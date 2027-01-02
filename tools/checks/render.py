#!/usr/bin/env python3
"""用真实 mihomo 内核校验生成的配置。

模拟 Xboard / subconverter的渲染过程，把节点注入模板后执行 `mihomo -t`，
并断言节点筛选（排除信息/倍率节点）和游戏专版端口。

用法：cd tools && python3 -m checks.render [mihomo 可执行文件路径]
      （默认读环境变量 MIHOMO，再默认 PATH 中的 mihomo）
"""
from __future__ import annotations

import copy
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

import build

# 节点名样本：真实格式 + 信息/倍率干扰项
NODES = [
    "🇭🇰 香港【华东】 S+ ⚡200M", "🇭🇰 香港 A+ ⚡500M", "🇩🇪 德国 S+ ⚡2.5G", "🇫🇷 法国 A ⚡1G",
    "🇺🇸 RN | 美东 | 水牛😐", "🇺🇸 DMIT | 美西 | 三网优化😀", "🇯🇵 Zouter | JP | 地😀", "🇸🇬 SG-01",
    "剩余流量：100 GB", "套餐到期：2027-01-01", "🇭🇰 香港 IPLC 倍率3",
]
JUNK = {"剩余流量：100 GB", "套餐到期：2027-01-01", "🇭🇰 香港 IPLC 倍率3"}
INFO = ["📋 订阅信息｜公告：德国节点维护", "订阅信息｜可用：100 GiB", "订阅信息｜有效至：2099-12-15"]
NODES.extend(INFO)
JUNK.update(INFO)
NODE_GROUPS = [g["name"] for g in build.S["groups"] if "$nodes" in g["proxies"]]
NO_NODE_GROUPS = [g["name"] for g in build.S["groups"] if "$nodes" not in g["proxies"]]


def proxies(nodes):
    return [{"name": n, "type": "ss", "server": "127.0.0.1", "port": 10000 + i,
             "cipher": "aes-128-gcm", "password": "x"} for i, n in enumerate(nodes)]


# ---------------------------------------------------------------- Xboard 渲染
def _is_regex(s: str) -> bool:
    return len(s) > 2 and s[0] == "/" and re.fullmatch(r"/.*/[a-z]*", s, re.S) is not None


def _pcre(s: str) -> re.Pattern:
    body, flags = s[1:s.rindex("/")], s[s.rindex("/") + 1:]
    return re.compile(body, re.I if "i" in flags else 0)


def xboard_render(tpl: dict, nodes: list[str]) -> dict:
    cfg = copy.deepcopy(tpl)
    cfg["proxies"] = proxies(nodes)
    for g in cfg["proxy-groups"]:
        # 上游先移除 regex，再在末尾追加匹配节点；不是在 regex 原位置插入。
        # 零节点时上游清理循环不执行，不能用“理想渲染”掩盖该限制。
        if not nodes:
            continue
        regex = [_pcre(p) for p in g["proxies"] if _is_regex(p)]
        literals = [p for p in g["proxies"] if not _is_regex(p)]
        matched = [n for n in nodes if not regex or any(p.search(n) for p in regex)]
        g["proxies"] = list(dict.fromkeys([*literals, *matched]))
    cfg["proxy-groups"] = [g for g in cfg["proxy-groups"] if g["proxies"]]
    return cfg


# ---------------------------------------------------------------- subconverter 渲染
def subconverter_render(base: dict, ini: str, nodes: list[str]) -> dict:
    cfg = copy.deepcopy(base)
    cfg["proxies"] = proxies(nodes)
    groups = []
    for line in ini.splitlines():
        if line.startswith("ruleset=") and line.endswith(",[]FINAL"):
            cfg["rules"].append(f"MATCH,{line[8:].split(',')[0]}")
        if not line.startswith("custom_proxy_group="):
            continue
        name, typ, *rest = line.split("=", 1)[1].split("`")
        g = {"name": name, "type": typ, "proxies": []}
        if typ == "url-test":
            url, opts = rest[-2], rest[-1].split(",")
            rest = rest[:-2]
            g |= {"url": url, "interval": int(opts[0]), "tolerance": int(opts[2])}
        for item in rest:
            if item.startswith("!!icon="):
                g["icon"] = item.removeprefix("!!icon=")
            elif item.startswith("[]"):
                g["proxies"].append(item[2:])
            else:
                g["proxies"].extend(n for n in nodes if re.search(item, n))
        groups.append(g)
    cfg["proxy-groups"] = groups
    return cfg


def assert_groups(cfg: dict, label: str):
    target = label.rsplit("-", 1)[1]
    ext = {"meta": "svg", "stash": "png"}[target]
    urls = [g["icon"] for g in cfg["proxy-groups"]]
    expected = build.S["groups"]
    if label.startswith("subconverter-"):
        expected = [expected[0], build.S["subscription_info"], *expected[1:]]
        assert cfg["proxy-groups"][1]["proxies"] == ["剩余流量：100 GB", "套餐到期：2027-01-01", *INFO]
    assert urls == [build.icon_url(g, target) for g in expected], label
    assert all(re.search(rf"/icons/{ext}/[^/]+-[0-9a-f]{{12}}\.{ext}$", url) for url in urls), label
    groups = {g["name"]: g["proxies"] for g in cfg["proxy-groups"]}
    if list(groups) != [g["name"] for g in expected]:
        sys.exit(f"[{label}] 策略组顺序/名称与 spec 不一致: {list(groups)}")
    want = [n for n in NODES if n not in JUNK]
    for name in NODE_GROUPS:
        got = [p for p in groups[name] if p in NODES]
        if set(got) != set(want):
            sys.exit(f"[{label}] {name} 节点筛选错误\n  期望 {want}\n  实际 {got}")
    for name in NO_NODE_GROUPS:
        if set(groups[name]) & set(NODES):
            sys.exit(f"[{label}] {name} 不应包含节点")


def mihomo_test(exe: str, cfg: dict, label: str, workdir: Path):
    d = workdir / label
    d.mkdir()
    f = d / "config.yaml"
    f.write_text(yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False), encoding="utf-8")
    r = subprocess.run([exe, "-t", "-d", str(d), "-f", str(f)], capture_output=True, text=True, timeout=300)
    out = (r.stdout + r.stderr).strip()
    ok = r.returncode == 0 and "test is successful" in out
    print(f"{'✓' if ok else '✗'} {label}")
    if not ok:
        print(out)
        sys.exit(1)


def main():
    exe = (sys.argv[1] if len(sys.argv) > 1 else None) or os.environ.get("MIHOMO") or shutil.which("mihomo")
    if not exe:
        sys.exit("找不到 mihomo，可执行：python3 -m checks.render /path/to/mihomo")
    meta_tpl = yaml.safe_load(build.xboard("meta"))
    stash_tpl = yaml.safe_load(build.xboard("stash"))
    base = yaml.safe_load(build.base("meta"))
    ini = build.ini("meta")


    xb = xboard_render(meta_tpl, NODES)
    assert_groups(xb, "xboard-meta")
    assert_groups(xboard_render(stash_tpl, NODES), "xboard-stash")
    sub = subconverter_render(base, ini, NODES)
    assert_groups(sub, "subconverter-meta")
    # 模拟完成重命名后的信息节点，保证有无 Emoji 均不进入自动选择或业务组。
    marker = build.S["subscription_info"]["marker"]
    renamed = [marker + "德国节点流量耗尽，15 日恢复", "📅 " + marker + "有效期限：2099-12-15",
               "📊 " + marker + "本月已用：5 GB", marker + "流量额度：1 PiB"]
    for variant in (ini, build.ini("meta", gaming=True), build.ini("meta", overseas=True), build.ini("stash")):
        rendered = subconverter_render(base, variant, [*renamed, "德国 S+"])["proxy-groups"]
        assert [g["name"] for g in rendered[:3]] == ["默认代理", "订阅信息", "自动选择"]
        assert rendered[1]["proxies"] == renamed
        assert not any(set(g["proxies"]) & set(renamed) for g in rendered if g["name"] != "订阅信息")
    stash_base = yaml.safe_load(build.base("stash"))
    assert_groups(subconverter_render(stash_base, build.ini("stash"), NODES), "subconverter-stash")
    assert xb["mixed-port"] == 7897 and not {"port", "socks-port"} & xb.keys()
    assert not xb["ipv6"] and xb["ntp"]["enable"] and not xb["ntp"]["write-to-system"]
    assert xb["proxy-groups"][1]["proxies"] == [p for p in NODES if p not in JUNK]
    game_ini = build.ini("meta", gaming=True)
    assert game_ini.endswith("/" + build.GAME_BASE + "\n")
    game = subconverter_render(yaml.safe_load(build.base("meta", gaming=True)), game_ini, NODES)
    ordinary = copy.deepcopy(game)
    listeners = ordinary.pop("listeners")
    extra = ordinary["proxy-groups"][-2:]
    del ordinary["proxy-groups"][-2:]
    assert ordinary == sub
    assert len(listeners) == 2
    for listener, group, port, name, default in zip(
        listeners, extra, (7898, 7899), ("国内游戏", "国外游戏"), ("DIRECT", "默认代理")
    ):
        assert listener["type"] == "socks" and listener["listen"] == "127.0.0.1" and listener["udp"]
        assert listener["port"] == port and listener["proxy"] == group["name"] == name
        assert group["type"] == "select" and group["proxies"][0] == default
        assert re.search(rf"/icons/svg/{listener['name']}-[0-9a-f]{{12}}\.svg$", group["icon"])
        assert [p for p in group["proxies"] if p in NODES] == [p for p in NODES if p not in JUNK]
    print("✓ 策略组顺序 / 节点筛选 / 双 SOCKS 游戏专版")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        mihomo_test(exe, game, "subconverter-game", tmp)
        mihomo_test(exe, xb, "xboard-meta", tmp)
        mihomo_test(exe, sub, "subconverter-meta", tmp)
        overseas_ini = build.ini("meta", overseas=True)
        assert overseas_ini.endswith("/" + build.OVERSEAS_BASE + "\n")
        overseas = subconverter_render(yaml.safe_load(build.base("meta", overseas=True)), overseas_ini, NODES)
        expected = copy.deepcopy(sub)
        expected["dns"] = build.meta_dns(overseas=True)
        expected["rules"] = [r for r in sub["rules"] if not r.startswith("AND,((NETWORK,udp),")]
        for group in expected["proxy-groups"]:
            if group["type"] == "select" and group["name"] not in ("AdBlock", "订阅信息"):
                group["proxies"].remove("DIRECT")
                group["proxies"].insert(0, "DIRECT")
        assert overseas == expected
        mihomo_test(exe, overseas, "subconverter-overseas", tmp)
        # 测速组只接受真实节点；全过滤的订阅须由订阅端拒绝，不能静默改为 DIRECT。
        for cfg in (xboard_render(meta_tpl, sorted(JUNK)), subconverter_render(base, ini, sorted(JUNK)),
                    subconverter_render(base, ini, [])):
            assert not any(g["proxies"] for g in cfg["proxy-groups"] if g["name"] == "自动选择")
        assert any(_is_regex(p) for g in xboard_render(meta_tpl, [])["proxy-groups"] for p in g["proxies"])
        print("! Xboard 零节点：上游可能残留 regex，需要订阅服务端处理；未声称可直接导入")


if __name__ == "__main__":
    main()
