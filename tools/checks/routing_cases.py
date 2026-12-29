"""离线分流夹具和连接用例，按协议、主机、端口、预期规则和策略组排列。"""
from . import quic


# 上游部分的小型夹具（按合并后的集合给出）；本地 rules/*.txt 按实际内容加载。
# 恶意/跟踪夹具和已有白名单发生冲突，以验证顺序，不依赖每日变化的远程列表。
OVERLAP = ["+.browserleaks.com", "+.acm.org", "+.cambridge.org"]
FIXTURE = {
    "adblock-domain": [
        "+.tracking.miui.com", "+.adjust.com", "+.umeng.com", "+.umengcloud.com",
        "+.googletraveladservices.com", "tracking-protection.cdn.mozilla.net",
        "challenges.cloudflare.com",
        # 真实广告源确实收录了 Sift 与 Intercom 分析上报（2026-10 核对 AdRules / anti-AD）
        "+.siftscience.com", "+.sift.com", "+.api-visitor-analytics.intercom.com",
        # AdRules 同样收录了 Statsig 功能开关主机（2026-10 核对）：放行 i= 主机，只拦 e= 上报主机
        "featureassets.org", "+.statsigapi.net", "statsig.anthropic.com",
        # 人工夹具，不声称这些主机存在；验证非必要子域名仍接受广告检查。
        "audit-telemetry.anthropic.com", "audit-telemetry.claude.ai", "audit-telemetry.together.ai",
    ],
    "private-domain": ["+.lan", "+.home.arpa"],
    "private-ip": ["127.0.0.0/8", "192.168.0.0/16"],
    "ai-domain": ["+.openai.com"],
    # 与上游一致：games@cn 含 steamserver.net（Steam CM）与 steamusercontent.com
    "direct-domain": [
        "+.nintendoswitch.cn", "gog.qtlglb.com", "+.steamserver.net", "+.steamusercontent.com",
        "dl.delivery.mp.microsoft.com", "blzdist-wow.necdn.leihuo.netease.com",
        "+.dl.playstation.net", "steampipe.akamaized.net",
        "+.iqiyi.com", "+.youku.com", "+.shanghaidisneyresort.com",
    ],
    "microsoft-domain": ["+.microsoft.com", "+.azurewebsites.net", "+.onedrive.live.com", "+.onedrive.com"],
    "apple-domain": ["+.apple.com"],
    "game-platform-domain": ["+.steamcontent.com", "+.steampowered.com", "+.steamserver.net", "+.ea.com", "+.origin.com",
              "+.battle.net", "+.ubisoft.com", "+.gog.com", "+.nintendoswitch.cn"],
    "youtube-domain": ["+.youtube.com", "+.googlevideo.com"],
    "netflix-domain": ["+.netflix.com", "+.nflxvideo.net"],
    "steam-domain": ["+.steampowered.com"],
    "game-download-domain": ["+.dl.playstation.net", "steampipe.akamaized.net", "dl.delivery.mp.microsoft.com"],
    "google-domain": ["+.google.com", "+.googleapis.cn", "+.gstatic.com", "+.googleusercontent.com",
               "+.googlevideo.com", "+.openai.com", "+.googletraveladservices.com", "+.gstatic.cn",
               "mtalk.google.com"],
    "global-domain": ["+.intercomcdn.com", "+.disneyplus.com", "+.twitch.tv", "+.spotify.com", *OVERLAP, "+.wikipedia.org", "+.battle.net", "+.dl.playstation.net", "steampipe.akamaized.net",
                "+.discord.media", "+.apple.com", "+.microsoft.com", "+.examplegame.com", "+.steamcontent.com",
                "+.steampowered.com", "+.ea.com", "+.gog.com", "+.intercom.io", "+.sift.com", "+.nvidia.com"],
    "cn-domain": ["+.qq.com", "+.cn", "+.shanghaidisneyresort.com", *OVERLAP],
    "cn-ip": ["116.131.56.103/32", "223.5.5.5/32"],
}


def connection_cases():
    cases = [
        *quic.CASES,
        ("tcp", "chromewebstore.google.com", 443, "google-domain", "Google"),
        ("tcp", "dl.google.com", 443, "google-domain", "Google"),
        ("tcp", "services.googleapis.cn", 443, "google-domain", "Google"),
        ("tcp", "www.gstatic.com", 443, "google-domain", "Google"),
        ("tcp", "lh3.googleusercontent.com", 443, "google-domain", "Google"),
        ("tcp", "www.gstatic.cn", 443, "google-domain", "Google"),
        ("tcp", "mtalk.google.com", 443, "google-domain", "Google"),
        ("tcp", "video.googlevideo.com", 443, "youtube-domain", "YouTube"),
        ("tcp", "widget.intercom.io", 443, "global-domain", "默认代理"),
        ("tcp", "js.intercomcdn.com", 443, "global-domain", "默认代理"),
        ("tcp", "cdn.sift.com", 443, "adblock-domain", "AdBlock"),
        ("tcp", "api.siftscience.com", 443, "adblock-domain", "AdBlock"),
        ("tcp", "relay-audit.heixiaohu.de", 443, "relay-ip", "_audit_direct"),
        ("tcp", "38.59.229.38", 443, "relay-ip", "_audit_direct"),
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
    ]:
        cases.append(("tcp", host, 443, "ai-domain", "AI"))
    cases += [
        ("tcp", "challenges.cloudflare.com", 443, "captcha-domain", "默认代理"),
        ("tcp", "client-api.arkoselabs.com", 443, "captcha-domain", "默认代理"),
        ("tcp", "160.79.104.10", 443, "anthropic-ip", "AI"),
        ("tcp", "2607:6bc0::10", 443, "anthropic-ip", "AI"),
        ("tcp", "http-intake.logs.us5.datadoghq.com", 443, "adblock-domain", "AdBlock"),
        ("tcp", "http-intake.logs.ap1.datadoghq.com", 443, "adblock-domain", "AdBlock"),
        ("tcp", "browser-intake-us5-datadoghq.com", 443, "adblock-domain", "AdBlock"),
        ("tcp", "browser-intake-datadoghq.eu", 443, "adblock-domain", "AdBlock"),
        ("tcp", "o1.ingest.sentry.io", 443, "adblock-domain", "AdBlock"),
        ("tcp", "o1.ingest.us.sentry.io", 443, "adblock-domain", "AdBlock"),
        ("tcp", "o1.ingest.de.sentry.io", 443, "adblock-domain", "AdBlock"),
        ("tcp", "events.statsigapi.net", 443, "adblock-domain", "AdBlock"),
        ("tcp", "prodregistryv2.org", 443, "adblock-domain", "AdBlock"),
        ("tcp", "beyondwickedmapping.org", 443, "adblock-domain", "AdBlock"),
        ("tcp", "statsig.anthropic.com", 443, "adblock-domain", "AdBlock"),
        ("tcp", "featureassets.org", 443, "ai-function-domain", "AI"),
        ("tcp", "statsigapi.net", 443, "ai-function-domain", "AI"),
        ("tcp", "cdn.usefathom.com", 443, "adblock-domain", "AdBlock"),
        ("tcp", "api-visitor-analytics.intercom.com", 443, "adblock-domain", "AdBlock"),
        ("tcp", "audit-telemetry.anthropic.com", 443, "adblock-domain", "AdBlock"),
        ("tcp", "audit-telemetry.claude.ai", 443, "adblock-domain", "AdBlock"),
        ("tcp", "audit-telemetry.together.ai", 443, "adblock-domain", "AdBlock"),
        ("tcp", "tracking.miui.com", 443, "adblock-domain", "AdBlock"),
        ("tcp", "app.adjust.com", 443, "adblock-domain", "AdBlock"),
        ("tcp", "errlog.umeng.com", 443, "adblock-domain", "AdBlock"),
        ("tcp", "msg.umengcloud.com", 443, "adblock-domain", "AdBlock"),
        ("tcp", "googletraveladservices.com", 443, "adblock-domain", "AdBlock"),
        ("tcp", "tracking-protection.cdn.mozilla.net", 443, "direct-exception-domain", "_audit_direct"),
        ("tcp", "claude.ai.evil.example", 443, "Match", "默认代理"),
        ("tcp", "notanthropic.com", 443, "Match", "默认代理"),
        ("tcp", "other.b-cdn.net", 443, "Match", "默认代理"),
        ("tcp", "epicgames-download1.akamaized.net", 443, "game-download-regex", "游戏下载"),
        ("tcp", "epicgames-download1-123.file.myqcloud.com", 443, "game-download-regex", "游戏下载"),
        ("tcp", "cdn2-epicgames-123.file.myqcloud.com", 443, "game-download-regex", "游戏下载"),
        ("tcp", "epicgames-download.evil.example", 443, "Match", "默认代理"),
        ("tcp", "epicgames-download1.akamaized.net.evil.example", 443, "Match", "默认代理"),
        ("tcp", "api.battle.net", 443, "game-platform-domain", "游戏平台"),
        ("tcp", "www.ubisoft.com", 443, "game-platform-domain", "游戏平台"),
        ("tcp", "www.gog.com", 443, "game-platform-domain", "游戏平台"),
        ("tcp", "www.nintendoswitch.cn", 443, "direct-domain", "国内直连"),
        ("tcp", "gog.qtlglb.com", 443, "direct-domain", "国内直连"),
        ("tcp", "www.disneyplus.com", 443, "global-domain", "默认代理"),
        ("tcp", "www.twitch.tv", 443, "global-domain", "默认代理"),
        ("tcp", "api.spotify.com", 443, "global-domain", "默认代理"),
        ("tcp", "my-claude-proxy.example", 443, "Match", "默认代理"),
        # 被墙的 Azure App Service 站点先于 Microsoft走代理；微软自有域名仍走微软组
        ("tcp", "example-app.azurewebsites.net", 443, "DomainSuffix", "默认代理"),
        ("tcp", "azure.microsoft.com", 443, "microsoft-domain", "Microsoft"),
        ("tcp", "dl.delivery.mp.microsoft.com", 443, "game-download-domain", "游戏下载"),
        ("tcp", "blzdist-wow.necdn.leihuo.netease.com", 443, "direct-domain", "国内直连"),
        ("tcp", "www.iqiyi.com", 443, "direct-domain", "国内直连"),
        ("tcp", "www.youku.com", 443, "direct-domain", "国内直连"),
        ("tcp", "www.shanghaidisneyresort.com", 443, "direct-domain", "国内直连"),
        ("tcp", "a.dl.playstation.net", 443, "game-download-domain", "游戏下载"),
        ("tcp", "steampipe.akamaized.net", 443, "game-download-domain", "游戏下载"),
        # 上游只逐个列 cacheN-xxx；新节点仍应直连
        ("tcp", "cache10-hkg1.steamcontent.com", 443, "game-download-domain", "游戏下载"),
        # 创意工坊下载：上游 games@cn 已直连
        ("tcp", "images.steamusercontent.com", 443, "game-download-domain", "游戏下载"),
        # EA / GOG 下载 CDN 直连；商店/登录走游戏平台
        ("tcp", "lvlt.cdn.ea.com", 443, "game-download-domain", "游戏下载"),
        ("tcp", "ssl-lvlt.cdn.ea.com", 443, "game-download-domain", "游戏下载"),
        ("tcp", "download.dm.origin.com", 443, "game-download-domain", "游戏下载"),
        ("tcp", "cdn.gog.com", 443, "game-download-domain", "游戏下载"),
        # NVIDIA 中国站驱动下载主机：上游 geolocation-!cn 里的 nvidia.com 默认走代理，本地固定直连
        ("tcp", "cn.download.nvidia.com", 443, "direct-domain", "国内直连"),
        ("tcp", "www.ea.com", 443, "game-platform-domain", "游戏平台"),
        # Steam CM 信令走游戏平台，即使上游 games@cn 收录了 steamserver.net
        ("tcp", "cm1-hkg1.cm.steampowered.com", 27017, "steam-domain", "游戏平台"),
        ("tcp", "cmp1-hkg1.steamserver.net", 443, "steam-domain", "游戏平台"),
        ("tcp", "store.steampowered.com", 443, "steam-domain", "游戏平台"),
    ]
    return cases
