"""通用投射物 + 爆炸。

原来飞刀/火球/冰锥各写了一个投射物类（三个文件共 860 行，大量重复），
现在统一成这一个，靠 weapons_data 里的配置区分行为：

    'projectile': {
        'sprite': 'images/projectiles/knife.png',
        'spin': True,        # 按飞行方向旋转（刀具）
        'homing': False,     # 追踪目标
        'explode': False,    # 命中后爆炸
        'trail': False,      # 拖尾粒子
    }
"""
import math

import pygame

from ..resource_manager import resource_manager


class Projectile:
    """一个会飞的东西。所有武器共用。"""

    __slots__ = (
        "weapon", "world_x", "world_y", "nx", "ny", "speed", "damage",
        "lifetime", "base_image", "image", "rect", "hit_ids",
        "pierce_left", "pierce_reduction", "homing", "target", "explode",
        "explosion_radius", "element", "dead", "trail_timer", "spin", "angle",
        "evolved", "special", "returning", "spawned", "_half_life",
    )

    def __init__(self, weapon, x, y, nx, ny, stats, config):
        self.weapon = weapon
        self.world_x = float(x)
        self.world_y = float(y)
        self.nx = float(nx)
        self.ny = float(ny)

        from .weapon_stats import WeaponStatType

        self.damage = stats.get(WeaponStatType.DAMAGE, 10)
        self.speed = float(stats.get(WeaponStatType.PROJECTILE_SPEED, 300))
        self.lifetime = float(stats.get(WeaponStatType.LIFETIME, 3.0))
        self.pierce_left = (int(stats.get(WeaponStatType.MAX_PENETRATION, 0))
                            if stats.get(WeaponStatType.CAN_PENETRATE) else 0)
        self.pierce_reduction = float(stats.get(WeaponStatType.PENETRATION_DAMAGE_REDUCTION, 0.0))

        self.homing = bool(config.get("homing", False))
        self.explode = bool(config.get("explode", False))
        self.explosion_radius = float(stats.get(WeaponStatType.EXPLOSION_RADIUS, 60))
        self.spin = bool(config.get("spin", False))
        self.element = weapon.element

        self.evolved = False
        self.special = None
        self.returning = False     # 千刃/处刑：飞到尽头往回折
        self.spawned = False       # 炼狱：分裂标记，避免无限分裂
        self._half_life = float(config.get("lifetime", 1.2)) * 0.5
        self.target = None
        self.hit_ids = set()
        self.dead = False
        self.trail_timer = 0.0
        self.angle = 0.0

        self.base_image = resource_manager.load_image(config["sprite"])
        self.image = self.base_image
        self.rect = self.image.get_rect(center=(int(x), int(y)))
        if self.spin:
            self._face()

    def refresh_stats(self):
        """提级后让空中的弹体也吃到新数值（避免"升级了但飞着的还是旧伤害"）。"""
        from .weapon_stats import WeaponStatType

        stats = self.weapon.current_stats
        self.damage = stats.get(WeaponStatType.DAMAGE, self.damage)
        self.pierce_reduction = float(stats.get(
            WeaponStatType.PENETRATION_DAMAGE_REDUCTION, self.pierce_reduction))

    def _face(self):
        angle = math.degrees(math.atan2(self.ny, self.nx))
        self.angle = angle
        self.image = pygame.transform.rotate(self.base_image, -angle)

    def update(self, dt, enemies):
        if self.dead:
            return

        if self.homing:
            self._steer(dt, enemies)
        if self.spin:
            self._face()

        self.world_x += self.nx * self.speed * dt
        self.world_y += self.ny * self.speed * dt
        self.rect.center = (int(self.world_x), int(self.world_y))

        if self.special == "boomerang" and not self.returning and self.lifetime <= self._half_life:
            self.returning = True
            self.hit_ids.clear()          # 折返可以再打一次
            self.nx, self.ny = -self.nx, -self.ny
        self.lifetime -= dt
        if self.lifetime <= 0:
            self.dead = True

    def _steer(self, dt, enemies):
        # 目标死了就换一个最近
        if self.target is None or (hasattr(self.target, "alive") and not self.target.alive()):
            self.target = self.weapon.find_nearest_enemy(enemies)
        if self.target is None:
            return
        dx = self.target.rect.centerx - self.world_x
        dy = self.target.rect.centery - self.world_y
        dist = math.hypot(dx, dy)
        if dist < 1:
            return
        tx, ty = dx / dist, dy / dist
        # 转向插值，避免瞬间掉头
        turn = min(1.0, 8.0 * dt)
        self.nx += (tx - self.nx) * turn
        self.ny += (ty - self.ny) * turn
        norm = math.hypot(self.nx, self.ny) or 1.0
        self.nx /= norm
        self.ny /= norm

    def _split(self):
        """炼狱：炸开之后分出 3 个更小的火球继续飞。"""
        import math
        for i in range(3):
            angle = math.tau * i / 3 + 0.4
            child = Projectile(
                self.weapon, self.world_x, self.world_y,
                {"speed": self.speed * 0.85, "damage": int(self.damage * 0.45),
                 "lifetime": 0.9, "image": self.base_image,
                 "explode": False, "element": self.element},
            )
            child.nx, child.ny = math.cos(angle), math.sin(angle)
            child.special = None
            child.spawned = True
            self.weapon.projectiles.append(child)

    def kill(self):
        """和 pygame Sprite 的接口对齐，Game 里统一调 kill()。"""
        self.dead = True

    def on_hit(self, enemy, enemies):
        """命中一个敌人。返回 True 表示弹体该消失。"""
        if self.dead or id(enemy) in self.hit_ids:
            return False
        self.hit_ids.add(id(enemy))

        if self.explode:
            self.weapon.explode(self.world_x, self.world_y, self.explosion_radius,
                                self.damage, enemies, exclude=enemy)
            self.weapon.deal_damage(enemy, self.damage)
            if self.special == "split_burst" and not self.spawned:
                self.spawned = True
                self._split()
            self.dead = True
            return True

        self.weapon.deal_damage(enemy, self.damage)

        # 雷暴：命中后向附近两个敌人跳一次电弧
        if self.special == "chain_bolt" and not self.returning:
            self.returning = True          # 一次弹体只连锁一次
            import math
            near = [e for e in enemies
                    if e.alive() and e is not enemy
                    and math.hypot(e.rect.centerx - enemy.rect.centerx,
                                   e.rect.centery - enemy.rect.centery) <= 110]
            near.sort(key=lambda e: math.hypot(e.rect.centerx - enemy.rect.centerx,
                                               e.rect.centery - enemy.rect.centery))
            from ..effects import fx
            for other in near[:2]:
                self.weapon.deal_damage(other, int(self.damage * 0.6))
                fx.add_pop("感电", other.rect.centerx, other.rect.top - 6,
                           (190, 220, 255), 16, cooldown=0.6)

        if self.pierce_left > 0:
            self.pierce_left -= 1
            self.damage *= (1 - self.pierce_reduction)
            return False

        self.dead = True
        return True

    def render(self, screen, camera_x, camera_y):
        if getattr(self, "evolved", False):
            img = pygame.transform.scale(self.image, (int(self.image.get_width() * 1.35),
                                                      int(self.image.get_height() * 1.35)))
            sx = int(self.world_x - camera_x + screen.get_width() // 2)
            sy = int(self.world_y - camera_y + screen.get_height() // 2)
            screen.blit(img, img.get_rect(center=(sx, sy)))
            return
        px = int(self.world_x - camera_x + screen.get_width() // 2)
        py = int(self.world_y - camera_y + screen.get_height() // 2)
        screen.blit(self.image, (px - self.image.get_width() // 2,
                                 py - self.image.get_height() // 2))
