# 每周规则报告（2026-12-28 08:28 北京时间）

**本周需要关注：** 旧 ACL4SSR 未审阅差异 25 条；geosite:category-ai-!cn +13 -9

## 关注的上游集合（相比上周）

- `geosite:category-game-platforms-download`：无变化（491 条）
- `geosite:category-ai-!cn`：新增 13、删除 9（现 253 条，预期去向 🤖 AI）
  - 新增：`+.ai.dev`, `+.ai.google.dev`, `+.kling.ai`, `aicode.googleapis.com`, `aida.googleapis.com`, `aisandbox-pa.googleapis.com`, `alkalimakersuiteapplets.pa.clients.google.com`, `alkalimakersuiteapplets.pa.clients6.google.com`, `geller-pa.googleapis.com`, `generativelanguage.googleapis.com`, `labstailwind.pa.googleapis.com`, `proactivebackend-pa.googleapis.com`, `robinfrontend-pa.googleapis.com`
  - 删除：`+.aicode.googleapis.com`, `+.aida.googleapis.com`, `+.aisandbox-pa.googleapis.com`, `+.geller-pa.googleapis.com`, `+.generativelanguage.googleapis.com`, `+.labstailwind.pa.googleapis.com`, `+.proactivebackend-pa.googleapis.com`, `+.robinfrontend-pa.googleapis.com`, `ai.google.dev`

新增条目已自动进入对应集合。⚠️ 表示实际去向与该集合不同：新增的被排在前面的集合截走（如遥测被 🛑 拦截属预期），删除的已不再命中原去向。
删除的主机若仍在使用，加进对应的 `rules/*.txt`（下载主机加进 `rules/direct.txt`）。

## 本地固定清单（spec `pin`）

- `geosite:anthropic` → `rules/ai.txt` / `rules/telemetry.txt`：已全部固定

## 旧 ACL4SSR 与当前规则的默认去向差异

未审阅差异 **25** 条（已审阅忽略 2803 条）。只比较 DOMAIN/DOMAIN-SUFFIX；“按IP”表示新版域名规则都未命中，取决于 IP 是否在国内。

| 旧列表 | 变化 | 条数 | 示例 |
|---|---|---|---|
| ProxyGFWlist | 代理→直连 | 22 | `+.airasia.com`, `+.busytrade.com`, `+.chuizi.net`, `+.cnabc.com`, `+.duanzhihu.com` |
| BanAD | 拦截→直连 | 1 | `+.tanx.com` |
| BanProgramAD | 拦截→直连 | 1 | `+.log.snssdk.com` |
| OneDrive | 直连→代理 | 1 | `+.spoprod-a.akamaihd.net` |

<details><summary>全部条目</summary>

| 条目 | 旧列表 / 旧组 | 新集合 / 新组 |
|---|---|---|
| `+.tanx.com` | BanAD / 🛑 广告 | cn / 🎯 直连 |
| `+.log.snssdk.com` | BanProgramAD / 🛑 广告 | cn / 🎯 直连 |
| `+.spoprod-a.akamaihd.net` | OneDrive / Ⓜ️ 微软 | foreign / 🚀 节点选择 |
| `+.airasia.com` | ProxyGFWlist / 🚀 节点选择 | cn / 🎯 直连 |
| `+.busytrade.com` | ProxyGFWlist / 🚀 节点选择 | cn / 🎯 直连 |
| `+.chuizi.net` | ProxyGFWlist / 🚀 节点选择 | cn / 🎯 直连 |
| `+.cnabc.com` | ProxyGFWlist / 🚀 节点选择 | cn / 🎯 直连 |
| `+.duanzhihu.com` | ProxyGFWlist / 🚀 节点选择 | cn / 🎯 直连 |
| `+.galaxymacau.com` | ProxyGFWlist / 🚀 节点选择 | cn / 🎯 直连 |
| `+.galstars.net` | ProxyGFWlist / 🚀 节点选择 | cn / 🎯 直连 |
| `+.iddddg.com` | ProxyGFWlist / 🚀 节点选择 | cn / 🎯 直连 |
| `+.istarshine.com` | ProxyGFWlist / 🚀 节点选择 | cn / 🎯 直连 |
| `+.jiepang.com` | ProxyGFWlist / 🚀 节点选择 | cn / 🎯 直连 |
| `+.lidecheng.com` | ProxyGFWlist / 🚀 节点选择 | cn / 🎯 直连 |
| `+.liuhanyu.com` | ProxyGFWlist / 🚀 节点选择 | cn / 🎯 直连 |
| `+.mysinablog.com` | ProxyGFWlist / 🚀 节点选择 | cn / 🎯 直连 |
| `+.naixi.net` | ProxyGFWlist / 🚀 节点选择 | cn / 🎯 直连 |
| `+.netbirds.com` | ProxyGFWlist / 🚀 节点选择 | cn / 🎯 直连 |
| `+.ozxw.com` | ProxyGFWlist / 🚀 节点选择 | cn / 🎯 直连 |
| `+.talk853.com` | ProxyGFWlist / 🚀 节点选择 | cn / 🎯 直连 |
| `+.thaicn.com` | ProxyGFWlist / 🚀 节点选择 | cn / 🎯 直连 |
| `+.wenweipo.com` | ProxyGFWlist / 🚀 节点选择 | cn / 🎯 直连 |
| `+.wujie.net` | ProxyGFWlist / 🚀 节点选择 | cn / 🎯 直连 |
| `+.yanghengjun.com` | ProxyGFWlist / 🚀 节点选择 | cn / 🎯 直连 |
| `+.icntv.xyz` | ProxyGFWlist / 🚀 节点选择 | cn / 🎯 直连 |

</details>

旧列表共 10170 条域名规则；另有 597 条关键词/IP/其他规则未比较。

---
处理方式：确需调整的条目加进 `rules/` 下对应文件；有意不同的条目连同理由记入 `src/legacy-review.yaml`，下周不再出现。完整流程见 `docs/maintenance.md`；处理完由仓库所有者回复结论并关闭，下次有新条目时会自动重新打开。
