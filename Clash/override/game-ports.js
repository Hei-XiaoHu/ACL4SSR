// 本地覆写：为每个游戏开一个 SOCKS5 端口。ProxiFyre 里填 127.0.0.1 和对应端口。
function main(config) {
  // name 和 port 各自唯一。match 可填正则或完整的节点名、策略组名。
  const GAME_PORTS = [
    { name: 'game-a', port: 7899, match: /节点关键词A/i },
    { name: 'game-b', port: 7898, match: /节点关键词B/i },
  ];
  const FALLBACK = 'DIRECT'; // 未匹配时直连，也可改为策略组名

  // 先找节点，再找策略组，取第一个匹配项。
  const targets = [...(config.proxies || []), ...(config['proxy-groups'] || [])];
  const listeners = (config.listeners || []).filter((listener) =>
    !GAME_PORTS.some((game) => game.name === listener.name || game.port === listener.port)
  );

  for (const { name, port, match } of GAME_PORTS) {
    const target = targets.find((t) => typeof match === 'string' ? t.name === match : match.test(t.name));
    const proxy = target ? target.name : FALLBACK;
    listeners.push({ name, type: 'socks', listen: '127.0.0.1', port, udp: true, proxy });
    console.log(`${name} 127.0.0.1:${port} -> ${proxy}${target ? '' : '（未匹配到节点）'}`);
  }

  config.listeners = listeners;
  return config;
}
