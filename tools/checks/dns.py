"""本地 DNS 夹具、生成配置检查及四层解析回归。"""
import ipaddress
import socket
import struct
import threading
import time

import yaml

import build
from .runtime import address, recv_exact, socks_reply

DIRECT_AUDIT = "direct-audit"  # 含此标记的查询返回回环地址，DIRECT 拨号不会访问公网
REMOTE_IP, CHINA_IP, LAN_IP, DIRECT_IP = "203.0.113.8", "116.131.56.103", "127.0.0.1", "127.0.0.2"
# DIRECT 解析器选择：测试专用域名经字面 DIRECT 规则真实拨号（答案均为回环，不出公网）
DIRECT_CASES = [
    (f"{DIRECT_AUDIT}.qq.com", "china", "国内域名 → 国内 policy"),
    (f"{DIRECT_AUDIT}.steamcontent.com", "china", "游戏下载 → 国内 policy"),
    (f"{DIRECT_AUDIT}.cdn.ea.com", "china", "EA 下载 → 国内 policy"),
    (f"{DIRECT_AUDIT}.unknown.example", "direct", "未知域名直连 → 国内 direct-nameserver"),
    (f"{DIRECT_AUDIT}.claude.ai", "remote", "显式 AI 策略优先于直连默认解析器"),
]
QUERY_LOG: list[tuple[str, str]] = []  # (DNS 标签, 查询域名)
QUERY_LOCK = threading.Lock()


def start_dns(sock: socket.socket, label: str, response_ip: str, audit_ip: str) -> threading.Thread:
    def serve():
        while True:
            try:
                packet, peer = sock.recvfrom(4096)
                end, labels = 12, []
                while packet[end]:
                    labels.append(packet[end + 1:end + 1 + packet[end]].decode(errors="replace"))
                    end += packet[end] + 1
                end += 5
                qname = ".".join(labels).lower()
                with QUERY_LOCK:
                    QUERY_LOG.append((label, qname))
                question = packet[12:end]
                answer = b"\xc0\x0c\x00\x01\x00\x01\x00\x00\x00\x3c\x00\x04"
                ip = audit_ip if DIRECT_AUDIT in qname else response_ip
                if qname == "relay-audit.heixiaohu.de":
                    ip = "38.59.229.38"
                answer += socket.inet_aton(ip)
                response = packet[:2] + b"\x81\x80\x00\x01\x00\x01\x00\x00\x00\x00"
                sock.sendto(response + question + answer, peer)
            except (OSError, IndexError):
                return

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    return thread


def queried(host: str) -> set[str]:
    with QUERY_LOCK:
        return {label for label, name in QUERY_LOG if name == host.lower()}


def dns_server(label: str, response_ip: str, audit_ip: str) -> socket.socket:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("127.0.0.1", 0))
    start_dns(sock, label, response_ip, audit_ip)
    return sock


def dns_query(port: int, host: str) -> str:
    question = b"".join(bytes([len(label)]) + label.encode() for label in host.split("."))
    packet = b"\xa1\xb2\x01\x00\x00\x01\x00\x00\x00\x00\x00\x00"
    packet += question + b"\x00\x00\x01\x00\x01"
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.settimeout(5)
        sock.sendto(packet, ("127.0.0.1", port))
        reply = sock.recv(4096)

    def skip_name(offset):
        while reply[offset]:
            length = reply[offset]
            if length & 0xc0 == 0xc0:
                return offset + 2
            offset += length + 1
        return offset + 1

    _, flags, questions, answers, _, _ = struct.unpack("!6H", reply[:12])
    if flags & 0xf:
        raise AssertionError(f"DNS {host} 错误码 {flags & 0xf}")
    offset = 12
    for _ in range(questions):
        offset = skip_name(offset) + 4
    for _ in range(answers):
        offset = skip_name(offset)
        kind, _, _, size = struct.unpack("!HHIH", reply[offset:offset + 10])
        offset += 10
        if kind == 1 and size == 4:
            return socket.inet_ntoa(reply[offset:offset + size])
        offset += size
    raise AssertionError(f"DNS {host} 未返回 A 记录")


CHINA_SERVERS = {"223.5.5.5", "119.29.29.29", "doh.pub", "1.2.4.8"}


def _has_china(servers) -> bool:
    return any(any(c in str(s) for c in CHINA_SERVERS) for s in servers)


def assert_dns_config():
    china, system = build.S["dns_china"], ["system"]
    campus = [item["servers"] for item in build.S["dns_campus"]]
    meta = build.meta_dns()
    stash = build.stash_dns()
    # mihomo：主 DNS 经默认代理；直连默认走国内，保留内网和校园网例外。
    assert meta["direct-nameserver-follow-policy"]
    assert all(f"#{build.DNS_GROUP}" in server for server in meta["nameserver"])
    assert not _has_china(meta["nameserver"])
    assert meta["direct-nameserver"] == china
    policy = meta["nameserver-policy"]
    assert policy["rule-set:private-domain"] == system and policy["localhost.ptlogin2.qq.com"] == system
    assert list(policy)[-1] == "rule-set:cn-domain" and policy["rule-set:cn-domain"] == china
    for name in build.S["dns_china_sets"]:
        assert policy[f"rule-set:{name}"] == china
    for name, group in (("youtube", "YouTube"), ("google", "Google"), ("ai", "AI"), ("steam", "游戏平台"), ("game-platform", "游戏平台")):
        assert policy[f"rule-set:{name}-domain"] == [f"{u}#{group}" for u in build.S["dns_remote"]]
    # 认证页只用校内 DNS；system 会被公共 DNS 的 NXDOMAIN 抢先
    assert policy["portal1.zzu.edu.cn"] == ["202.196.64.1"] and "+.zzu.edu.cn" not in policy
    assert "portal1.zzu.edu.cn" in meta["fake-ip-filter"]
    # Stash：没有 direct-nameserver，默认直连的游戏下载集合单独走国内；private / cn 与 mihomo 一样用规则集
    stash_policy = stash["nameserver-policy"]
    assert not _has_china(stash["nameserver"])
    assert stash["proxy-server-nameserver"] == china  # 节点域名国内直连解析（Stash 3.6+）
    assert stash_policy["+.azurewebsites.net"] == build.S["dns_remote"]
    assert all(v in (system, china, *campus, build.S["dns_remote"]) for v in stash_policy.values()), stash_policy
    assert stash_policy["portal1.zzu.edu.cn"] == ["202.196.64.1"]
    assert stash_policy["rule-set:private-domain"] == system and stash_policy["localhost.ptlogin2.qq.com"] == system
    # 默认直连的 direct 集合（含游戏下载 CDN）整体走国内 DNS，与分流共用同一规则集
    assert stash_policy["rule-set:game-download-domain"] == china and "game-download-domain" in build.providers("stash")
    assert not any(k.startswith("+.steam") for k in stash_policy)
    assert list(stash_policy)[-1] == "rule-set:cn-domain" and stash_policy["rule-set:cn-domain"] == china
    assert not any(key.startswith("geosite:") for key in stash_policy), stash_policy
    for host in ("+.claude.ai", "+.anthropic.com", "+.steamserver.net", "challenges.cloudflare.com"):
        assert host not in stash_policy, host
    # 国外覆写：不含任何国内服务器；只替换 DNS，不改规则
    ov = yaml.safe_load(build.overseas())
    assert list(ov) == ["dns!"], list(ov)
    od = ov["dns!"]
    for key in ("default-nameserver", "nameserver", "proxy-server-nameserver", "direct-nameserver"):
        assert not _has_china(od[key]), (key, od[key])
    # 只有上游和解析策略可以变化，监听、缓存、Fake-IP 等必须沿用主配置。
    expected = build.S["overseas"]
    assert od == {
        **meta,
        "default-nameserver": expected["dns_bootstrap"],
        "nameserver": [f"{server}#{build.DNS_GROUP}" for server in expected["dns"]],
        "proxy-server-nameserver": expected["dns"],
        "direct-nameserver": expected["dns"],
        "nameserver-policy": {
            k: (v if v == system else expected["dns"] if v == china else
                [f"{u}#{v[0].split('#')[1]}" for u in expected["dns"]])
            for k, v in policy.items() if v not in campus
        },
    }
    assert any(s.startswith("tls://") for s in od["nameserver"]) and any(s.startswith("https://") for s in od["nameserver"])
    assert not any("#" in s for s in od["direct-nameserver"] + od["proxy-server-nameserver"])

    assert meta["fake-ip-filter"] == stash["fake-ip-filter"] == od["fake-ip-filter"]
    filters = set(meta["fake-ip-filter"])
    assert len(filters) == len(meta["fake-ip-filter"])
    assert set(build.S["dns_system_domains"]) <= filters
    assert {"+.stun.*.*", "+.ntp.org.cn", "time-ios.apple.com", "time-macos.apple.com",
            "ntp1.aliyun.com", "ntp7.aliyun.com", "ntp5.tencent.com", "time4.google.com"} <= filters
    assert not {"ntp1.*.com", "time1.*.com", "ntp8.aliyun.com", "ntp6.tencent.com", "time5.google.com"} & filters
    assert {"Mijia Cloud", "dlg.io.mi.com"} <= set(build.meta_sniffer()["sniffer"]["skip-domain"])


def configure(cfg, dns_port, china_dns, lan_dns, direct_dns):
    china_server = [f"udp://127.0.0.1:{china_dns.getsockname()[1]}"]
    lan_server = [f"udp://127.0.0.1:{lan_dns.getsockname()[1]}"]
    # 保留生成的 policy 顺序/匹配条件，只把上游替换为返回不同 A 记录的本地 DNS。
    policy = {}
    campus_servers = [item["servers"] for item in build.S["dns_campus"]]
    for key, servers in build.dns_policy("meta").items():
        if servers == ["system"] or servers in campus_servers:
            policy[key] = lan_server
        elif servers == build.S["dns_china"]:
            policy[key] = china_server
        else:
            assert all("#" in server for server in servers)
            policy[key] = cfg["dns"]["nameserver"]
    meta_dns = build.meta_dns()
    cfg["dns"].update({
        "listen": f"127.0.0.1:{dns_port}",
        "proxy-server-nameserver": china_server,
        "direct-nameserver": [f"udp://127.0.0.1:{direct_dns.getsockname()[1]}"],
        "direct-nameserver-follow-policy": meta_dns["direct-nameserver-follow-policy"],
        "respect-rules": meta_dns["respect-rules"],
        "nameserver-policy": policy,
    })
    cfg["rules"][:0] = [
        "DOMAIN,router.audit.lan,DIRECT",
        *(f"DOMAIN,{host},DIRECT" for host, _, _ in DIRECT_CASES),
        "IP-CIDR,127.0.0.0/8,DIRECT,no-resolve",  # 测试 DNS 均为本地接收端
    ]


def assert_no_leaks(cases):
    # 必须在主动查询前运行，防止污染查询记录。
    def is_ip(host):
        try:
            ipaddress.ip_address(host)
            return True
        except ValueError:
            return False

    udp_hosts = {h for n, h, _, _, _ in cases if n == "udp" and not is_ip(h)}
    # mihomo 对 UDP 域名目标固定先在本地解析（NAT 映射），按主解析器 policy 选服务器：
    # 国内域名 → 国内，内网 → system，其余只能是境外。
    udp_allowed = {"gchat.qpic.qq.com": {"china"}, "router.lan": {"system"}}
    for host in ("a.dl.playstation.net", "steampipe.akamaized.net", "cache10-hkg1.steamcontent.com",
                 "www.apple.com", "update.microsoft.com"):
        udp_allowed[host] = {"china"}
    domains = {(h, r) for n, h, _, r, _ in cases if not is_ip(h)}
    for host, rule in sorted(domains):
        seen = queried(host)
        if host in udp_hosts:
            allowed = udp_allowed.get(host, {"remote"})
            assert seen <= allowed, (host, seen, f"UDP 本地解析只允许 {allowed}")
        elif rule in ("Match", "relay-ip"):
            # L2：未命中任何域名规则，为国内 IP 规则解析一次，只能发往境外 DNS
            assert seen == {"remote"}, (host, seen, "未知域名只能发给境外 DNS")
        else:
            # L1：TCP 域名规则直接命中，交给出站远端解析，本地任何 DNS 都不应看到
            assert not seen, (host, seen, "走代理/已命中的域名不应在本地解析")
    with QUERY_LOCK:
        china_seen = {name for label, name in QUERY_LOG if label == "china"}
    assert china_seen == {h for h in udp_hosts if udp_allowed.get(h) == {"china"}}, china_seen
    print(f"✓ DNS 泄露 L1/L2：{len(domains)} 个域名；TCP 命中规则者本地零查询，"
          f"未知域名只查境外；UDP 按域名策略解析", flush=True)


def assert_direct(socks_port):
    # L3：DIRECT 出站实际选用的解析器
    for host, expected, note in DIRECT_CASES:
        with socket.create_connection(("127.0.0.1", socks_port), timeout=3) as client:
            client.settimeout(3)
            client.sendall(b"\x05\x01\x00")
            assert recv_exact(client, 2) == b"\x05\x00"
            client.sendall(b"\x05\x01\x00" + address(host, 9))
            deadline = time.monotonic() + 5
            while not queried(host) and time.monotonic() < deadline:
                time.sleep(0.05)
            time.sleep(0.3)
        seen = queried(host)
        assert seen == {expected}, (host, seen, f"期望 {expected}")
        print(f"✓ DNS DIRECT {host} → {expected}（{note}）", flush=True)


def assert_resolvers(dns_port):
    # L4：主解析器（fake-ip-filter、IP 规则、本地 DNS 监听使用）
    expectations = [
        (REMOTE_IP, "境外", [
            "claude.ai", "platform.claude.com", "claude.app", "api.anthropic.com",
            "cdn.sift.com", "challenges.cloudflare.com", "example-app.azurewebsites.net",
            "chromewebstore.google.com", "api.battle.net", "www.disneyplus.com",
            "cmp1-hkg1.steamserver.net", "services.googleapis.cn", "acm.org", "never-seen.example",
        ]),
        (CHINA_IP, "国内", [
            "onedrive.live.com", "api.onedrive.com", "gchat.qpic.qq.com", "www.baidu.cn", "www.nintendoswitch.cn",
            "cache10-hkg1.steamcontent.com",
        ]),
        (LAN_IP, "内网 system / 校内 DNS", ["nas.lan", "router.home.arpa", "portal2.zzu.edu.cn"]),
    ]
    for want, label, hosts in expectations:
        for host in hosts:
            result = dns_query(dns_port, host)
            assert result == want, (host, result, f"主解析器应使用{label} DNS")
        print(f"✓ DNS 主解析器 → {label}：{', '.join(hosts)}", flush=True)


def assert_lan(socks_port):
    # 真正使用 DIRECT 解析器与本地 TCP 服务；若绕过 LAN policy 则无法连接。
    with socket.socket() as peer:
        peer.bind(("127.0.0.1", 0))
        peer.listen()
        peer.settimeout(5)
        with socket.create_connection(("127.0.0.1", socks_port), timeout=3) as client:
            client.settimeout(3)
            client.sendall(b"\x05\x01\x00")
            assert recv_exact(client, 2) == b"\x05\x00"
            client.sendall(b"\x05\x01\x00" + address("router.audit.lan", peer.getsockname()[1]))
            socks_reply(client)
            client.sendall(b"direct-dns-policy")
            conn, _ = peer.accept()
            with conn:
                conn.settimeout(3)
                assert recv_exact(conn, 17) == b"direct-dns-policy"
    assert queried("router.audit.lan") == {"system"}
    print("✓ DIRECT 内网域名实际连接 → system；没有被独立直连 DNS 绕过", flush=True)
