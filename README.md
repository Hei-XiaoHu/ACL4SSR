# ACL4SSR · Hei-XiaoHu

适用于 **mihomo** 与 **Stash** 的分流配置和规则集。国内服务及游戏下载默认直连，境外服务按应用选择代理节点。两端共用规则数据，按内核能力分别生成配置。

[配置选择](#配置选择) · [游戏专版](#游戏专版) · [日常分流](#日常分流) · [DNS](docs/routing.md#dns) · [QUIC](docs/routing.md#quic) · [更新记录](docs/config-updates.md)

## 配置选择

**已有成品订阅？** 直接在客户端导入或刷新订阅，然后查看[各策略组怎么选](docs/routing.md#选哪个组)。下表中的文件不含节点，不能代替订阅。

自行转换订阅时，复制对应 **INI 链接**，粘贴到 subconverter 的「远程配置」。转换器会自动加载[配套底包](Clash/customBaseConfigs/)。使用 Xboard 自建订阅服务时，按 [Xboard 部署说明](xboard/README.md) 设置模板，无需转换。

| 版本 | 适用场景 | 远程配置（subconverter） | Xboard 模板 |
|---|---|---|---|
| mihomo 标准版 | Clash Party、CMFA、FlClash 等 | [标准版 INI](https://raw.githubusercontent.com/Hei-XiaoHu/ACL4SSR/master/Clash/config/ACL4SSR_Online_Full_AdblockPlus.ini) | [Clash Meta](xboard/custom.clashmeta.yaml) |
| mihomo 海外版 | 业务默认直连，使用 Cloudflare 与 Google DNS | [海外版 INI](https://raw.githubusercontent.com/Hei-XiaoHu/ACL4SSR/master/Clash/config/ACL4SSR_Online_Full_AdblockPlus_Overseas.ini) | — |
| mihomo 游戏版 | Windows · ProxiFyre 按进程分流 | [游戏版 INI](https://raw.githubusercontent.com/Hei-XiaoHu/ACL4SSR/master/Clash/config/ACL4SSR_Online_Full_AdblockPlus_Game.ini) | — |
| Stash | iOS 3.6+、macOS 4.3+ | [Stash INI](https://raw.githubusercontent.com/Hei-XiaoHu/ACL4SSR/master/Clash/config/ACL4SSR_Online_Full_AdblockPlus_Stash.ini) | [Stash](xboard/custom.stash.yaml) |

**本机代理**：mihomo 默认使用混合端口 `7897`，支持 HTTP 和 SOCKS5。若端口或 DNS 与预期不符，先检查客户端的覆写设置。

## 游戏专版

游戏版在标准版基础上增加两个本机 SOCKS5 入口和两个独立的选点组。其余规则、DNS 和通用端口与标准版一致。

| ProxiFyre 代理地址 | 策略组 | 初始出口 |
|---|---|---|
| `127.0.0.1:7898` | 国内游戏 | DIRECT |
| `127.0.0.1:7899` | 国外游戏 | 默认代理 |

在 ProxiFyre 中将游戏进程分配至对应入口，再在客户端选择节点。两个入口均支持 TCP 和 UDP，仅监听本机。

> [!IMPORTANT]
> 通过这两个入口的流量直接使用对应策略组，不再匹配普通分流规则。要让游戏下载保持直连，请勿把下载进程也绑定到游戏入口。

## 日常分流

| 用途 | 配置说明 |
|---|---|
| 默认出口 | 「默认代理」初始使用「自动选择」，可手动固定节点。自动测速不检查服务地区限制。 |
| AI 与影音 | AI、YouTube、Netflix、TikTok 等可分别选点。Bilibili 默认直连，可按需切换。 |
| 游戏服务 | Steam 商店、社区和其他平台共用「游戏平台」；「游戏下载」独立选点，默认直连。 |
| 微软与苹果 | Microsoft、Apple 默认直连。OneDrive 跟随 Microsoft。 |
| 广告过滤 | AdBlock 默认拒绝命中的广告及遥测请求。误拦排查见[规则维护](docs/rules.md)。 |
| 海外网络 | 在 Sub-Web 选择「mihomo · 海外版」重新生成订阅，停用旧海外覆写。默认代理与业务组首选 DIRECT，广告仍拦截。客户端可能保留上次手选的节点。 |

[完整分流说明](docs/routing.md) · [Claude 与遥测处理](docs/claude-routing.md) · [为域名或 IP 指定节点](Clash/override/README.md#指定节点)

## 更新与维护

- **规则条目更新**：规则集每天北京时间 **04:00** 自动构建，相关源文件变更也会触发构建。jsDelivr 分支缓存可能延迟约 12 小时，详见[版本核对方法](docs/rules.md#生效延迟)。
- **配置更新**：策略组、监听端口、规则集名称或[图标](icons/README.md)变更后，请刷新整份订阅。图标需使用 Xboard 或支持 `!!icon=` 的 [subconverter](https://github.com/asdlokj1qpi233/subconverter)。

### 本地构建

配置源为 [src/spec.yaml](src/spec.yaml)，本地条目位于 [rules/](rules/)。请勿直接编辑生成的 INI、YAML 或自动发布分支。新增规则及处理报告前，请阅读[维护流程](docs/maintenance.md)。

本地校验需要 Python 3.10+、PyYAML 和 Node.js 18+。完整校验可自动下载 mihomo，离线校验需要本机或缓存的内核。

```bash
python3 tools/build.py            # 生成配置
python3 tools/verify.py           # 完整校验，与 CI 一致
python3 tools/verify.py --offline # 离线校验
python3 tools/after_push.py       # 推送后确认发布结果
```
