#!/usr/bin/env python3
"""从 src/spec.yaml 生成全部客户端配置。

用法：
  python3 tools/build.py          生成/覆盖输出文件
  python3 tools/build.py --check  只检查输出是否与源头一致（CI 用），不一致时退出码 1
"""
from __future__ import annotations

import copy
import hashlib
import ipaddress
import json
import re
import subprocess
import sys
from pathlib import Path
from textwrap import indent

import yaml

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "src" / "spec.yaml"
# 客户端：meta = mihomo（Clash Party / CMFA），stash = Stash iOS/macOS。两者用同一份规则集，
# sets 里 clients: [meta] 表示 Stash 不生成（仅进程规则）。
TARGETS = ("meta", "stash")
RULES_DIR = ROOT / "rules"

S = yaml.safe_load(SPEC.read_text(encoding="utf-8"))
CDN = S["cdn"]
REPO = S["repo"]
RAW_SELF = f"https://raw.githubusercontent.com/{REPO}/master"
RULES_BASE = f"{CDN}/{REPO}@{S['rules_branch']}"
RULES_SUBDIR = "mihomo"  # rules 分支内的目录（历史名称；Stash 也下载这里的文件，mrs 两边同格式）
GENERATED = "由 tools/build.py 根据 src/spec.yaml 生成，请勿手改。"


DNS_GROUP = S["dns_group"]

# ---------------------------------------------------------------- 节点筛选正则
NODES_RE = f"^(?!.*({S['node_exclude']})).*"


# ---------------------------------------------------------------- 规则集
SETS = {item["name"]: item for item in S["sets"] if isinstance(item, dict) and "name" in item}


def set_type(name: str) -> str:
    return SETS[name].get("type", "domain")


def enabled(name: str, target: str) -> bool:
    """集合是否在该客户端生成（clients 省略 = 全部客户端）。"""
    return target in SETS[name].get("clients", TARGETS)


def pin_targets(value: str | list[str]) -> list[str]:
    """spec pin 的值：集合名，或集合名列表（任一集合覆盖即算已固定）。"""
    return [value] if isinstance(value, str) else list(value)


def local_rows(name: str) -> list[str]:
    """rules/<name>.txt：每行一条，# 注释；domain 用 x / +.x，classical 另可 regex: / process:，ip 为 CIDR。"""
    if "suffix" in SETS[name]:
        return ["+." + SETS[name]["suffix"]]
    path = RULES_DIR / f"{name}.txt"
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith(("regex:", "process:")) and set_type(name) != "classical":
            sys.exit(f"rules/{name}.txt: 只有 classical 集合允许 regex: / process: 条目：{line}")
        if line.startswith("process:"):
            # 进程名（Windows 含 .exe）或安卓包名；mihomo 按不区分大小写的完整名称匹配
            if not re.fullmatch(r"process:[a-z0-9][a-z0-9._+-]*", line):
                sys.exit(f"rules/{name}.txt: 进程名只能用小写字母、数字与 ._+-：{line}")
        elif set_type(name) == "ip":
            ipaddress.ip_network(line, strict=False)
        elif not line.startswith("regex:") and not re.fullmatch(r"(\+\.)?[a-z0-9*_-]+(\.[a-z0-9*_-]+)*", line):
            sys.exit(f"rules/{name}.txt: 无法识别的条目：{line}")
        rows.append(line)
    return rows


def classical_line(row: str) -> str:
    if row.startswith("regex:"):
        return f"DOMAIN-REGEX,{row[6:]}"
    if row.startswith("process:"):
        return f"PROCESS-NAME,{row[8:]}"
    if row.startswith("+."):
        return f"DOMAIN-SUFFIX,{row[2:]}"
    return f"DOMAIN,{row}"


def sources(name: str, target: str) -> list[str]:
    return list(SETS[name].get("from", [])) if enabled(name, target) else []


def has_provider(name: str, target: str) -> bool:
    return "suffix" not in SETS[name] and enabled(name, target) and bool(local_rows(name) or sources(name, target))


def provider_file(name: str) -> str:
    # domain / ipcidr 用 mrs 二进制（mihomo；Stash iOS 3.1.1+ 同样支持），classical 只能 yaml
    ext = "yaml" if set_type(name) == "classical" else "mrs"
    return f"{RULES_SUBDIR}/{name}.{ext}"


def providers(target: str) -> dict:
    out = {}
    for name in SETS:
        if not has_provider(name, target):
            continue
        rel = provider_file(name)
        behavior = {"domain": "domain", "ip": "ipcidr", "classical": "classical"}[set_type(name)]
        out[name] = {
            "type": "http",
            "behavior": behavior,
            "format": rel.rsplit(".", 1)[1],
            "interval": S["provider_interval"],
            # 独立子目录（与 URL 同构）：与旧配置的缓存隔离，换配置时必定重新下载，
            # 不会读到旧版 Stash 配置缓存的小广告列表
            "path": f"./ruleset/acl4ssr/{rel}",
            "url": f"{RULES_BASE}/{rel}",
        }
    return out


def rules(target: str, *, overseas: bool = False) -> list[str]:
    out = []
    # 紧贴原业务规则，避免全局 UDP 拦截抢在私网、直连、游戏等规则之前。
    ports = "/".join(map(str, S["quic_udp_ports"]))
    transport = "PROTOCOL,QUIC" if target == "stash" else f"DST-PORT,{ports}"
    exemptions = [
        f"(RULE-SET,{item['name']})" for item in S["sets"]
        if item.get("to") in S["quic_exempt_groups"] and has_provider(item["name"], target)
    ]
    exemptions.extend(f"(DOMAIN-SUFFIX,{suffix})" for suffix in S["quic_voice_suffixes"])

    def route(condition: str, to: str, suffix: str = "") -> None:
        if not overseas and to in S["quic_proxy_groups"]:
            if condition != "MATCH":
                # 不给 IP 集合额外触发 DNS。游戏和语音可能也命中通用服务域名。
                guard = f"(NETWORK,udp),({transport}),({condition}{suffix})"
                if target == "meta":
                    guard += f",(NOT,((OR,({','.join(exemptions)}))))"
                out.append(f"AND,({guard}),REJECT")
            elif target == "stash":
                # 只有能识别协议时才拦截兜底，不能将裸 IP 的游戏 UDP 视作 QUIC。
                out.append("AND,((NETWORK,udp),(PROTOCOL,QUIC)),REJECT")
        out.append(f"{condition},{to}{suffix}")

    if target == "stash":
        # Stash 用 follow-rule + DoH 端点 IP 规则指定出站（该 IP 的其他流量也受影响）
        for u in S["dns_remote"]:
            ip = re.match(r"https://([\d.]+)/", u).group(1)
            out.append(f"IP-CIDR,{ip}/32,{DNS_GROUP},no-resolve")
    for item in S["sets"]:
        if "match" in item:
            route("MATCH", item["match"])
        elif "suffix" in item:
            route(f"DOMAIN-SUFFIX,{item['suffix']}", item["to"])
        elif item.get("to"):
            name, to = item["name"], item["to"]
            ip_suffix = ",no-resolve" if item.get("no_resolve") and set_type(name) == "ip" else ""
            if has_provider(name, target):
                route(f"RULE-SET,{name}", to, ip_suffix)
    return out


# ---------------------------------------------------------------- 策略组
PNG_DIR = ROOT / "icons" / "png"
ICON_INDEX = PNG_DIR / "manifest.json"
ICONS = json.loads(ICON_INDEX.read_text(encoding="utf-8")) if ICON_INDEX.exists() else {}


def build_icons(check: bool) -> list[str]:
    # 只转换变更的原图，避免不同平台渲染器版本导致无关图标的地址变化。
    changed = []
    for name in sorted({g["icon"] for g in S["groups"] + S["game_listeners"] + [S["subscription_info"]]}):
        svg = ROOT / "icons" / f"{name}.svg"
        original = svg.read_bytes()
        source = hashlib.sha256(original).hexdigest()
        versioned = svg.parent / "svg" / f"{name}-{source[:12]}.svg"
        if not versioned.is_file() or versioned.read_bytes() != original:
            if check:
                sys.exit(f"版本化 SVG 缺失或已变更：{name}，请运行 python3 tools/build.py")
            versioned.parent.mkdir(exist_ok=True)
            versioned.write_bytes(original)
            changed.append(str(versioned.relative_to(ROOT)))
        entry = ICONS.get(name, {})
        digest = entry.get("png", "")
        path = PNG_DIR / f"{name}-{digest[:12]}.png"
        if entry.get("svg") == source and path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == digest:
            continue
        if check:
            sys.exit(f"图标缺失或已变更：{name}，请运行 python3 tools/build.py")
        try:
            data = subprocess.check_output(["rsvg-convert", "-w", "256", "-h", "256", str(svg)])
        except FileNotFoundError:
            sys.exit("生成新图标需要 rsvg-convert，请安装 librsvg 后重试")
        digest = hashlib.sha256(data).hexdigest()
        path = PNG_DIR / f"{name}-{digest[:12]}.png"
        PNG_DIR.mkdir(exist_ok=True)
        path.write_bytes(data)
        ICONS[name] = {"svg": source, "png": digest}
        changed.append(str(path.relative_to(ROOT)))
    if any(path.endswith(".png") for path in changed):
        ICON_INDEX.write_text(json.dumps(ICONS, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        changed.append(str(ICON_INDEX.relative_to(ROOT)))
    return changed


def icon_url(group: dict, target: str) -> str:
    name = group["icon"]
    ext = "svg" if target == "meta" else "png"
    return f"{CDN}/{REPO}@master/icons/{ext}/{name}-{ICONS[name][ext][:12]}.{ext}"


def xboard_groups(target: str) -> list[dict]:
    """Xboard：/正则/i 为节点筛选；不含正则的组 Xboard 会自动追加全部节点，用 /^$/ 阻止。"""
    out = []
    for g in S["groups"]:
        typ = g.get("type", "select")
        proxies = [f"/{NODES_RE}/i" if p == "$nodes" else p for p in g["proxies"]]
        if "$nodes" not in g["proxies"]:
            proxies.append("/^$/")  # 不匹配任何节点
        d = {"name": g["name"], "type": typ, "icon": icon_url(g, target)}
        if typ == "url-test":
            d |= {"url": S["test_url"], "interval": S["test_interval"], "tolerance": g.get("tolerance", 50), "lazy": True}
        d["proxies"] = proxies
        out.append(d)
    return out


def ini_groups(target: str, *, gaming: bool = False, overseas: bool = False) -> list[str]:
    # 只展示信息，不作为任何分流规则的目标；允许转换器添加 Emoji 前缀。
    info = S["subscription_info"]
    marker = info["marker"]
    out = []
    node_re = NODES_RE.replace("订阅信息｜", f"{marker}|订阅信息｜")
    groups = list(S["groups"])
    if gaming:
        groups.extend({**g, "name": g["proxy"]} for g in S["game_listeners"])
    for g in groups:
        typ = g.get("type", "select")
        proxies = g["proxies"]
        if overseas and typ == "select" and "$nodes" in proxies:
            proxies = ["DIRECT", *(p for p in proxies if p != "DIRECT")]
        parts = [f"(?i){node_re}" if p == "$nodes" else f"[]{p}" for p in proxies]
        # asdlokj1qpi233/subconverter 的 !! 扩展字段；测速地址和时间参数仍放在最后。
        parts.append(f"!!icon={icon_url(g, target)}")
        line = f"custom_proxy_group={g['name']}`{typ}`" + "`".join(parts)
        if typ == "url-test":
            line += f"`{S['test_url']}`{S['test_interval']},,{g.get('tolerance', 50)}"
        out.append(line)
        if g["name"] == info["after"]:
            out.append(f"custom_proxy_group={info['name']}`select`({marker}|{info['match']})`!!icon={icon_url(info, target)}")
    return out


# ---------------------------------------------------------------- 全局与 DNS
def fake_ip_filter() -> list:
    campus = [domain for item in S["dns_campus"] for domain in item["domains"]]
    ntp = [host.format(i) for host, count in S["fake_ip_ntp_pools"].items() for i in range(1, count + 1)]
    return list(dict.fromkeys([*S["dns_private_domains"], *S["dns_system_domains"], *campus, *S["fake_ip_filter"], *ntp]))


def dns_policy(target: str, *, overseas: bool = False) -> dict:
    policy = {"rule-set:private-domain": ["system"], **{domain: ["system"] for domain in S["dns_system_domains"]}}
    remote = S["overseas"]["dns"] if overseas else S["dns_remote"]
    if not overseas:
        for item in S["dns_campus"]:
            policy.update({domain: item["servers"] for domain in item["domains"]})
    # 按业务顺序匹配，避免 GitHub 被 Microsoft、YouTube 被 Google 抢先。
    for name, item in SETS.items():
        key = f"rule-set:{name}"
        if "suffix" in item:
            policy["+." + item["suffix"]] = [f"{u}#{item['to']}" for u in remote] if target == "meta" else remote
        elif name in S["dns_china_sets"]:
            policy[key] = remote if overseas else S["dns_china"]
        elif (target == "meta" and set_type(name) == "domain"
              and item.get("to") not in (None, "DIRECT", "AdBlock")):
            policy[key] = [f"{u}#{item['to']}" for u in remote]
    return policy


def meta_general() -> dict:
    return copy.deepcopy(S["clients"]["meta"]["general"])


def meta_sniffer() -> dict:
    return {"sniffer": copy.deepcopy(S["clients"]["meta"]["sniffer"])}


def meta_dns(*, overseas: bool = False) -> dict:
    # 海外版保留内网和业务策略，节点和直连域名也改用境外解析。
    source = S["overseas"] if overseas else S
    remote = source["dns"] if overseas else S["dns_remote"]
    direct = remote if overseas else S["dns_china"]
    dns = copy.deepcopy(S["clients"]["meta"]["dns"])
    dns.update({
        "default-nameserver": source["dns_bootstrap"],
        "nameserver": [f"{u}#{DNS_GROUP}" for u in remote],
        "proxy-server-nameserver": direct,
        "direct-nameserver": direct,
        "nameserver-policy": dns_policy("meta", overseas=overseas),
        "fake-ip-filter": fake_ip_filter(),
    })
    return dns


def stash_general() -> dict:
    return copy.deepcopy(S["clients"]["stash"]["general"])


def stash_dns() -> dict:
    dns = copy.deepcopy(S["clients"]["stash"]["dns"])
    dns.update({
        "default-nameserver": S["dns_bootstrap"],
        "nameserver": S["dns_remote"],
        # 节点域名用国内 DNS 直连解析，不跟随 follow-rule（需 Stash iOS 3.6+）
        "proxy-server-nameserver": S["dns_china"],
        "nameserver-policy": dns_policy("stash"),  # rule-set: 需 3.6+
        "fake-ip-filter": fake_ip_filter(),
    })
    return dns


# ---------------------------------------------------------------- YAML 输出
class _NoAliasDumper(yaml.SafeDumper):
    """不输出 &id/*id 锚点别名：Stash 等客户端无法正确展开。"""

    def ignore_aliases(self, data):
        return True


def _dump(obj, flow=False) -> str:
    return yaml.dump(
        obj, Dumper=_NoAliasDumper, allow_unicode=True, sort_keys=False, width=100000,
        default_flow_style=None if flow else False,
    )


def dns_yaml(dns: dict) -> str:
    # 策略的短列表用行内格式，较长的 Fake-IP 例外放在最后。
    settings = dns.copy()
    policy = settings.pop("nameserver-policy")
    filters = settings.pop("fake-ip-filter")
    body = _dump(settings)
    body += "\n" + _dump({"nameserver-policy": policy}, flow=True)
    body += "\n# 以下域名返回真实 IP，不改变分流去向。\n" + _dump({"fake-ip-filter": filters})
    return "dns:\n" + indent(body, "  ")


def _comment(lines: list[str], mark="#") -> str:
    return "".join(f"{mark} {line}".rstrip() + "\n" for line in lines)


def yaml_doc(header: list[str], *sections: tuple[str, str]) -> str:
    out = _comment(header)
    for note, body in sections:
        out += "\n"
        if note:
            out += _comment(note.splitlines())
        out += body
    return out


def full_config(target: str, *, with_groups: bool, final: bool, overseas: bool = False) -> list[tuple[str, str]]:
    gen, dns = (meta_general(), meta_dns(overseas=overseas)) if target == "meta" else (stash_general(), stash_dns())
    sec = [("", _dump(gen))]
    if target == "meta":
        sec.append(("从 HTTP、TLS 或 QUIC 握手识别域名，用于分流。", _dump(meta_sniffer())))
    sec.append(("", dns_yaml(dns)))
    if with_groups:
        sec.append(("节点由 Xboard 注入", "proxies: []\n"))
        sec.append(("", _dump({"proxy-groups": xboard_groups(target)})))
    sec.append(("", _dump({"rule-providers": providers(target)}, flow=True)))
    r = rules(target, overseas=overseas)
    if not final:
        r = [x for x in r if not x.startswith("MATCH,")]  # FINAL 由 ini 生成
    sec.append(("", _dump({"rules": r})))
    return sec


HDR = {
    "meta": [
        f"境外业务按组解析，其他境外查询经 {DNS_GROUP}；国内和直连域名用国内 DNS，内网用系统 DNS。",
        "BT 进程直连依赖进程查找，请勿关闭 find-process-mode。",
    ],
    "stash": [
        "需 Stash iOS 3.6+ 或 macOS 4.3+。与 mihomo 共用规则集，不含 BT 进程规则。",
        f"境外 DoH 通过 follow-rule 和端点 IP 规则走 {DNS_GROUP}。",
    ],
}
LABEL = {"meta": "mihomo", "stash": "Stash"}


XBOARD_NAME = {"meta": "custom.clashmeta.yaml", "stash": "custom.stash.yaml"}
INI_NAME = {"meta": "ACL4SSR_Online_Full_AdblockPlus.ini", "stash": "ACL4SSR_Online_Full_AdblockPlus_Stash.ini"}
BASE_NAME = {"meta": "dns_enhanced.yml", "stash": "dns_enhanced_stash.yml"}


def xboard(target: str) -> str:
    name = XBOARD_NAME[target]
    hdr = [f"Xboard · {LABEL[target]} 订阅模板（{name}）", GENERATED,
           "Xboard 按 /正则/i 筛选节点；/^$/ 表示不追加节点。", *HDR[target]]
    return yaml_doc(hdr, *full_config(target, with_groups=True, final=True))


GAME_INI = "ACL4SSR_Online_Full_AdblockPlus_Game.ini"
GAME_BASE = "dns_enhanced_game.yml"
OVERSEAS_INI = "ACL4SSR_Online_Full_AdblockPlus_Overseas.ini"
OVERSEAS_BASE = "dns_enhanced_overseas.yml"


def base(target: str, *, gaming: bool = False, overseas: bool = False) -> str:
    ini_name = OVERSEAS_INI if overseas else GAME_INI if gaming else INI_NAME[target]
    notes = ["海外版：按业务组使用 Cloudflare / Google DNS，内网走系统解析，不使用校园 DNS。"] if overseas else HDR[target]
    hdr = [f"subconverter · {LABEL[target]} 底包", GENERATED,
           f"配套的 {ini_name} 提供策略组和最后的 MATCH 规则。", *notes]
    sections = full_config(target, with_groups=False, final=False, overseas=overseas)
    if gaming:
        listeners = [
            {"name": g["name"], "type": "socks", "listen": "127.0.0.1",
             "port": g["port"], "udp": True, "proxy": g["proxy"]}
            for g in S["game_listeners"]
        ]
        sections.append(("ProxiFyre 专用入口，仅限本机。", _dump({"listeners": listeners})))
    return yaml_doc(hdr, *sections)


def ini(target: str, *, gaming: bool = False, overseas: bool = False) -> str:
    base_name = OVERSEAS_BASE if overseas else GAME_BASE if gaming else BASE_NAME[target]
    info = S["subscription_info"]
    marker = info["marker"]
    # 先重命名，再由专属图标规则抢在默认的国家和流量识别规则之前匹配。
    display = [f"rename=^订阅信息｜{src}@{marker}{label}" for src, label, _ in info["fields"]]
    display.extend(dict.fromkeys(
        f"emoji=^{marker}{label},{emoji}" for _, label, emoji in info["fields"] if label
    ))
    display.extend([f"emoji=^{marker},📢", "emoji=!!import:snippets/emoji.txt"])
    lines = [
        "[custom]",
        f"; ACL4SSR · {LABEL[target]} 策略组与 FINAL 兜底",
        f"; {GENERATED}",
        f"; 分流规则和 DNS 由底包 {base_name} 提供。",
        "",
        *display,
        "",
        f"ruleset={S['sets'][-1]['match']},[]FINAL",
        "",
        *ini_groups(target, gaming=gaming, overseas=overseas),
        "",
        "enable_rule_generator=true",
        "overwrite_original_rules=false",
        "",
        # 由 subconverter 服务端拉取，直接用 GitHub 原地址，改动即时生效
        f"clash_rule_base={RAW_SELF}/Clash/customBaseConfigs/{base_name}",
    ]
    return "\n".join(lines) + "\n"


def outputs():
    for target in TARGETS:
        yield f"Clash/config/{INI_NAME[target]}", ini(target)
        yield f"Clash/customBaseConfigs/{BASE_NAME[target]}", base(target)
        yield f"xboard/{XBOARD_NAME[target]}", xboard(target)
    yield f"Clash/config/{GAME_INI}", ini("meta", gaming=True)
    yield f"Clash/customBaseConfigs/{GAME_BASE}", base("meta", gaming=True)
    yield f"Clash/config/{OVERSEAS_INI}", ini("meta", overseas=True)
    yield f"Clash/customBaseConfigs/{OVERSEAS_BASE}", base("meta", overseas=True)


def validate_spec() -> list[str]:
    """spec 与 rules/ 的一致性自检（离线）。返回问题列表，空表示通过。

    重点防止“静默失效”：rules/ 下文件名拼错不会被任何集合读取；
    DNS/watch 列表引用了不存在的集合或来源；去向写错组名。
    """
    problems = []
    names = [item["name"] for item in S["sets"] if isinstance(item, dict) and "name" in item]
    dupes = sorted({n for n in names if names.count(n) > 1})
    if dupes:
        problems.append(f"sets 中集合重名: {dupes}")
    for path in sorted(RULES_DIR.glob("*")):
        if path.suffix != ".txt" or path.stem not in SETS:
            problems.append(f"rules/{path.name} 没有同名集合，不会被使用（检查文件名或 src/spec.yaml 的 sets）")
    groups = [g["name"] for g in S["groups"]]
    for key in ("quic_proxy_groups", "quic_exempt_groups"):
        if not set(S[key]) <= set(groups):
            problems.append(f"{key} 引用了不存在的策略组")
    if set(S["quic_proxy_groups"]) & set(S["quic_exempt_groups"]):
        problems.append("QUIC 拦截组和豁免组不能重叠")
    targets = set(groups) | {"DIRECT", "REJECT"}
    for g in S["groups"]:
        for p in g["proxies"]:
            if p != "$nodes" and p not in targets:
                problems.append(f"策略组 {g['name']} 引用了不存在的成员: {p}")
    if S["dns_group"] not in groups:
        problems.append(f"dns_group 不是已定义的策略组: {S['dns_group']}")
    for g in [*S["groups"], *S["game_listeners"]]:
        if not (ROOT / "icons" / f"{g['icon']}.svg").is_file():
            problems.append(f"策略组缺少图标: {g['name']}")
    if not (isinstance(S["sets"][-1], dict) and "match" in S["sets"][-1]):
        problems.append("sets 最后一项必须是 {match: 组名} 兜底")
    for item in S["sets"]:
        if not isinstance(item, dict):
            continue
        to = item.get("match") or item.get("to")
        if to and to not in targets:
            problems.append(f"{item.get('name', 'match')}: 去向 {to} 不是已定义的策略组")
        if "name" in item:
            if item.get("type", "domain") not in ("domain", "ip", "classical"):
                problems.append(f"{item['name']}: 未知 type {item['type']}")
            if not set(item.get("clients", TARGETS)) <= set(TARGETS):
                problems.append(f"{item['name']}: clients 只能取 {TARGETS}")
            if any(r.startswith("process:") for r in local_rows(item["name"])) and "stash" in item.get("clients", TARGETS):
                problems.append(f"{item['name']}: 进程规则只用于 mihomo，需写 clients: [meta]（Stash iOS 不支持）")
            for target in TARGETS:
                for src in sources(item["name"], target):
                    kind = src.partition(":")[0]
                    if kind not in ("geosite", "geoip") and src not in S["upstream"]:
                        problems.append(f"{item['name']}: 未定义的上游 {src}")
            if "suffix" in item:
                if ("from" in item or (RULES_DIR / f"{item['name']}.txt").exists()
                        or not re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+", item["suffix"])):
                    problems.append(f"{item['name']}: 内联域名后缀不能混用上游或本地文件，且须为纯域名")
            elif not any(has_provider(item["name"], t) for t in TARGETS):
                problems.append(f"{item['name']}: 既没有 rules/{item['name']}.txt 也没有上游来源")
    all_sources = {src for n in SETS for t in TARGETS for src in sources(n, t)}
    for src in S["watch"]:
        if src not in all_sources:
            problems.append(f"watch 中的 {src} 不是任何集合的来源")
    for src, value in (S.get("pin") or {}).items():
        if not src.startswith("geosite:") and src not in S["upstream"]:
            problems.append(f"pin 中的 {src} 不是 geosite 或已定义的上游")
        for name in pin_targets(value):
            if name not in SETS or set_type(name) != "domain":
                problems.append(f"pin 的目标 {name} 不是域名集合")
    for item in S["dns_china_sets"]:
        if item not in SETS or set_type(item) != "domain":
            problems.append(f"dns_china_sets 引用了不存在的集合: {item}")
    # 同一条目出现在两个去向不同的本地文件里：后面那条永远不会生效
    seen: dict[str, tuple[str, str]] = {}
    for item in S["sets"]:
        if not isinstance(item, dict) or "name" not in item or not item.get("to"):
            continue
        for row in local_rows(item["name"]):
            first = seen.setdefault(row, (item["name"], item["to"]))
            if first[1] != item["to"]:
                problems.append(f"rules/{item['name']}.txt: {row} 已在 rules/{first[0]}.txt（{first[1]}）中，不会生效")
    return problems


def main() -> int:
    check = "--check" in sys.argv
    problems = validate_spec()
    if problems:
        print("src/spec.yaml / rules/ 自检失败：\n" + "\n".join(f"  {x}" for x in problems))
        return 1
    stale = build_icons(check)
    for rel, text in outputs():
        path = ROOT / rel
        if not rel.endswith(".ini"):
            yaml.safe_load(text)  # 自检：输出必须是合法 YAML
            if re.search(r"[&*]id\d+", text):
                sys.exit(f"{rel}: 输出含 YAML 锚点/别名，Stash 不支持")
        if path.exists() and path.read_text(encoding="utf-8") == text:
            continue
        stale.append(rel)
        if not check:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
    if check and stale:
        print("以下文件与 src/spec.yaml 不一致，请运行 python3 tools/build.py 并提交：")
        print("\n".join(f"  {s}" for s in stale))
        return 1
    if stale:
        print("已生成：\n" + "\n".join(f"  {s}" for s in stale))
    else:
        print("一致" if check else "已是最新")
    return 0


if __name__ == "__main__":
    sys.exit(main())
