"""UDP/443 与普通流量共用业务分流，不按端口拒绝。"""

CASES = [
    # 国内地址和未知 IP 不应被 QUIC 规则误拦。
    ("udp", "116.131.56.103", 443, "cn-ip", "国内直连"),
    ("udp", "223.5.5.5", 443, "cn-ip", "国内直连"),
    ("udp", "gchat.qpic.qq.com", 443, "cn-ip", "国内直连"),
    ("udp", "203.0.113.9", 443, "Match", "默认代理"),
    ("udp", "router.lan", 443, "private-domain", "_audit_direct"),
    ("udp", "160.79.104.10", 443, "anthropic-ip", "AI"),
    ("udp", "claude.ai", 443, "ai-domain", "AI"),
    ("udp", "video.googlevideo.com", 443, "youtube-domain", "YouTube"),
    ("udp", "www.netflix.com", 443, "netflix-domain", "Netflix"),
    ("udp", "claude.ai", 8443, "ai-domain", "AI"),
    ("udp", "www.wikipedia.org", 443, "global-domain", "默认代理"),
    ("udp", "www.acm.org", 443, "global-domain", "默认代理"),
    ("udp", "www.twitch.tv", 443, "global-domain", "默认代理"),
    ("udp", "challenges.cloudflare.com", 443, "captcha-domain", "默认代理"),
    ("udp", "api.battle.net", 443, "game-platform-domain", "游戏平台"),
    ("udp", "a.dl.playstation.net", 443, "game-download-domain", "游戏下载"),
    ("udp", "steampipe.akamaized.net", 443, "game-download-domain", "游戏下载"),
    ("udp", "cache10-hkg1.steamcontent.com", 443, "game-download-domain", "游戏下载"),
    ("udp", "call.discord.media", 443, "global-domain", "默认代理"),
    # UDP/443 仍跟随业务组
    ("udp", "www.apple.com", 443, "apple-domain", "Apple"),
    ("udp", "update.microsoft.com", 443, "microsoft-domain", "Microsoft"),
    ("udp", "play.examplegame.com", 443, "global-domain", "默认代理"),
]
