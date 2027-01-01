# 策略组与分流

[首页](../README.md) · [选哪个组](#选哪个组) · [DNS](#dns) · [QUIC](#quic) · [客户端限制](#客户端限制)

| 常见需求 | 操作 |
|---|---|
| 游戏登录走节点，下载不占节点流量 | 「游戏平台」选代理，「游戏下载」保持 `DIRECT` |
| 固定 AI 服务的出口 | 在「AI」里指定节点，不要跟随自动测速 |
| 检查某次连接为什么走代理 | 在客户端连接详情查看命中规则及最终出口，再对照[本地规则](rules.md) |

## 选哪个组

| 组 | 初始选择 | 说明 |
|---|---|---|
| 默认代理、自动选择 | 自动测速 | 可手选固定出口；测速只含节点，不判断服务可用地区 |
| AI、Google、YouTube、Netflix、TikTok | 默认代理 | FCM 跟随 Google，AI 和 YouTube 先于 Google |
| Microsoft、Apple、Bilibili | DIRECT | OneDrive 跟随 Microsoft；仅 Azure App Service 国际站保留代理例外 |
| 游戏平台 | 默认代理 | Steam 商店、社区与 CM 和其他境外游戏平台共用出口；两组规则分开以保留国内游戏优先级 |
| 游戏下载 | DIRECT | 含创意工坊和共享内容主机，切换后旧连接可能需要重连 |
| 国内直连 | DIRECT | 明确直连业务及国内 IP |
| AdBlock | REJECT | 广告与遥测；切到 DIRECT 是强制直连，不是跳过规则 |

GitHub、Telegram 和共享验证码走默认代理。私网、必要直连例外及 mihomo 的 BT 进程固定 DIRECT。
已知境外域名优先代理。其余流量命中 [relay-ip 中转地址](../rules/relay-ip.txt) 时固定直连，再匹配 cn-ip，最后 MATCH 默认代理。
Xboard 和订阅转换共用[本仓库的图标](../icons/)，mihomo 输出 SVG，Stash 输出 PNG。INI 使用 [subconverter 的 `!!icon=` 扩展](https://github.com/asdlokj1qpi233/subconverter/blob/32d7b7be4ae3a7296cd2cd89c1c306c51ade5a84/src/config/binding.h#L213-L300)，其他版本的转换器不一定支持。测速需要至少一个有效节点。

## DNS

**分流决定连接走哪条线路，DNS 决定在哪里解析。** 切换策略组不等于同步切换解析器。

- 内网走系统解析，校园认证走专用服务器。保留必要的 Fake-IP 例外，不排除整个 cn。
- mihomo 对境外业务按域名集合指定 DoH 出口，其余境外查询走默认代理；国内、默认直连业务及节点域名优先国内 DoH。cn-domain 只参与 DNS，不直接决定路由。
- 显式策略优先于 `direct-nameserver`，所以手动切 `DIRECT` 也可能查询境外 DoH；已交给代理服务器解析的连接由远端决定。缓存不随切组立即刷新。
- Stash 通过 follow-rule 和 DoH 端点 IP 统一走默认代理，其他访问相同 IP 的流量也受影响。
- mihomo 海外版的默认代理和业务组首选 DIRECT，AdBlock 保持 REJECT，自动选择只测速节点。保留内网系统解析和业务出口，使用 Cloudflare 与 Google 的 DoH / DoT，不使用校园专用 DNS。

## QUIC

标准版和游戏版在**默认走代理的业务规则前**拒绝 QUIC，让支持回退的浏览器改用 TCP。不是禁用节点 UDP，也不会把被拒绝的连接改成直连。

| 场景 | 处理 |
|---|---|
| mihomo | 用 UDP `443`、`8443` 近似匹配，仅限已识别的代理目标。其他端口、未知裸 IP 和 `MATCH` 兜底不拦，以免误伤对战。 |
| Stash | 用 `PROTOCOL,QUIC` 识别协议，包括默认代理兜底；不按端口封普通 UDP。 |
| 国内直连、默认直连业务、海外版 | 不加 QUIC 拦截。按分流规则判断，不按服务器物理位置判断。 |
| 游戏平台、Steam、游戏下载 | 保留 UDP，包括 `443`。专用游戏入口不经过普通分流。节点本身仍需支持 UDP。 |

> [!NOTE]
> 规则只知道默认策略，不能跟随手动切组。mihomo 的端口匹配不能区分同端口的所有协议：未被识别为游戏的代理域名仍可能误拦，非标准端口 QUIC 也可能通过。遇到游戏异常，先在连接记录核对目标、端口和命中规则。

保留 HTTP、TLS、QUIC 嗅探，不改写目标。DNS `prefer-h3` 保持关闭。mihomo 使用 `ntp.aliyun.com` 每 360 分钟校时，不写系统时钟。

## 客户端限制

- **电脑系统代理**只接管 TCP。WebRTC 的 UDP 可能暴露本机出口，可使用 Chrome 策略 `WebRtcIPHandling: disable_non_proxied_udp` 或 Firefox 的 `media.peerconnection.ice.proxy_only=true`。终端中的 Claude Code 需单独设置 `HTTPS_PROXY`。系统时区由设备设置决定，与 NTP 分流无关。
- **mihomo** 默认 `allow-lan: false`，控制器和 DNS 只监听本机。DNS 的 `ipv6: false` 不会关闭系统 IPv6。引导 DNS 仍使用明文。
- **Stash** 与 mihomo 共用规则集，不用原生 GEOSITE/GEOIP。两端在 DoH 端点绑定、BT 进程规则与 QUIC 匹配方式上有差异。iOS 网络扩展有 50 MB 内存限制，2026-10-31 实机确认当时的配置可加载；若隧道意外断开，在「设置 → 隐私与安全性 → 分析与改进 → 分析数据」中查找 `JetsamEvent`。自动校验只静态比对 Stash 输出，不能代替实机验证。
- **其他客户端**：Clash Mi（iOS 15+）可选 mihomo 模板，本仓库未实测。Xboard 的协议过滤和其他模板限制见 [Xboard 说明](../xboard/README.md)。

[配置更新记录](config-updates.md) · [初始审计快照](mihomo-stash-audit.md)
