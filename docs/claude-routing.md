# Claude 域名、共享服务与遥测分流

**只有功能初始化端点优先于广告检查走 AI。** Claude 主站、登录和 API 等域名仍接受广告检查。

## 匹配顺序

按下表从上到下匹配，首次命中即停止。

| 顺序 | 类型 | 去向与范围 |
|---|---|---|
| 1 | 共享验证 | `challenges.cloudflare.com`、`client-api.arkoselabs.com` 走默认代理。共享验证码无法按调用网站区分。 |
| 2 | [功能初始化](../rules/ai-function-domain.txt) | 精确匹配下列 Statsig 主机，走 AI。 |
| 3 | [广告和遥测](../rules/adblock-domain.txt) | 拦截两份上游列表和本地规则命中的请求，包括 Datadog、Sentry、Statsig 事件、Fathom 等。共享接收端被拦截也会影响其他应用。 |
| 4 | [AI 域名](../rules/ai-domain.txt) | 主站、登录、API、资源、MCP 和内容域名走 AI。Intercom 不再整域绑定 AI。 |
| 5 | [Anthropic IP](../rules/anthropic-ip.txt) | 仅用已有目标地址匹配，不触发解析。不将整个 Cloudflare、Azure 或其他共享网络指向 AI。 |

## 维护与排查

- **Statsig**：仅精确放行 `api.statsig.com`、`statsigapi.net`、`featureassets.org`、`assetsconfigcdn.org` 和旧版 `featuregates.org`。复核 `featureassets.org` 的 TXT 记录时，区分 `i=`（初始化）与 `e=`（上报），不能把 `statsigapi.net` 扩成整域。
- **登录验证**：经维护者确认，已撤掉 Sift 整域豁免。若验证异常，先核实具体请求。
- **上游变动**：由[每周报告](rules.md#每周报告)跟踪，用真实规则集检查重点主机。

规则测试不代表实机登录成功，也不保证服务端无法识别客户端。历史决策见[更新记录](config-updates.md)。

## 依据

- [Claude Code network configuration](https://code.claude.com/docs/en/network-config)
- [Claude Desktop network requirements](https://code.claude.com/docs/en/desktop)
- [Claude Code data usage](https://code.claude.com/docs/en/data-usage)
- [Claude in Chrome admin controls](https://support.claude.com/en/articles/13065128-claude-in-chrome-admin-controls)
- [v2fly anthropic](https://github.com/v2fly/domain-list-community/blob/master/data/anthropic)
- [ARIN IPv4](https://rdap.arin.net/registry/ip/160.79.104.0)、[IPv6](https://rdap.arin.net/registry/ip/2607:6bc0::)、[ASN](https://rdap.arin.net/registry/autnum/399358)
- [Cloudflare Turnstile CSP](https://developers.cloudflare.com/turnstile/reference/content-security-policy/)
- [NTPv4 / RFC5905](https://www.rfc-editor.org/rfc/rfc5905)
