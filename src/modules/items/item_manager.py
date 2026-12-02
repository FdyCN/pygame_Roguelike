import random

from .item import Item

ELITE_TYPES = {"bat", "skull"}


class ItemManager:
    MERGE_RADIUS = 26.0

    def __init__(self):
        self.items = []
        self.vacuum_timer = 0.0
        self.base_coin_drop_rate = 0.10
        self.base_health_drop_rate = 0.05

    def spawn_item(self, x, y, enemy_type=None, player=None, elite=False):
        if enemy_type in ELITE_TYPES:
            elite = True

        luck = getattr(player, "luck", 1.0) if player else 1.0

        # 经验：精英怪掉大份的。落在已有经验球旁边就合并，
        # 否则一场下来地上会堆两百多颗小碎片（实测过）。
        exp_value = 45 if elite else 10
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
            self.items.append(Item(x + 6, y - 6, "chest"))
            for _ in range(3):
                self.items.append(Item(x + random.randint(-14, 14),
                                       y + random.randint(-14, 14), "coin"))
            return

        if random.random() < self.base_coin_drop_rate * luck:
            self.items.append(Item(x + random.randint(-10, 10),
                                   y + random.randint(-10, 10), "coin"))
        if random.random() < self.base_health_drop_rate * luck:
            self.items.append(Item(x + random.randint(-10, 10),
                                   y + random.randint(-10, 10), "health"))

    def vacuum(self, player, duration=1.0):
        """升级时把场上所有掉落物吸过来（避免玩家为了捡东西往回跑）。"""
        self.vacuum_timer = max(self.vacuum_timer, duration)

    def update(self, dt, player):
        self.vacuum_timer = max(0.0, self.vacuum_timer - dt)
        vacuum = self.vacuum_timer > 0
        for item in list(self.items):
            item.update(dt, player, vacuum=vacuum)
            if item.collected:
                self.items.remove(item)

    def render(self, screen, camera_x, camera_y, screen_center_x, screen_center_y):
        for item in self.items:
            item.render(screen, camera_x, camera_y, screen_center_x, screen_center_y)
