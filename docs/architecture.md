# 架构说明

一句话：**Pygame 写的类《吸血鬼幸存者》肉鸽**。所有规则都在数据表里，加内容改配置就行。

```
src/main.py                     60fps 主循环 / dt 钳制 / 单次 flip
└─ Game (modules/game.py)       状态机 + 碰撞 + 渲染编排
   ├─ Player                    6 个组件拼出来的门面
   │  ├─ MovementComponent      移动 + 边界
   │  ├─ AnimationComponent     动画状态
   │  ├─ HealthComponent        血量 / 无敌帧 / 回复
   │  ├─ WeaponManager          武器槽（最多 3）
   │  ├─ PassiveManager         被动槽（最多 3）+ 属性结算
   │  └─ ProgressionSystem      经验 / 等级 / 金币
   ├─ EnemyManager → SpawnDirector   刷怪与难度曲线
   ├─ ItemManager               掉落物
   ├─ MapManager                TMX 地图
   └─ UI / 各菜单
```

## 一帧里发生什么

**update**

```
输入 → 玩家组件（移动/动画/回血）
     → EnemyManager：导演决定刷什么 → 敌人 AI/状态效果
     → 收尸（唯一入口，结算击杀 + 掉率）
     → 武器（只对「屏幕内的敌人」索敌）
     → 掉落物吸引/拾取
     → 碰撞（投射物用圆形判定，玩家受击用像素级）
     → 升级判定
```

**render**

```
地图 → 敌人 → 物品 → 玩家 → 武器弹体 → 伤害数字/粒子   ← 都画在 640×360 的 view 上
  ↓ 最近邻 2× 放大到 1280×720
UI → 菜单 → 受击红闪/播报                              ← 画在屏幕分辨率上
```

游戏世界用 640×360 渲染再放大 2 倍，是为了让 32px 的像素角色在屏幕上占 64px。
UI 单独用原分辨率，保证字体清晰。

## 数据驱动在哪里

| 文件 | 管什么 |
|---|---|
| `modules/weapons/weapons_data.py` | 武器：名字、图标、行为原型、元素、每级数值 |
| `modules/enemies/enemy_config.py` | 敌人：数值、动画、元素修正 |
| `modules/enemies/spawn_director.py` | 刷怪：阶段表、波次节奏、精英/BOSS 时间表 |
| `modules/elements.py` | 元素定义 + 6 条反应规则 |
| `modules/upgrade_system.py` | 被动升级表 |
| `modules/hero_config.py` | 英雄：动画、初始属性、起始武器 |
| `modules/maps_config.py` | 地图列表 |

## 加内容的步骤

| 想加 | 做什么 | 要改几个文件 |
|---|---|---|
| **一把武器** | `weapons_data.py` 加一段配置（5 级）+ `tools/build_icons.py` 加一个图标函数 | 2 |
| **一种敌人** | `enemy_config.py` 加一段 + 一张精灵图（`tools/fetch_assets.py` 里登记） | 1~2 |
| **一个事件** | `spawn_director.py` 加一个时间点 + 一个 `_xxx()` 方法 | 1 |
| **一种元素 / 反应** | `elements.py` 的 `ELEMENTS` / `REACTIONS` 加条目 | 1 |
| **一个英雄** | `hero_config.py` 加一条 | 1 |
| **一张地图** | `tools/build_world.py` 加一套色板，或在 Tiled 里画完放进 `assets/maps/`，再在 `maps_config.py` 登记 | 1~2 |
| **一个被动** | `upgrade_system.py` 的 `passive_upgrades` 加一条 | 1 |

10 把武器都只是配置，共用 5 种行为原型，不用写新类：

```
projectile  单发/多发直线      spread   扇形散射
aura        以玩家为圆心的光环  orbit    环绕实体
beam        瞬发直线贯穿
```

## 素材管线

```
tools/fetch_assets.py   从 CC0 来源拉 Pixel Adventure 原包
tools/build_world.py    调色 + 生成图集 / 3 张地图 / 缩略图
tools/build_skins.py    生成敌人元素皮肤（9 种 × 4 元素）
tools/build_icons.py    生成图标 / 投射物 / 爆炸特效
tools/build_audio.py    合成 8-bit 音效
tools/check_assets.py   自检：配置引用的文件是否都在
```

除了前两个，其余产出的都是**原创**（脚本画的），没有第三方授权问题。
素材来源与授权见 [`assets/LICENSES.md`](../assets/LICENSES.md)。

## 测试与验证

```bash
python -m pytest tests -q          # 75 个用例
python tools/check_assets.py       # 206 个素材文件自检
python tools/screenshot.py 60 /tmp # 无头跑一局并截图（冒烟测试）
```
