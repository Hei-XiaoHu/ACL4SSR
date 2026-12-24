# 客户端覆写

国外模式是远程 YAML，适合直接导入。其余四个 JavaScript 文件是本地模板，按需复制，不必全部启用。

## 国外模式

适用于海外电脑上的 Clash Party。用 Cloudflare 和 Google 的 DoH / DoT 替换国内 DNS，内网仍用系统 DNS。策略组和分流规则不变。

1. 在设置中关闭「控制 DNS 设置」，避免客户端覆盖配置。建议同时关闭「控制域名嗅探」。
2. 打开「覆写 → 导入远程链接」，粘贴以下地址：

   ```text
   https://testingcf.jsdelivr.net/gh/Hei-XiaoHu/ACL4SSR@master/Clash/override/overseas.yaml
   ```

3. 在订阅的「编辑信息」里勾选该覆写。主 DNS 默认仍经 🛰️ DNS 发出，需要直连时将该组切到 DIRECT。

## 本地脚本

在 Clash Party 的「覆写」中新建 [JavaScript 覆写](https://clashparty.org/docs/guide/override/javascript)，复制脚本，修改 `main` 开头的常量，再为订阅启用。**填入节点、地址或密码后只保存在本机。**

| 模板 | 填什么 | 注意事项 |
|---|---|---|
| [local-node.js](local-node.js) | `NODES` 填自有节点；`ANCHOR` 决定插入位置 | 只加入含订阅节点的手选组。改名后把旧名称填入 `OLD_NAMES` |
| [pinned-node.js](pinned-node.js) | `NODE` 填默认节点或策略组；规则可单独指定 `DIRECT` 等去向 | 找不到 `NODE` 时，`FALLBACK = null` 保留订阅原有分流，`'DIRECT'` 则改为直连 |
| [tunnels.js](tunnels.js) | `NODE` 填出口；`TUNNELS` 填协议、本机监听地址和远端地址 | 找不到节点不加隧道。已有监听地址优先 |
| [game-ports.js](game-ports.js) | 每个游戏填不同的监听名、端口和节点匹配条件；在 ProxiFyre 中使用相同端口 | 先找节点再找策略组，找不到默认直连。会替换同名或同端口的监听 |

**找不到节点时会怎样？** 例如 `NODE = '节点 A'`、`FALLBACK = null`，但订阅没有节点 A：

- `DOMAIN,example.com` 和 `DOMAIN,example.com,节点 A` 都不添加。最终是否直连，取决于订阅原有规则。
- `DOMAIN,other.example,DIRECT` 仍然添加，因为它不需要节点 A。

**域名和 IP 放哪？** 已知域名或直接访问 IP 时用 `RULES`，它排在最前，IP 规则自动加 `no-resolve`。要让域名也按解析出的 IP 匹配，用 `LATE_IP_RULES`。这组规则放在 `cn-ip` 前，只有前面没命中的连接才会走到这里。如无 `cn-ip`，则放在 `MATCH` 前；两者都没有时追加到末尾。

## 同时使用多个脚本

从旧版 `pinned-node.js` 迁移时，将 `RULES`、`LATE_IP_RULES` 和 `FALLBACK` 留在规则脚本，把 `TUNNELS` 复制到 `tunnels.js`。两个脚本分别填写 `NODE`，只需要其中一项时只启用对应脚本。停用旧版，避免重复添加。

- **Clash Party** 支持多个覆写。如果要引用 `local-node.js` 新增的节点，先执行它。
- **FlClash** 每个订阅只能用一个脚本。例如同时使用指定节点和隧道，把两个模板粘贴到同一个文件，分别将 `main` 改名为 `pinnedNode`、`tunnels`，最后加上：

  ```js
  function main(config) {
    return tunnels(pinnedNode(config));
  }
  ```

- **Stash** 不使用这些 JavaScript 模板。数组覆写只能前插或整段替换，不能直接插到 `cn-ip` 前。指定直连时优先用域名规则，前插的 IP 规则加 `no-resolve`。
