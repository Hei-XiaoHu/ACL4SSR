# 配置更新记录

## 2026-12-25 整理本地覆写、配置生成与校验

- `pinned-node.js` 只负责域名和 IP 分流，原有端口映射改用 [tunnels.js](../Clash/override/tunnels.js)。已有本地副本不会自动拆分，迁移方法见[覆写说明](../Clash/override/README.md)。
- 简化生成文件的注释和 DNS 排版，保留原有下载路径、分流规则和解析策略。修改模板仍从 [spec.yaml](../src/spec.yaml) 和生成器入手。
- `tools/verify.py` 新增本地覆写测试，需要 Node.js 18+。离线模式不再检查远端内核版本；完整校验共用一份上游数据核对冲突与构建规则。

## 年度归档

- [2026 年（截至 12 月 23 日）](updates/2026.md)：初始审计修复、规则集重构、Stash 适配、DNS 与分流调整。

[初始审计](mihomo-stash-audit.md) · [Claude 分流依据](claude-routing.md) · [维护流程](maintenance.md)
