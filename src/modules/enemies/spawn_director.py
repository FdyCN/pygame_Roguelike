"""出怪导演：梯度式的波次刷怪。

设计目标（对齐《吸血鬼幸存者》的节奏）：
1. **前期只出最基础的怪**，让玩家先熟悉操作；
2. **一波一波**：连续刷怪的间隔按正弦波动，每 22 秒一个波峰，
   同时在波峰处一次性补一小波（burst），形成"涌上来 → 缓一下"的节奏；
3. **新怪是解锁进来的**：每个阶段有独立的构成比例，越往后配比越杂；
4. **精英 / BOSS 按时间表出现**，出现时屏幕中央有播报。

时间表（秒）：

    0:00  试探     幽灵
    1:00  增援     + 萝卜
    2:00  混编     + 史莱姆、小鸡
    3:00  包围     + 兔子
    4:00  压迫     + 愤怒猪
    5:00  精英潮   + 蘑菇，并开始周期性刷精英
   10:00  绝境     开始周期性刷 BOSS

精英：5:00 第一次，之后每 120 秒一次。
BOSS：10:00 第一次，之后每 300 秒一次。
"""
import math
import random

from ..effects import fx
from ..utils import VIEW_H, VIEW_W

WAVE_PERIOD = 22.0        # 一个「波」的长度（秒）
WAVE_AMPLITUDE = 0.55     # 波峰波谷的间隔差异

# 阶段表。interval 是「刚进这个阶段 → 这个阶段末尾」的刷怪间隔（秒），
# 会在这个区间内线性收紧，再叠加正弦波动。
PHASES = [
    {
        "from": 0, "name": "试探",
        "types": {"ghost": 1.0},
        "interval": (1.80, 1.10), "burst": 2,
    },
    {
        "from": 60, "name": "增援",
        "types": {"ghost": 7, "radish": 3},
        "interval": (1.05, 0.85), "burst": 3,
    },
    {
        "from": 120, "name": "混编",   # 远程波：史莱姆拉满
        "types": {"ghost": 3, "radish": 2, "slime": 5, "chicken": 2},
        "interval": (0.85, 0.62), "burst": 3,
    },
    {
        "from": 180, "name": "包围",   # 速度波：快速杂兵成群
        "types": {"ghost": 2, "radish": 1, "slime": 1, "chicken": 5, "bunny": 5},
        "interval": (0.62, 0.45), "burst": 4,
    },
    {
        "from": 240, "name": "压迫",   # 重甲波：慢但肉
        "types": {"ghost": 2, "radish": 4, "slime": 1, "chicken": 1, "bunny": 1,
                  "angrypig": 5},
        "interval": (0.52, 0.36), "burst": 4,
    },
    {
        "from": 300, "name": "精英潮",  # 混合波：什么都有
        "types": {"ghost": 3, "radish": 3, "slime": 3, "chicken": 3, "bunny": 3,
                  "angrypig": 3, "mushroom": 3},
        "interval": (0.42, 0.26), "burst": 5,
    },
    {
        "from": 420, "name": "混战",   # 蘑菇波：中速高伤
        "types": {"ghost": 2, "radish": 2, "slime": 2, "chicken": 2, "bunny": 2,
                  "angrypig": 2, "mushroom": 6},
        "interval": (0.32, 0.18), "burst": 6,
    },
    {
        "from": 540, "name": "绝境",
        "types": {"ghost": 3, "radish": 3, "slime": 2, "chicken": 3, "bunny": 3,
                  "angrypig": 3, "mushroom": 3},
        "interval": (0.26, 0.16), "burst": 7,
    },
    {
        "from": 720, "name": "深渊",
        "types": {"ghost": 4, "radish": 4, "slime": 3, "chicken": 4, "bunny": 4,
                  "angrypig": 4, "mushroom": 4},
        "interval": (0.20, 0.12), "burst": 8,
    },
    {
        "from": 840, "name": "终局",
        "types": {"ghost": 4, "radish": 4, "slime": 3, "chicken": 4, "bunny": 4,
                  "angrypig": 5, "mushroom": 5},
        "interval": (0.16, 0.10), "burst": 9,
    },
]

# 精英 / BOSS 时间表
# 一局按 15 分钟设计（见 RUN_DURATION）。
# 小 boss（精英）2:00 起每 90 秒一个，一局 9 个，每个都掉宝箱；
# 大 boss 8:00 和 12:30 各一个。
# 玩家反馈：3 分钟那一波（精英 + 史莱姆 + 合围）一起来太猝不及防。
# 现在精英从 3:00 开始，合围挪到精英之间的空档。
ELITE_FIRST = 180.0
ELITE_INTERVAL = 90.0
BOSS_FIRST = 480.0
BOSS_INTERVAL = 270.0

RUN_DURATION = 900.0

# 合围：一圈又厚又慢的「墙」，要靠火力凿出缺口才能脱身
# 卡在两次精英的正中间（精英每 90 秒一次，合围就放 45 秒处），
# 避免「精英 + 合围」同时压上来；也要避开 8:00 和 12:30 的大 BOSS。
ENCIRCLE_TIMES = [225.0, 405.0, 585.0, 855.0]
ENCIRCLE_COUNT = 14
# 用椭圆而不是正圆：屏幕是 640x360，正圆的上半圈会跑到屏幕外
ENCIRCLE_RX = 250.0
ENCIRCLE_RY = 150.0

ELITE_KINDS = ["bat", "angrypig", "skull"]
BOSS_KINDS = ["skull"]


def phase_at(game_time):
    current = PHASES[0]
    for p in PHASES:
        if game_time >= p["from"]:
            current = p
        else:
            break
    return current


def phase_index(game_time):
    idx = 0
    for i, p in enumerate(PHASES):
        if game_time >= p["from"]:
            idx = i
    return idx


def _phase_end(index):
    if index + 1 < len(PHASES):
        return PHASES[index + 1]["from"]
    return PHASES[index]["from"] + 300


def current_interval(game_time):
    """当前刷怪间隔：阶段内线性收紧 + 正弦波动。"""
    idx = phase_index(game_time)
    phase = PHASES[idx]
    start, end = phase["interval"]
    span = max(1.0, _phase_end(idx) - phase["from"])
    progress = min(1.0, (game_time - phase["from"]) / span)
    base = start + (end - start) * progress
    # 波峰（sin < 0）时更密，波谷时更稀
    pulse = 1.0 + WAVE_AMPLITUDE * math.sin(math.tau * game_time / WAVE_PERIOD)
    return max(0.12, base * pulse)


def pick_type(game_time):
    phase = phase_at(game_time)
    types = list(phase["types"].keys())
    weights = list(phase["types"].values())
    return random.choices(types, weights=weights, k=1)[0]


def target_visible(game_time):
    """希望屏幕上同时存在多少敌人。

    用二次曲线：前 3 分钟温和（8~15），中段开始咬人（5 分钟约 20），
    后段陡增（10 分钟 45、终局 60）。线性曲线会让压力过早堆在前两分钟。
    """
    t = min(1.0, max(0.0, game_time / 900.0))
    return 8 + 52 * (t ** 1.8)


def pressure(manager, player, game_time):
    """屏幕越空，刷得越快。返回 interval 的除数（1.0 = 正常，3.0 = 三倍速）。

    没有这个自适应，玩家清怪速度一旦超过刷怪速度，屏幕就会一直是空的
    （实测中期屏幕里只有 1~5 只怪）。
    """
    hw = VIEW_W / 2 + 20
    hh = VIEW_H / 2 + 20
    cx = getattr(player, "world_x", 0)
    cy = getattr(player, "world_y", 0)
    visible = 0
    for e in manager.enemies:
        if abs(e.rect.centerx - cx) <= hw and abs(e.rect.centery - cy) <= hh:
            visible += 1
    target = target_visible(game_time)
    ratio = visible / max(1.0, target)
    if ratio >= 1.15:
        # 已经太挤了，减速；否则会一路堆到 max_alive（实测能堆到 150 只）
        return max(0.35, 1.15 / ratio)
    if ratio >= 1.0:
        return 1.0
    return 1.0 + 2.0 * (1.0 - ratio)


class SpawnDirector:
    """负责「什么时候、刷什么」。EnemyManager 只负责真正创建敌人。"""

    def __init__(self):
        self.timer = 0.0
        self.last_wave = -1
        self.last_phase = -1
        self.next_elite = ELITE_FIRST
        self.next_boss = BOSS_FIRST
        self.next_encircle = 0
        self.enabled = True

    def reset(self):
        self.timer = 0.0
        self.last_wave = -1
        self.last_phase = -1
        self.next_elite = ELITE_FIRST
        self.next_boss = BOSS_FIRST
        self.next_encircle = 0

    # ---------------- 主循环 ----------------

    def tick(self, dt, manager, player):
        if not self.enabled or not manager.spawning_enabled:
            return

        t = manager.game_time

        # 阶段播报
        idx = phase_index(t)
        if idx != self.last_phase:
            self.last_phase = idx
            if idx > 0:
                fx.add_banner(f"{PHASES[idx]['name']}", (230, 200, 120), 1.6)
                # 进入新阶段时先来一波，让玩家立刻感觉到变化
                self._burst(manager, player, PHASES[idx]["burst"] + 2)

        # 波峰 burst
        wave = int(t // WAVE_PERIOD)
        if wave != self.last_wave:
            self.last_wave = wave
            if wave > 0:
                self._burst(manager, player, PHASES[idx]["burst"])

        # 连续刷怪：基础间隔 ÷ 自适应压力
        interval = current_interval(t) / max(1.0, pressure(manager, player, t))
        self.timer += dt
        guard = 0
        while self.timer >= interval and guard < 12:
            self.timer -= interval
            guard += 1
            if len(manager.enemies) >= manager.max_alive:
                self.timer = 0.0
                break
            self._spawn_one(manager, player)
            interval = current_interval(t) / max(1.0, pressure(manager, player, t))

        # 精英 / BOSS / 合围
        self._check_events(manager, player, t)

    # ---------------- 具体刷怪 ----------------

    def _spawn_one(self, manager, player):
        enemy_type = pick_type(manager.game_time)
        x, y = manager._pick_spawn_point(player)
        manager.spawn_enemy(enemy_type, x, y, element=manager._roll_element())

    def _burst(self, manager, player, count):
        if not manager.spawning_enabled or count <= 0:
            return
        for i in range(count):
            if len(manager.enemies) >= manager.max_alive:
                return
            angle = math.tau * i / count + random.uniform(-0.25, 0.25)
            manager._spawn_at_angle(player, angle, manager.spawn_radius * 0.92)

    def _check_events(self, manager, player, t):
        while (self.next_encircle < len(ENCIRCLE_TIMES)
               and t >= ENCIRCLE_TIMES[self.next_encircle]):
            self._encircle(manager, player)
            self.next_encircle += 1

        while t >= self.next_elite:
            self._spawn_special(manager, player, "elite")
            self.next_elite += ELITE_INTERVAL

        while t >= self.next_boss:
            self._spawn_special(manager, player, "boss")
            self.next_boss += BOSS_INTERVAL

    def _encircle(self, manager, player):
        """在玩家周围摆一圈铁壁，缓慢收拢。要凿开一个缺口才能出去。"""
        count = ENCIRCLE_COUNT
        for i in range(count):
            angle = math.tau * i / count
            x = player.world_x + ENCIRCLE_RX * math.cos(angle)
            y = player.world_y + ENCIRCLE_RY * math.sin(angle)
            min_x, min_y, max_x, max_y = manager.map_boundaries or (-10 ** 9, -10 ** 9, 10 ** 9, 10 ** 9)
            x = max(min_x + 40, min(x, max_x - 40))
            y = max(min_y + 40, min(y, max_y - 40))
            manager.spawn_enemy("wall_guard", x, y)
        fx.add_banner("合 围 ！", (255, 150, 90), 2.2)
        fx.add_trauma(0.55)
        fx.add_flash(0.3, (255, 140, 80))

    def _spawn_special(self, manager, player, kind):
        if kind == "boss":
            enemy_type = random.choice(BOSS_KINDS)
            hp_mult, scale = 5.0, 1.9
            banner, color = "BOSS 出现", (255, 120, 120)
        else:
            enemy_type = random.choice(ELITE_KINDS)
            hp_mult, scale = 2.2, 1.35
            banner, color = "精英来袭", (255, 210, 120)

        angle = random.uniform(0, math.tau)
        x, y = manager._spawn_at_angle(
            player, angle, manager.spawn_radius * 1.05,
            enemy_type=enemy_type, hp_mult=hp_mult, scale=scale)
        if x is not None:
            fx.add_banner(banner, color, 1.8)
            fx.add_trauma(0.3)
            fx.add_flash(0.25, color)
