"""武器原型（archetype）。

以前「加一把武器」= 新建一个 300 行的文件 + 改 4 个注册点。
现在武器只有 5 种行为原型，加武器 = 在 weapons_data 里加一段配置 + 一张图。

    projectile  单发/多发直线（飞刀）
    spread      扇形散射（霰弹、多重火球）—— 本质是 projectile 的多发，单独列出便于配表
    aura        以玩家为圆心的持续伤害（毒雾、圣光领域）
    orbit       环绕玩家的实体（旋转匕首、护身灵）
    beam        瞬发直线伤害（激光、闪电链）
"""
import math

import pygame

from .projectile import Projectile

TRAIL_COLORS = {
    "fire": (230, 120, 50),
    "ice": (140, 200, 235),
    "poison": (140, 200, 90),
    "thunder": (190, 150, 240),
    None: (200, 210, 230),
}


def _dir_to(weapon, enemies):
    return weapon.aim_direction(enemies)


class ProjectileArchetype:
    name = "projectile"

    def __init__(self, config):
        self.cfg = config or {}

    def update(self, weapon, dt, enemies):
        if enemies and weapon.can_attack():
            direction = weapon.aim_direction(enemies)
            if direction:
                weapon.attack_timer = 0
                self._fire(weapon, direction)

        for p in weapon.projectiles:
            p.update(dt, enemies)
        if any(p.dead for p in weapon.projectiles):
            weapon.projectiles = [p for p in weapon.projectiles if not p.dead]

    def _fire(self, weapon, direction):
        from .weapon_stats import WeaponStatType

        count = max(1, int(weapon.current_stats.get(WeaponStatType.PROJECTILES_PER_CAST, 1)))
        spread = float(weapon.current_stats.get(WeaponStatType.SPREAD_ANGLE, 0) or 0)
        base = math.atan2(direction[1], direction[0])

        if count == 1:
            angles = [base]
        else:
            step = math.radians(spread) / max(1, count - 1)
            start = base - math.radians(spread) / 2
            angles = [start + step * i for i in range(count)]

        for a in angles:
            weapon.projectiles.append(Projectile(
                weapon, weapon.player.world_x, weapon.player.world_y,
                math.cos(a), math.sin(a), weapon.current_stats, self.cfg))

        from ..resource_manager import resource_manager
        resource_manager.play_sound(weapon.fire_sound or "knife_throw")

    def render(self, weapon, screen, camera_x, camera_y):
        for p in weapon.projectiles:
            p.evolved = getattr(weapon, "evolved", False)
            p.render(screen, camera_x, camera_y)


AURA_COLORS = {
    "fire": (232, 122, 58),
    "ice": (150, 212, 244),
    "poison": (140, 200, 90),
    "thunder": (196, 158, 246),
}


class AuraArchetype:
    """以玩家为圆心的持续伤害区域。"""
    name = "aura"

    def __init__(self, config):
        self.cfg = config or {}
        self.pulse = 0.0

    def update(self, weapon, dt, enemies):
        from .weapon_stats import WeaponStatType

        self.pulse += dt
        radius = float(weapon.current_stats.get(WeaponStatType.RADIUS, 48))
        interval = 1.0 / max(0.2, float(weapon.current_stats.get(WeaponStatType.ATTACK_SPEED, 2.0)))
        weapon.tick_timer += dt
        if enemies and weapon.tick_timer >= interval:
            weapon.tick_timer = 0.0
            px, py = weapon.player.world_x, weapon.player.world_y
            hit_any = False
            for enemy in list(enemies):
                if not enemy.alive():
                    continue
                dx = enemy.rect.centerx - px
                dy = enemy.rect.centery - py
                if dx * dx + dy * dy <= (radius + enemy.rect.width / 2) ** 2:
                    weapon.deal_damage(enemy, weapon.current_stats.get(WeaponStatType.DAMAGE, 5), quiet=True)
                    hit_any = True
            if hit_any:
                from ..effects import fx
                color = self.cfg.get("color") or AURA_COLORS.get(
                    getattr(weapon, "element", None), (140, 200, 90))
                fx.spawn_particles(px, py, color, 4, 70, (1, 2), (0.2, 0.4))

    def render(self, weapon, screen, camera_x, camera_y):
        from .weapon_stats import WeaponStatType

        radius = int(weapon.current_stats.get(WeaponStatType.RADIUS, 48))
        cx = int(weapon.player.world_x - camera_x + screen.get_width() // 2)
        cy = int(weapon.player.world_y - camera_y + screen.get_height() // 2)
        color = self.cfg.get("color") or AURA_COLORS.get(
            getattr(weapon, "element", None), (140, 200, 90))
        surf = pygame.Surface((radius * 2 + 4, radius * 2 + 4), pygame.SRCALPHA)
        wobble = int(2 * math.sin(self.pulse * 6))
        pygame.draw.circle(surf, color + (22,), (radius + 2, radius + 2), radius + wobble)
        pygame.draw.circle(surf, color + (90,), (radius + 2, radius + 2), radius + wobble, 2)
        screen.blit(surf, (cx - radius - 2, cy - radius - 2))


class OrbitArchetype:
    """环绕玩家的实体，碰到敌人造成伤害。"""
    name = "orbit"

    def __init__(self, config):
        self.cfg = config or {}
        self.angle = 0.0
        self.cooldowns = {}   # (id(enemy)) -> 剩余冷却

    def update(self, weapon, dt, enemies):
        from .weapon_stats import WeaponStatType

        count = max(1, int(weapon.current_stats.get(WeaponStatType.PROJECTILES_PER_CAST, 1)))
        radius = float(self.cfg.get("orbit_radius", 44))
        speed = float(self.cfg.get("orbit_speed", 2.6))
        self.angle = (self.angle + speed * dt) % math.tau

        for key in list(self.cooldowns):
            self.cooldowns[key] -= dt
            if self.cooldowns[key] <= 0:
                del self.cooldowns[key]

        px, py = weapon.player.world_x, weapon.player.world_y
        blade_hit = 9
        for i in range(count):
            a = self.angle + math.tau * i / count
            bx = px + math.cos(a) * radius
            by = py + math.sin(a) * radius
            for enemy in list(enemies):
                if not enemy.alive() or id(enemy) in self.cooldowns:
                    continue
                if math.hypot(enemy.rect.centerx - bx, enemy.rect.centery - by) < \
                        enemy.rect.width / 2 + blade_hit:
                    weapon.deal_damage(enemy, weapon.current_stats.get(WeaponStatType.DAMAGE, 10))
                    self.cooldowns[id(enemy)] = 0.35

    def render(self, weapon, screen, camera_x, camera_y):
        from ..resource_manager import resource_manager
        from .weapon_stats import WeaponStatType

        count = max(1, int(weapon.current_stats.get(WeaponStatType.PROJECTILES_PER_CAST, 1)))
        radius = float(self.cfg.get("orbit_radius", 44))
        img = resource_manager.load_image(self.cfg["sprite"])
        px = weapon.player.world_x - camera_x + screen.get_width() // 2
        py = weapon.player.world_y - camera_y + screen.get_height() // 2
        for i in range(count):
            a = self.angle + math.tau * i / count
            bx = int(px + math.cos(a) * radius)
            by = int(py + math.sin(a) * radius)
            rotated = pygame.transform.rotate(img, -math.degrees(a) - 90)
            screen.blit(rotated, (bx - rotated.get_width() // 2,
                                  by - rotated.get_height() // 2))


class BeamArchetype:
    """瞬发直线伤害。"""
    name = "beam"

    def __init__(self, config):
        self.cfg = config or {}
        self.beams = []   # [(x1,y1,x2,y2,life,color)]

    def update(self, weapon, dt, enemies):
        from .weapon_stats import WeaponStatType

        for i in range(len(self.beams) - 1, -1, -1):
            b = self.beams[i]
            self.beams[i] = (b[0], b[1], b[2], b[3], b[4] - dt, b[5])
            if b[4] - dt <= 0:
                self.beams.pop(i)

        if not enemies or not weapon.can_attack():
            return
        direction = weapon.aim_direction(enemies)
        if not direction:
            return
        weapon.attack_timer = 0

        px, py = weapon.player.world_x, weapon.player.world_y
        reach = float(weapon.current_stats.get(WeaponStatType.RANGE,
                                       self.cfg.get("range", 320)))
        x2, y2 = px + direction[0] * reach, py + direction[1] * reach
        width = float(self.cfg.get("width", 10))
        self.beams.append((px, py, x2, y2, 0.12, self.cfg.get("color", (190, 150, 240))))

        for enemy in list(enemies):
            if not enemy.alive():
                continue
            # 点到线段距离
            ex, ey = enemy.rect.centerx, enemy.rect.centery
            dx, dy = x2 - px, y2 - py
            length2 = dx * dx + dy * dy or 1
            t = max(0.0, min(1.0, ((ex - px) * dx + (ey - py) * dy) / length2))
            cx, cy = px + dx * t, py + dy * t
            if math.hypot(ex - cx, ey - cy) <= width / 2 + enemy.rect.width / 2:
                weapon.deal_damage(enemy, weapon.current_stats.get(WeaponStatType.DAMAGE, 20))

        from ..effects import fx
        fx.add_trauma(0.10)

    def render(self, weapon, screen, camera_x, camera_y):
        evolved = getattr(weapon, "evolved", False)
        for (x1, y1, x2, y2, life, color) in self.beams:
            a = max(0.0, min(1.0, life / 0.12))
            sx1 = int(x1 - camera_x + screen.get_width() // 2)
            sy1 = int(y1 - camera_y + screen.get_height() // 2)
            sx2 = int(x2 - camera_x + screen.get_width() // 2)
            sy2 = int(y2 - camera_y + screen.get_height() // 2)
            if evolved:
                # 进化后是「双层辉光 + 末端爆点」，一眼能看出不是原来那道
                glow = max(2, int(26 * a))
                pygame.draw.line(screen, tuple(int(c * 0.45) for c in color),
                                 (sx1, sy1), (sx2, sy2), glow)
                pygame.draw.line(screen, color, (sx1, sy1), (sx2, sy2), max(2, int(15 * a)))
                pygame.draw.line(screen, (255, 255, 255), (sx1, sy1), (sx2, sy2),
                                 max(2, int(7 * a)))
                if a > 0.35:
                    r = int(7 * a)
                    pygame.draw.circle(screen, (255, 255, 255), (sx2, sy2), r)
                    pygame.draw.circle(screen, color, (sx2, sy2), r + 3, 2)
            else:
                width = max(1, int(10 * a))
                pygame.draw.line(screen, color, (sx1, sy1), (sx2, sy2), width)
                pygame.draw.line(screen, (255, 255, 255), (sx1, sy1), (sx2, sy2),
                                 max(1, width // 3))


ARCHETYPES = {
    "projectile": ProjectileArchetype,
    "spread": ProjectileArchetype,
    "aura": AuraArchetype,
    "orbit": OrbitArchetype,
    "beam": BeamArchetype,
}


def create_archetype(name, config):
    cls = ARCHETYPES.get(name)
    if cls is None:
        raise ValueError(f"未知的武器原型: {name}")
    return cls(config)
