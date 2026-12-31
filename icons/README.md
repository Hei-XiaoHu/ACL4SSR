# 策略组图标

各版本共用本目录的 SVG 原图。客户端使用的是带版本号的文件，图标更新后请**刷新整份订阅**。

| 客户端 | 格式 | 发布目录 |
|---|---|---|
| mihomo | SVG 矢量图 | [svg/](svg/) |
| Stash | 256 × 256 透明 PNG | [png/](png/) |

## 更新图标

1. 修改本目录下的 SVG 原图，不要直接编辑发布目录中的文件。
2. 在仓库根目录运行 `python3 tools/build.py`，再运行 `python3 tools/build.py --check` 检查生成结果。
3. 一并提交原图、新生成的图标、[版本清单](png/manifest.json) 和变更的订阅模板。SVG 与 PNG 各取自身内容的 SHA-256 前 12 个十六进制字符作为版本号。请保留历史文件，供旧订阅使用。

首次生成或修改原图时需要 `rsvg-convert`（Debian/Ubuntu：`librsvg2-bin`，macOS：`librsvg`）。原图未变且生成文件齐全时，常规构建和 `--check` 无需安装渲染器。

## 图标预览与来源

图标参考 [Bettbox 托管脚本](https://github.com/appshubcc/Bettbox/blob/HEAD/assets/scripts/managed.js) 的映射，素材取自 [appshubcc/Qure_Style_SVG](https://github.com/appshubcc/Qure_Style_SVG/tree/eefec05e12917b9c1c940ad6b89e69423c2390a3/icon/svg)。原作者 **Koolson / Qure**，整理与重绘来源见[上游第三方说明](https://github.com/appshubcc/Qure_Style_SVG/blob/eefec05e12917b9c1c940ad6b89e69423c2390a3/THIRD_PARTY_NOTICES.md)。本仓库用于个人学习交流，不用于商业盈利。品牌与商标归各自权利人所有。

| 本地文件 | 上游文件（相对 icon/svg） |
|---|---|
| <img src="proxy.svg" width="32" height="32" alt="proxy"> [`proxy.svg`](proxy.svg) | `common/Proxy.svg` |
| <img src="auto.svg" width="32" height="32" alt="auto"> [`auto.svg`](auto.svg) | `common/Auto.svg` |
| <img src="ai.svg" width="32" height="32" alt="ai"> [`ai.svg`](ai.svg) | `common/Anthropic.svg` |
| <img src="google.svg" width="32" height="32" alt="google"> [`google.svg`](google.svg) | `common/Google.svg` |
| <img src="microsoft.svg" width="32" height="32" alt="microsoft"> [`microsoft.svg`](microsoft.svg) | `common/Microsoft.svg` |
| <img src="apple.svg" width="32" height="32" alt="apple"> [`apple.svg`](apple.svg) | `common/Apple.svg` |
| <img src="youtube.svg" width="32" height="32" alt="youtube"> [`youtube.svg`](youtube.svg) | `common/YouTube.svg` |
| <img src="netflix.svg" width="32" height="32" alt="netflix"> [`netflix.svg`](netflix.svg) | `common/Netflix.svg` |
| <img src="bilibili.svg" width="32" height="32" alt="bilibili"> [`bilibili.svg`](bilibili.svg) | `common/Bilibili.svg` |
| <img src="tiktok.svg" width="32" height="32" alt="tiktok"> [`tiktok.svg`](tiktok.svg) | `common/TikTok.svg` |
| <img src="gaming.svg" width="32" height="32" alt="gaming"> [`gaming.svg`](gaming.svg) | `common/Game.svg` |
| <img src="download.svg" width="32" height="32" alt="download"> [`download.svg`](download.svg) | `common/Download.svg` |
| <img src="direct.svg" width="32" height="32" alt="direct"> [`direct.svg`](direct.svg) | `flag/China.svg` |
| <img src="adblock.svg" width="32" height="32" alt="adblock"> [`adblock.svg`](adblock.svg) | `common/AdBlock.svg` |
| <img src="game-cn.svg" width="32" height="32" alt="国内游戏"> [`game-cn.svg`](game-cn.svg) | 本地绘制 |
| <img src="game-global.svg" width="32" height="32" alt="国外游戏"> [`game-global.svg`](game-global.svg) | 本地绘制 |

相关许可与署名见 [Qure 与旗帜几何](licenses/geometry-and-qure.txt)、[Circle Flags](licenses/CircleFlags-MIT.txt)、[Lobe Icons](licenses/LobeIcons-MIT.txt)、[Simple Icons](licenses/SimpleIcons-CC0.md)。
