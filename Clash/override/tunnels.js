// 本地覆写：把本机端口的流量经 NODE 转发到远端服务。
function main(config) {
  const NODE = '节点名或策略组名';
  // address 是本机监听地址，target 是远端地址。兼用两种协议时写 ['tcp', 'udp']。
  const TUNNELS = [
    // { network: ['tcp'], address: '127.0.0.1:51040', target: '203.0.113.5:51040' },
  ];

  if (!TUNNELS.length) return config;
  const hasNode =
    (config.proxies || []).some((p) => p.name === NODE) ||
    (config['proxy-groups'] || []).some((g) => g.name === NODE);
  if (!hasNode) {
    console.log(`未找到「${NODE}」，跳过隧道`);
    return config;
  }

  // 同一监听地址只保留第一条，已有隧道优先。
  const tunnels = config.tunnels || [];
  const used = new Set(tunnels.map((t) => t.address));
  for (const tunnel of TUNNELS) {
    if (used.has(tunnel.address)) continue;
    tunnels.push({ ...tunnel, proxy: NODE });
    used.add(tunnel.address);
  }
  config.tunnels = tunnels;
  return config;
}
