"""可击破木箱：地图上的场景物件。

刻意**不走敌人系统**——它不是怪：不会追人、不计击杀、不掉经验、
武器也不会主动索敌去打它。只有飞行中的弹体撞上才会掉血。

打碎之后掉金币，偶尔掉血包。给地图一点"顺手可推"的互动。
"""
import math
import random

import pygame

from ..effects import fx
from ..resource_manager import resource_manager
from ..utils import get_shadow

BOX_DIR = "packs/pixel_adventure/Items/Boxes/Box1"
BOX_HP = 60
BOX_SIZE = (28, 24)
SCALE = 1.4
BOX_COUNT = 6

_FRAME_CACHE = {}


def _frames(name):
    key = name
    if key in _FRAME_CACHE:
        return _FRAME_CACHE[key]
    path = f"{BOX_DIR}/{name}"
    sheet = resource_manager.load_image(path)
    fw, fh = BOX_SIZE
    count = max(1, sheet.get_width() // fw)
    frames = resource_manager.slice_frames(path, fw, fh, count)
    scaled = [pygame.transform.scale(f, (int(fw * SCALE), int(fh * SCALE)))
              for f in frames]
    _FRAME_CACHE[key] = scaled
    return scaled


class Box:
    def __init__(self, x, y):
        self.world_x = float(x)
        self.world_y = float(y)
        self.health = BOX_HP
        self.max_health = BOX_HP
        self.broken = False
        self.break_timer = 0.0
        self.hit_timer = 0.0
        self.frames_idle = _frames("Idle.png")
        self.frames_break = _frames("Break (28x24).png") + _frames("Hit (28x24).png")
        self.size = self.frames_idle[0].get_size()
        self.rect = pygame.Rect(0, 0, *self.size)
        self.rect.center = (int(x), int(y))
        self._shake = random.uniform(0, 6.28)

    # ---------------- 受伤 ----------------

    def take_damage(self, amount):
        if self.broken:
            return False
        self.health -= amount
        self.hit_timer = 0.12
        if self.health <= 0:
            self.broken = True
            self.break_timer = 0.32
            return True
        return False

    # ---------------- 更新 ----------------

    def update(self, dt):
        if self.hit_timer > 0:
            self.hit_timer = max(0.0, self.hit_timer - dt)
        if self.broken:
            self.break_timer = max(0.0, self.break_timer - dt)

    def render(self, screen, camera_x, camera_y, cx, cy):
        if self.broken and self.break_timer <= 0:
            return
        sx = int(cx + (self.world_x - camera_x))
        sy = int(cy + (self.world_y - camera_y))
        rect = self.size and pygame.Rect(0, 0, *self.size)
        rect.center = (sx, sy)

        shadow = get_shadow(int(self.size[0] * 0.8), 6)
        screen.blit(shadow, (rect.centerx - shadow.get_width() // 2, rect.bottom - 6))

        if self.broken:
            # 碎裂：按剩余时间挑一帧
            t = 1.0 - self.break_timer / 0.32
            idx = min(len(self.frames_break) - 1, int(t * len(self.frames_break)))
            screen.blit(self.frames_break[idx], rect)
        else:
            frames = self.frames_idle
            idx = int(pygame.time.get_ticks() / 220) % len(frames)
            if self.hit_timer > 0:
                idx = min(len(frames) - 1, len(frames) - 1)
            screen.blit(frames[idx], rect)


class BoxManager:
    def __init__(self):
        self.boxes = []

    def spawn_random(self, count, map_size, avoid, avoid_radius=260):
        """在地图上随机撒箱子，避开出生点。"""
        map_w, map_h = map_size
        for _ in range(count):
            for _try in range(20):
                x = random.uniform(200, map_w - 200)
                y = random.uniform(200, map_h - 200)
                if avoid and math.hypot(x - avoid[0], y - avoid[1]) < avoid_radius:
                    continue
                if any(math.hypot(x - b.world_x, y - b.world_y) < 200 for b in self.boxes):
                    continue
                self.boxes.append(Box(x, y))
                break

    def update(self, dt):
        for box in list(self.boxes):
            box.update(dt)
            if box.broken and box.break_timer <= 0:
                self.boxes.remove(box)

    def hit(self, x, y, radius, damage):
        """弹体命中判定。返回被击中的箱子（打碎了要掉东西）。"""
        for box in self.boxes:
            if box.broken:
                continue
            if math.hypot(box.world_x - x, box.world_y - y) > radius + box.size[0] / 2:
                continue
            broke = box.take_damage(damage)
            return box, broke
        return None, False

    def render(self, screen, camera_x, camera_y, cx, cy):
        for box in self.boxes:
            box.render(screen, camera_x, camera_y, cx, cy)
