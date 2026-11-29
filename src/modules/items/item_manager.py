import random

from .item import Item

ELITE_TYPES = {"bat", "skull"}


class ItemManager:
    def __init__(self):
        self.items = []
        self.base_coin_drop_rate = 0.10
        self.base_health_drop_rate = 0.05

    def spawn_item(self, x, y, enemy_type=None, player=None, elite=False):
        if enemy_type in ELITE_TYPES:
            elite = True

        luck = getattr(player, "luck", 1.0) if player else 1.0

        # 经验：精英怪掉大份的
        exp_value = 45 if elite else 10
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

    def update(self, dt, player):
        for item in list(self.items):
            item.update(dt, player)
            if item.collected:
                self.items.remove(item)

    def render(self, screen, camera_x, camera_y, screen_center_x, screen_center_y):
        for item in self.items:
            item.render(screen, camera_x, camera_y, screen_center_x, screen_center_y)
