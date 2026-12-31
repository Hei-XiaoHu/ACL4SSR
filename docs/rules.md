# 本地规则与发布

[首页](../README.md) · [分流说明](routing.md) · [维护流程](maintenance.md) · [更新记录](config-updates.md)

| 要做什么 | 从哪里开始 |
|---|---|
| 单个网站走错了 | [先核对命中结果](maintenance.md#2-用最新数据预览)，再选[本地文件](#本地规则文件) |
| 规则已改，客户端没变化 | 看[构建与发布](#构建与发布)是否成功，再核对[缓存版本](#生效延迟) |
| 跟踪上游新增或删除 | 查看[每周报告](#每周报告) |

[`src/spec.yaml`](../src/spec.yaml) 的 `sets` 从上到下匹配，**先命中的规则生效**。一个集合可以同时包含同名本地文件和多个上游列表。

## 本地规则文件

[规则目录](../rules)内文件名与 spec 的集合名相同，扩展名为 `.txt`。每行一条，`#` 开头为注释。

| 类型 | 格式 | 示例集合 |
|---|---|---|
| 域名 | `example.org` 只匹配本身；`+.example.org` 也匹配子域 | direct-exception-domain、captcha-domain、ai-function-domain、ai-domain、adblock-domain |
| IP | CIDR | anthropic-ip、relay-ip |
| 进程 | `process:` 后接小写进程名 | bt-process（仅 mihomo） |
| 正则 | `regex:` 后接完整域名表达式 | game-download-regex |

游戏内容域名进 game-download-domain，Steam CM 进 steam-domain。国际 Azure 托管后缀在 spec 中内联，其他特殊直连服务进 direct-domain。各组优先级见[分流说明](routing.md)。

## 构建与发布

[发布工作流](../.github/workflows/rules.yml) 每天北京时间 04:00 运行，相关源文件变更也会触发。`tools/build_rules.py` 将本地条目和 MetaCubeX 等上游数据合并去重。域名和 IP 集合生成 MRS，含正则或进程名的 `classical` 集合生成 YAML。

下列情况会阻止发布，客户端继续使用上一版：

- 配置自检、上游下载或规则转换失败。
- 上一版至少 50 条的集合或单个来源，条目数减少超过 30%。
- 本地条目被更靠前且去向不同的集合整体覆盖，或需要保持境外归属的 AI 相关条目被 `geosite:cn` 收录。
- 用新规则集实测时，关键域名没有命中预期集合或策略组。

内容未变时跳过发布。内容有变时覆盖 `rules` 分支，不保留历史。mihomo 和 Stash 从同一 `mihomo/` 目录下载，Stash 不使用 `bt-process`。

## 生效延迟

jsDelivr 对分支地址的缓存最长约 12 小时。发布后会尝试刷新，但压缩与未压缩的响应可能分开缓存，手动更新也可能拿到旧版。打开 [CDN 清单](https://fastly.jsdelivr.net/gh/Hei-XiaoHu/ACL4SSR@rules/manifest.json)，比较 `generated`（UTC）和 `counts`，可判断当前缓存版本。

## 每周报告

[报告工作流](../.github/workflows/weekly.yml) 每周一北京时间 05:00 更新固定 issue。基准与历史报告保存在 `report` 分支。报告包含：

- `watch`：游戏下载和 AI 上游集合的增删。⚠️ 表示实际去向与预期不同。
- `pin`：应固定到本地但尚未覆盖的条目。Anthropic 的功能域名和遥测分别由 `ai-domain`、`adblock-domain` 覆盖。
- 旧 ACL4SSR 列表中尚未审阅的去向差异。已确认的差异及理由记录在 [legacy-review.yaml](../src/legacy-review.yaml)。

有待处理条目时，工作流会追加评论并重新打开 issue。用 `python3 tools/weekly_report.py --preview` 预览最新结果，不写入远端。
