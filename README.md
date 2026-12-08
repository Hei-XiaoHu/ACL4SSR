# ACL4SSR（Hei-XiaoHu 自用版）

一套规则，覆盖三个客户端：

| 客户端 | 获取方式 | 使用的文件 |
|---|---|---|
| Clash Party（电脑） | subconverter + ini，或 Xboard 订阅 | `Clash/config/ACL4SSR_Online_Full_AdblockPlus.ini`（底包 `dns_enhanced.yml`）/ `xboard/custom.clashmeta.yaml` |
| Clash Meta for Android / FlClash | 同上 | 同上 |
| Stash（iOS，需 3.6+） | subconverter + Stash ini，或 Xboard 订阅 | `Clash/config/ACL4SSR_Online_Full_AdblockPlus_Stash.ini`（底包 `dns_enhanced_stash.yml`）/ `xboard/custom.stash.yaml` |
| 国外模式（仅海外电脑） | Clash Party 远程覆写 | `Clash/override/overseas.yaml` |

## 修改规则

> 完整流程（处理 Action 的 issue → 修改 → 校验 → 推送 → 确认发布 → 回复并关闭 issue）见 [docs/maintenance.md](docs/maintenance.md)；pi 中可直接用 `/weekly-review`、`/add-rule <域名>`。

**加一条规则**：先想它该走哪个组，然后在 `rules/` 下同名文件里加一行（`example.com` 精确，`+.example.com` 含子域名），推送即可。Action 几分钟内重新合并并发布到 `rules` 分支，但客户端经 jsDelivr 下载，**最多约 12 小时后才拿到新版**（见下方说明）。

| 文件 | 去向 | 放什么 |
|---|---|---|
| `rules/bt.txt` | DIRECT（最前，仅 mihomo） | BT/PT 客户端进程名（`process:qbittorrent.exe`），只在 TUN 模式下生效 |
| `rules/local-direct.txt` | 🎯 直连（最前） | 必须先于广告与一切分流的直连（功能白名单、运营商一键登录、易盾）；唯一允许 `regex:` |
| `rules/telemetry.txt` | 🛑 广告 | Claude 相关遥测上报、Statsig 事件上报 |
| `rules/ai-essential.txt` | 🤖 AI | 必须先于广告放行的 AI 端点（Claude 核心、Sift、Statsig 功能开关） |
| `rules/auth.txt` | 🚀 节点选择 | 共享验证码（CF / Arkose），先于广告 |
| `rules/ai.txt` / `ai-ip.txt` | 🤖 AI | Claude 家族、其他 AI 补充；Anthropic 自有 IP |
| `rules/game-proxy.txt` | 🎮 游戏 | Steam CM 等需先于国内游戏集合的条目 |
| `rules/bilibili.txt` | 📺 B站 | B站国际版 / 港澳台视频 CDN |
| `rules/direct.txt` | 🎯 直连 | 游戏下载 CDN 漏网条目、群晖 DDNS、TeamViewer（Stash 同时走国内 DNS） |
| `rules/proxy.txt` | 🚀 节点选择 | 被墙但会被默认直连组或 cn 截走的域名 |
| `rules/quic-exempt.txt` | 不改去向 | 因 QUIC 拦截连不上的游戏/应用 |

**发布流程**：`src/spec.yaml` 的 `sets` 定义每个集合 = 同名本地文件 + 上游列表，顺序即分流顺序。`.github/workflows/rules.yml` 每天北京时间 04:00（以及本地规则改动时）运行 `tools/build_rules.py` 合并去重，经 `tools/check_rules.py` 用真实规则集验证关键域名后，发布到 `rules` 分支（单提交、不留历史）并尝试刷新 jsDelivr 缓存。spec 自检失败、上游下载失败、某集合或某上游条目数骤减 30% 以上、本地条目被前面去向不同的集合整体截走（如广告源收录了 `direct.txt` 的条目）或 Claude 域名进入 geosite:cn 时不发布，在“规则集构建失败” issue 里记录。客户端只从 `rules` 分支下载：`https://fastly.jsdelivr.net/gh/Hei-XiaoHu/ACL4SSR@rules/mihomo/<集合>`（mihomo 与 Stash 同一目录）。

**生效延迟**：jsDelivr 对分支地址的缓存最长 12 小时，刷新接口清不干净（实测 fastly 按是否压缩分别缓存，mihomo 带 gzip 拿到的是未被清掉的旧版；cdn/testingcf 源站层也会继续给旧内容）。因此规则改动最多约 12 小时后才到客户端，期间手动更新规则集也可能拿到旧版。判断客户端能拿到哪一版：浏览器打开 `https://fastly.jsdelivr.net/gh/Hei-XiaoHu/ACL4SSR@rules/manifest.json`（浏览器同样带压缩），看 `generated`（UTC）与 `counts`。

改了 `src/spec.yaml`（组、DNS、集合顺序）后需重新生成配置：

```bash
pip install pyyaml
python3 tools/build.py                 # 生成全部配置
python3 tools/verify.py                # 推送前一键校验（与 CI 相同，下面各项全跑；--offline 只跑离线项）
python3 tools/after_push.py            # 推送后等 Actions 结束并确认规则集已发布
python3 tools/weekly_report.py --preview  # 用最新数据预览每周报告（只打印）
python3 tools/build.py --check         # spec 自检（孤儿 rules 文件、组名/集合引用、跨文件冲突）+ 七份输出一致
python3 tools/check.py /path/to/mihomo  # 渲染与真实内核校验，含节点全过滤/零节点场景
python3 tools/check_routing.py /path/to/mihomo # 离线连接、DNS 泄露、QUIC 与广告回归
python3 tools/check_upstream.py        # 联网：Claude 域名不在 cn、本地条目未被前面的集合截走（mihomo/Stash 分别查）
python3 tools/build_rules.py --out dist --mihomo /path/to/mihomo   # 本地试构建规则集
python3 tools/check_rules.py --dist dist --mihomo /path/to/mihomo  # 真实规则集关键域名分流
python3 tools/build_rules.py --conflicts   # 报告集合间的覆盖关系（调整顺序前看一眼）
```

**每周报告**：`.github/workflows/weekly.yml` 每周一北京时间 05:00 运行 `tools/weekly_report.py`，更新 issue“每周规则报告”：
旧 ACL4SSR 列表中新出现、未审阅的去向差异（`tools/legacy_diff.py`，审阅结论记在 `src/legacy-review.yaml`），
以及 spec `watch` 中上游集合（游戏下载、AI）相比上周的增删；每条增删都按当日规则算出实际去向，与该集合预期去向不同的标 ⚠️（新增被前面的集合截走、删除后不再直连等）。另列出 spec `pin` 中上游条目尚未固定到本地文件的（目前是 v2fly anthropic → `rules/ai.txt` 与 `rules/telemetry.txt`，任一集合覆盖即算已固定）。基准与历次报告存于 `report` 分支；只有出现待处理条目时才追加评论并重新打开 issue，处理完回复结论并关闭。

Stash 的结论来自官方文档与静态检查，不能用 mihomo 代替 Stash 实机验证。

## 方案要点

**策略组**（面板顺序；不设地区组，节点固定手选）：

| 组 | 默认 | 内容 |
|---|---|---|
| 🚀 节点选择 | ♻️ 自动选择 | 通用代理出口；已知国外域名、GitHub、Telegram、共享验证码 |
| ♻️ 自动选择 | 测速 | 全部节点（已排除信息/倍率节点） |
| 🤖 AI | 🚀 | Claude（含 Sift/Intercom/auth0）、OpenAI、Gemini 等 |
| 🎬 流媒体 | 🚀 | YouTube、Netflix、巴哈姆特、其他境外娱乐 |
| 📺 B站 | DIRECT | 看港澳台番剧时切到港台节点 |
| 🎮 游戏 | 🚀 | 游戏平台商店/登录/社区、Steam CM；下载 CDN 不在这里 |
| 🔍 谷歌 | 🚀 | 谷歌服务 + FCM 推送 |
| Ⓜ️ 微软 | DIRECT | Bing、OneDrive、微软服务 |
| 🍎 苹果 | DIRECT | 苹果服务 |
| 🎯 直连 | DIRECT | 国内、游戏下载、网易云、功能白名单 |
| 🐟 漏网之鱼 | 🚀 | 只接所有规则都未命中、IP 也不在国内的流量 |
| 🛰️ DNS | 🚀 | 境外 DoH 的出口 |
| 🛑 广告 | REJECT | 广告与遥测 |

- **规则来源**：本地 `rules/*.txt` + MetaCubeX/meta-rules-dat（v2fly 社区）等上游，每日合并为 24 个集合发布到 `rules` 分支。domain/ipcidr 集合用 mrs 二进制格式（mihomo 与 Stash 3.1.1+ 均支持），匹配快、内存小；classical 集合（local-direct、bt）只能用 yaml。mihomo 与 Stash 下载同一目录 `mihomo/` 的同一批文件（Stash 不用其中的 bt）。
- **去广告**：AdRules + anti-AD 合并去重后的单个集合（约 21 万条，两者有独有规则），mihomo 与 Stash 相同。字节系应用（番茄小说、红果短剧）的穿山甲广告靠域名即可拦截，不需要 MITM。
- **性能**：已有 IP 的直接分类使用 `no-resolve`，需要额外解析的 `cn-ip` / `GEOIP,CN` 放末尾；已知国外域名提前分流。
- **测速**：600 秒；Xboard 显式 `lazy:true`，INI 的 mihomo 依赖内核默认 true，其他转换器/客户端以实际输出为准。节点全被过滤时自动选择组保留 REJECT。测速不验证 AI/媒体解锁，AI 应手动选支持地区的节点。
- **DNS**：已知国内（`cn`）→ 国内 DoH；其余 → 经 `🛰️ DNS` 查境外 DoH；内网 → system。走代理的连接把域名交给节点远端解析，本地不查询；本地解析只发生在 IP 规则、DIRECT、fake-ip-filter 与节点域名上。mihomo 的 DIRECT 用国内 `direct-nameserver`（follow-policy 只为让内网名走 system）；Stash 没有该字段，改为在 `nameserver-policy` 里用 `rule-set:direct` 让默认直连集合（含游戏下载 CDN）走国内 DNS。两者的节点域名都用 `proxy-server-nameserver`（国内）直连解析。Stash follow-rule 加 DoH 端点 IP 绑定指定组；绑定也影响这些 IP 的其他流量。
- **防泄露（电脑系统代理模式）**：系统代理只接管 TCP，浏览器 WebRTC 会用 UDP 暴露真实 IP，需用插件或策略限制（Chrome `WebRtcIPHandling: disable_non_proxied_udp`，Firefox `media.peerconnection.ice.proxy_only=true`）；终端里的 Claude Code 需设置 `HTTPS_PROXY`；系统时区应与 AI 节点所在地一致（时区来自系统设置，与 NTP 分流无关）。手机 B 站 App 自带 HTTPDNS，可能绕过域名规则。
- **安全**：mihomo `allow-lan:false`，代理控制器与 DNS 监听本机；DNS `ipv6:false` 只控制解析，不能代替系统 IPv6 设置。Bootstrap 仍用明文引导 DNS。
- **QUIC**：默认走代理的境外域名（AI、媒体、gfw、geolocation-!cn、共享验证码等）及 Anthropic 自有 IP 的 QUIC 被拒绝，回落 TCP（VLESS 等 TCP 传输承载 QUIC 效果差）。默认直连的苹果/微软/Bing/OneDrive/网易云/B站、国内、游戏、游戏下载、通信语音、`quic-exempt.txt` 和未知裸 IP 不拦；保留 `google-cn` 的 QUIC 豁免。mihomo 按 UDP443 判断；Stash 用 `PROTOCOL,QUIC` 只拦真正的 QUIC。规则按默认分组判断，手动切换策略组后不会跟着变。
- **谷歌服务**：`google-cn` 与完整 `google` 集合走 `🔍 谷歌`，默认选择 `🚀 节点选择`，使用境外 DNS；Chrome 商店、Google 资源与 `dl.google.com` 下载统一分流。AI、谷歌 FCM 和 YouTube 保留各自专用策略。
- **分类**：游戏下载使用完整的 `category-game-platforms-download`（约 490 条，含 Steam/PSN/Epic 等全球 CDN），默认直连；上游只逐个列 Steam `cacheN-xxx` 主机，新节点与 EA/GOG 漏网 CDN 由 `rules/direct.txt` 兜底直连；Steam CM 由 `rules/game-proxy.txt` 走游戏组。集合顺序经 `build_rules.py --conflicts` 核对：游戏平台先于流媒体（社区娱乐集合收录了大量游戏域名），苹果先于国内娱乐（收录了 Apple Music）。
- **iOS**：Stash 规则与 mihomo 逐条相同（`check_routing.py` 断言），只差三处平台限制：DoH 端点 IP 绑定（follow-rule 需要）、QUIC 用 `PROTOCOL,QUIC` 而非 `DST-PORT,443`、无 bt 进程规则。不使用 Stash 原生 GEOSITE/GEOIP。约 36 万条域名，iOS 网络扩展上限 50 MB，2026-10-31 实机确认可加载；隧道无故断开时到 iOS 设置 → 隐私与安全性 → 分析与改进 → 分析数据查 `JetsamEvent`。另一条路是内置 mihomo 内核的 Clash Mi（KaringX/clashmi，App Store 上架，iOS 15+），直接用 mihomo 模板；本仓库未做实机测试。
- **Stash**：需 iOS 3.6+ / macOS 4.3+（mrs 规则集 3.1.1+，DNS policy 的 `rule-set:` 与 `proxy-server-nameserver` 3.6+）。
- **其他客户端**：Xboard 后台的 clash 槽位放的也是 mihomo 模板——现在 UA 落到 `clash` 的基本都是 mihomo 内核（Clash Nyanpasu、Clash Mi、通用 UA 的客户端），Clash Premium 已停更且不支持 mrs。注意 Xboard 的 Clash 渲染器只下发 ss/vmess/trojan/socks/http 节点，VLESS/Hysteria2/TUIC/AnyTLS 会被过滤。sing-box / Surge / Surfboard 未做模板：需要 rules 分支另发 .srs 与 Surge 文本列表，且 DNS/QUIC 语义不同，暂不维护。

完整改动与验证边界见 [修复结果](docs/config-updates.md)、[Claude 分类依据](docs/claude-routing.md)。[初始逐项审计](docs/mihomo-stash-audit.md)保留修改前的行号与问题。

## 国外模式（Clash Party，仅海外电脑）

只替换 DNS：所有国内 DNS 换成 Cloudflare / Google 的 DoH + DoT，分流规则与策略组完全不变。主 DNS 仍经 `🛰️ DNS` 组发出，想更快可在面板把该组切到 DIRECT；内网仍走 system。

1. 设置里**关闭「控制 DNS 设置」**（否则软件自身 DNS 优先级更高，覆写里的 DNS 不生效）；建议同时关闭「控制域名嗅探」，统一使用配置内的嗅探设置。
2. 覆写 → 导入远程链接：`https://testingcf.jsdelivr.net/gh/Hei-XiaoHu/ACL4SSR@master/Clash/override/overseas.yaml`
3. 在订阅的「编辑信息」里勾选该覆写。

Xboard 零订阅节点时所对照的上游可能残留筛选 regex，需要服务端处理。文件推送并刷新订阅/规则后才会影响远程客户端；旧连接可重启内核清理。

## 本地覆写模板（Clash Party / FlClash，JavaScript）

`Clash/override/*.js` 是手写模板，不含任何节点、域名、IP 或凭据；**复制到客户端的本地覆写里改常量后使用**，不要把填好的版本放回仓库。格式都是 `function main(config)`，重复导入幂等。

| 文件 | 用途 |
|---|---|
| `game-ports.js` | 配合 ProxiFyre：每个本机 SOCKS5 端口对应一个游戏，按节点名正则（或精确的节点/策略组名）选节点，没匹配到走 `FALLBACK`（默认 DIRECT） |
| `pinned-node.js` | 指定域名/IP 固定走某个节点，并可开本地端口隧道（`tunnels`）到该节点后面的服务。`RULES` 插最前（域名规则零解析，IP 规则自动补 `no-resolve`）；`LATE_IP_RULES` 插在 `cn-ip` 前面，用于"解析到某 IP 的域名也要命中"——只有前面所有域名规则都没命中的域名才会走到这里，而 `cn-ip` 本来就要解析它们，不多花 DNS。节点不在订阅里时引用它的规则改走 `FALLBACK` 或跳过，隧道不加 |
| `local-node.js` | 追加订阅之外的自有节点（落地机、家宽），插到锚点节点后面并进入所有含订阅节点的手选组 |

- Clash Party 支持同时启用多个覆写。FlClash 每个订阅只能启用一个脚本：把需要的模板粘到一个文件，各自的 `main` 改名（如 `localNode` / `pinnedNode` / `gamePorts`），末尾加 `function main(config) { return [localNode, pinnedNode, gamePorts].reduce((c, f) => f(c), config); }`——先加节点再写规则，否则检测不到新节点。
- Stash 的覆写只有"插最前"与 `#!replace` 两种数组合并，做不到插在 `cn-ip` 前；Stash 上想让某些服务器直连请按域名写（`DOMAIN,...,DIRECT`），IP 规则加 `no-resolve`。
