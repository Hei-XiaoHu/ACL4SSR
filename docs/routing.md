# 策略组与分流

## 选哪个组

下表按面板顺序排列。默认跟随 🚀 的组会随「节点选择」一起切换，也可以单独指定节点。没有地区组。

| 组 | 默认 | 匹配内容 |
|---|---|---|
| 🚀 节点选择 | ♻️ 自动选择 | 通用代理出口，含已知境外域名、GitHub、Telegram 和共享验证码 |
| ♻️ 自动选择 | 测速 | 排除套餐信息、流量和倍率等节点后自动选择 |
| 🤖 AI | 🚀 | Claude、OpenAI、Gemini 等，详见 [Claude 分流依据](claude-routing.md) |
| 🎬 流媒体 | 🚀 | YouTube、Netflix、巴哈姆特等 |
| 📺 B站 | DIRECT | B站及港澳台视频 CDN |
| 🎮 游戏 | 🚀 | 商店、登录、社区和 Steam CM，不含游戏下载 CDN |
| 🔍 谷歌 | 🚀 | 谷歌服务、Chrome 商店、FCM 推送和 `dl.google.com` |
| Ⓜ️ 微软 | DIRECT | 微软服务、Bing 和 OneDrive |
| 🍎 苹果 | DIRECT | 苹果服务 |
| 🎯 直连 | DIRECT | 国内服务、游戏下载、网易云和功能白名单 |
| 🐟 漏网之鱼 | 🚀 | 只接最后的 `MATCH` 兜底 |
| 🛰️ DNS | 🚀 | 境外 DoH 出口 |
| 🛑 广告 | REJECT | 广告与可选遥测 |

测速间隔为 600 秒。Xboard 显式设置 `lazy: true`，INI 依赖转换器和客户端默认值。所有节点都被过滤时，自动选择组保留 `REJECT`，不会自动切换为直连。测速只检查连接，不验证 AI 或流媒体地区限制。

## 为什么有些域名不走同名组

匹配顺序以 [spec 的 `sets`](../src/spec.yaml) 为准，不看面板顺序。

- **广告**：AdRules 和 anti-AD 合并去重。必要的功能端点先放行，普通 AI 域名仍接受广告检查，不需要 MITM。
- **游戏**：游戏下载集合先于游戏平台，平台又先于流媒体。Steam CM 信令单独放在下载集合前。Apple Music 也先于国内娱乐集合匹配。
- **谷歌**：AI 和 YouTube 先按各自的服务分流，`google-cn` 和其余 Google 服务走 🔍 谷歌。
- **兜底**：已知境外域名先于 `cn` 匹配。已有 IP 的规则使用 `no-resolve` 避免额外解析，最后的 `cn-ip` 才按解析出的 IP 判断是否直连。

## DNS

代理连接通常把域名交给节点解析。需要本地解析时，内网用系统 DNS，指定校园网认证页用校内 DNS，已知国内域名用国内 DoH，其余用经 🛰️ DNS 发出的境外 DoH。两端都用国内 `proxy-server-nameserver` 解析节点域名。

| 场景 | mihomo | Stash |
|---|---|---|
| 直连域名 | `direct-nameserver` 用国内 DNS，同时遵守内网等专用策略 | 没有独立直连解析器，用 `nameserver-policy` 将 `direct` 等默认直连集合指定到国内 DNS |
| 境外 DoH 出口 | 在服务器地址指定策略组 | `follow-rule` 配合端点 IP 规则；发往相同 IP 的其他流量也受影响 |

海外电脑可单独启用[国外模式](../Clash/override/README.md#国外模式)。手机应用自带的 HTTPDNS（如 B站）可能绕过域名规则。

## QUIC

对已识别的境外代理服务和 Anthropic 自有 IP，拒绝 QUIC 以便回落到 TCP。mihomo 按 UDP 443 近似判断，Stash 用 `PROTOCOL,QUIC` 判断实际协议。国内、游戏、下载、通信语音、默认直连服务、`google-cn`、自定义豁免和未知裸 IP 不在拦截范围内。

豁免按默认分组配置，手动切换策略组不会改变判断。应用因拦截而无法连接时，先核实域名，再考虑补充 [quic-exempt.txt](../rules/quic-exempt.txt)。

## 客户端限制

- **电脑系统代理**只接管 TCP。WebRTC 的 UDP 可能暴露本机出口，可使用 Chrome 策略 `WebRtcIPHandling: disable_non_proxied_udp` 或 Firefox 的 `media.peerconnection.ice.proxy_only=true`。终端中的 Claude Code 需单独设置 `HTTPS_PROXY`。系统时区由设备设置决定，与 NTP 分流无关。
- **mihomo** 默认 `allow-lan: false`，控制器和 DNS 只监听本机。DNS 的 `ipv6: false` 不会关闭系统 IPv6。引导 DNS 仍使用明文。
- **Stash** 与 mihomo 共用规则集，不用原生 GEOSITE/GEOIP。两端规则只有 DoH 端点绑定、QUIC 判断和 BT 进程规则三处差异。iOS 网络扩展有 50 MB 内存限制，2026-10-31 实机确认当时的配置可加载；若隧道意外断开，在「设置 → 隐私与安全性 → 分析与改进 → 分析数据」中查找 `JetsamEvent`。自动校验只静态比对 Stash 输出，不能代替实机验证。
- **其他客户端**：Clash Mi（iOS 15+）可选 mihomo 模板，本仓库未实测。Xboard 的协议过滤和其他模板限制见 [Xboard 说明](../xboard/README.md)。

[配置更新记录](config-updates.md) · [初始审计快照](mihomo-stash-audit.md)
