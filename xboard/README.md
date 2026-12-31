# Xboard 订阅模板

Xboard 可直接向模板注入节点，无需经过 subconverter。模板与[远程配置](../README.md#配置选择)共用同一套规则，由 [tools/build.py](../tools/build.py) 从 [src/spec.yaml](../src/spec.yaml) 生成，**请勿手改生成文件**。

## 部署方式

在新版 Xboard 的 **后台 → 系统配置 → 订阅模板** 中，将下列文件的完整内容填入对应槽位并保存。模板保存在数据库中，修改 `resources/rules/custom.*.yaml` 不会生效。

| 文件 | 后台模板槽位（按 UA 分发） | 说明 |
|---|---|---|
| [custom.clashmeta.yaml](custom.clashmeta.yaml) | `clashmeta`（UA 含 meta / verge / flclash / nekobox / clashmetaforandroid）与 `clash`（其余含 clash 的 UA） | mihomo 规则集、广告过滤、嗅探和 DNS 分流 |
| [custom.stash.yaml](custom.stash.yaml) | `stash` | 共用 mihomo 规则集，用 `follow-rule` 指定 DNS 出口。需 Stash iOS 3.6+ / macOS 4.3+ |

`clash` 和 `clashmeta` 都要填入同一份模板，以覆盖 Clash Nyanpasu、Clash Mi 等 UA 可能只命中 `clash` 的 mihomo 客户端。旧版 Clash Premium 不支持 MRS 规则集。`singbox`、`surge`、`surfboard` 留空，使用 Xboard 自带模板。

> [!IMPORTANT]
> **模板相同，返回的节点可能不同。** Xboard 的 `clash` 渲染器只下发 SS、VMess、Trojan、SOCKS 和 HTTP 节点。若缺少 VLESS、Hysteria2、TUIC 或 AnyTLS 节点，请检查订阅请求的 User-Agent（UA）。支持自定义 UA 的 mihomo 客户端可改用含 `meta` 的值，再刷新订阅。

## OVH 自动同步

本仓库的 OVH 实例已配置定时同步，其他部署不会自动启用。脚本每小时第 15 分钟从 `master` 拉取上表两份模板并校验 YAML。仅当内容变化时，才通过 `php artisan tinker` 更新对应槽位并清理 Redis 缓存。

- 立即同步：在服务器执行 `/docker/service/xboard/scripts/sync-subscribe-template.sh`。
- 核对结果：查看 `/docker/log/xboard-template-sync.log`，确认同步成功后在客户端刷新整份订阅。

## 发布前检查

请检查**实际下发的订阅**，而非空模板：

1. **节点**：`proxies: []` 应由 Xboard 填充。策略组中的 `/正则/i` 由服务端按 PCRE 执行。若订阅无节点且仍残留正则，请在服务端排查。
2. **自动选择**：至少保留一个有效节点。名称含「剩余、到期、过期、官网、套餐、流量、重置、倍率」任一关键词的节点会被排除。此组不使用 `REJECT` 占位，空组可能被 Xboard 删除，导致引用失效。
3. **AdBlock**：不应出现代理节点。Xboard 默认给没有筛选器的组追加全部节点，因此模板使用 `/^$/` 排除非空节点名。
4. **首条规则**：Xboard 会自动将订阅域名设为 `DIRECT`。如旧连接仍走原出口，可重启内核后重新测试。
