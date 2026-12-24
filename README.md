# ACL4SSR · Hei-XiaoHu 自用版

mihomo 和 Stash 共用一套分流规则。国内服务和游戏下载默认直连，AI、流媒体与游戏商店可分别选节点，广告和可选遥测默认拦截。

## 选择配置

**已有订阅的用户**直接在客户端导入或刷新订阅。下面是订阅转换和服务端使用的模板，不含节点，不能代替订阅链接。

| 客户端 | subconverter 远程配置 | Xboard 订阅模板 |
|---|---|---|
| Clash Party、Clash Meta for Android、FlClash | [mihomo INI](https://raw.githubusercontent.com/Hei-XiaoHu/ACL4SSR/master/Clash/config/ACL4SSR_Online_Full_AdblockPlus.ini) | [custom.clashmeta.yaml](xboard/custom.clashmeta.yaml) |
| Stash（iOS 3.6+ / macOS 4.3+） | [Stash INI](https://raw.githubusercontent.com/Hei-XiaoHu/ACL4SSR/master/Clash/config/ACL4SSR_Online_Full_AdblockPlus_Stash.ini) | [custom.stash.yaml](xboard/custom.stash.yaml) |

- **subconverter**：复制对应 INI 的链接，填入转换器的「远程配置」。转换器会自动读取[配套底包](Clash/customBaseConfigs/)，无需单独导入。
- **Xboard**：`clashmeta` 和 `clash` 使用 mihomo 模板，`stash` 使用 Stash 模板。见 [Xboard 部署与兼容性](xboard/README.md)。

## 常用调整

| 需求 | 操作 |
|---|---|
| 固定代理出口 | 在 🚀 节点选择 中手选节点；默认使用 ♻️ 自动选择 |
| AI 或流媒体提示地区不支持 | 在 🤖 AI 或 🎬 流媒体 中手选可用节点，自动测速不检查地区限制 |
| 玩游戏、下载游戏 | 商店、登录、社区和 Steam CM 走 🎮 游戏；下载 CDN 走 🎯 直连 |
| 看港澳台番剧 | 把 📺 B站 从 DIRECT 切到对应地区节点 |
| 在海外电脑上使用 Clash Party | 启用[国外模式](Clash/override/README.md#国外模式)，只替换 DNS，不改分流 |

**本地覆写**：[指定域名或 IP](Clash/override/pinned-node.js) · [端口隧道](Clash/override/tunnels.js) · [游戏端口](Clash/override/game-ports.js) · [追加节点](Clash/override/local-node.js)。按[覆写说明](Clash/override/README.md)复制到本机，填写后不要公开分享。

[完整策略组、DNS 和 QUIC](docs/routing.md) · [Claude 分流依据](docs/claude-routing.md) · [配置更新记录](docs/config-updates.md)

## 规则什么时候生效？

规则集每天北京时间 **04:00** 自动构建，相关源文件变更也会触发构建。客户端通过 jsDelivr 更新，发布后最多约 **12 小时** 才能拿到新版。手动刷新仍无变化时，先[查看 CDN 版本](docs/rules.md#生效延迟)。

## 项目维护

| 目录 | 用途 |
|---|---|
| [Clash/](Clash/) · [xboard/](xboard/) | 对外配置与模板。保留现有路径；只有本地覆写 `.js` 需要手写 |
| [src/](src/) | [策略组、DNS 与规则顺序](src/spec.yaml)，以及旧版差异审阅记录 |
| [rules/](rules/) | 本地规则，每个文件对应一个集合。见[文件选择与发布说明](docs/rules.md) |
| [tools/](tools/) · [tools/checks/](tools/checks/) | 构建、周报、发布确认与各项检查 |
| [docs/](docs/) · [.github/workflows/](.github/workflows/) | 设计说明、维护流程与自动化任务 |

本地校验需要 Python 3.10+、PyYAML 和 Node.js 18+。首次完整校验可自动下载 mihomo，离线时使用本机或缓存的内核。

```bash
pip install pyyaml
python3 tools/build.py            # 修改 src/spec.yaml 后重新生成配置
python3 tools/verify.py           # 推送前完整校验，与 CI 相同
python3 tools/verify.py --offline # 只检查本地配置、覆写、渲染与分流
python3 tools/after_push.py       # 推送后确认 Actions 和发布结果
```

新增规则或处理每周报告时，按[维护流程](docs/maintenance.md)先核对当前去向，再修改、补测试和记录。不要直接编辑生成的 INI、YAML 或自动发布的分支。
