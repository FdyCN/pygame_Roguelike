"""打击感反馈：伤害数字 / 命中闪白 / 屏震 / 命中停顿（hitstop）/ 全屏闪光。

设计取舍：
- 全部集中在一个 EffectManager 单例里，仿照 resource_manager 的做法。
  敌人和武器都不需要知道 Game 的存在，直接调 fx.xxx()。
- 数字和粒子在 640x360 的「世界视图」里画，和游戏像素网格一致；
  全屏闪光画在 1280x720 的屏幕上（它是界面层的东西）。
- 所有效果都有数量上限，打久了不会因为粒子/数字堆积掉帧。
"""
import math
import random

import pygame

from ..resource_manager import resource_manager
from ..utils import PALETTE, FontManager

MAX_NUMBERS = 90
MAX_POPS = 10          # 效果文字（灼烧/爆燃/冰冻…）同时最多这么多条
MAX_LABELS_PER_FRAME = 4   # 反应名一帧最多显示四条（原来 2 条，基本看不到）
MAX_PARTICLES = 260

# 数字出现时的上升距离 / 存活时间
NUMBER_RISE = 24
NUMBER_LIFE = 0.55


def _draw_zone(view, zone, camera_x, camera_y, cx, cy):
    """画地面预警：外圈不动，内圈按进度收满。"""
    t = min(1.0, zone["age"] / max(0.01, zone["life"]))
    sx = int(cx + (zone["x"] - camera_x))
    sy = int(cy + (zone["y"] - camera_y))
    r = int(zone["radius"])
    if r <= 1:
        return
    color = zone["color"]
    alpha = int(70 + 150 * t)
    surf = pygame.Surface((r * 2 + 4, r * 2 + 4), pygame.SRCALPHA)
    pygame.draw.circle(surf, color + (alpha // 3,), (r + 2, r + 2), r)
    pygame.draw.circle(surf, color + (alpha,), (r + 2, r + 2), r, 2)
    inner = max(0, int(r * (0.15 + 0.85 * t)))
    pygame.draw.circle(surf, color + (alpha,), (r + 2, r + 2), inner, 2)
    view.blit(surf, (sx - r - 2, sy - r - 2))


class DamageNumber:
    __slots__ = ("x", "y", "vx", "text", "color", "size", "life", "age", "crit", "pop")

    def __init__(self, x, y, text, color, size, crit=False, pop=False):
        self.x = float(x)
        self.y = float(y)
        self.vx = random.uniform(-14, 14)
        self.text = text
        self.color = color
        self.size = size
        self.life = NUMBER_LIFE
        self.age = 0.0
        self.crit = crit
        self.pop = pop
        self.life = NUMBER_LIFE * (1.6 if pop else 1.0)


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "size", "color", "life", "age")

    def __init__(self, x, y, vx, vy, size, color, life):
        self.x = float(x)
        self.y = float(y)
        self.vx = vx
        self.vy = vy
        self.size = size
        self.color = color
        self.life = life
        self.age = 0.0


class EffectManager:
    def __init__(self):
        self.numbers = []
        self.particles = []
        self.explosions = []       # 一次性爆炸动画，元素武器往这里塞
        self.trauma = 0.0          # 0..1，屏震强度
        self.hitstop = 0.0
        self.hitstop_cooldown = 0.0         # 剩余冻结时间（秒）
        self.hitstop_cooldown = 0.0  # 冷却：两次顿帧至少隔这么久
        self.flash = 0.0
        self.banner = None
        self._pop_cooldown = {}           # 全屏闪光强度 0..1
        self.flash_color = (220, 60, 60)
        self.enabled = True
        self._text_cache = {}
        self._max_offset = 7.0     # view 像素
        self._labels_this_frame = 0
        self._pop_cooldown = {}   # 文字 -> 剩余冷却，避免同一句话刷屏
        self.zones = []           # 地面预警圈：{x, y, radius, life, age, color}
        self.banner = None        # (text, color, life, max_life)

    def reset(self):
        self.numbers.clear()
        self.particles.clear()
        self.explosions.clear()
        self.trauma = 0.0
        self.hitstop = 0.0
        self.hitstop_cooldown = 0.0
        self.flash = 0.0
        self.banner = None

    # ---------------- 触发接口 ----------------

    def add_pop(self, text, x, y, color=(255, 220, 140), size=20, cooldown=0.9):
        """效果文字：比伤害数字更大、更亮、上浮更少，一眼能读出「发生了什么」。

        关键不是"多"，而是"准"：同一句话有全局冷却，
        不然一群怪同时被冻就是五个「减速」叠在一起，比不显示还糊。
        """
        if not self.enabled:
            return
        if self._pop_cooldown.get(text, 0.0) > 0:
            return
        self._pop_cooldown[text] = cooldown

        pops = [n for n in self.numbers if getattr(n, "pop", False)]
        if len(pops) >= MAX_POPS:
            self.numbers.remove(pops[0])
        x += random.uniform(-6, 6)
        y -= random.uniform(0, 10)
        self.numbers.append(DamageNumber(x, y, text, color, size, crit=True, pop=True))

    def add_number(self, x, y, text, color, size=12, crit=False, label=False):
        if not self.enabled:
            return
        if label:
            if self._labels_this_frame >= MAX_LABELS_PER_FRAME:
                return
            self._labels_this_frame += 1
        if len(self.numbers) >= MAX_NUMBERS:
            self.numbers.pop(0)
        # 同一位置短时间内连击会让数字叠成一团，这里做一个错位
        for other in self.numbers:
            if other.age > 0.22:
                continue
            if abs(other.x - x) < 18 and abs(other.y - y) < 14:
                x += random.choice((-11, 11))
                y -= random.uniform(5, 10)
        self.numbers.append(DamageNumber(x, y, text, color, size, crit))

    def add_trauma(self, amount):
        self.trauma = min(1.0, self.trauma + amount)

    HITSTOP_COOLDOWN = 0.22

    def add_hitstop(self, seconds):
        """顿帧。带冷却——不然一秒十几杀会把游戏冻住 13% 的帧，看起来就是卡顿。"""
        if self.hitstop_cooldown > 0:
            return
        self.hitstop = max(self.hitstop, seconds)
        self.hitstop_cooldown = self.HITSTOP_COOLDOWN

    def add_banner(self, text, color=(230, 200, 120), duration=1.8):
        """屏幕中央的播报（阶段名 / 精英来袭 / BOSS 出现）。"""
        self.banner = [text, color, 0.0, max(0.4, duration)]

    def add_zone(self, x, y, radius, color=(255, 120, 60), duration=1.0):
        """地面预警圈：圈慢慢缩到实心，缩满就是伤害砸下来的时刻。"""
        self.zones.append({"x": x, "y": y, "radius": radius,
                           "life": duration, "age": 0.0, "color": color})

    def add_flash(self, strength, color=(220, 60, 60)):
        # 取较强的那次，不要叠加成一片白
        if strength >= self.flash:
            self.flash = min(1.0, strength)
            self.flash_color = color

    def spawn_particles(self, x, y, color, count=8, speed=110, size=(2, 3), life=(0.25, 0.5)):
        if not self.enabled:
            return
        for _ in range(count):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(speed * 0.35, speed)
            self.particles.append(Particle(
                x, y,
                math.cos(ang) * spd, math.sin(ang) * spd - 30,
                random.randint(*size), color, random.uniform(*life)))
        if len(self.particles) > MAX_PARTICLES:
            del self.particles[:len(self.particles) - MAX_PARTICLES]

    # ---------------- 战斗事件 ----------------

    def hit_enemy(self, enemy, amount, crit=False, quiet=False):
        cx, top = enemy.rect.centerx, enemy.rect.top - 18  # 让开血条
        if not quiet:
            color = PALETTE["gold"] if crit else (240, 244, 252)
            self.add_number(cx, top, str(int(amount)), color, 24 if crit else 12, crit)
        enemy.flash = 0.05
        self.add_trauma(0.09 if crit else 0.045)
        # 命中/暴击都不顿。这个游戏一秒要打十几次，
        # 顿帧留给「被打」和「精英/BOSS 倒下」这种低频大事。
        if crit:
            self.spawn_particles(cx, enemy.rect.centery, PALETTE["gold"], 5, 90, (1, 2), (0.15, 0.32))

    def enemy_killed(self, enemy):
        self.add_trauma(0.10)
        if getattr(enemy, "elite", False) or getattr(enemy, "scale", 1.0) > 1.2:
            self.add_hitstop(0.05)
        color = PALETTE["gold"] if getattr(enemy, "elite", False) else (180, 196, 220)
        self.spawn_particles(enemy.rect.centerx, enemy.rect.centery, color,
                             14 if getattr(enemy, "elite", False) else 8)

    def killed_at(self, x, y, elite=False):
        """只拿到坐标时的击杀特效（敌人已被移除）。"""
        self.add_trauma(0.10)
        if elite:
            self.add_hitstop(0.045)
        self.spawn_particles(x, y, PALETTE["gold"] if elite else (180, 196, 220),
                             14 if elite else 8)

    def player_hit(self, player, amount):
        self.add_number(player.world_x, player.world_y - 22, f"-{int(amount)}",
                        (255, 210, 210), 24)
        self.add_flash(0.55, (190, 40, 40))
        self.add_trauma(0.32)
        self.add_hitstop(0.055)
        self.spawn_particles(player.world_x, player.world_y, (255, 120, 120), 10, 130)

    def player_healed(self, player, amount):
        self.add_number(player.world_x, player.world_y - 22, f"+{int(amount)}",
                        (140, 230, 150), 12)

    def level_up(self, player):
        self.add_number(player.world_x, player.world_y - 34, "LEVEL UP",
                        PALETTE["gold"], 24, crit=True)
        self.add_flash(0.30, (230, 200, 90))
        self.add_trauma(0.18)

    # ---------------- 更新 ----------------

    def update(self, dt):
        self._labels_this_frame = 0
        self._pop_cooldown = {}   # 文字 -> 剩余冷却，避免同一句话刷屏
        self.zones = []           # 地面预警圈：{x, y, radius, life, age, color}
        self.hitstop_cooldown = max(0.0, self.hitstop_cooldown - dt)

        # 数字
        for n in self.numbers:
            n.age += dt
        self.numbers = [n for n in self.numbers if n.age < n.life]

        # 地面预警圈
        for z in self.zones:
            z["age"] += dt
        self.zones = [z for z in self.zones if z["age"] < z["life"]]

        # 粒子
        for p in self.particles:
            p.age += dt
            p.x += p.vx * dt
            p.y += p.vy * dt
            p.vy += 220 * dt
            p.vx *= (1 - 3.0 * dt)
        self.particles = [p for p in self.particles if p.age < p.life]

        # 一次性爆炸动画
        for e in self.explosions:
            e.update(dt)
        self.explosions = [e for e in self.explosions if not e.done]

        # 震屏衰减
        if self.trauma > 0:
            self.trauma = max(0.0, self.trauma - dt * 1.7)

        if self.banner:
            self.banner[2] += dt
            if self.banner[2] >= self.banner[3]:
                self.banner = None

        # 全屏闪光衰减
        if self.flash > 0:
            self.flash = max(0.0, self.flash - dt * 2.6)

    def consume_hitstop(self, dt):
        """返回本帧是否处于命中停顿。只有世界逻辑被冻结，特效照常走。"""
        if self.hitstop <= 0:
            return False
        self.hitstop = max(0.0, self.hitstop - dt)
        self.update(dt * 0.35)
        self.hitstop_cooldown = max(0.0, self.hitstop_cooldown - dt)
        return True

    def shake_offset(self):
        if self.trauma <= 0:
            return 0, 0
        mag = self._max_offset * (self.trauma ** 2)
        return int(round(random.uniform(-mag, mag))), int(round(random.uniform(-mag, mag)))

    # ---------------- 渲染 ----------------

    def _text_surface(self, text, color, size):
        key = (text, color, size)
        surf = self._text_cache.get(key)
        if surf is None:
            if len(self._text_cache) > 400:
                self._text_cache.clear()
            font = FontManager.get_font(size)
            surf = font.render(text, True, color)
            shadow = font.render(text, True, (12, 14, 20))
            out = pygame.Surface((surf.get_width() + 2, surf.get_height() + 2), pygame.SRCALPHA)
            out.blit(shadow, (2, 2))
            out.blit(surf, (0, 0))
            self._text_cache[key] = out
            return out
        return surf

    def render_world(self, view, camera_x, camera_y):
        """在世界视图（640x360）里画数字和粒子。"""
        if not view:
            return
        cx, cy = view.get_width() // 2, view.get_height() // 2

        for z in self.zones:
            _draw_zone(view, z, camera_x, camera_y, cx, cy)

        for e in self.explosions:
            e.render(view, camera_x, camera_y)

        for p in self.particles:
            t = p.age / p.life
            if t >= 1:
                continue
            alpha = int(255 * (1 - t) ** 1.4)
            sx = int(cx + (p.x - camera_x))
            sy = int(cy + (p.y - camera_y))
            if -8 <= sx <= view.get_width() + 8 and -8 <= sy <= view.get_height() + 8:
                color = p.color
                if alpha < 255:
                    color = tuple(int(c * (alpha / 255) + 26 * (1 - alpha / 255)) for c in p.color)
                s = p.size
                view.fill(color, (sx, sy, s, s))

        for n in self.numbers:
            t = n.age / n.life
            if getattr(n, "pop", False):
                rise = NUMBER_RISE * 0.45 * (1 - (1 - t) ** 2)
            else:
                rise = NUMBER_RISE * (1 - (1 - t) ** 2)
            surf = self._text_surface(n.text, n.color, n.size)
            if t > 0.55:
                fade = 1 - (t - 0.55) / 0.45
                surf = surf.copy()
                surf.set_alpha(int(255 * max(0.0, fade)))
            sx = int(cx + (n.x - camera_x) - surf.get_width() // 2 + n.vx * n.age)
            sy = int(cy + (n.y - camera_y) - surf.get_height() // 2 - rise)
            view.blit(surf, (sx, sy))

    def render_banner(self, screen):
        if not self.banner:
            return
        text, color, age, life = self.banner
        t = age / life
        alpha = 255 if t < 0.6 else int(255 * (1 - (t - 0.6) / 0.4))
        surf = self._text_surface(text, color, 48)
        surf = surf.copy()
        surf.set_alpha(max(0, alpha))
        y = int(screen.get_height() * 0.17 - t * 12)
        screen.blit(surf, surf.get_rect(centerx=screen.get_width() // 2, top=y))

    def render_overlay(self, screen):
        """屏幕层：受击红闪 / 升级金闪。

        只画四周的「受伤暗角」，中间完全透明——整屏刷色会糊住视野，
        而且看起来像蒙了层塑料膜。
        """
        if self.flash <= 0.01:
            return
        w, h = screen.get_size()
        key = ("edge", w, h, self.flash_color)
        surf = self._text_cache.get(key)
        if surf is None:
            surf = pygame.Surface((w, h), pygame.SRCALPHA)
            band = min(w, h) // 4
            for i in range(band):
                a = int(210 * (1 - i / band) ** 1.8)
                if a <= 0:
                    continue
                pygame.draw.rect(surf, self.flash_color + (a,),
                                 (i, i, w - i * 2, h - i * 2), 1)
            self._text_cache[key] = surf
        surf.set_alpha(int(255 * min(1.0, self.flash)))
        screen.blit(surf, (0, 0))

fx = EffectManager()
