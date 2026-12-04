import math
import random

import random as _random

from .enemy_config import ENEMY_CONFIGS, ELEMENT_CHANCE, ELEMENT_MODS
from .spawn_director import SpawnDirector
from .types import Bat, Ghost, Radish, Slime

_ENEMY_CLASSES = {
    "ghost": Ghost,
    "radish": Radish,
    "bat": Bat,
    "slime": Slime,
}


def _make_class(enemy_type):
    """没专门写类的敌人统一用一个匿名子类（行为由 config 决定）。"""
    from .enemy import Enemy

    class _ConfigEnemy(Enemy):
        pass

    _ConfigEnemy.__name__ = enemy_type.title()
    return _ConfigEnemy


class EnemyManager:
    """刷怪 + 收尸。

    设计约定：
      - 敌人只负责标记死亡，掉落/计数由 Game 消费 pop_dead() 统一处理，
        避免「烧死不算击杀」这类两套死亡路径不一致的问题。
    """

    def __init__(self):
        self.enemies = []
        self.spawn_timer = 0.0
        self.difficulty = "normal"
        self.difficulty_level = 1
        self.game_time = 0.0
        self.map_boundaries = None
        self._dead_events = []
        # 刷怪半径贴着屏幕边缘（屏幕半对角 367），别在 560 外刷：
        # 那样怪要走四五秒才进屏，开局会有一段"没人"的空窗
        self.spawn_radius = 400
        self._opening_wave_done = False
        self.director = SpawnDirector()
        self.max_alive = 140
        self.spawning_enabled = True  # 测试/调试可以关掉刷怪

    def set_map_boundaries(self, min_x, min_y, max_x, max_y):
        self.map_boundaries = (min_x, min_y, max_x, max_y)

    # ---------------- 生成 ----------------

    def spawn_enemy(self, enemy_type, x, y, health=None, element=None,
                    hp_mult=1.0, scale=None):
        if enemy_type not in ENEMY_CONFIGS:
            raise ValueError(f"未知的敌人类型: {enemy_type}")
        cls = _ENEMY_CLASSES.get(enemy_type)
        is_boss = (scale or 1.0) >= 1.8
        if is_boss:
            from .types.boss import BossEnemy
            cls = BossEnemy
        elif cls is None:
            cls = _make_class(enemy_type)
            _ENEMY_CLASSES[enemy_type] = cls
        enemy = cls(x, y, enemy_type, self.difficulty, self.difficulty_level,
                    scale=scale, element=element)
        enemy.manager = self
        if hp_mult != 1.0:
            enemy.max_health = int(enemy.max_health * hp_mult)
            enemy.health = enemy.max_health
        if element:
            mods = ELEMENT_MODS.get(element, {})
            enemy.max_health = int(enemy.max_health * mods.get("health", 1.0))
            enemy.health = enemy.max_health
            enemy.damage = int(enemy.damage * mods.get("damage", 1.0))
            enemy.speed = int(enemy.speed * mods.get("speed", 1.0))
            enemy.base_speed = enemy.speed
        if health is not None:
            enemy.health = health
            enemy.max_health = health
        # 精英/BOSS 复用普通模型，用描边标明身份
        is_elite = getattr(enemy, "elite", False)
        is_boss = (scale or 1.0) >= 1.8
        if is_boss:
            enemy.toggle_outline(True, color=(255, 96, 96), thickness=2)
        elif is_elite or (scale or 1.0) > 1.2:
            enemy.toggle_outline(True, color=(255, 208, 96), thickness=2)

        self.enemies.append(enemy)
        return enemy

    def _roll_element(self):
        """开局一段时间后才开始出现元素怪，稀有度按元素区分。"""
        if self.game_time < 45:
            return None
        chance = min(ELEMENT_CHANCE[1], ELEMENT_CHANCE[0] + self.game_time / 2400.0)
        if _random.random() > chance:
            return None
        elements = list(ELEMENT_MODS.keys())
        weights = [ELEMENT_MODS[e].get("weight", 1.0) for e in elements]
        return _random.choices(elements, weights=weights, k=1)[0]

    def _spawn_at_angle(self, player, angle, radius, enemy_type=None,
                        hp_mult=1.0, scale=None):
        """在指定角度刷一只。返回 (x, y)，失败返回 (None, None)。"""
        min_x, min_y, max_x, max_y = self.map_boundaries or (-10 ** 9, -10 ** 9, 10 ** 9, 10 ** 9)
        x = player.world_x + radius * math.cos(angle)
        y = player.world_y + radius * math.sin(angle)
        x = max(min_x + 40, min(x, max_x - 40))
        y = max(min_y + 40, min(y, max_y - 40))
        if enemy_type is None:
            from .spawn_director import pick_type
            enemy_type = pick_type(self.game_time)
        self.spawn_enemy(enemy_type, x, y, element=self._roll_element(),
                         hp_mult=hp_mult, scale=scale)
        return x, y

    def _pick_spawn_point(self, player):
        """在玩家周围的环上找一个合法点，尽量不出屏、不贴脸。"""
        min_x, min_y, max_x, max_y = self.map_boundaries or (0, 0, 10 ** 9, 10 ** 9)
        for _ in range(12):
            angle = random.uniform(0, math.tau)
            r = self.spawn_radius * random.uniform(0.9, 1.15)
            x = player.world_x + r * math.cos(angle)
            y = player.world_y + r * math.sin(angle)
            if min_x + 40 <= x <= max_x - 40 and min_y + 40 <= y <= max_y - 40:
                return x, y
        # 兜底：夹到边界内
        return (max(min_x + 40, min(x, max_x - 40)),
                max(min_y + 40, min(y, max_y - 40)))

    def update(self, dt, player):
        self.game_time += dt
        self.difficulty_level = max(1, int(self.game_time // 45) + 1)

        # 场上上限随阶段放宽，避免导演刷了但挤不进去
        self.max_alive = min(320, 80 + int(self.game_time // 3))

        if not self._opening_wave_done and self.game_time > 0.3:
            self._opening_wave_done = True

        # 出怪交给导演：阶段 → 波峰 burst → 连续刷怪 → 精英/BOSS 事件
        self.director.tick(dt, self, player)

        for enemy in list(self.enemies):
            enemy.update(dt, player)
            if not enemy.alive():
                is_boss = getattr(enemy, "scale", 1.0) >= 1.8
                self._dead_events.append((enemy.type, enemy.rect.centerx,
                                          enemy.rect.centery, enemy.elite, is_boss))
                self.enemies.remove(enemy)

    def pop_dead(self):
        """取出本帧死亡的敌人 (type, world_x, world_y)，由 Game 统一处理掉落。"""
        if not self._dead_events:
            return []
        events = self._dead_events
        self._dead_events = []
        return events

    def render(self, screen, camera_x, camera_y, screen_center_x, screen_center_y):
        half_w = screen.get_width() // 2 + 48
        half_h = screen.get_height() // 2 + 48
        for enemy in self.enemies:
            sx = screen_center_x + (enemy.rect.centerx - camera_x)
            sy = screen_center_y + (enemy.rect.centery - camera_y)
            if -half_w <= sx - screen_center_x <= half_w and \
                    -half_h <= sy - screen_center_y <= half_h:
                enemy.render(screen, sx, sy)

    def remove_enemy(self, enemy):
        if enemy in self.enemies:
            self.enemies.remove(enemy)

    def set_difficulty(self, difficulty):
        self.difficulty = difficulty

    def reset_director(self):
        self.director.reset()
