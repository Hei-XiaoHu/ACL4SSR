# ACL4SSR（Hei-XiaoHu 自用版）· 代理须知

mihomo（Clash Party / CMFA）与 Stash 的分流配置和规则集。参见[仓库概览](README.md)、[策略组与分流](docs/routing.md)和[本地规则文件](docs/rules.md)。

## 处理 issue、新增或调整规则

一律按[维护流程](docs/maintenance.md)执行：

- **核对与判断（第 1–3 步）**：看 issue，用 `python3 tools/weekly_report.py --preview` 核对最新数据。单个域名则按第 2 步算出当前去向。按判断表逐项处理。
- **修改与校验（第 4–5 步）**：改 `rules/`、补测试、写[配置更新记录](docs/config-updates.md)，运行 `python3 tools/verify.py`，必须全部通过。
- **发布与汇报（第 6–9 步）**：提交推送后用 `python3 tools/after_push.py` 确认发布，用 `gh` 在 issue 中回复结论并关闭，按第 9 步汇报。

## 必须遵守

- 源头只有 `src/spec.yaml`（组、DNS、集合顺序）与 `rules/*.txt`（本地条目，文件名 = 集合名）。
  `Clash/config/*.ini`、`Clash/customBaseConfigs/*.yml`、`xboard/custom.*.yaml`、`Clash/override/overseas.yaml` 由
  `python3 tools/build.py` 生成，禁止手改。`Clash/override/*.js` 是手写的本地覆写模板，不含任何节点/域名/IP/凭据，改动时保持这一点。
- 推送前 `python3 tools/verify.py` 必须全部通过（与 CI 相同）。推送 master 会立即触发规则集重新发布到 rules 分支。
- 不要手动改 `rules` / `report` 分支，它们由 Actions 生成。
- 依据优先：官方文档 > v2fly / MetaCubeX 社区数据 > 第三方页面。不泛化整个 CDN 或供应商后缀，不用 DOMAIN-KEYWORD。
- 去向不明确，或会改变现有放行/拦截行为又缺少官方依据的判断，先问维护者再改；照做后在提交说明和 issue 回复里单独写明。
- 提交说明用一句中文概括处理内容；文档与注释用中文。

## 已定的设计（不要“顺手改掉”）

- 规则经 jsDelivr 分发，分支缓存最多约 12 小时延迟，已接受；不改为经节点从 GitHub 原地址下载。
- 不设地区策略组；🐟 漏网之鱼只接 MATCH 兜底。
- Claude：必需端点在 `ai-essential`（排在广告前）；家族域名在 `ai`（排在广告后，仍接受广告检查）；可选遥测在 `telemetry` 拦截。
  Statsig 只放行功能开关（`i=`）主机，拦截上报（`e=`）主机。详见 [Claude 分流](docs/claude-routing.md)。
- 游戏下载 CDN 一律直连，商店/登录/社区/Steam CM 走 🎮 游戏。
