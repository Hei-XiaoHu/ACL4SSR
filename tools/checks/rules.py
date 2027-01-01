#!/usr/bin/env python3
"""发布前把关：用刚生成的真实规则集 + 生成器产出的完整规则顺序，让 mihomo 实际匹配关键域名。

用法：cd tools && python3 -m checks.rules --dist ../dist --mihomo /path/to/mihomo

所有策略组接到一个不监听的本地端口（拨号立即失败并记录命中规则），DNS 为本地假服务器；不访问业务站点。
任一关键域名走错集合/策略组即失败，Action 不发布。
"""
from __future__ import annotations

import argparse
import shutil
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

import build
from .dns import REMOTE_IP, dns_server
from .runtime import address, free_port, from_port, log_reader, recv_exact, stop_mihomo, warmup

# (域名, 端口, 期望集合, 期望策略组)；只放长期稳定、用户明确要求的分流
CASES = [
    ("relay-audit.heixiaohu.de", 443, "relay-ip", "DIRECT"),
    ("38.59.229.38", 443, "relay-ip", "DIRECT"),
    ("152.175.8.6", 443, "relay-ip", "DIRECT"),
    ("www.tiktok.com", 443, "tiktok-domain", "TikTok"),
    ("api.statsig.com", 443, "ai-function-domain", "AI"),
    ("events.statsigapi.net", 443, "adblock-domain", "AdBlock"),
    ("pglstatp-toutiao.com", 443, "adblock-domain", "AdBlock"),
    ("pangolin-sdk-toutiao.com", 443, "adblock-domain", "AdBlock"),
    # Claude / AI
    ("claude.ai", 443, "ai-domain", "AI"),
    ("api.anthropic.com", 443, "ai-domain", "AI"),
    ("cdn.sift.com", 443, "adblock-domain", "AdBlock"),
    ("www.anthropic.com", 443, "ai-domain", "AI"),
    ("widget.intercom.io", 443, "global-domain", "默认代理"),
    ("chatgpt.com", 443, "ai-domain", "AI"),
    ("gemini.google.com", 443, "ai-domain", "AI"),
    ("browser-intake-us5-datadoghq.com", 443, "adblock-domain", "AdBlock"),
    ("o1.ingest.us.sentry.io", 443, "adblock-domain", "AdBlock"),
    ("challenges.cloudflare.com", 443, "captcha-domain", "默认代理"),
    # 游戏：下载直连，其余走游戏
    ("cache1-hkg1.steamcontent.com", 443, "game-download-domain", "游戏下载"),
    ("cache10-hkg1.steamcontent.com", 443, "game-download-domain", "游戏下载"),
    ("steampipe.akamaized.net", 443, "game-download-domain", "游戏下载"),
    ("download.epicgames.com", 443, "game-download-domain", "游戏下载"),
    ("egs-cloudfront-chunks.epicgamescdn.com", 443, "game-download-domain", "游戏下载"),
    ("cloudflare.epicgamescdn.com", 443, "game-download-domain", "游戏下载"),
    ("epicgames-download1.akamaized.net", 443, "game-download-domain", "游戏下载"),
    ("lvlt.cdn.ea.com", 443, "game-download-domain", "游戏下载"),
    ("origin-a.akamaihd.net", 443, "game-download-domain", "游戏下载"),
    ("cdn.gog.com", 443, "game-download-domain", "游戏下载"),
    ("cn.download.nvidia.com", 443, "direct-domain", "国内直连"),
    ("level3.blizzard.com", 443, "game-download-domain", "游戏下载"),
    ("gs2.ww.prod.dl.playstation.net", 443, "game-download-domain", "游戏下载"),
    ("csgo.wmsj.cn", 443, "steam-cn-domain", "国内直连"),
    ("dota2.wmsj.cn", 443, "steam-cn-domain", "国内直连"),
    ("gstore.val.manlaxy.com", 443, "steam-cn-domain", "国内直连"),
    ("steampowered.com.8686c.com", 443, "steam-cn-domain", "国内直连"),
    ("steamstatic.com.8686c.com", 443, "steam-cn-domain", "国内直连"),
    ("cmp1-hkg1.steamserver.net", 443, "steam-domain", "游戏平台"),
    ("cm1-hkg1.cm.steampowered.com", 27017, "steam-domain", "游戏平台"),
    ("store.steampowered.com", 443, "steam-domain", "游戏平台"),
    ("steamcommunity.com", 443, "steam-domain", "游戏平台"),
    ("store.epicgames.com", 443, "game-platform-domain", "游戏平台"),
    ("api.epicgames.dev", 443, "game-platform-domain", "游戏平台"),
    ("account-public-service-prod03.ol.epicgames.com", 443, "game-platform-domain", "游戏平台"),
    ("www.ea.com", 443, "game-platform-domain", "游戏平台"),
    # 各服务组
    ("www.bilibili.com", 443, "bilibili-domain", "Bilibili"),
    ("music.163.com", 443, "direct-domain", "国内直连"),
    ("productionresultssa0.blob.core.windows.net", 443, "github-domain", "默认代理"),
    ("productionresultssa199.blob.core.windows.net", 443, "github-domain", "默认代理"),
    ("github.com", 443, "github-domain", "默认代理"),
    ("onedrive.live.com", 443, "microsoft-domain", "Microsoft"),
    ("spoprod-a.akamaihd.net", 443, "microsoft-domain", "Microsoft"),
    ("api.onedrive.com", 443, "microsoft-domain", "Microsoft"),
    ("sn3302.up.1drv.com", 443, "microsoft-domain", "Microsoft"),
    ("sample.files.1drv.com", 443, "microsoft-domain", "Microsoft"),
    ("api.telegram.org", 443, "telegram-domain", "默认代理"),
    ("www.bing.com", 443, "microsoft-domain", "Microsoft"),
    ("dl.delivery.mp.microsoft.com", 443, "game-download-domain", "游戏下载"),
    ("www.apple.com", 443, "apple-domain", "Apple"),
    ("music.apple.com", 443, "apple-domain", "Apple"),
    ("www.youtube.com", 443, "youtube-domain", "YouTube"),
    ("www.netflix.com", 443, "netflix-domain", "Netflix"),
    ("www.google.com", 443, "google-domain", "Google"),
    ("mtalk.google.com", 443, "google-domain", "Google"),
    ("www.wikipedia.org", 443, "global-domain", "默认代理"),
    ("browserleaks.com", 443, "global-domain", "默认代理"),
    ("www.baidu.com", 443, "Match", "默认代理"),
    ("www.qq.com", 443, "Match", "默认代理"),
    ("tracking-protection.cdn.mozilla.net", 443, "direct-exception-domain", "DIRECT"),
    # 运营商一键登录与易盾验证码先于广告放行；日志上报仍拦
    ("config.cmpassport.com", 443, "direct-exception-domain", "DIRECT"),
    ("verify.id6.me", 443, "direct-exception-domain", "DIRECT"),
    ("ye.dun.163yun.com", 443, "direct-exception-domain", "DIRECT"),
    ("log.cmpassport.com", 443, "adblock-domain", "AdBlock"),
    # 校园网认证页（校园网 DNS 才能解析）
    ("portal2.zzu.edu.cn", 443, "Match", "默认代理"),
    # Statsig 功能开关不拦
    ("featuregates.org", 443, "ai-function-domain", "AI"),
    ("featureassets.org", 443, "ai-function-domain", "AI"),
    ("prodregistryv2.org", 443, "adblock-domain", "AdBlock"),
    ("statsig.anthropic.com", 443, "adblock-domain", "AdBlock"),
    ("sso.claude.com", 443, "ai-domain", "AI"),
    ("claude.site", 443, "ai-domain", "AI"),
    # 群晖 DDNS / TeamViewer 直连；B站港澳台 CDN 跟随 B站组
    ("mynas.myds.me", 5001, "direct-domain", "国内直连"),
    ("global.quickconnect.to", 443, "direct-domain", "国内直连"),
    ("www.teamviewer.com", 443, "direct-domain", "国内直连"),
    # 被墙的 Azure App Service 第三方站点：先于 Microsoft（默认直连）走代理
    ("example-app.azurewebsites.net", 443, "DomainSuffix", "默认代理"),
    ("upos-bstar1-mirrorakam.akamaized.net", 443, "bilibili-domain", "Bilibili"),
    ("160.79.104.10", 443, "anthropic-ip", "AI"),
    ("router.lan", 80, "private-domain", "DIRECT"),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dist", type=Path, required=True)
    ap.add_argument("--mihomo", required=True)
    args = ap.parse_args()

    # 接收端端口不监听：拨号立即失败，mihomo 随即输出含“命中规则与策略组”的日志，不产生任何外部流量
    sink_port = free_port()
    socks_port = free_port()

    providers = {}
    for name, spec in build.providers("meta").items():
        rel = build.provider_file(name)
        if not (args.dist / rel).exists():
            sys.exit(f"缺少规则集文件: {args.dist / rel}")
        # mihomo 只允许读取工作目录内的文件，启动前整体复制进去
        providers[name] = {"type": "file", "behavior": spec["behavior"], "format": spec["format"], "path": f"./{rel}"}
    # 固定 DIRECT 出站也接到接收端；保留生成的完整规则顺序
    rules = [r.replace(",DIRECT", ",_direct") for r in build.rules("meta")]
    groups = {"_direct"} | {g["name"] for g in build.S["groups"]}
    dns = dns_server("remote", REMOTE_IP, REMOTE_IP)
    cfg = {
        "socks-port": socks_port, "allow-lan": False, "mode": "rule", "log-level": "info",
        "dns": {"enable": True, "ipv6": False, "enhanced-mode": "redir-host",
                "nameserver": [f"udp://127.0.0.1:{dns.getsockname()[1]}"], "default-nameserver": ["127.0.0.1"]},
        "proxies": [{"name": "_sink", "type": "ss", "server": "127.0.0.1", "port": sink_port,
                     "cipher": "aes-128-gcm", "password": "test"}],
        "proxy-groups": [{"name": g, "type": "select", "proxies": ["_sink"]} for g in sorted(groups)],
        "rule-providers": providers,
        "rules": ["IP-CIDR,127.0.0.0/8,DIRECT,no-resolve", *rules],
    }
    failures = []
    with tempfile.TemporaryDirectory(prefix="acl4ssr-rules-") as tmp:
        shutil.copytree(args.dist / build.RULES_SUBDIR, Path(tmp) / build.RULES_SUBDIR)
        cfg_path = Path(tmp) / "config.yaml"
        cfg_path.write_text(yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False), encoding="utf-8")
        proc = subprocess.Popen([args.mihomo, "-d", tmp, "-f", str(cfg_path)],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        try:
            wait = log_reader(proc)
            wait(lambda line: "SOCKS proxy listening at" in line, timeout=20)
            warmup(socks_port, wait)

            def probe(host, port, timeout):
                with socket.create_connection(("127.0.0.1", socks_port), timeout=3) as c:
                    c.settimeout(3)
                    c.sendall(b"\x05\x01\x00")
                    assert recv_exact(c, 2) == b"\x05\x00"
                    c.sendall(b"\x05\x01\x00" + address(host, port))
                    src = c.getsockname()[1]
                    try:
                        c.recv(64)
                    except OSError:
                        pass
                return wait(lambda line: from_port(line, src) and f"{host}:{port}" in line and "match " in line, timeout)

            for host, port, want_set, want_group in CASES:
                line = probe(host, port, 10)
                want_group = "_direct" if want_group == "DIRECT" else want_group
                ok = (f"match {want_set}" in line if want_set in ("Match", "DomainSuffix") else f"RuleSet({want_set})" in line or f"RuleSet/{want_set}" in line) and want_group in line
                print(f"{'✓' if ok else '✗'} {host}:{port} → {want_set} / {want_group}"
                      + ("" if ok else f"\n    实际: {line.split('match ', 1)[-1]}"), flush=True)
                if not ok:
                    failures.append(host)
        finally:
            stop_mihomo(proc)
            dns.close()
    if failures:
        print(f"{len(failures)} 个关键域名分流错误，不发布")
        return 1
    print(f"✓ 真实规则集：{len(CASES)} 个关键域名全部命中预期集合与策略组")
    return 0


if __name__ == "__main__":
    sys.exit(main())
