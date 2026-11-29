# 素材来源与授权

> 目标：**全部素材可以免费商用**。凡是不能商用的，都已经移出 `assets/` 的正式目录，
> 放进了 `assets/_archive/noncommercial/`（保留是为了可回溯，**发版前请删掉整个 `_archive/`**）。

## 正式使用的素材

| 目录 | 来源 | 授权 | 说明 |
|---|---|---|---|
| `packs/pixel_adventure/` | [PixelFrog · Pixel Adventure 1](https://pixelfrog-assets.itch.io/pixel-adventure-1) | **CC0 1.0** | 4 个角色、9 种敌人、水果/箱子、地形、7 色背景、菜单按钮。原包是 20fps。 |
| `fonts/fusion-pixel-12px-proportional-zh_hans.ttf` | [Fusion Pixel Font / 缝合像素字体](https://github.com/TakWolf/fusion-pixel-font) | **SIL OFL 1.1** | 必须随包附 `OFL-fusion-pixel.txt`；不可单独售卖字体；字号取 12 的整数倍。 |
| `maps/tiles_*.png` / `arena_*.tmx` | 由 [CraftPix · Free Fields Tileset](https://craftpix.net/freebies/free-fields-tileset-pixel-art-for-tower-defense/) 重新调色生成 | CraftPix Freebie | 可商用/可改/随游戏分发，但**禁止再分发源文件**。所以 `FieldsTileset.png` 原图**不进仓库**（已在 `.gitignore`），仓库里只有重新调色后的图集。 |
| `images/ui/icons/*.png` | 本项目原创（`tools/build_icons.py` 生成） | 随项目 | 脚本画的，无第三方授权问题。 |
| `images/effects/fire_burst.png` / `ice_burst.png` | 本项目原创（`tools/build_icons.py` 生成） | 随项目 | 同上。 |
| `sounds/*.wav` | 本项目原创（`tools/build_audio.py` 合成） | 随项目 | 8-bit 风格合成音效。 |

## 已归档（不可商用 / 未使用）

整个 `assets/_archive/` 目录**已在 `.gitignore` 里，不会进仓库**。
放在本地只是为了可回溯，发版前可以整个删掉。

`assets/_archive/noncommercial/` 里的东西**不要发布**：

| 文件 | 原来源 | 授权问题 |
|---|---|---|
| `all_32x32.png`（2192 个 32×32 图标） | Raven Fantasy Icons（疑似） | 免费版**仅限个人/免费项目**；项目有任何收入即需 premium 授权 |
| `weapons/*.png`、`passives/*.png` | Raven Fantasy Icons | 同上 |
| `items/gems|money|potions.png` | Raven Fantasy Icons（疑似） | 同上 |
| `effects/explosion_64x64.png` | BDragon1727 · Pixel Effect RPG | 免费版**仅限非商用**；商用需 FULL 授权 |
| `player/*.png`、`enemy/*.png` | Pixel Adventure 1（CC0） | 授权没问题，只是已经被 `packs/` 下的完整版取代，属于重复 |

`assets/_archive/unused/`：旧地图 `simple_map.tmx` 与 `box1.png`，已被 `arena_*.tmx` 取代。

## 后续加素材时请遵守

1. 新包放 `assets/packs/<包名>/`，**保持原包目录结构**，不要按类型打散。
2. 在这个文件里补一节：名称 / 作者 / URL / 授权原文摘一句 / 下载日期。
3. 能 commercial 的才放进 `assets/`；不确定的先放 `_archive/`。
4. 加完跑一次 `python tools/check_assets.py` 和 `pytest tests/test_assets.py`。

## 关于地图底图的一个坦白

CraftPix 的 Freebie 授权（[原文](https://craftpix.net/file-licenses/) 第 2.2.1 条）说的是：

> 不能转售源文件或**稍微修改过的版本**；也不能以「让最终用户可直接取用素材文件」的方式再分发。

严格读的话，仓库里提交 `tiles_*.png`（从原图重新调色而来）也算「稍微修改过的版本」。
目前的处理是：

- **原图 `FieldsTileset.png` 完全不进仓库**（这是最明确的一条）
- `tiles_*.png` 先保留，因为游戏要能开箱即跑

如果你想做到 100% 干净，可以把地面换成 CC0 素材（比如 Pixel Adventure 自带的 16×16 地形），
`tools/build_world.py` 只依赖一张输入图，换掉之后其余流程不用动。
