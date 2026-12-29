# Claude 域名、共享服务与遥测分流

按首次命中顺序处理，AI 并不整体绕过广告检查。

1. 共享验证：challenges.cloudflare.com、client-api.arkoselabs.com 走默认代理。不能按调用网站区分共享验证码。
2. [功能初始化](../rules/ai-function-domain.txt)：仅精确放行 api.statsig.com、statsigapi.net、featureassets.org、assetsconfigcdn.org 和旧版 featuregates.org 到 AI。复核 featureassets.org TXT 的 i=（初始化）和 e=（上报），不能把 statsigapi.net 扩成整域。
3. [广告和遥测](../rules/adblock-domain.txt)：双源与本地 Datadog、Sentry、Statsig 事件、Fathom 等合并。共享接收端会影响其他应用。经维护者确认撤掉 Sift 整域豁免；若登录验证异常，先核实具体请求。
4. [AI 域名](../rules/ai-domain.txt)：主站、登录、API、资源、MCP 和内容域名接受广告检查后走 AI。Intercom 不再整域绑定 AI。上游变动由周报跟踪；重点主机通过真实规则集检查。
5. [Anthropic IP](../rules/anthropic-ip.txt)：只匹配已有目标地址，不触发解析。不将整个 Cloudflare、Azure 或其他共享网络指向 AI。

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
