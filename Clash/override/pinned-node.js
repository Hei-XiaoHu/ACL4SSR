// 本地覆写：指定域名或 IP 走哪个节点。省略去向时走 NODE，不要写 MATCH。
function main(config) {
  const NODE = '节点名或策略组名';
  // 找不到 NODE 时，null 表示不添加原本要走它的规则，仍按订阅分流。
  // 想改为直连就填 'DIRECT'。已指定其他去向的规则不受影响。
  const FALLBACK = null;

  // 插到最前面。IP 规则自动补 no-resolve，不为匹配 IP 而解析域名。
  const RULES = [
    // 'DOMAIN,example.com',
    // 'IP-CIDR,203.0.113.5/32',
    // 'DOMAIN,b.example.com,DIRECT',
  ];

  // 插到 cn-ip 前。前面没命中的域名，也可以按解析出的 IP 匹配。
  const LATE_IP_RULES = [
    // 'IP-CIDR,198.51.100.7/32,DIRECT',
  ];

  if (!RULES.length && !LATE_IP_RULES.length) return config;
  const hasNode =
    (config.proxies || []).some((p) => p.name === NODE) ||
    (config['proxy-groups'] || []).some((g) => g.name === NODE);
  const defaultTarget = hasNode ? NODE : FALLBACK;
  if (!hasNode) {
    const action = FALLBACK ? `改走 ${FALLBACK}` : '需要该节点的流量仍按订阅分流';
    console.log(`未找到「${NODE}」：${action}`);
  }

  const ipRule = /^(IP-CIDR6?|IP-SUFFIX|IP-ASN|GEOIP)$/;
  function buildRules(list, noResolve) {
    const rules = [];
    for (const rule of list) {
      const [type, value, target = NODE, ...options] = rule.split(',');
      const policy = target === NODE ? defaultTarget : target;
      if (!policy) continue;
      if (noResolve && ipRule.test(type) && !options.includes('no-resolve')) options.push('no-resolve');
      rules.push([type, value, policy, ...options].join(','));
    }
    return rules;
  }

  const first = buildRules(RULES, true);
  const late = buildRules(LATE_IP_RULES, false);
  const added = new Set([...first, ...late]);
  const rules = (config.rules || []).filter((rule) => !added.has(rule));

  let at = rules.findIndex((rule) => rule.startsWith('RULE-SET,cn-ip,'));
  if (at < 0) at = rules.findIndex((rule) => rule.startsWith('MATCH,'));
  if (at < 0) at = rules.length;
  rules.splice(at, 0, ...late);
  config.rules = [...first, ...rules];
  return config;
}
