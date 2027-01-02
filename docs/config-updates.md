# 配置更新记录

[首页](../README.md) · [分流说明](routing.md) · [规则发布](rules.md) · [2026 年早期记录](updates/2026.md)

> **如何更新？** 只增删已有集合内的域名，刷新规则集即可。涉及分流顺序、策略组或 DNS 时，Xboard 用户刷新完整订阅，订阅转换用户重新转换。已有连接需重连才会重新匹配。

## 2027-01-02 订阅信息独立展示

四种订阅转换配置新增「订阅信息」，只展示公告和个人额度等信息，不参与自动测速和业务分流。无匹配内容时转换器可能显示 DIRECT。请更新完整订阅。

## 2027-01-01 新增 ISIF 中转直连

- `relay-ip` 新增 `152.175.8.6/32`，仅匹配该服务器。刷新规则集即可。

## 2026-12-31 限制代理侧 QUIC，保留游戏 UDP

标准版和游戏版按默认代理业务限制 QUIC，直连业务、游戏组和海外版不加限制。mihomo 按目标与端口判断，Stash 按协议判断。详见[匹配范围与例外](routing.md#quic)。**需更新模板并刷新整份订阅**，单独更新规则集无法改变匹配顺序。

## 2026-12-31 补齐 Epic 游戏分块下载主机

根据 [Epic 启动器下载日志](https://github.com/uklans/cache-domains/pull/295)，将 `egs-cloudfront-chunks.epicgamescdn.com` 精确加入「游戏下载」（默认直连）。不放行整个 CDN 后缀，商店、登录和 API 仍走「游戏平台」。已有新版模板只需更新规则集。

## 2026-12-30 恢复 SteamCN 与 SharePoint 六个主机的默认直连（#6）

- `steam-cn-domain` 在广告检查和游戏下载之后、Steam 平台之前匹配完美世界、数云科技与网宿的五个国内主机，走「国内直连」。不改变 Steam CM、国际商店或其他子域的分流。
- 微软全球端点清单 ID 37 将 `spoprod-a.akamaihd.net` 列为 SharePoint 服务；仅该主机改随 Microsoft，不泛化 Akamai 后缀。
- 新增规则集需刷新整份订阅。AI 新增域名已由上游覆盖，无需手动补充。

## 2026-12-30 新增 mihomo 海外版

海外版默认代理与各业务组首选 DIRECT，保留广告拦截及节点测速。海外 DNS 策略改由独立 INI 和配套底包提供，移除 `Clash/override/overseas.yaml`。原用户请停用此覆写并重新转换海外版订阅。

## 2026-12-30 统一订阅图标

mihomo 标准版与游戏版使用带内容哈希的 SVG，Stash 保持 256×256 透明 PNG。保留历史图标，刷新整份订阅即切换图标地址。

Xboard 与三种 INI 共用 Qure 风格图标，游戏版另配两枚手绘入口图标。Sub-Web 使用现有转换器的 `!!icon=` 字段，无需额外覆写。刷新完整订阅后生效。

## 2026-12-29 统一分流、DNS 与规则命名（本地重构）

- [v2fly #4537](https://github.com/v2fly/domain-list-community/pull/4537) 将 GitHub Actions 存储主机改为正则。域名数据不含正则，改从 GitHub 官方 /meta 补入精确主机，不扩展整个 Azure 后缀。
- 新增 ProxiFyre 游戏版，额外提供 7898、7899 两个本机 SOCKS5 入口与独立选点组。移除旧游戏端口、本地节点和隧道脚本；指定节点改为逐条前置匹配。海外 DNS 保留业务组出口。
- 标准版改为 14 组，去掉地区、DNS 和独立兜底组。mihomo 混合端口 7897，关闭 IPv6，每 6 小时用阿里云 NTP 校准内核时间。QUIC 默认放行。
- OneDrive 网页与 API 改跟随 Microsoft，默认直连；国际 Azure 托管后缀仍优先代理。Steam 与其他平台共用「游戏平台」，下载单独控制；未分类流量依次判断中转 IP、国内 IP、默认代理。删除独立 GFW 上游，cn 域名只选 DNS。详见[分流说明](routing.md)。
- 经维护者确认：撤掉 Sift 整域豁免和 Intercom 的 AI 绑定，仅五个功能初始化主机提前走 AI。双源广告与本地遥测合并，保留验证码及国内功能例外。
- 组名与规则文件名有变，发布后需刷新整份订阅并重新检查手选出口。新配置依赖新版 rules 分支；旧配置不能依靠只更新规则集完成迁移。

## 2026-12-25 整理本地覆写、配置生成与校验

- `pinned-node.js` 只负责域名和 IP 分流，原有端口映射改用 [tunnels.js](../Clash/override/tunnels.js)。已有本地副本不会自动拆分，迁移方法见[覆写说明](../Clash/override/README.md)。
- 简化生成文件的注释和 DNS 排版，保留原有下载路径、分流规则和解析策略。修改模板仍从 [spec.yaml](../src/spec.yaml) 和生成器入手。
- `tools/verify.py` 新增本地覆写测试，需要 Node.js 18+。离线模式不再检查远端内核版本；完整校验共用一份上游数据核对冲突与构建规则。

## 年度归档

- [2026 年（截至 12 月 23 日）](updates/2026.md)：初始审计修复、规则集重构、Stash 适配、DNS 与分流调整。

[初始审计](mihomo-stash-audit.md) · [Claude 分流依据](claude-routing.md) · [维护流程](maintenance.md)
