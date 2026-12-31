---
description: 新增或调整一条分流规则，完整走到推送
argument-hint: "<域名> [期望去向或说明]"
---
在本仓库为 `$1` 新增或调整分流规则。${@:2}

按 `docs/maintenance.md` 依次执行第 1 至第 9 步：

- 第 2 步：按「单个域名」核对当前去向。
- 第 4 步：根据 `docs/rules.md` 的「本地规则文件」表和 `src/spec.yaml` 的集合顺序选定条目位置。
- 第 8 步：没有对应 issue 时跳过此步。
