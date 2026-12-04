import math

import pygame

from ..enemy import Enemy
from ...resource_manager import resource_manager
from ...utils import PALETTE


class Slime(Enemy):
    """史莱姆：远程。保持在射程外、定期吐弹。"""

    def __init__(self, x, y, enemy_type="slime", difficulty="normal", level=1, scale=None,
                 element=None):
        super().__init__(x, y, enemy_type, difficulty, level, scale, element=element)

        self.attack_range = self.config.get("attack_range", 430)
        self.min_attack_range = self.config.get("min_attack_range", 160)
        self.attack_cooldown = 0.0
        self.attack_cooldown_time = self.config.get("attack_cooldown", 1.8)
        self.projectile_speed = self.config.get("projectile_speed", 290)
        self.projectiles = []
        self.charge = 0.0            # 起手预警时间，开火前先亮一下
        self.charge_time = self.config.get("charge_time", 0.3)
        self.keep_range = (self.min_attack_range + self.attack_range) * 0.45

    def update(self, dt, player):
        super().update(dt, player)

        if self.attack_cooldown > 0:
            self.attack_cooldown -= dt
        self._update_projectiles(dt, player)

        dx = player.world_x - self.rect.centerx
        dy = player.world_y - self.rect.centery
        dist = math.hypot(dx, dy)

        # 太近就后撤，保持在射程带里
        if dist < self.min_attack_range and self.spawn_anim_left <= 0 and dist > 1:
            self.rect.x -= int(dx / dist * self.speed * 0.6 * dt)
            self.rect.y -= int(dy / dist * self.speed * 0.6 * dt)

        # 起手预警：先亮一下再射，让玩家知道这发是从哪来的
        if self.charge > 0:
            self.charge -= dt
            if self.charge <= 0:
                self._fire_at(player)
                self.attack_cooldown = self.attack_cooldown_time
            return

        if self.attack_cooldown <= 0 and self.min_attack_range < dist < self.attack_range:
            self.charge = self.charge_time

    def _move(self, dt, player):
        """远程怪不该像近战一样贴脸。

        原来它继承的是"直线追人"，追击速度 76 比后撤速度 45 快，
        结果会被推到最小射程以内卡住——既不后退也不开火，
        玩家体感就是「史莱姆站在我身上，然后子弹凭空冒出来」。
        """
        dx = player.world_x - self.rect.centerx
        dy = player.world_y - self.rect.centery
        dist = math.hypot(dx, dy)
        if dist < 1:
            return

        keep = self.keep_range           # 想保持的距离
        if dist < keep - 30:
            # 太近：全速后退
            self.rect.x -= int(dx / dist * self.speed * dt)
            self.rect.y -= int(dy / dist * self.speed * dt)
            self.facing_right = dx < 0
        elif dist > keep + 90:
            # 太远：靠近
            self.rect.x += int(dx / dist * self.speed * 0.8 * dt)
            self.rect.y += int(dy / dist * self.speed * 0.8 * dt)
            self.facing_right = dx > 0
        else:
            # 正好在射程带里：左右横移，别贴上去
            side = -1 if int(self.rect.centerx // 40) % 2 else 1
            self.rect.y += int(side * self.speed * 0.45 * dt)
            self.facing_right = dx > 0
        if self.hurt_timer <= 0:
            self.set_animation("walk")

    def _fire_at(self, player):
        """按玩家当前速度做一次提前量，不然慢弹永远打空、看起来像乱射。"""
        cx, cy = self.rect.centerx, self.rect.centery
        dx = player.world_x - cx
        dy = player.world_y - cy
        dist = math.hypot(dx, dy) or 1.0
        flight = dist / self.projectile_speed
        # 只取一部分提前量：全量预判会变成必中，太劝退
        vx = getattr(player.movement, "velocity", (0, 0))[0]
        vy = getattr(player.movement, "velocity", (0, 0))[1]
        tx = player.world_x + vx * flight * 0.65
        ty = player.world_y + vy * flight * 0.65
        nx = tx - cx
        ny = ty - cy
        norm = math.hypot(nx, ny) or 1.0
        self.projectiles.append(SlimeProjectile(cx, cy, nx / norm, ny / norm,
                                                self.damage, self.projectile_speed))
        resource_manager.play_sound("knife_throw")

    def _update_projectiles(self, dt, player):
        for p in list(self.projectiles):
            p.update(dt)
            if p.lifetime <= 0 or p.traveled > 460:
                self.projectiles.remove(p)
                continue
            # 判定半径收窄到 13：原来 16+6=22，擦着边也算中，手感很怪
            if math.hypot(p.x - player.world_x, p.y - player.world_y) < 13:
                # 命中就消耗掉；玩家无敌时也算被挡下，别让它穿身而过继续飞
                if not player.invincible:
                    player.take_damage(p.damage)
                self.projectiles.remove(p)

    def render(self, screen, screen_x, screen_y):
        super().render(screen, screen_x, screen_y)

        # 起手预警：嘴前一个亮圈
        if self.charge > 0:
            t = 1 - self.charge / max(0.01, self.charge_time)
            radius = int(3 + 7 * t)
            cx = int(screen_x)
            cy = int(screen_y - self.rect.height // 2 - 8)
            pygame.draw.circle(screen, (0, 0, 0), (cx, cy), radius + 2, 1)
            pygame.draw.circle(screen, (170, 240, 120), (cx, cy), radius - 1)
        for p in self.projectiles:
            p.render(screen, screen_x, screen_y, self.rect.centerx, self.rect.centery)


class SlimeProjectile:
    def __init__(self, x, y, nx, ny, damage, speed):
        self.x = x
        self.y = y
        self.nx = nx
        self.ny = ny
        self.damage = damage
        self.speed = speed
        self.radius = 6
        self.lifetime = 4.0
        self.traveled = 0.0
        self.image = self._make_image()

    def _make_image(self):
        surf = pygame.Surface((14, 14), pygame.SRCALPHA)
        pygame.draw.circle(surf, PALETTE["ink"], (7, 7), 7)
        pygame.draw.circle(surf, (0x9b, 0xe0, 0x6a), (7, 7), 5)
        pygame.draw.circle(surf, (0xd6, 0xf7, 0xb8), (5, 5), 2)
        return surf

    def update(self, dt):
        step = self.speed * dt
        self.x += self.nx * step
        self.y += self.ny * step
        self.traveled += step
        self.lifetime -= dt

    def render(self, screen, enemy_screen_x, enemy_screen_y, enemy_world_x, enemy_world_y):
        sx = enemy_screen_x + (self.x - enemy_world_x)
        sy = enemy_screen_y + (self.y - enemy_world_y)
        screen.blit(self.image, (sx - 7, sy - 7))
