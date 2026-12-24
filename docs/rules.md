# 本地规则与发布

先按[维护流程](maintenance.md)查当前去向，再选文件。[`src/spec.yaml`](../src/spec.yaml) 的 `sets` 从上到下匹配，**先命中的规则生效**。一个集合可以同时包含同名本地文件和多个上游列表。

## 本地规则文件

每行一条，`#` 开头为注释。`example.com` 只匹配该主机，`+.example.com` 同时匹配它和所有子域名。优先写精确主机，不要把共享 CDN 的整个后缀划给单个服务。

| 文件 | 去向 | 适用范围 |
|---|---|---|
| [local-direct.txt](../rules/local-direct.txt) | 🎯 直连 | 必须先于广告放行的功能端点，如一键登录、易盾；支持 `regex:` |
| [bt.txt](../rules/bt.txt) | DIRECT | BT/PT 进程名，如 `process:qbittorrent.exe`。仅 mihomo，需 TUN 接管流量 |
| [telemetry.txt](../rules/telemetry.txt) | 🛑 广告 | Claude 可选遥测、Statsig 事件上报 |
| [ai-essential.txt](../rules/ai-essential.txt) | 🤖 AI | 必须先于广告放行的 Claude 核心端点、Sift、Statsig 功能开关 |
| [auth.txt](../rules/auth.txt) | 🚀 节点选择 | 多站共用的 Cloudflare / Arkose 验证码，先于广告 |
| [ai.txt](../rules/ai.txt) | 🤖 AI | Claude 家族域名与其他 AI 补充，仍接受广告检查 |
| [ai-ip.txt](../rules/ai-ip.txt) | 🤖 AI | 已核实的 Anthropic 自有 IP 网段，使用 CIDR |
| [game-proxy.txt](../rules/game-proxy.txt) | 🎮 游戏 | Steam CM 等需要先于国内游戏集合匹配的主机 |
| [bilibili.txt](../rules/bilibili.txt) | 📺 B站 | B站国际版、港澳台视频 CDN |
| [direct.txt](../rules/direct.txt) | 🎯 直连 | 游戏下载 CDN、群晖 DDNS、TeamViewer 等直连补充 |
| [proxy.txt](../rules/proxy.txt) | 🚀 节点选择 | 会被后续默认直连组或 `cn` 截走的代理域名 |
| [quic-exempt.txt](../rules/quic-exempt.txt) | 不改去向 | 为受 QUIC 拦截影响的游戏或应用添加豁免 |

`rules/` 只能放与集合对应的 `.txt`。修改条目后运行 `python3 tools/verify.py`；修改了 `src/spec.yaml` 时先运行 `python3 tools/build.py`。

## 构建与发布

[发布工作流](../.github/workflows/rules.yml) 每天北京时间 04:00 运行，相关源文件变更也会触发。`tools/build_rules.py` 将本地条目和 MetaCubeX 等上游数据合并去重。域名和 IP 集合生成 MRS，含正则或进程名的 `classical` 集合生成 YAML。

下列情况会阻止发布，客户端继续使用上一版：

- 配置自检、上游下载或规则转换失败。
- 上一版至少 50 条的集合或单个来源，条目数减少超过 30%。
- 本地条目被更靠前且去向不同的集合整体覆盖，或需要保持境外归属的 AI 相关条目被 `geosite:cn` 收录。
- 用新规则集实测时，关键域名没有命中预期集合或策略组。

内容未变时跳过发布。内容有变时覆盖 `rules` 分支，不保留历史。mihomo 和 Stash 从同一 `mihomo/` 目录下载，Stash 不使用 `bt`。

## 生效延迟

jsDelivr 对分支地址的缓存最长约 12 小时。发布后会尝试刷新，但压缩与未压缩的响应可能分开缓存，手动更新也可能拿到旧版。打开 [CDN 清单](https://fastly.jsdelivr.net/gh/Hei-XiaoHu/ACL4SSR@rules/manifest.json)，比较 `generated`（UTC）和 `counts`，可判断当前缓存版本。

## 每周报告

[报告工作流](../.github/workflows/weekly.yml) 每周一北京时间 05:00 更新固定 issue。基准与历史报告保存在 `report` 分支。报告包含：

- `watch`：游戏下载和 AI 上游集合的增删。⚠️ 表示实际去向与预期不同。
- `pin`：应固定到本地但尚未覆盖的条目。Anthropic 的功能域名和遥测分别由 `ai`、`telemetry` 覆盖。
- 旧 ACL4SSR 列表中尚未审阅的去向差异。已确认的差异及理由记录在 [legacy-review.yaml](../src/legacy-review.yaml)。

有待处理条目时，工作流会追加评论并重新打开 issue。用 `python3 tools/weekly_report.py --preview` 预览最新结果，不写入远端。
