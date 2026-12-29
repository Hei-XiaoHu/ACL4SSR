# 客户端覆写

原海外 DNS 覆写已改为 [mihomo 海外版远程配置](../../README.md#配置选择)。切换后请停用旧覆写。

## 指定节点

将 [pinned-node.js](pinned-node.js) 复制为本地 JavaScript 覆写，在 `RULES` 中填写规则。每条规则使用订阅中的完整节点名，不需要单独创建策略组。

```js
const RULES = [
  'DOMAIN,example.org,节点 A',
  'DOMAIN-SUFFIX,example.net,节点 B',
  'IP-CIDR,192.0.2.1/32,节点 A',
  'IP-CIDR6,2001:db8::1/128,节点 B',
];
```

按填写顺序优先匹配。IP 规则自动补充 `no-resolve`，不主动解析域名。节点不存在时跳过对应规则，保留原分流。请勿公开带有私人节点信息的脚本。

ProxiFyre 双端口已移至[游戏专版](../../README.md#游戏专版)，无需再加载旧端口脚本。
