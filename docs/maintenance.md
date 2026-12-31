# 维护流程：从 issue 到推送

人工维护与 [AI 代理](../AGENTS.md)（pi 命令 `/weekly-review`、`/add-rule`）遵循同一流程。每次改动都要有依据、测试和记录，推送后确认发布结果。

[核对最新数据](#2-用最新数据预览) · [逐项判断](#3-逐项判断) · [推送前校验](#5-推送前校验) · [回复并关闭 issue](#8-回复并关闭-issue)

## 什么时候需要处理

| 来源 | 说明 |
|---|---|
| issue「每周规则报告」被重新打开 | `weekly.yml` 每周一 05:00（北京时间）生成；只有出现待处理条目时才追加评论并重新打开 |
| issue「规则集构建失败」 | `rules.yml` 每日构建失败时记录，客户端继续用上一版；恢复后自动关闭 |
| 自己发现某个域名走错，或要新增规则 | 第 1 步后改做第 2 步的「单个域名」核对，再从第 3 步开始 |

**issue 状态约定**：打开 = 有待处理条目；处理完在 issue 中回复结论并关闭。下次有新条目时 Action 会自动重新打开。

## 步骤

### 1. 准备

```bash
git pull --ff-only
pip install pyyaml            # Python 3.10+；另需 Node.js 18+ 和已登录的 gh CLI
gh issue list --state open
gh issue view <编号> --comments
```

### 2. 用最新数据预览

**每周报告**：issue 生成后，上游数据可能已变化。以 `report` 分支的基准作为“上周”重新计算（只打印，不写任何分支）：

```bash
python3 tools/weekly_report.py --preview
```

**单个域名**：按当日规则算出它现在实际命中哪个集合、走哪个组（mihomo 与 Stash 都看；都未命中则按 IP / 兜底）：

```bash
cd tools && python3 - <域名> [域名...] <<'EOF'
import sys, build, build_rules as br
cache = br.fetch_all()
tables = {t: br.route_table(br.collect(cache, t)) for t in build.TARGETS}
for host in sys.argv[1:]:
    print(host, {t: br.route(tables[t], host) for t in tables})
EOF
```

同时查清它的用途与归属（优先官方文档）。

### 3. 逐项判断

| 报告中的情况 | 处理 |
|---|---|
| 关注集合「新增」，无 ⚠️ | 已自动进入对应集合，无需操作 |
| 「新增」带 ⚠️，被 `adblock-domain` 截走 | 确认是遥测/统计 → 预期，无需操作；确认是功能端点 → 放进排在广告前的 `ai-function-domain.txt`（AI）或 `direct-exception-domain.txt`（直连） |
| 「新增」带 ⚠️，被其他服务集合截走 | 判断归属；需要改去向时放进更靠前的本地文件（顺序见 `src/spec.yaml` 的 `sets`） |
| 「删除」带 ⚠️ | 主机仍在使用 → 加进对应 `rules/*.txt`（下载主机进 `game-download-domain.txt`）；已废弃 → 无需操作 |
| 本地固定清单「待固定」 | 把列出的条目加进对应文件（`geosite:anthropic` 的 Claude 家族域名 → `rules/ai-domain.txt` 并更新该段同步日期；明确的可选遥测 → `rules/adblock-domain.txt`，spec `pin` 允许写多个集合） |
| 旧 ACL4SSR 未审阅差异 | 采纳 → 加进 `rules/`；不采纳 → 连同理由记入 `src/legacy-review.yaml` |
| 构建失败：上游下载失败 | 多为临时网络问题，Actions 页面重跑；持续失败再考虑换源 |
| 构建失败：条目数骤减 | 打开对应上游确认（同一份数据是否仍覆盖常用地址、被删的网段是否还有 BGP 宣告）。确属异常 → 等上游恢复；确属正常删减或换源 → Actions 手动运行「构建并发布规则集」并勾选 `skip_shrink_check` |
| 构建失败：本地条目被前面的集合截走 | 按日志提示：必需端点挪进 `ai-function-domain.txt` / `direct-exception-domain.txt`，不再需要的删掉 |
| 构建失败：关键域名分流错误（`checks.rules`） | 看日志中的“实际”命中集合，按上面同样的原则调整 |

判断依据优先级：官方文档 / 官方清单 > v2fly、MetaCubeX 社区数据 > 第三方参考页。

**先问再改**：去向不明确，或查不到官方依据、又会改变现有放行/拦截行为的条目，AI 代理先列出来询问维护者，不要自行决定；
确认后照做，并在提交说明与 issue 回复中单独列出，便于日后回退。

### 4. 修改

- 条目放哪：见[本地规则文件表](rules.md)。原则：精确主机优先，不泛化整个 CDN / 供应商后缀；
  `example.com` 精确，`+.example.com` 含子域名；每组条目写注释说明用途与依据链接/日期。
- 重要端点补两类测试：
  - 离线测试：`tools/checks/routing_cases.py` 中的夹具与连接用例。
  - 发布前实测：`tools/checks/rules.py` 中的 `CASES`。
- [QUIC](routing.md#quic) 和 [DNS](routing.md#dns) 的专项用例分别在 `tools/checks/quic.py`、`tools/checks/dns.py`。
- 改了 `src/spec.yaml` 要运行 `python3 tools/build.py` 重新生成配置；七份生成文件不要手改。
- 在[配置更新记录](config-updates.md)顶部加一节「日期 + 标题」，写清处理的条目与理由。涉及 Claude 时同步更新 [Claude 分流](claude-routing.md)。
- 跨年时将往年条目按日期倒序移入 `docs/updates/<年份>.md`，保留索引并调整相对链接。

### 5. 推送前校验

```bash
python3 tools/verify.py        # 与 CI 完全相同；必须全部通过
```

依次运行：源文件与生成结果核对 → JavaScript 覆写测试 → `mihomo -t` 渲染校验 → 分流、QUIC、广告、DNS 泄露回归 →
试构建规则集（含上游冲突及骤减检查）→ 真实规则集关键域名。内核按 `--mihomo`、环境变量 `MIHOMO`、`PATH` 的顺序查找。
未找到时，完整校验会下载到 `.cache/`；离线校验只查本地缓存，没有可执行内核就停止。

只排查某一项时，在仓库根目录执行以下命令。单项通过不能代替完整校验。

```bash
python3 tools/build.py --check                    # 检查 spec 和七份生成文件
python3 tools/verify.py --offline                  # 只跑前四项
node --test tools/checks/overrides.test.js         # 仅检查本地覆写，无需 npm 安装依赖
python3 tools/build_rules.py --conflicts           # 查看集合之间的覆盖关系
python3 tools/build_rules.py --out dist --mihomo /path/to/mihomo

cd tools
python3 -m checks.render /path/to/mihomo           # 渲染、节点过滤和空订阅
python3 -m checks.routing /path/to/mihomo          # 本地分流和 DNS 回归
python3 -m checks.upstream                         # 单独核对当日上游
python3 -m checks.rules --dist ../dist --mihomo /path/to/mihomo
```

### 6. 提交推送

```bash
git add -A
git commit -m "<一句话中文概括：处理了什么 + 关键改动>"
git push
```

推送 `rules/`、`src/spec.yaml`、规则相关工具时会立刻触发 `rules.yml` 重新发布；内容未变则不发布。

### 7. 推送后确认

```bash
python3 tools/after_push.py    # 等本次提交的 Actions 结束，确认 rules 分支已发布
```

客户端经 jsDelivr 下载，最多约 12 小时后才拿到新版，详见[生效延迟](rules.md#生效延迟)。

### 8. 回复并关闭 issue

按下面的模板回复（`gh issue comment <编号> --body ...`），然后 `gh issue close <编号>`：

```text
已处理（提交 <短哈希>）：
- <条目/情况>：<处理方式与理由>
- 无需操作：<条目>（<原因>）
校验：tools/verify.py 全部通过；规则集已发布（rules 分支 <时间>），客户端最多约 12 小时后生效。
```

「规则集构建失败」issue 在下一次构建成功时由 Action 自动关闭。

没有需要处理的条目时，仍完成第 2 步的预览核对，回复“无需操作”的结论并关闭 issue，不产生提交。

### 9. 汇报（AI 代理）

最后向维护者简要汇报：

- 处理了哪些条目：放在哪个文件、改前 → 改后的去向（第 2 步的核对结果）；
- 哪些无需操作及原因；
- 提交哈希、规则集发布时间，并提醒客户端最多约 12 小时后生效。
