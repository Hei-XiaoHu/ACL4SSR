# Xboard 订阅模板（免 subconverter）

与本仓库 `Clash/config/ACL4SSR_Online_Full_AdblockPlus*.ini` 同一套规则，均由 `tools/build.py` 从 `src/spec.yaml` 生成，**请勿手改**。

| 文件 | 后台模板槽位（按 UA 分发） | 说明 |
|---|---|---|
| [custom.clashmeta.yaml](custom.clashmeta.yaml) | `clashmeta`（UA 含 meta / verge / flclash / nekobox / clashmetaforandroid）与 `clash`（其余含 clash 的 UA） | mihomo 规则集、广告过滤、嗅探和 DNS 分流 |
| [custom.stash.yaml](custom.stash.yaml) | `stash` | 共用 mihomo 规则集，用 `follow-rule` 指定 DNS 出口。需 Stash iOS 3.6+ / macOS 4.3+ |

- `clash` 槽位也放 mihomo 模板：Clash Premium 已停更且不支持 mrs，现在 UA 落到 `clash` 的基本是 mihomo 内核但 UA 不含上述关键字的客户端（Clash Nyanpasu、Clash Mi 等）。
  注意 Xboard 的 Clash 渲染器只下发 ss/vmess/trojan/socks/http 节点，VLESS/Hysteria2/TUIC/AnyTLS 会被过滤——这是 Xboard 的限制，不是模板的问题；能改 UA 的客户端建议把 UA 改成含 `meta` 的值。
- `singbox` / `surge` / `surfboard` 槽位留空，Xboard 会下发自带默认模板（只有国内直连 + 节点选择）。本仓库暂不维护这三种格式：需要 rules 分支另发 .srs 与 Surge 文本列表，且 DNS/QUIC 语义与 mihomo 不同。

## 部署方式

新版 Xboard 的订阅模板存在数据库（后台 → 系统配置 → 订阅模板），`resources/rules/custom.*.yaml` 文件已不再读取。
OVH 上 `/docker/service/xboard/scripts/sync-subscribe-template.sh` 每小时（cron `15 * * * *`）从本仓库 master 拉取 `xboard/custom.clashmeta.yaml` → `clash` + `clashmeta`、`xboard/custom.stash.yaml` → `stash`，
校验 YAML 后经 `php artisan tinker` 写入数据库并清 Redis 缓存；内容无变化不写入。日志在 `/docker/log/xboard-template-sync.log`。
推送 master 后最多 1 小时生效，想立即生效可手动执行该脚本。

## 模板机制备忘

- `proxies: []` 由 Xboard 注入节点
- 订阅没有节点时，Xboard 可能保留筛选正则，需在服务端处理。模板更新后刷新订阅，旧连接可重启内核清理。
- 策略组里 `/正则/i` 是节点筛选器（PCRE，Xboard 侧执行）；不含正则的组 Xboard 会自动追加全部节点，所以不该含节点的组（AdBlock）写了一个永不匹配的 `/^$/`
- 节点筛选正则统一排除名称含 剩余/到期/过期/官网/套餐/流量/重置/倍率 的节点
- 自动选择仅含通过筛选的节点，不再用 REJECT 保活。发布前应确认至少有一个有效节点，否则 Xboard 可能删除空组，导致引用失效。
- Xboard 会自动把订阅域名加为 DIRECT 首条规则
