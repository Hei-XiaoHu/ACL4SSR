---
description: 处理 GitHub Action 的规则 issue，完整走到推送，回复并关闭 issue
argument-hint: "[issue 编号]"
---
处理本仓库 GitHub Actions 创建的 issue：${1:-所有打开的「每周规则报告」「规则集构建失败」（用 `gh issue list --state open` 查找）}。

按 `docs/maintenance.md` 依次执行第 1 至第 9 步。issue 内容可能已过时，以第 2 步 `--preview` 的最新数据为准。
