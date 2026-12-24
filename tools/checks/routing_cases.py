"""离线分流夹具和连接用例，按协议、主机、端口、预期规则和策略组排列。"""
import build
from . import quic

# 上游部分的小型夹具（按合并后的集合给出）；本地 rules/*.txt 按实际内容加载。
# 恶意/跟踪夹具和已有白名单发生冲突，以验证顺序，不依赖每日变化的远程列表。
OVERLAP = ["+.browserleaks.com", "+.acm.org", "+.cambridge.org"]
FIXTURE = {
    "ads": [
        "+.tracking.miui.com", "+.adjust.com", "+.umeng.com", "+.umengcloud.com",
        "+.googletraveladservices.com", "tracking-protection.cdn.mozilla.net",
        # Claude 必需主机即使被广告源误收，仍应走明确的本地 Claude 规则。
        "api.anthropic.com", "challenges.cloudflare.com",
        # 真实广告源确实收录了 Sift 与 Intercom 分析上报（2026-10 核对 AdRules / anti-AD）
        "+.siftscience.com", "+.sift.com", "+.api-visitor-analytics.intercom.com",
        # AdRules 同样收录了 Statsig 功能开关主机（2026-10 核对）：放行 i= 主机，只拦 e= 上报主机
        "featureassets.org", "+.statsigapi.net", "statsig.anthropic.com",
        # 人工夹具，不声称这些主机存在；验证非必要子域名仍接受广告检查。
        "audit-telemetry.anthropic.com", "audit-telemetry.claude.ai", "audit-telemetry.together.ai",
    ],
    "private": ["+.lan", "+.home.arpa"],
    "private-ip": ["127.0.0.0/8", "192.168.0.0/16"],
    "ai": ["+.openai.com"],
    # 与上游一致：games@cn 含 steamserver.net（Steam CM）与 steamusercontent.com
    "direct": [
        "+.nintendoswitch.cn", "gog.qtlglb.com", "+.steamserver.net", "+.steamusercontent.com",
        "dl.delivery.mp.microsoft.com", "blzdist-wow.necdn.leihuo.netease.com",
        "+.dl.playstation.net", "steampipe.akamaized.net",
        "+.iqiyi.com", "+.youku.com", "+.shanghaidisneyresort.com",
    ],
    "microsoft": ["+.microsoft.com", "+.azurewebsites.net"],
    "apple": ["+.apple.com"],
    "games": ["+.steamcontent.com", "+.steampowered.com", "+.steamserver.net", "+.ea.com", "+.origin.com",
              "+.battle.net", "+.ubisoft.com", "+.gog.com", "+.nintendoswitch.cn"],
    "media": ["+.youtube.com", "+.googlevideo.com", "+.netflix.com", "+.nflxvideo.net",
              "+.disneyplus.com", "+.twitch.tv", "+.spotify.com", "+.shanghaidisneyresort.com"],
    "google": ["+.google.com", "+.googleapis.cn", "+.gstatic.com", "+.googleusercontent.com",
               "+.googlevideo.com", "+.openai.com", "+.googletraveladservices.com", "+.gstatic.cn",
               "mtalk.google.com"],
    "foreign": [*OVERLAP, "+.wikipedia.org", "+.battle.net", "+.dl.playstation.net", "steampipe.akamaized.net",
                "+.discord.media", "+.apple.com", "+.microsoft.com", "+.examplegame.com", "+.steamcontent.com",
                "+.steampowered.com", "+.ea.com", "+.gog.com", "+.intercom.io", "+.sift.com", "+.nvidia.com"],
    "cn": ["+.qq.com", "+.cn", "+.shanghaidisneyresort.com", *OVERLAP],
    "cn-ip": ["116.131.56.103/32", "223.5.5.5/32"],
    "quic-exempt": ["+.discord.media", "+.examplegame.com", "+.gstatic.cn"],
}


def connection_cases():
    essentials = set(build.local_rows("ai-essential"))
    cases = [
        ("tcp", "chromewebstore.google.com", 443, "google", "🔍 谷歌"),
        ("tcp", "dl.google.com", 443, "google", "🔍 谷歌"),
        ("tcp", "services.googleapis.cn", 443, "google", "🔍 谷歌"),
        ("tcp", "www.gstatic.com", 443, "google", "🔍 谷歌"),
        ("tcp", "lh3.googleusercontent.com", 443, "google", "🔍 谷歌"),
        ("tcp", "www.gstatic.cn", 443, "google", "🔍 谷歌"),
        ("tcp", "mtalk.google.com", 443, "google", "🔍 谷歌"),
        ("tcp", "video.googlevideo.com", 443, "media", "🎬 流媒体"),
        *quic.CASES,
    ]
    for host in [
        "claude.ai", "www.claude.ai", "audit-subdomain.claude.ai", "downloads.claude.ai",
        "claude.com", "platform.claude.com", "code.claude.com",
        "claude.app", "api.anthropic.com", "console.anthropic.com",
        "a-api.anthropic.com", "s-cdn.anthropic.com", "assets-proxy.anthropic.com",
        "a.claude.ai", "a-cdn.claude.ai", "assets.claude.ai",
        "test.livepreview.claude.ai", "test.livepreview.claude.app",
        "mcp-proxy.anthropic.com",
        "bridge.claudeusercontent.com", "test.frame.claudeusercontent.com",
        "files.claudemcpcontent.com", "api.claudemcpclient.com",
        "claude.dev", "clau.de", "servd-anthropic-website.b-cdn.net",
        "sso.claude.com", "anthropic.com", "claude.site", "www.claude.new", "ant.dev",
        "anthropic.com.cdn.cloudflare.net",
        "anthropic.auth0.com", "anthropic-com.ghost.io",
        "widget.intercom.io", "js.intercomcdn.com",
        # 广告源收录了 Sift，必须由排在广告前的 essential 放行到 AI
        "cdn.sift.com", "api.siftscience.com",
    ]:
        essential = host in essentials or any(
            host == domain[2:] or host.endswith(domain[1:])
            for domain in essentials if domain.startswith("+.")
        )
        cases.append(("tcp", host, 443, "ai-essential" if essential else "ai", "🤖 AI"))
    cases += [
        ("tcp", "challenges.cloudflare.com", 443, "auth", "🚀 节点选择"),
        ("tcp", "client-api.arkoselabs.com", 443, "auth", "🚀 节点选择"),
        ("tcp", "160.79.104.10", 443, "ai-ip", "🤖 AI"),
        ("tcp", "2607:6bc0::10", 443, "ai-ip", "🤖 AI"),
        ("tcp", "http-intake.logs.us5.datadoghq.com", 443, "telemetry", "🛑 广告"),
        ("tcp", "http-intake.logs.ap1.datadoghq.com", 443, "telemetry", "🛑 广告"),
        ("tcp", "browser-intake-us5-datadoghq.com", 443, "telemetry", "🛑 广告"),
        ("tcp", "browser-intake-datadoghq.eu", 443, "telemetry", "🛑 广告"),
        ("tcp", "o1.ingest.sentry.io", 443, "telemetry", "🛑 广告"),
        ("tcp", "o1.ingest.us.sentry.io", 443, "telemetry", "🛑 广告"),
        ("tcp", "o1.ingest.de.sentry.io", 443, "telemetry", "🛑 广告"),
        ("tcp", "events.statsigapi.net", 443, "telemetry", "🛑 广告"),
        ("tcp", "prodregistryv2.org", 443, "telemetry", "🛑 广告"),
        ("tcp", "beyondwickedmapping.org", 443, "telemetry", "🛑 广告"),
        ("tcp", "statsig.anthropic.com", 443, "telemetry", "🛑 广告"),
        ("tcp", "featureassets.org", 443, "ai-essential", "🤖 AI"),
        ("tcp", "statsigapi.net", 443, "ai-essential", "🤖 AI"),
        ("tcp", "cdn.usefathom.com", 443, "telemetry", "🛑 广告"),
        ("tcp", "api-visitor-analytics.intercom.com", 443, "ads", "🛑 广告"),
        ("tcp", "audit-telemetry.anthropic.com", 443, "ads", "🛑 广告"),
        ("tcp", "audit-telemetry.claude.ai", 443, "ads", "🛑 广告"),
        ("tcp", "audit-telemetry.together.ai", 443, "ads", "🛑 广告"),
        ("tcp", "tracking.miui.com", 443, "ads", "🛑 广告"),
        ("tcp", "app.adjust.com", 443, "ads", "🛑 广告"),
        ("tcp", "errlog.umeng.com", 443, "ads", "🛑 广告"),
        ("tcp", "msg.umengcloud.com", 443, "ads", "🛑 广告"),
        ("tcp", "googletraveladservices.com", 443, "ads", "🛑 广告"),
        ("tcp", "tracking-protection.cdn.mozilla.net", 443, "local-direct", "🎯 直连"),
        ("tcp", "claude.ai.evil.example", 443, "Match", "🐟 漏网之鱼"),
        ("tcp", "notanthropic.com", 443, "Match", "🐟 漏网之鱼"),
        ("tcp", "other.b-cdn.net", 443, "Match", "🐟 漏网之鱼"),
        ("tcp", "epicgames-download1.akamaized.net", 443, "local-direct", "🎯 直连"),
        ("tcp", "epicgames-download1-123.file.myqcloud.com", 443, "local-direct", "🎯 直连"),
        ("tcp", "cdn2-epicgames-123.file.myqcloud.com", 443, "local-direct", "🎯 直连"),
        ("tcp", "epicgames-download.evil.example", 443, "Match", "🐟 漏网之鱼"),
        ("tcp", "epicgames-download1.akamaized.net.evil.example", 443, "Match", "🐟 漏网之鱼"),
        ("tcp", "api.battle.net", 443, "games", "🎮 游戏"),
        ("tcp", "www.ubisoft.com", 443, "games", "🎮 游戏"),
        ("tcp", "www.gog.com", 443, "games", "🎮 游戏"),
        ("tcp", "www.nintendoswitch.cn", 443, "direct", "🎯 直连"),
        ("tcp", "gog.qtlglb.com", 443, "direct", "🎯 直连"),
        ("tcp", "www.disneyplus.com", 443, "media", "🎬 流媒体"),
        ("tcp", "www.twitch.tv", 443, "media", "🎬 流媒体"),
        ("tcp", "api.spotify.com", 443, "media", "🎬 流媒体"),
        ("tcp", "my-claude-proxy.example", 443, "Match", "🐟 漏网之鱼"),
        # 被墙的 Azure App Service 站点先于 Ⓜ️ 微软走代理；微软自有域名仍走微软组
        ("tcp", "example-app.azurewebsites.net", 443, "proxy", "🚀 节点选择"),
        ("tcp", "azure.microsoft.com", 443, "microsoft", "Ⓜ️ 微软"),
        ("tcp", "dl.delivery.mp.microsoft.com", 443, "direct", "🎯 直连"),
        ("tcp", "blzdist-wow.necdn.leihuo.netease.com", 443, "direct", "🎯 直连"),
        ("tcp", "www.iqiyi.com", 443, "direct", "🎯 直连"),
        ("tcp", "www.youku.com", 443, "direct", "🎯 直连"),
        ("tcp", "www.shanghaidisneyresort.com", 443, "direct", "🎯 直连"),
        ("tcp", "a.dl.playstation.net", 443, "direct", "🎯 直连"),
        ("tcp", "steampipe.akamaized.net", 443, "direct", "🎯 直连"),
        # 上游只逐个列 cacheN-xxx；新节点仍应直连
        ("tcp", "cache10-hkg1.steamcontent.com", 443, "direct", "🎯 直连"),
        # 创意工坊下载：上游 games@cn 已直连
        ("tcp", "images.steamusercontent.com", 443, "direct", "🎯 直连"),
        # EA / GOG 下载 CDN 直连；商店/登录走游戏平台
        ("tcp", "lvlt.cdn.ea.com", 443, "direct", "🎯 直连"),
        ("tcp", "ssl-lvlt.cdn.ea.com", 443, "direct", "🎯 直连"),
        ("tcp", "download.dm.origin.com", 443, "direct", "🎯 直连"),
        ("tcp", "cdn.gog.com", 443, "direct", "🎯 直连"),
        # NVIDIA 中国站驱动下载主机：上游 geolocation-!cn 里的 nvidia.com 默认走代理，本地固定直连
        ("tcp", "cn.download.nvidia.com", 443, "direct", "🎯 直连"),
        ("tcp", "www.ea.com", 443, "games", "🎮 游戏"),
        # Steam CM 信令走游戏平台，即使上游 games@cn 收录了 steamserver.net
        ("tcp", "cm1-hkg1.cm.steampowered.com", 27017, "game-proxy", "🎮 游戏"),
        ("tcp", "cmp1-hkg1.steamserver.net", 443, "game-proxy", "🎮 游戏"),
        ("tcp", "store.steampowered.com", 443, "games", "🎮 游戏"),
    ]
    return cases
