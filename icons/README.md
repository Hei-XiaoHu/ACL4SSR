# 策略组图标

SVG 原图保留在本目录。mihomo 加载 `svg/` 中的矢量图，Stash 加载 `png/` 中的 256×256 透明 PNG。两种文件分别以自身内容的 SHA-256 前 12 位标识版本。更新原图后运行 `python3 tools/build.py`，提交新图标、`png/manifest.json` 和生成的订阅模板。历史图标不自动删除。

首次生成或修改原图时需要 `rsvg-convert`（Debian/Ubuntu：`librsvg2-bin`，macOS：`librsvg`）。常规构建和 `--check` 直接核对已提交文件的哈希，无需安装渲染器。

标准版与游戏版共用此目录。图标参考 [Bettbox 托管脚本](https://github.com/appshubcc/Bettbox/blob/HEAD/assets/scripts/managed.js) 的映射，素材取自 [appshubcc/Qure_Style_SVG](https://github.com/appshubcc/Qure_Style_SVG/tree/eefec05e12917b9c1c940ad6b89e69423c2390a3/icon/svg)。原作者 **Koolson / Qure**，整理与重绘来源见[上游第三方说明](https://github.com/appshubcc/Qure_Style_SVG/blob/eefec05e12917b9c1c940ad6b89e69423c2390a3/THIRD_PARTY_NOTICES.md)。本仓库用于个人学习交流，不用于商业盈利。品牌与商标归各自权利人所有。

| 本地文件 | 上游文件（相对 icon/svg） |
|---|---|
| ![proxy](proxy.svg) `proxy.svg` | `common/Proxy.svg` |
| ![auto](auto.svg) `auto.svg` | `common/Auto.svg` |
| ![ai](ai.svg) `ai.svg` | `common/Anthropic.svg` |
| ![google](google.svg) `google.svg` | `common/Google.svg` |
| ![microsoft](microsoft.svg) `microsoft.svg` | `common/Microsoft.svg` |
| ![apple](apple.svg) `apple.svg` | `common/Apple.svg` |
| ![youtube](youtube.svg) `youtube.svg` | `common/YouTube.svg` |
| ![netflix](netflix.svg) `netflix.svg` | `common/Netflix.svg` |
| ![bilibili](bilibili.svg) `bilibili.svg` | `common/Bilibili.svg` |
| ![tiktok](tiktok.svg) `tiktok.svg` | `common/TikTok.svg` |
| ![gaming](gaming.svg) `gaming.svg` | `common/Game.svg` |
| ![download](download.svg) `download.svg` | `common/Download.svg` |
| ![direct](direct.svg) `direct.svg` | `flag/China.svg` |
| ![adblock](adblock.svg) `adblock.svg` | `common/AdBlock.svg` |
| ![国内游戏](game-cn.svg) `game-cn.svg` | 本地绘制 |
| ![国外游戏](game-global.svg) `game-global.svg` | 本地绘制 |

相关许可与署名见 [Qure 与旗帜几何](licenses/geometry-and-qure.txt)、[Circle Flags](licenses/CircleFlags-MIT.txt)、[Lobe Icons](licenses/LobeIcons-MIT.txt)、[Simple Icons](licenses/SimpleIcons-CC0.md)。
