// 在本机填写完整规则，每行指定一个节点。IP 使用 CIDR，自动加 no-resolve。
function main(config) {
  const RULES = [
    // 'DOMAIN,完整域名,节点名称',
    // 'DOMAIN-SUFFIX,域名后缀,节点名称',
    // 'IP-CIDR,单个地址加掩码或网段,节点名称',
    // 'IP-CIDR6,IPv6网段,节点名称',
  ];

  const nodes = new Set((config.proxies || []).map(p => p.name));
  const first = new Set();
  for (const line of RULES) {
    const [type, value, node] = line.split(',').map(s => s.trim());
    if (!value || !nodes.has(node)) continue;
    if (type === 'DOMAIN' || type === 'DOMAIN-SUFFIX') first.add([type, value, node].join(','));
    if (type === 'IP-CIDR' || type === 'IP-CIDR6') first.add([type, value, node, 'no-resolve'].join(','));
  }
  if (first.size) config.rules = [...first, ...(config.rules || []).filter(r => !first.has(r))];
  return config;
}
