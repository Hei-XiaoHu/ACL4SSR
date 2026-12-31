"""代理业务限制 QUIC；游戏、直连和未分类 UDP 保留业务分流。"""

CASES = [
    # 国内地址和未知 IP 不应被 QUIC 规则误拦。
    ("udp", "116.131.56.103", 443, "cn-ip", "国内直连"),
    ("udp", "223.5.5.5", 443, "cn-ip", "国内直连"),
    ("udp", "gchat.qpic.qq.com", 443, "cn-ip", "国内直连"),
    ("udp", "203.0.113.9", 443, "Match", "默认代理"),
    ("udp", "router.lan", 443, "private-domain", "_audit_direct"),
    ("udp", "160.79.104.10", 443, "AND", "REJECT"),
    ("udp", "claude.ai", 443, "AND", "REJECT"),
    ("udp", "video.googlevideo.com", 443, "AND", "REJECT"),
    ("udp", "www.netflix.com", 443, "AND", "REJECT"),
    ("udp", "claude.ai", 8443, "AND", "REJECT"),
    ("udp", "www.wikipedia.org", 443, "AND", "REJECT"),
    ("udp", "www.acm.org", 443, "AND", "REJECT"),
    ("udp", "www.twitch.tv", 443, "AND", "REJECT"),
    ("udp", "challenges.cloudflare.com", 443, "AND", "REJECT"),
    ("udp", "www.twitch.tv", 3478, "global-domain", "默认代理"),
    ("udp", "203.0.113.9", 27015, "Match", "默认代理"),
    ("udp", "api.battle.net", 8443, "game-platform-domain", "游戏平台"),
    ("udp", "store.steampowered.com", 443, "steam-domain", "游戏平台"),
    ("udp", "api.battle.net", 443, "game-platform-domain", "游戏平台"),
    ("udp", "a.dl.playstation.net", 443, "game-download-domain", "游戏下载"),
    ("udp", "steampipe.akamaized.net", 443, "game-download-domain", "游戏下载"),
    ("udp", "cache10-hkg1.steamcontent.com", 443, "game-download-domain", "游戏下载"),
    ("udp", "call.discord.media", 443, "global-domain", "默认代理"),
    # 默认直连优先于 global-domain。
    ("udp", "www.apple.com", 443, "apple-domain", "Apple"),
    ("udp", "update.microsoft.com", 443, "microsoft-domain", "Microsoft"),
    ("udp", "play.examplegame.com", 443, "google-domain", "Google"),
]
