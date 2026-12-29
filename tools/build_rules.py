#!/usr/bin/env python3
"""合并本地 rules/*.txt 与上游列表，生成发布到 rules 分支的规则集。

用法：
  python3 tools/build_rules.py --out dist --mihomo /path/to/mihomo [--previous old/manifest.json]
  python3 tools/build_rules.py --conflicts      只下载并报告集合间的覆盖关系，不生成文件

输出（dist/，mihomo 与 Stash 共用同一目录）：
  mihomo/<集合>.mrs     domain / ipcidr（mihomo convert-ruleset 转换）
  mihomo/<集合>.yaml    classical（游戏下载正则与 BT 进程）
  manifest.json         每个集合的条目数、来源与内容指纹，供下次比较
失败（退出码 1，不应发布）：spec 自检失败；任一上游下载/解析失败；某集合或某上游条目数比上一版少 30% 以上；
本地条目被前面去向不同的集合整体截走或 Claude 域名进入 geosite:cn（tools/checks/upstream.py）；转换失败。
"""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import ipaddress
import json
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import yaml

import build
from github_api import make_request

GEO_RAW = "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo"
SHRINK_LIMIT = 0.7  # 新条目数低于上一版的 70% 视为上游异常
SHRINK_MIN_BASE = 50  # 上一版不足 50 条的小集合/小上游正常增删比例大，不做骤减判断


# ---------------------------------------------------------------- 下载与解析
def source_url(src: str) -> tuple[str, str | None]:
    kind, _, name = src.partition(":")
    if kind in ("geosite", "geoip") and name:
        return f"{GEO_RAW}/{kind}/{name}.yaml", None
    spec = build.S["upstream"][src]
    return spec["url"], spec.get("plain")


def _download(url: str) -> str:
    for attempt in range(1, 4):
        try:
            req = make_request(url, "ACL4SSR-rules-builder")
            with urllib.request.urlopen(req, timeout=60) as resp:
                return resp.read().decode("utf-8", "replace")
        except Exception as exc:  # noqa: BLE001 - 统一重试
            if attempt == 3:
                raise RuntimeError(f"下载失败 {url}: {exc}") from exc
            time.sleep(2 * attempt)


def fetch(src: str) -> list[str]:
    url, plain = source_url(src)
    body = _download(url)
    if src == "github-actions":
        rows = [host for host in json.loads(body)["domains"]["actions"]
                if re.fullmatch(r"productionresultssa[0-9]+\.blob\.core\.windows\.net", host)]
    elif url.endswith((".yaml", ".yml")):
        rows = yaml.safe_load(body).get("payload") or []
    else:
        rows = [line.strip() for line in body.splitlines()
                if line.strip() and not line.lstrip().startswith(("#", "!"))]
    out = []
    for row in rows:
        row = str(row).strip().strip("'\"").lower()
        if not row:
            continue
        if plain == "suffix" and not row.startswith(("+.", ".", "*")):
            row = "+." + row
        out.append(row)
    if not out:
        raise RuntimeError(f"上游为空 {src}: {url}")
    return out


def needed_sources() -> list[str]:
    """需要下载的全部上游（Stash 的集合是 mihomo 的子集，按 meta 收集即可）。"""
    return sorted({src for n in build.SETS for src in build.sources(n, "meta")})


def fetch_all(sources: list[str] | None = None) -> dict[str, list[str]]:
    sources = needed_sources() if sources is None else sources
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        return dict(zip(sources, pool.map(fetch, sources)))


# ---------------------------------------------------------------- 合并
def _host(entry: str) -> str:
    return entry[2:] if entry.startswith("+.") else entry.removeprefix(".")


def _parents(host: str):
    while "." in host:
        host = host.partition(".")[2]
        yield host


def merge_domains(rows: list[str]) -> list[str]:
    """去重；删除已被同集合内 +.父域 覆盖的条目（同一去向，结果不变）。"""
    unique = sorted(set(rows))
    suffixes = {e[2:] for e in unique if e.startswith("+.")}
    out = []
    for entry in unique:
        if "*" in entry:
            out.append(entry)
            continue
        host = _host(entry)
        if any(p in suffixes for p in _parents(host)):
            continue
        if not entry.startswith("+.") and host in suffixes:
            continue
        out.append(entry)
    return out


def merge_ips(rows: list[str]) -> list[str]:
    nets = [ipaddress.ip_network(r, strict=False) for r in rows]
    v4 = ipaddress.collapse_addresses(n for n in nets if n.version == 4)
    v6 = ipaddress.collapse_addresses(n for n in nets if n.version == 6)
    return [str(n) for n in (*v4, *v6)]


def collect(cache: dict, target: str = "meta") -> dict[str, list[str]]:
    result = {}
    for name in build.SETS:
        if not build.has_provider(name, target):
            continue
        rows = build.local_rows(name)
        for src in build.sources(name, target):
            rows += cache[src]
        kind = build.set_type(name)
        if kind == "classical":
            result[name] = [build.classical_line(r) for r in dict.fromkeys(rows)]
        elif kind == "ip":
            result[name] = merge_ips(rows)
        else:
            result[name] = merge_domains(rows)
        if not result[name]:
            raise RuntimeError(f"[{target}] 集合为空: {name}")
    return result


# ---------------------------------------------------------------- 按客户端语义匹配域名（供检查与报告使用）
class DomainMatcher:
    """按 mihomo/Stash 的 domain 语义匹配：x 精确；+.x 含自身与子域；.x 仅子域；
    classical 的 DOMAIN / DOMAIN-SUFFIX / DOMAIN-REGEX。通配符条目不参与（无法离线等价判断）。"""

    def __init__(self, entries: list[str]):
        self.exact, self.suffix, self.sub, self.regex = set(), set(), set(), []
        for e in entries:
            if e.startswith(("PROCESS-NAME,", "process:")):
                continue  # 进程规则与域名无关
            if e.startswith("DOMAIN-REGEX,"):
                self.regex.append(re.compile(e.split(",", 1)[1]))
            elif e.startswith("DOMAIN-SUFFIX,"):
                self.suffix.add(e.split(",", 1)[1])
            elif e.startswith("DOMAIN,"):
                self.exact.add(e.split(",", 1)[1])
            elif e.startswith("+."):
                self.suffix.add(e[2:])
            elif e.startswith("."):
                self.sub.add(e[1:])
            elif "*" not in e:
                self.exact.add(e)

    def _parent(self, host: str) -> bool:
        return any(p in self.suffix or p in self.sub for p in _parents(host))

    def match(self, host: str) -> bool:
        if host in self.exact or host in self.suffix or self._parent(host):
            return True
        return any(r.search(host) for r in self.regex)

    def covers(self, row: str) -> bool:
        """本地条目整体被覆盖：精确条目命中即算；+.x 需 x 自身按后缀命中（只截走某些子域不算）。"""
        if row.startswith("regex:"):
            return False
        if row.startswith("+."):
            host = row[2:]
            return host in self.suffix or self._parent(host)
        return self.match(row)


def route_table(sets: dict[str, list[str]]) -> list[tuple[str, str, DomainMatcher]]:
    """按 spec 顺序排列的 (集合, 去向, 匹配器)，只含有去向的域名/classical 集合。"""
    domains = {**sets, **{n: build.local_rows(n) for n, item in build.SETS.items() if "suffix" in item}}
    return [(item["name"], item["to"], DomainMatcher(domains[item["name"]])) for item in build.S["sets"]
            if isinstance(item, dict) and item.get("to") and item["name"] in domains
            and build.set_type(item["name"]) != "ip"]


def route(table: list[tuple[str, str, DomainMatcher]], host: str) -> tuple[str | None, str | None]:
    """域名规则中第一个命中的 (集合, 去向)；都未命中返回 (None, None)，即按 IP / 兜底。"""
    for name, to, matcher in table:
        if matcher.match(host):
            return name, to
    return None, None


# ---------------------------------------------------------------- 输出
def write_outputs(out: Path, sets: dict[str, list[str]], mihomo: str):
    (out / build.RULES_SUBDIR).mkdir(parents=True, exist_ok=True)
    for name, rows in sets.items():
        rel = build.provider_file(name)
        path = out / rel
        if rel.endswith(".yaml"):
            path.write_text(yaml.safe_dump({"payload": rows}, allow_unicode=True, sort_keys=False, width=100000),
                            encoding="utf-8")
            continue
        behavior = "ipcidr" if build.set_type(name) == "ip" else "domain"
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as tmp:
            tmp.write("\n".join(rows) + "\n")
        r = subprocess.run([mihomo, "convert-ruleset", behavior, "text", tmp.name, str(path)],
                           capture_output=True, text=True)
        Path(tmp.name).unlink()
        if r.returncode != 0 or not path.exists() or path.stat().st_size == 0:
            raise RuntimeError(f"mrs 转换失败 {rel}: {r.stdout}{r.stderr}")


def _shrunk(old, new) -> bool:
    return bool(old) and old >= SHRINK_MIN_BASE and new < old * SHRINK_LIMIT


def check_shrink(manifest: dict, previous: dict) -> list[str]:
    """集合与单个上游都检查：两个广告源合并成一个集合，其中一个腰斩时集合整体可能仍在阈值内。"""
    problems = []
    pct = int((1 - SHRINK_LIMIT) * 100)
    for name, count in manifest["counts"].items():
        # 旧版 manifest 按客户端分组（counts.meta.<集合>），兼容一次
        old = previous.get("counts", {}).get(name) or previous.get("counts", {}).get("meta", {}).get(name)
        if _shrunk(old, count):
            problems.append(f"{name}: {old} → {count}（减少超过 {pct}%）")
    for src, count in manifest["upstream_counts"].items():
        old = previous.get("upstream_counts", {}).get(src)
        if _shrunk(old, count):
            problems.append(f"[上游] {src}: {old} → {count}（减少超过 {pct}%）")
    return problems


# ---------------------------------------------------------------- 覆盖关系报告
def _covered(host: str, exact: set[str], suffixes: set[str]) -> bool:
    return host in exact or host in suffixes or any(p in suffixes for p in _parents(host))


def conflicts(cache: dict, target: str = "meta"):
    """列出排序后可能改变去向的条目：后面集合的条目被前面不同去向的集合覆盖。"""
    order = [item["name"] for item in build.S["sets"]
             if isinstance(item, dict) and item.get("to") and build.set_type(item["name"]) == "domain"
             and ("suffix" in item or build.has_provider(item["name"], target))]
    per_source = {}
    for name in order:
        for src in ["local", *build.sources(name, target)]:
            rows = build.local_rows(name) if src == "local" else cache[src]
            per_source[(name, src)] = rows
    for i, later in enumerate(order):
        for earlier in order[:i]:
            if build.SETS[earlier]["to"] == build.SETS[later]["to"]:
                continue
            e_rows = [r for (n, _), rows in per_source.items() if n == earlier for r in rows]
            exact = {r for r in e_rows if not r.startswith(("+.", "."))}
            suffixes = {_host(r) for r in e_rows if r.startswith("+.")}
            for (n, src), rows in per_source.items():
                if n != later:
                    continue
                hits = [r for r in rows if "*" not in r and _covered(_host(r), exact, suffixes)]
                if hits:
                    sample = ", ".join(hits[:6]) + (" ..." if len(hits) > 6 else "")
                    print(f"{later}[{src}] 被 {earlier}（{build.SETS[earlier]['to']}）截走 {len(hits)} 条: {sample}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path)
    ap.add_argument("--mihomo")
    ap.add_argument("--previous", type=Path)
    ap.add_argument("--conflicts", action="store_true")
    args = ap.parse_args()
    if not args.conflicts and (not args.out or not args.mihomo):
        ap.error("需要 --out 与 --mihomo")

    problems = build.validate_spec()
    if problems:
        print("src/spec.yaml / rules/ 自检失败，本次不发布：\n" + "\n".join(f"  {p}" for p in problems))
        return 1
    cache = fetch_all()
    if args.conflicts:
        conflicts(cache)
        return 0
    sets = collect(cache)
    manifest = {
        "generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "counts": {n: len(rows) for n, rows in sets.items()},
        "sources": {n: build.sources(n, "meta") for n in build.SETS},
        "upstream_counts": {src: len(rows) for src, rows in cache.items()},
    }
    if args.previous and args.previous.exists() and args.previous.stat().st_size:
        previous = json.loads(args.previous.read_text(encoding="utf-8"))
        # v2fly #4537：仅在分拆后可逐条还原旧版 64 条清单时迁移基线。
        # 新版 manifest 继续分别记录、校验两个真实上游的数量。
        counts = previous.get("upstream_counts", {})
        if counts.get("geosite:github") == 64 and "github-actions" not in counts:
            migrated = {f"productionresultssa{i}.blob.core.windows.net" for i in range(20)}
            original = set(cache["geosite:github"]) | (migrated & set(cache["github-actions"]))
            digest = hashlib.sha256("\n".join(sorted(original)).encode()).hexdigest()
            if digest == "c054d358e0ae0d07f18a48e6da19c6ac1d5d193a20e7520d54226509ab662c9a":
                counts["geosite:github"] -= len(migrated)
        problems = check_shrink(manifest, previous)
        if problems:
            print("条目数异常减少，本次不发布：\n" + "\n".join(problems))
            return 1
    # 与发布内容同一份数据：本地条目被上游截走 / Claude 进入 cn 时不发布，客户端继续用上一版
    from checks import upstream
    problems, notes = upstream.check(cache, sets)
    if notes:
        print("\n".join(notes))
    if problems:
        print("本地规则与当日上游冲突，本次不发布：\n" + "\n".join(problems))
        return 1
    args.out.mkdir(parents=True, exist_ok=True)
    write_outputs(args.out, sets, args.mihomo)
    # 内容指纹：只覆盖规则内容（不含生成时间），内容未变时 Action 不重复发布
    digest = hashlib.sha256()
    for path in sorted(args.out.rglob("*")):
        if path.is_file() and path.parent != args.out:
            digest.update(path.relative_to(args.out).as_posix().encode() + b"\0" + path.read_bytes())
    manifest["content_sha256"] = digest.hexdigest()
    (args.out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    (args.out / "README.md").write_text(
        "# rules 分支（自动生成，请勿手改）\n\n"
        "由 master 上的 `tools/build_rules.py` 合并 `rules/*.txt` 与上游列表生成，每日更新。\n"
        "`mihomo/` 目录同时供 mihomo（Clash Party / CMFA）与 Stash 下载（mrs 两边同格式，Stash 不用其中的 bt）；条目数见 `manifest.json`。\n",
        encoding="utf-8")
    print("  ".join(f"{n}:{c}" for n, c in manifest["counts"].items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
