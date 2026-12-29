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

test('域名和 IP 分别固定到节点，优先、幂等且不触发地址解析', () => {
  const proxies = [{ name: 'A' }, { name: 'B' }];
  const run = load('pinned-node', { RULES: [
    'DOMAIN,one.test,A', 'DOMAIN-SUFFIX,two.test,B',
    'IP-CIDR,192.0.2.1/32,B', 'IP-CIDR6,2001:db8::/32,A,no-resolve',
    'DOMAIN,missing.test,不存在', 'MATCH,all,A',
  ] });
  twice(run, { proxies, rules: ['MATCH,DIRECT'] }, { proxies, rules: [
    'DOMAIN,one.test,A', 'DOMAIN-SUFFIX,two.test,B',
    'IP-CIDR,192.0.2.1/32,B,no-resolve', 'IP-CIDR6,2001:db8::/32,A,no-resolve',
    'MATCH,DIRECT',
  ] });
});

test('空模板或节点缺失时保留原配置', () => {
  assert.deepEqual(load('pinned-node')({}), {});
  assert.deepEqual(load('pinned-node', { RULES: ['DOMAIN,one.test,A'] })({}), {});
});
