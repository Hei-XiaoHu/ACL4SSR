"""QUIC 拦截与豁免：静态检查两端规则，实测 mihomo 的 UDP 行为。"""

CASES = [
    # 国内地址和未知 IP 不应被 QUIC 规则误拦。
    ("udp", "116.131.56.103", 443, "cn-ip", "🎯 直连"),
    ("udp", "223.5.5.5", 443, "cn-ip", "🎯 直连"),
    ("udp", "gchat.qpic.qq.com", 443, "cn", "🎯 直连"),
    ("udp", "203.0.113.9", 443, "Match", "🐟 漏网之鱼"),
    ("udp", "router.lan", 443, "private", "_audit_direct"),
    ("udp", "160.79.104.10", 443, "AND", "REJECT"),
    ("udp", "claude.ai", 443, "AND", "REJECT"),
    ("udp", "video.googlevideo.com", 443, "AND", "REJECT"),
    ("udp", "www.netflix.com", 443, "AND", "REJECT"),
    ("udp", "claude.ai", 8443, "ai-essential", "🤖 AI"),
    ("udp", "www.wikipedia.org", 443, "AND", "REJECT"),
    ("udp", "www.acm.org", 443, "AND", "REJECT"),
    ("udp", "www.twitch.tv", 443, "AND", "REJECT"),
    ("udp", "challenges.cloudflare.com", 443, "AND", "REJECT"),
    ("udp", "api.battle.net", 443, "games", "🎮 游戏"),
    ("udp", "a.dl.playstation.net", 443, "direct", "🎯 直连"),
    ("udp", "steampipe.akamaized.net", 443, "direct", "🎯 直连"),
    ("udp", "cache10-hkg1.steamcontent.com", 443, "direct", "🎯 直连"),
    ("udp", "call.discord.media", 443, "foreign", "🚀 节点选择"),
    # 默认直连的境外服务与自定义豁免：QUIC 不拦
    ("udp", "www.apple.com", 443, "apple", "🍎 苹果"),
    ("udp", "update.microsoft.com", 443, "microsoft", "Ⓜ️ 微软"),
    ("udp", "play.examplegame.com", 443, "foreign", "🚀 节点选择"),
]


def assert_rule(target, rules):
    quic = next(rule for rule in rules if rule.startswith("AND,"))
    assert "(RULE-SET,ai)" in quic and "(RULE-SET,foreign)" in quic, target
    assert "(RULE-SET,ai-ip,no-resolve)" in quic, target
    assert "RULE-SET,cn-ip,no-resolve" in quic and "(RULE-SET,cn)" in quic, target
    assert "GEOSITE" not in quic and "GEOIP" not in quic, target
    assert "(RULE-SET,quic-exempt)" in quic and "(RULE-SET,apple)" in quic, target
    if target == "stash":
        assert "(PROTOCOL,QUIC)" in quic and "DST-PORT" not in quic
