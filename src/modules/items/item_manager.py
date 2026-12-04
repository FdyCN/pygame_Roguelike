import random

from ..resource_manager import resource_manager
from .item import Item

ELITE_TYPES = {"bat", "skull"}


class ItemManager:
    MERGE_RADIUS = 26.0

    def __init__(self):
        self.items = []
        self.game_time = 0.0
        self.vacuum_timer = 0.0
        self.base_coin_drop_rate = 0.10
        self.base_health_drop_rate = 0.05
        self.base_magnet_drop_rate = 0.006
        self.on_chest = None          # 由 Game 注入：捡到宝箱时回调

    def roll_chest_cards(self, boss=False):
        """宝箱保底 1 张，有概率爆多张。BOSS 箱子爆得更多。"""
        roll = random.random()
        if boss:
            if roll < 0.15:
                return 5
            if roll < 0.50:
                return 3
            return 1
        if roll < 0.20:
            return 3
        return 1

    def spawn_item(self, x, y, enemy_type=None, player=None, elite=False, boss=False):
        if enemy_type in ELITE_TYPES:
            elite = True

        luck = getattr(player, "luck", 1.0) if player else 1.0

        # 经验：和敌人的血量挂钩（越肉掉越多），再随时间放大，
        # 这样后期一屏怪能提供的经验跟得上指数增长的需求曲线。
        from ..enemies.enemy_config import ENEMY_CONFIGS
        base_hp = ENEMY_CONFIGS.get(enemy_type, {}).get("health", 50)
        exp_value = max(8, int(base_hp * 0.18 * (1.0 + self.game_time / 420.0)))
        if elite:
            exp_value = int(exp_value * 2.5)
        merged = False
        for it in self.items:
            if it.item_type != "exp":
                continue
            if abs(it.world_x - x) <= self.MERGE_RADIUS and abs(it.world_y - y) <= self.MERGE_RADIUS:
                it.add_value(exp_value)
                merged = True
                break
        if not merged:
            self.items.append(Item(x, y, "exp", value=exp_value))

        if elite:
            # 精英也掉宝箱（玩家反馈：小 boss 应该都给）
            self.items.append(Item(x + 6, y - 6, "chest",
                                   value=self.roll_chest_cards(boss=boss)))
            for _ in range(3):
                self.items.append(Item(x + random.randint(-14, 14),
                                       y + random.randint(-14, 14), "coin"))
            return

        if random.random() < self.base_coin_drop_rate * luck:
            self.items.append(Item(x + random.randint(-10, 10),
                                   y + random.randint(-10, 10), "coin"))
        # 磁铁：稀有掉落，吃掉瞬间吸取全场掉落物
        if random.random() < self.base_magnet_drop_rate * luck:
            self.items.append(Item(x + random.randint(-10, 10),
                                   y + random.randint(-10, 10), "magnet"))
        if random.random() < self.base_health_drop_rate * luck:
            self.items.append(Item(x + random.randint(-10, 10),
                                   y + random.randint(-10, 10), "health"))

    def vacuum(self, player, duration=1.0):
        """吸取全场掉落物。只有磁铁道具能触发，升级不会自动吸。"""
        self.vacuum_timer = max(self.vacuum_timer, duration)
        resource_manager.play_sound("level_up")

    def update(self, dt, player):
        self.game_time += dt
        self.vacuum_timer = max(0.0, self.vacuum_timer - dt)
        vacuum = self.vacuum_timer > 0
        for item in list(self.items):
            item.update(dt, player, vacuum=vacuum)
            if item.collected:
                if item.item_type == "magnet":
                    self.vacuum(player, 0.9)
                elif item.item_type == "chest" and self.on_chest:
                    self.on_chest(int(item.value or 1))
                self.items.remove(item)

    def render(self, screen, camera_x, camera_y, screen_center_x, screen_center_y):
        for item in self.items:
            item.render(screen, camera_x, camera_y, screen_center_x, screen_center_y)
