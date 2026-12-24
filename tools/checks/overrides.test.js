const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { join } = require('node:path');
const test = require('node:test');

// 直接测试客户端模板。用参数替换同名常量，不向脚本添加测试专用入口。
function load(name, settings = {}) {
  const path = join(__dirname, '../../Clash/override', `${name}.js`);
  let source = readFileSync(path, 'utf8');
  for (const key of Object.keys(settings)) {
    const declaration = new RegExp(`^  const ${key} = [^;]*;`, 'm');
    assert.match(source, declaration);
    source = source.replace(declaration, '');
  }
  return new Function(...Object.keys(settings), `${source}\nreturn main;`)(...Object.values(settings));
}

function twice(run, config, expected) {
  assert.deepEqual(run(config), expected);
  assert.deepEqual(run(config), expected);
}

const pinned = {
  NODE: 'A',
  RULES: ['DOMAIN,one.test', 'IP-CIDR,192.0.2.1/32,A', 'DOMAIN,two.test,DIRECT'],
  LATE_IP_RULES: ['IP-CIDR,192.0.2.2/32'],
};

test('找不到节点：null 保留原分流，DIRECT 强制直连，指定其他去向的规则不变', () => {
  const original = ['DOMAIN,one.test,B', 'MATCH,B'];
  twice(load('pinned-node', pinned), { rules: original }, {
    rules: ['DOMAIN,two.test,DIRECT', ...original],
  });
  twice(load('pinned-node', { ...pinned, FALLBACK: 'DIRECT' }), { rules: original }, {
    rules: ['DOMAIN,one.test,DIRECT', 'IP-CIDR,192.0.2.1/32,DIRECT,no-resolve',
      'DOMAIN,two.test,DIRECT', original[0], 'IP-CIDR,192.0.2.2/32,DIRECT', original[1]],
  });
});

test('策略组也可作出口；延后规则依次选择 cn-ip 前、MATCH 前或末尾', () => {
  const run = load('pinned-node', pinned);
  const groups = [{ name: 'A' }];
  for (const tail of [['RULE-SET,cn-ip,DIRECT', 'MATCH,B'], ['MATCH,B'], []]) {
    twice(run, { 'proxy-groups': groups, rules: ['DOMAIN,old.test,B', ...tail] }, {
      'proxy-groups': groups,
      rules: ['DOMAIN,one.test,A', 'IP-CIDR,192.0.2.1/32,A,no-resolve', 'DOMAIN,two.test,DIRECT',
        'DOMAIN,old.test,B', 'IP-CIDR,192.0.2.2/32,A', ...tail],
    });
  }
});

test('隧道只在节点存在时添加，同一监听地址保留第一条', () => {
  const used = { address: '127.0.0.1:8000', proxy: 'B' };
  const item = { network: ['tcp'], address: '127.0.0.1:8001', target: '192.0.2.1:80' };
  const run = load('tunnels', { NODE: 'A', TUNNELS: [used, item, item] });
  assert.deepEqual(run({}), {});
  twice(run, { proxies: [{ name: 'A' }], tunnels: [used] }, {
    proxies: [{ name: 'A' }], tunnels: [used, { ...item, proxy: 'A' }],
  });
});

test('游戏监听替换同名或同端口项，节点先于组匹配，无匹配才回退', () => {
  const run = load('game-ports', { GAME_PORTS: [
    { name: 'a', port: 8101, match: /^A/ },
    { name: 'b', port: 8102, match: 'A组' },
    { name: 'c', port: 8103, match: '缺失' },
  ] });
  const base = { proxies: [{ name: 'A1' }], 'proxy-groups': [{ name: 'A组' }] };
  const keep = { name: 'other', port: 8104 };
  const socks = { type: 'socks', listen: '127.0.0.1', udp: true };
  twice(run, { ...base, listeners: [keep, { name: 'a' }, { port: 8102 }] }, {
    ...base, listeners: [keep, { ...socks, name: 'a', port: 8101, proxy: 'A1' },
      { ...socks, name: 'b', port: 8102, proxy: 'A组' }, { ...socks, name: 'c', port: 8103, proxy: 'DIRECT' }],
  });
});

test('先加自有节点再分流；清理旧名，只加入含订阅节点的手选组', () => {
  const local = load('local-node', { NODES: [{ name: 'A' }], OLD_NAMES: ['old'], ANCHOR: /^B/ });
  const pin = load('pinned-node', { NODE: 'A', RULES: ['DOMAIN,one.test'] });
  twice((config) => pin(local(config)), {
    proxies: ['B1', 'B2', 'C', 'old'].map((name) => ({ name })),
    'proxy-groups': [
      { type: 'select', proxies: ['B1', 'B2', 'C', 'old'] },
      { type: 'url-test', proxies: ['B1', 'old'] },
      { type: 'select', proxies: ['DIRECT'] },
    ],
  }, {
    proxies: ['B1', 'B2', 'A', 'C'].map((name) => ({ name })),
    'proxy-groups': [
      { type: 'select', proxies: ['B1', 'B2', 'A', 'C'] },
      { type: 'url-test', proxies: ['B1'] },
      { type: 'select', proxies: ['DIRECT'] },
    ],
    rules: ['DOMAIN,one.test,A'],
  });
});
