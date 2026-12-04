# 像素生存 · Pixel Survivors

一个用 Python + Pygame 写的 2D 像素风肉鸽（类《吸血鬼幸存者》）。
自动攻击、越打越多、边打边升级。

> **这是 v2。** 最初是 2025 年上半年用 Cursor + Claude 3.5 Sonnet 做的练手项目（v1），
> 2026 年换了 DeepSeek 的 `deepseek-v4.1-flash-1017` 重做了一遍：修掉近战判定失效等遗留 bug、
> 统一美术风格、加了元素反应和打击感、把所有素材换成可免费商用的。
>
> 👉 **[v1 → v2 前后对照](docs/v1-vs-v2.md)**
> 　  v1 源码：`git switch v1.0-cursor`（[GitHub 上查看](https://github.com/FdyCN/pygame_Roguelike/tree/v1.0-cursor)）

![实机画面](docs/images/v2-gameplay.png)

## 运行

需要 **Python 3.10+**（开发环境是 3.13）。依赖只有三个：`pygame-ce` / `pytmx` / `pyscroll`。

```bash
pip install -r requirements.txt
python src/main.py
```

就这样，不需要别的步骤。不依赖当前工作目录（脚本会自己处理 import 路径）。
如果系统里 `python` 不存在或指向 Python 2，把上面的 `python` 换成 `python3`。

<details>
<summary>建议用虚拟环境（可选，避免污染全局 Python）</summary>

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python src/main.py
```

`.venv` 是上面第一条命令**新建**出来的，不在仓库里（已在 `.gitignore` 中忽略）。
如果你看到「项目里没有 .venv 这个文件」——是的，它本来就没有，跑一下就有了。
</details>

## 操作

| 键 | 作用 |
|---|---|
| `WASD` | 移动 |
| `ESC` | 暂停 / 返回 |
| `↑↓` `W/S` + `Enter` | 菜单选择 |
| `F2` | 显示碰撞轮廓（调试） |
| `F11` | 全屏 |

武器是自动攻击的，你只需要走位、躲弹、捡经验。

## 玩法

- 4 个英雄，起始武器和成长曲线不同
- 9 种敌人（近战 / 远程 / 精英），按阶段解锁、22 秒一个波峰，5 分钟首精英、10 分钟首 BOSS
- 3 张地图（苔庭 / 霜原 / 烬土），同一套地形不同色调
- 10 把武器，覆盖 5 种行为原型（单发 / 扇形 / 光环 / 环绕 / 贯穿）；**6 个武器槽 + 6 个被动槽**
- 11 种被动 × 5 级，武器也是 5 级：全点满要 60 个节点，一局只够点一半 —— 必须取舍
- 升级时三选一，可以花金币重掷
- 元素系统：火/冰/毒/雷，敌人有元素变体与抗性，双元素触发 6 种反应
- 打击感：伤害数字 / 命中闪白 / 屏震 / 命中停顿（hitstop）+ 暴击
- 3 张存档位 + 跨局档案（金币 / 永久强化 / 12 个成就）

## 项目结构

```
src/
  main.py                    入口：60fps 主循环 + dt 钳制
  modules/
    game.py                  总控（状态机 / 碰撞 / 渲染）
    player.py                玩家门面（6 个组件组合）
    components/              动画 / 移动 / 生命 / 武器 / 被动 / 成长
    enemies/                 敌人基类 + 数值配置 + 刷怪导演（阶段/波次/精英）
    weapons/                 武器（5 种原型 + 数据表，加武器只改配置）
    elements.py              元素与元素反应表
    items/                   掉落物
    menus/                   主菜单 / 选人 / 存档
    menu.py                  暂停 / 升级 / 游戏结束
    ui.py                    HUD
    effects/                 打击感（伤害数字 / 闪白 / 屏震 / hitstop）
    map_manager.py           TMX 地图加载与渲染
    resource_manager.py      图片 / 动画 / 音频（按路径缓存）
    hero_config.py           英雄配置
    maps_config.py           地图列表
    save_system.py           存档
    upgrade_system.py        升级池
    utils.py                 字体 / 色板 / 遮罩碰撞

assets/
  packs/pixel_adventure/     PixelFrog 原包（CC0）
  packs/skins/               敌人元素皮肤（由上面的原包生成）
  fonts/                     Fusion Pixel（OFL，含中文）
  maps/                      地图、图集、缩略图
  images/ui/icons/           脚本生成的图标
  images/projectiles/        脚本生成的投射物
  images/effects/            脚本生成的特效
  sounds/                    脚本合成的音效
  LICENSES.md                素材来源与授权（加素材前先看这个）

tools/
  fetch_assets.py            拉取 CC0 素材
  build_world.py             调色 + 生成图集 / 地图 / 缩略图
  build_icons.py             生成图标 + 爆炸特效 + 投射物
  build_skins.py             生成敌人元素皮肤（9×4）
  build_audio.py             合成音效
  check_assets.py            素材自检
  screenshot.py              无头跑一局并截图（冒烟测试）

tests/                       75 个用例
```

## 开发

```bash
pip install -r requirements-dev.txt   # 在 requirements.txt 基础上多 pytest / pillow

# 测试
python -m pytest tests -q

# 素材自检（配置里引用的文件是否都在）
python tools/check_assets.py

# 不开窗口跑一局并截图（顺便验证没有崩）
python tools/screenshot.py 60 /tmp/shots
```

### 加内容要改哪里

| 想加 | 改 | 要动几个文件 |
|---|---|---|
| 一把武器 | `weapons/weapons_data.py` 加一段配置（5 级）+ `tools/build_icons.py` 加个图标（**不用写类**） | 1~2 |
| 一种敌人 | `enemies/enemy_config.py` 加一条（**不用写类**，行为全由配置驱动） | 1 |
| 一种元素 / 反应 | `modules/elements.py` 的 `ELEMENTS` / `REACTIONS` 加条目 | 1 |
| 一个英雄 | `hero_config.py` 加一条 | 1 |
| 一个被动 | `upgrade_system.py` 的 `passive_upgrades` 加一条 | 1 |
| 一张地图 | `tools/build_world.py` 加一套色板，或在 Tiled 里画完放进 `assets/maps/`，再在 `maps_config.py` 登记 | 1~2 |

## 关于这次重构

v1 是 2025 年上半年用 Cursor + Claude 3.5 Sonnet 一点点磨出来的。
那会儿的用法基本是：让它补一个函数、解释一段报错，来来回回几十轮；
每一处改动对不对，还得人自己盯着看。

v2 是 2026 年用 `deepseek-v4.1-flash-1017` 做的。
这次的流程变成了：让它读完整个仓库、自己跑无头测试和截图、定位问题、改完再验一遍，
最后把「改了什么 / 为什么这么改 / 怎么验证的」一起交出来。人做的事情从「写代码」变成了「提需求 + 验收」。

一年半时间，从「补全一行」到「重构一个项目」，这个跨度说实话超出了我当初的预期。
不过有些东西没变：哪些该做、哪些不值得做、美术好不好看，这些还是得人来拍板 ——
模型能把活干完，但「要不要干」这件事还是人的。

## 致谢

素材全部可免费商用，来源见 [`assets/LICENSES.md`](assets/LICENSES.md)：

- 角色 / 敌人 / 掉落 / 背景：[PixelFrog · Pixel Adventure 1](https://pixelfrog-assets.itch.io/pixel-adventure-1)（CC0）
- 地图底图：[CraftPix · Free Fields Tileset](https://craftpix.net/freebies/free-fields-tileset-pixel-art-for-tower-defense/)（Freebie，经重新调色）
- 字体：[Fusion Pixel Font](https://github.com/TakWolf/fusion-pixel-font)（SIL OFL 1.1）
- 图标 / 特效 / 音效：本项目脚本生成

## 文档

- [更新日志](CHANGELOG.md) —— 每个版本改了什么
- [游戏设计文档（GDD）](docs/GDD.md) —— 系统、数值、时间轴，设计的唯一真相
- [Roadmap](docs/ROADMAP.md) —— 已完成 / 下一步 / 发布前还要做什么
- [架构说明](docs/architecture.md) —— 模块划分、加内容改哪里
- [v1 → v2 对照](docs/v1-vs-v2.md) —— 这次重构到底改了什么

## 还没做

见 [Roadmap](docs/ROADMAP.md)。简单说：元进度（金币解锁 / 成就）、大 boss 差异化、设置菜单、打包发布。

## License

代码 MIT（见 `LICENSE`）。素材各自授权见 `assets/LICENSES.md`。
