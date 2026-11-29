import math

import pygame

from ..resource_manager import resource_manager

PA_ITEMS = "packs/pixel_adventure/Items"

# 经验球按「值」分档，用 PA 的不同水果区分（同一套素材，17 帧的摆动动画）
EXP_TIERS = [
    # (最小经验, 水果文件, 缩放)
    (0, "Fruits/Apple.png", 0.55),
    (30, "Fruits/Orange.png", 0.6),
    (60, "Fruits/Bananas.png", 0.6),
    (100, "Fruits/Melon.png", 0.65),
    (150, "Fruits/Pineapple.png", 0.65),
]

_FRAME_CACHE = {}


def _frames(rel, scale, fps=12):
    key = (rel, round(scale, 3))
    if key in _FRAME_CACHE:
        return _FRAME_CACHE[key]
    img = resource_manager.load_image(f"{PA_ITEMS}/{rel}")
    fw = fh = img.get_height() if img.get_width() % img.get_height() == 0 else 32
    fw = fh = 32
    count = max(1, img.get_width() // fw)
    frames = resource_manager.slice_frames(f"{PA_ITEMS}/{rel}", fw, fh, count)
    scaled = [pygame.transform.scale(f, (max(8, int(fw * scale)), max(8, int(fh * scale))))
              for f in frames]
    _FRAME_CACHE[key] = (scaled, 1.0 / fps)
    return _FRAME_CACHE[key]


class Item(pygame.sprite.Sprite):
    def __init__(self, x, y, item_type, value=None):
        super().__init__()
        self.world_x = x
        self.world_y = y
        self.item_type = item_type
        self.collected = False
        self.timer = 0.0
        self.bob = 0.0

        if item_type == "exp":
            self.value = value or 10
            rel = EXP_TIERS[0][1]
            self.scale = EXP_TIERS[0][2]
            for threshold, path, sc in EXP_TIERS:
                if self.value >= threshold:
                    rel, self.scale = path, sc
            self.frames, self.frame_dur = _frames(rel, self.scale)
            self.draw_size = self.frames[0].get_size()
        elif item_type == "coin":
            self.value = value or 1
            self.frames, self.frame_dur = _frames("Fruits/Cherries.png", 0.55)
            self.draw_size = self.frames[0].get_size()
        elif item_type == "health":
            self.value = value or 20
            self.frames, self.frame_dur = _frames("Fruits/Kiwi.png", 0.6)
            self.draw_size = self.frames[0].get_size()
        elif item_type == "chest":
            self.value = 0
            img = resource_manager.load_image(f"{PA_ITEMS}/Boxes/Box1/Idle.png")
            self.frames = [pygame.transform.scale(img, (img.get_width() * 2, img.get_height() * 2))]
            self.frame_dur = 1.0
            self.draw_size = self.frames[0].get_size()
        else:
            raise ValueError(f"未知物品类型: {item_type}")

        self.anim_index = 0
        self.anim_timer = 0.0
        self.image = self.frames[0]
        self.rect = self.image.get_rect(center=(int(x), int(y)))
        self.attract_speed = 420
        self.pickup_radius = 12

    def update(self, dt, player):
        if self.collected:
            return

        self.timer += dt
        self.anim_timer += dt
        if self.anim_timer >= self.frame_dur and len(self.frames) > 1:
            self.anim_timer -= self.frame_dur
            self.anim_index = (self.anim_index + 1) % len(self.frames)

        dx = player.world_x - self.world_x
        dy = player.world_y - self.world_y
        dist = math.hypot(dx, dy)

        if dist < player.pickup_range and dist > 0:
            self.world_x += dx / dist * self.attract_speed * dt
            self.world_y += dy / dist * self.attract_speed * dt

        if dist < self.pickup_radius + 8:
            self.collect(player)

    def collect(self, player):
        if self.collected:
            return
        self.collected = True
        if self.item_type == "exp":
            player.add_experience(self.value)
            resource_manager.play_sound("collect_exp")
        elif self.item_type == "coin":
            player.add_coins(self.value)
            resource_manager.play_sound("collect_coin")
        elif self.item_type == "health":
            player.heal(self.value)
            resource_manager.play_sound("heal")
        elif self.item_type == "chest":
            pass  # TODO: 宝箱抽奖

    def render(self, screen, camera_x, camera_y, screen_center_x, screen_center_y):
        if self.collected:
            return
        self.image = self.frames[self.anim_index]
        self.rect = self.image.get_rect()
        sx = int(screen_center_x + (self.world_x - camera_x))
        sy = int(screen_center_y + (self.world_y - camera_y))
        self.rect.center = (sx, sy)
        screen.blit(self.image, self.rect)
