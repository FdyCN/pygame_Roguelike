import math

import pygame

from ..resource_manager import resource_manager

PA_ITEMS = "packs/pixel_adventure/Items"

# 经验球按「值」分档，用 PA 的不同水果区分（同一套素材，17 帧的摆动动画）
EXP_TIERS = [
    # (最小经验, 水果文件, 缩放)  之前 0.55~0.65 太小，铺在地上跟地砖一个亮度
    (0, "Fruits/Apple.png", 0.85),
    (30, "Fruits/Orange.png", 0.90),
    (60, "Fruits/Bananas.png", 0.90),
    (100, "Fruits/Melon.png", 0.95),
    (150, "Fruits/Pineapple.png", 0.95),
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


_OUTLINE_CACHE = {}


def _outlined(frames, color=(18, 20, 28)):
    """给每帧加一圈深色描边（预烘，运行时只是一次 blit）。"""
    out = []
    for f in frames:
        mask = pygame.mask.from_surface(f)
        # Mask 没有 union，但 draw 是累加的：同一张 mask 偏移画四次就是膨胀
        big = pygame.mask.Mask(mask.get_size())
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
            big.draw(mask, (dx, dy))
        silhouette = big.to_surface(setcolor=color + (255,), unsetcolor=(0, 0, 0, 0))
        canvas = pygame.Surface(f.get_size(), pygame.SRCALPHA)
        canvas.blit(silhouette, (0, 0))
        canvas.blit(f, (0, 0))
        out.append(canvas)
    return out


_MAGNET_CACHE = None


def _magnet_frames():
    """画一个 U 形磁铁（PA 素材里没有现成的）。16x16 画完放大 2 倍。"""
    global _MAGNET_CACHE
    if _MAGNET_CACHE is not None:
        return _MAGNET_CACHE

    base = pygame.Surface((16, 16), pygame.SRCALPHA)
    red = (206, 72, 72)
    dark = (24, 18, 22)
    steel = (198, 202, 214)

    # 描边（先画大一号的深色，再盖红色）
    pygame.draw.rect(base, dark, (2, 2, 4, 12))
    pygame.draw.rect(base, dark, (10, 2, 4, 12))
    pygame.draw.rect(base, dark, (2, 2, 12, 2))

    pygame.draw.rect(base, red, (3, 3, 2, 10))
    pygame.draw.rect(base, red, (11, 3, 2, 10))
    pygame.draw.rect(base, red, (3, 3, 10, 2))
    pygame.draw.rect(base, (236, 110, 110), (3, 3, 10, 1))   # 高光

    pygame.draw.rect(base, steel, (3, 11, 2, 3))
    pygame.draw.rect(base, steel, (11, 11, 2, 3))
    pygame.draw.rect(base, dark, (3, 13, 2, 1))
    pygame.draw.rect(base, dark, (11, 13, 2, 1))

    big = pygame.transform.scale(base, (40, 40))
    # 两帧做一点脉动
    frames = [big, pygame.transform.scale(base, (44, 44))]
    _MAGNET_CACHE = (frames, 0.35)
    return _MAGNET_CACHE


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
            raw, self.frame_dur = _frames(rel, self.scale)
            key = (rel, self.scale)
            if key not in _OUTLINE_CACHE:
                _OUTLINE_CACHE[key] = _outlined(raw)
            self.frames = _OUTLINE_CACHE[key]
            self.draw_size = self.frames[0].get_size()
        elif item_type == "coin":
            self.value = value or 1
            self.frames, self.frame_dur = _frames("Fruits/Cherries.png", 0.55)
            self.draw_size = self.frames[0].get_size()
        elif item_type == "health":
            self.value = value or 20
            self.frames, self.frame_dur = _frames("Fruits/Kiwi.png", 0.6)
            self.draw_size = self.frames[0].get_size()
        elif item_type == "magnet":
            self.value = 0
            self.frames, self.frame_dur = _magnet_frames()
            self.draw_size = self.frames[0].get_size()
        elif item_type == "chest":
            self.value = value or 1      # 这个宝箱能开几张卡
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

    def update(self, dt, player, vacuum=False):
        if self.collected:
            return

        self.timer += dt
        self.anim_timer += dt
        # 经验球固定在第一帧：地上一堆果子还在播动画纯属浪费
        if self.item_type != "exp" and self.anim_timer >= self.frame_dur and len(self.frames) > 1:
            self.anim_timer -= self.frame_dur
            self.anim_index = (self.anim_index + 1) % len(self.frames)

        dx = player.world_x - self.world_x
        dy = player.world_y - self.world_y
        dist = math.hypot(dx, dy)

        # 只有「在拾取范围内」或「磁铁生效中」才会被吸走。
        # 掉落物本身不会自己飘过去——那是磁铁道具的专属能力。
        pull = vacuum or dist < player.pickup_range
        if pull and dist > 0:
            speed = self.attract_speed * (2.2 if vacuum else 1.0)
            self.world_x += dx / dist * speed * dt
            self.world_y += dy / dist * speed * dt

        if dist < self.pickup_radius + 8:
            self.collect(player)

    def add_value(self, extra):
        """把另一颗经验球并进来（避免满地小碎片）。"""
        self.value += extra
        rel, scale = EXP_TIERS[0][1], EXP_TIERS[0][2]
        for threshold, path, sc in EXP_TIERS:
            if self.value >= threshold:
                rel, scale = path, sc
        raw, self.frame_dur = _frames(rel, scale)
        key = (rel, scale)
        if key not in _OUTLINE_CACHE:
            _OUTLINE_CACHE[key] = _outlined(raw)
        self.frames = _OUTLINE_CACHE[key]
        self.scale = scale
        self.anim_index = min(self.anim_index, len(self.frames) - 1)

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
        elif self.item_type == "magnet":
            resource_manager.play_sound("upgrade")
        elif self.item_type == "chest":
            resource_manager.play_sound("upgrade")

    def render(self, screen, camera_x, camera_y, screen_center_x, screen_center_y):
        if self.collected:
            return
        self.image = self.frames[self.anim_index]
        self.rect = self.image.get_rect()
        sx = int(screen_center_x + (self.world_x - camera_x))
        sy = int(screen_center_y + (self.world_y - camera_y))
        self.rect.center = (sx, sy)
        screen.blit(self.image, self.rect)
