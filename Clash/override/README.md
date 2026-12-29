# 客户端覆写

## 国外模式

适用于海外网络中的 Clash Party。标准版使用国内 DNS 解析代理节点和部分直连服务；国外模式改用 Cloudflare 和 Google 的 DoH / DoT，保留内网系统解析及各业务组的 DNS 出口，不使用校园网专用 DNS。

1. 关闭客户端的「控制 DNS 设置」。
2. 在「覆写 → 导入远程链接」中添加 [overseas.yaml](https://testingcf.jsdelivr.net/gh/Hei-XiaoHu/ACL4SSR@master/Clash/override/overseas.yaml)。
3. 在订阅的「编辑信息」中启用覆写。此文件使用 Clash Party 的 `dns!` 替换语法，不是完整订阅。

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
