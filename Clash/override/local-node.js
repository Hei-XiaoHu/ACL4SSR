// 本地覆写：追加自有节点。填入凭据后只保存在本机，不要提交或分享。
function main(config) {
  const NODES = [
    // 按 mihomo 节点格式填写，以下为 Shadowsocks 示例。
    { name: '🏠 自有节点', type: 'ss', server: 'example.com', port: 443, cipher: 'aes-128-gcm', password: '', udp: true },
  ];
  const OLD_NAMES = []; // 节点改名后，在这里填要移除的旧名称
  const ANCHOR = /自有节点/; // 插到最后一个匹配项之后；填 null 或无匹配时追加到末尾

  function insertAfterAnchor(list, item) {
    for (let i = list.length - 1; ANCHOR && i >= 0; i--) {
      const name = typeof list[i] === 'string' ? list[i] : list[i].name;
      if (ANCHOR.test(name)) {
        list.splice(i + 1, 0, item);
        return;
      }
    }
    list.push(item);
  }

  const names = NODES.map((node) => node.name);
  const remove = new Set([...names, ...OLD_NAMES]);
  config.proxies = (config.proxies || []).filter((p) => !remove.has(p.name));
  const subscribed = new Set(config.proxies.map((p) => p.name));
  for (const node of NODES) insertAfterAnchor(config.proxies, node);

  // 所有组都清理旧名称，只有含订阅节点的手选组才加入自有节点。
  for (const group of config['proxy-groups'] || []) {
    if (!Array.isArray(group.proxies)) continue;
    group.proxies = group.proxies.filter((name) => !remove.has(name));
    if (group.type !== 'select' || !group.proxies.some((name) => subscribed.has(name))) continue;
    for (const name of names) insertAfterAnchor(group.proxies, name);
  }
  return config;
}
