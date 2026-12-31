#!/usr/bin/env python3
"""离线行为回归：用真实 mihomo 匹配 QQ、Claude、游戏下载、QUIC 与广告连接，并做 DNS 泄露断言。

用法：cd tools && python3 -m checks.routing /path/to/mihomo

使用小型规则夹具，保留生成器产出的完整分流顺序和本仓库列表。
所有出站都改接本地 SS 接收端，DNS 也在本地，测试不访问业务站点。
四台假 DNS（境外 / 国内 / 内网 system / 直连 direct-nameserver）各自返回不同地址并记录收到的查询，
据此断言：
  L1 走代理的域名本地零查询（交给节点远端解析，任何本地 DNS 都看不到）
  L2 未知域名为匹配国内 IP 规则只查境外 DNS，绝不发给国内 DNS
  L3 DIRECT 出站：国内域名走国内 policy，其余走 direct-nameserver，内网走 system
  L4 主解析器（fake-ip-filter / IP 规则使用）：已知国内 → 国内，其余 → 境外，内网 → system
这验证 mihomo 的实际匹配行为，并静态核对 Stash 输出；不是 Stash 实机测试。
"""
from __future__ import annotations

import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

import build
from . import dns
from .routing_cases import FIXTURE, connection_cases
from .runtime import address, free_port, from_port, log_reader, recv_exact, socks_reply, stop_mihomo, warmup


def config(dns_port: int, sink_port: int, socks_port: int) -> dict:
    providers = {}
    for name, spec in build.providers("meta").items():
        local = build.local_rows(name)
        if spec["behavior"] == "classical":
            rows = [build.classical_line(r) for r in local]
        else:
            rows = local
        rows += FIXTURE.get(name, [])
        if not rows:
            rows = ["192.0.2.254/32"] if spec["behavior"] == "ipcidr" else ["unused.invalid"]
        providers[name] = {"type": "inline", "behavior": spec["behavior"], "payload": rows}

    # 保留原规则，仅把固定 DIRECT 出站也接到本地测试端。
    rules = [rule.replace(",DIRECT", ",_audit_direct") for rule in build.rules("meta")]
    targets = {"_audit_direct"}
    for rule in rules:
        parts = rule.split(",")
        target = parts[-2] if parts[-1] == "no-resolve" else parts[-1]
        if target != "REJECT":
            targets.add(target)
    return {
        "socks-port": socks_port,
        "allow-lan": False,
        "mode": "rule",
        "log-level": "info",
        "dns": {
            "enable": True,
            "listen": "127.0.0.1:0",
            "ipv6": False,
            "enhanced-mode": "redir-host",
            "nameserver": [f"udp://127.0.0.1:{dns_port}"],
            "default-nameserver": ["127.0.0.1"],
        },
        "proxies": [{
            "name": "_audit_sink", "type": "ss", "server": "127.0.0.1",
            "port": sink_port, "cipher": "aes-128-gcm", "password": "test", "udp": True,
        }],
        "proxy-groups": [
            {"name": name, "type": "select", "proxies": ["_audit_sink"]}
            for name in sorted(targets)
        ],
        "rule-providers": providers,
        "rules": rules,
    }


def assert_outputs():
    dns.assert_dns_config()
    for target in build.TARGETS:
        rules = build.rules(target)
        assert all("RULE-SET,unban," not in rule for rule in rules), target
        ad_index = rules.index("RULE-SET,adblock-domain,AdBlock")
        assert rules.index("RULE-SET,ai-function-domain,AI") < ad_index, target
        assert rules.index("RULE-SET,captcha-domain,默认代理") < ad_index, target
        assert rules.index("RULE-SET,ai-domain,AI") > ad_index, target
        order = [r.split(",")[1] for r in rules if r.startswith("RULE-SET,")]
        # Steam CM 先于 direct；下载直连先于游戏平台/微软；苹果先于 direct；游戏先于流媒体；YouTube 先于谷歌
        for before, after in (("steam-domain", "direct-domain"), ("direct-domain", "game-platform-domain"), ("direct-domain", "microsoft-domain"),
                              ("apple-domain", "direct-domain"), ("bilibili-domain", "direct-domain"), ("game-download-domain", "steam-domain"),
                              ("youtube-domain", "google-domain"), ("ai-domain", "google-domain"), ("ai-domain", "microsoft-domain"), ("github-domain", "microsoft-domain")):
            assert order.index(before) < order.index(after), (target, before, after)
        guards = [r for r in rules if r.startswith("AND,")]
        transport = "DST-PORT,443/8443" if target == "meta" else "PROTOCOL,QUIC"
        assert guards and all(r.startswith(f"AND,((NETWORK,udp),({transport})") and r.endswith(",REJECT") for r in guards)
        for i, rule in enumerate(rules):
            if not rule.startswith(("RULE-SET,", "DOMAIN-SUFFIX,")):
                continue
            kind, value, group, *opts = rule.split(",")
            guarded = i > 0 and rules[i-1] in guards
            assert guarded == (group in build.S["quic_proxy_groups"]), rule
            if guarded:
                condition = ",".join([kind, value, *opts])
                assert f"({condition})" in rules[i-1], rule
        assert rules.index("DOMAIN-SUFFIX,azurewebsites.net,默认代理") < rules.index("RULE-SET,microsoft-domain,Microsoft")
        tail = ["RULE-SET,relay-ip,DIRECT", "RULE-SET,cn-ip,国内直连"]
        if target == "stash":
            tail.append("AND,((NETWORK,udp),(PROTOCOL,QUIC)),REJECT")
        tail.append("MATCH,默认代理")
        assert rules[-len(tail):] == tail
    # BT 进程直连：只出现在 mihomo，排在广告之前，固定 DIRECT；Stash 没有进程规则
    meta_rules, stash_rules = build.rules("meta"), build.rules("stash")
    assert meta_rules.index("RULE-SET,bt-process,DIRECT") < meta_rules.index("RULE-SET,adblock-domain,AdBlock")
    assert not any(",bt-process," in r for r in stash_rules) and "bt-process" not in build.providers("stash")
    assert build.providers("meta")["bt-process"]["behavior"] == "classical"
    # 两端业务顺序相同；QUIC 条件、DoH 端点绑定和 BT 进程规则分别校验。
    dns_pins = [r for r in stash_rules if r.startswith("IP-CIDR,") and r.endswith(f",{build.DNS_GROUP},no-resolve")]
    assert len(dns_pins) == len(build.S["dns_remote"]) and stash_rules[:len(dns_pins)] == dns_pins
    expect = [r for r in meta_rules if ",bt-process," not in r and not r.startswith("AND,")]
    assert [r for r in stash_rules[len(dns_pins):] if not r.startswith("AND,")] == expect
    assert not any("GEOSITE" in r or "GEOIP" in r for r in stash_rules)
    meta_prov, stash_prov = build.providers("meta"), build.providers("stash")
    assert set(stash_prov) == set(meta_prov) - {"bt-process"}
    assert all(stash_prov[n] == meta_prov[n] for n in stash_prov)
    essential = build.local_rows("ai-function-domain")
    assert set(essential) == {"api.statsig.com", "statsigapi.net", "featuregates.org", "featureassets.org", "assetsconfigcdn.org"}
    assert "+.claude.app" in build.local_rows("ai-domain")
    print("✓ mihomo / Stash / 海外版 DNS、STUN、白名单、Claude 与游戏优先级、中转及默认代理兜底", flush=True)


def check_connections(cases, socks_port, await_line):
    for network, host, port, expected_rule, expected_policy in cases:
        tcp = socket.create_connection(("127.0.0.1", socks_port), timeout=3)
        tcp.settimeout(3)
        udp = None
        try:
            tcp.sendall(b"\x05\x01\x00")
            assert recv_exact(tcp, 2) == b"\x05\x00"
            if network == "udp":
                tcp.sendall(b"\x05\x03\x00\x01\x00\x00\x00\x00\x00\x00")
                relay = socks_reply(tcp)
                udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                udp.bind(("127.0.0.1", 0))
                source_port = udp.getsockname()[1]
                udp.sendto(b"\x00\x00\x00" + address(host, port) + b"audit", relay)
            else:
                source_port = tcp.getsockname()[1]
                tcp.sendall(b"\x05\x01\x00" + address(host, port))
                tcp.sendall(b"GET / HTTP/1.0\r\n\r\n")
            destination = f"[{host}]:{port}" if ":" in host else f"{host}:{port}"
            retry = (lambda: udp.sendto(b"\x00\x00\x00" + address(host, port) + b"audit", relay)) if udp is not None else None
            line = await_line(lambda line: f"[{network.upper()}]" in line
                              and from_port(line, source_port)
                              and destination in line
                              and "match " in line, retry=retry)
            if expected_rule in ("DomainSuffix", "Match", "AND"):
                matched = bool(re.search(rf"match {expected_rule}(?:[/ ()]|$)", line))
            else:
                matched = f"match RuleSet({expected_rule})" in line or f"match RuleSet/{expected_rule}" in line
            if not matched or expected_policy not in line:
                raise AssertionError(f"{network} {host}:{port}: 期望 {expected_rule} → {expected_policy}\n{line}")
            print(f"✓ {network.upper()} {host}:{port} → {expected_rule} / {expected_policy}", flush=True)
        finally:
            tcp.close()
            if udp is not None:
                udp.close()


def check_bt(tmp, socks_port, await_line):
    # Linux 下用改名的 Python 解释器模拟 BT 进程。
    if sys.platform.startswith("linux"):
        bt_name = next(r[8:] for r in build.local_rows("bt-process") if r.startswith("process:") and "." not in r)
        fake = Path(tmp) / bt_name
        shutil.copy2(os.path.realpath(sys.executable), fake)
        client = (
            "import socket,struct,sys\n"
            f"c=socket.create_connection(('127.0.0.1',{socks_port}),timeout=3)\n"
            "c.sendall(b'\\x05\\x01\\x00');c.recv(2)\n"
            "c.sendall(b'\\x05\\x01\\x00\\x01'+socket.inet_aton('203.0.113.20')+struct.pack('!H',6881))\n"
            "print(c.getsockname()[1],flush=True);c.recv(10);sys.stdin.read()\n"
        )
        env = {**os.environ, "PYTHONHOME": sys.base_prefix}
        peer = subprocess.Popen([str(fake), "-c", client], stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE, text=True, env=env)
        try:
            src = int(peer.stdout.readline())
            line = await_line(lambda log: from_port(log, src) and "203.0.113.20:6881" in log)
            # 隔离环境中 UID 为 0 时，内核可能只打印进程名。
            process = re.search(rf":{src}\({re.escape(bt_name)}(?:,[^)]*)?\) -->", line)
            if not process or "match RuleSet(bt-process)" not in line or "_audit_direct" not in line:
                raise AssertionError(f"BT 进程 {bt_name} 期望 bt → DIRECT\n{line}")
            print(f"✓ TCP 进程 {bt_name} → 203.0.113.20:6881 → bt / DIRECT", flush=True)
        finally:
            peer.kill()
            peer.wait(timeout=5)
    else:
        print("! 非 Linux：跳过 BT 进程名实测（CI 为 Linux）", flush=True)


def native_regressions(exe: str):
    # UDP 与 TCP 接收端只在回环地址上接收；不转发任何数据。
    for _ in range(16):
        sink_udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sink_udp.bind(("127.0.0.1", 0))
        sink_tcp = socket.socket()
        sink_tcp.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sink_tcp.bind(sink_udp.getsockname())
            break
        except OSError:
            sink_udp.close()
            sink_tcp.close()
    else:
        raise RuntimeError("无法分配同时空闲的 TCP/UDP 测试端口")
    sink_tcp.listen()
    # 境外 / 国内 / 内网 / 直连：常规答案各不相同；direct-audit 测试名一律答回环地址
    remote_dns = dns.dns_server("remote", dns.REMOTE_IP, "127.0.0.4")
    china_dns = dns.dns_server("china", dns.CHINA_IP, "127.0.0.3")
    lan_dns = dns.dns_server("system", dns.LAN_IP, dns.LAN_IP)
    direct_dns = dns.dns_server("direct", dns.DIRECT_IP, dns.DIRECT_IP)
    dns_port = free_port(socket.SOCK_DGRAM)
    socks_port = free_port()
    proc = None
    try:
        with tempfile.TemporaryDirectory(prefix="acl4ssr-routing-") as tmp:
            path = Path(tmp) / "config.yaml"
            cfg = config(remote_dns.getsockname()[1], sink_udp.getsockname()[1], socks_port)
            dns.configure(cfg, dns_port, china_dns, lan_dns, direct_dns)
            path.write_text(yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False))
            proc = subprocess.Popen([exe, "-d", tmp, "-f", str(path)], stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, text=True)

            await_line = log_reader(proc)
            waiting = {"SOCKS proxy listening at", "DNS server(UDP) listening at"}

            def ready(line):
                waiting.difference_update(marker for marker in tuple(waiting) if marker in line)
                return not waiting

            await_line(ready)
            warmup(socks_port, await_line)

            cases = connection_cases()
            check_connections(cases, socks_port, await_line)
            check_bt(tmp, socks_port, await_line)
            dns.assert_no_leaks(cases)
            dns.assert_direct(socks_port)
            dns.assert_resolvers(dns_port)
            dns.assert_lan(socks_port)
    finally:
        if proc is not None:
            stop_mihomo(proc)
        remote_dns.close()
        china_dns.close()
        lan_dns.close()
        direct_dns.close()
        sink_udp.close()
        sink_tcp.close()


def main():
    exe = (sys.argv[1] if len(sys.argv) > 1 else None) or os.environ.get("MIHOMO") or shutil.which("mihomo")
    if not exe:
        sys.exit("找不到 mihomo，请传入可执行文件路径")
    assert_outputs()
    native_regressions(exe)


if __name__ == "__main__":
    main()
