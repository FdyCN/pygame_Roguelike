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

from .weapon_stats import WeaponStatType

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
            p.special = getattr(weapon, "special", None)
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
        # 剑阵：第二圈反向转，半径略大，视觉上就是「双环」
        rings = [(self.angle, radius)]
        if getattr(weapon, "special", None) == "double_orbit":
            rings.append((-self.angle * 0.85, radius * 1.45))
        for ring_angle, ring_radius in rings:
            for i in range(count):
                a = ring_angle + math.tau * i / count
                bx = px + math.cos(a) * ring_radius
                by = py + math.sin(a) * ring_radius
                for enemy in list(enemies):
                    if not enemy.alive() or id(enemy) in self.cooldowns:
                        continue
                    if math.hypot(enemy.rect.centerx - bx, enemy.rect.centery - by) > \
                            blade_hit + enemy.rect.width / 2:
                        continue
                    weapon.deal_damage(enemy, weapon.current_stats.get(WeaponStatType.DAMAGE, 10))
                    self.cooldowns[id(enemy)] = 0.18
    def render(self, weapon, screen, camera_x, camera_y):
        from ..resource_manager import resource_manager
        from .weapon_stats import WeaponStatType

        count = max(1, int(weapon.current_stats.get(WeaponStatType.PROJECTILES_PER_CAST, 1)))
        radius = float(self.cfg.get("orbit_radius", 44))
        img = resource_manager.load_image(self.cfg["sprite"])
        rings = [(self.angle, radius)]
        if getattr(weapon, "special", None) == "double_orbit":
            rings.append((-self.angle * 0.85, radius * 1.45))
        px = weapon.player.world_x - camera_x + screen.get_width() // 2
        py = weapon.player.world_y - camera_y + screen.get_height() // 2
        for i in range(count):
            a = self.angle + math.tau * i / count
            bx = int(px + math.cos(a) * radius)
            by = int(py + math.sin(a) * radius)
            rotated = pygame.transform.rotate(img, -math.degrees(a) - 90)
            screen.blit(rotated, (bx - rotated.get_width() // 2,
                                  by - rotated.get_height() // 2))


# 光束起笔的留白：从玩家中心往外让出这么远，玩家才看得见自己
BEAM_GAP = 26


class BeamArchetype:
    """瞬发直线伤害。"""
    name = "beam"

    def __init__(self, config):
        self.cfg = config or {}
        self.beams = []   # [(x1,y1,x2,y2,life,color)]
        self.sweeps = []  # 进化「天罚」：绕玩家扫一圈的光束

    def update(self, weapon, dt, enemies):
        from .weapon_stats import WeaponStatType

        for i in range(len(self.beams) - 1, -1, -1):
            b = self.beams[i]
            self.beams[i] = (b[0], b[1], b[2], b[3], b[4] - dt, b[5])
            if b[4] - dt <= 0:
                self.beams.pop(i)

        # 扫射推进：每一帧扫过一个角度，扫到哪打到哪
        self._update_sweeps(weapon, dt, enemies)

        if not enemies or not weapon.can_attack():
            return
        direction = weapon.aim_direction(enemies)
        if not direction:
            return
        weapon.attack_timer = 0

        if getattr(weapon, "special", None) == "sweep_beam":
            self._start_sweep(weapon, direction)
            return
        if getattr(weapon, "special", None) == "radial_beams":
            self._fire_radial(weapon, direction, enemies)
            return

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

    # ---------------- 进化机制 ----------------

    def _start_sweep(self, weapon, direction):
        """天罚：两道 180° 光束，从瞄准方向开始绕着玩家扫 360°。"""
        start = math.atan2(direction[1], direction[0])
        self.sweeps.append({
            "angle": start,
            "end": start + math.tau,
            "radius": float(weapon.current_stats.get(WeaponStatType.RANGE, 420)),
            "hit": set(),
            "life": 0.55,
            "total": 0.55,
            "color": self.cfg.get("color", (190, 150, 240)),
        })
        from ..effects import fx
        fx.add_flash(0.10, (200, 180, 255))

    def _update_sweeps(self, weapon, dt, enemies):
        if not self.sweeps:
            return
        for sw in list(self.sweeps):
            step = (sw["end"] - sw["angle"]) * (dt / max(0.01, sw["life"]))
            prev = sw["angle"]
            sw["angle"] += step
            sw["life"] -= dt
            px, py = weapon.player.world_x, weapon.player.world_y
            dmg = weapon.current_stats.get(WeaponStatType.DAMAGE, 20)
            for enemy in list(enemies):
                if not enemy.alive() or id(enemy) in sw["hit"]:
                    continue
                ex, ey = enemy.rect.centerx, enemy.rect.centery
                dist = math.hypot(ex - px, ey - py)
                if dist > sw["radius"]:
                    continue
                ang = math.atan2(ey - py, ex - px)
                # 光束是「两条对穿」的，所以角度差要按 180° 折叠
                for base in (sw["angle"], sw["angle"] + math.pi):
                    if self._angle_between(ang, prev, base) or self._angle_close(ang, base, 0.16):
                        sw["hit"].add(id(enemy))
                        weapon.deal_damage(enemy, dmg)
                        break
            if sw["life"] <= 0:
                self.sweeps.remove(sw)

    @staticmethod
    def _angle_between(ang, a, b):
        """ang 是否落在 a→b 这段扫过的弧里（弧度，允许绕圈）。"""
        def norm(x):
            return x % math.tau
        a, b, ang = norm(a), norm(b), norm(ang)
        if a <= b:
            return a - 0.02 <= ang <= b + 0.02
        return ang >= a - 0.02 or ang <= b + 0.02

    @staticmethod
    def _angle_close(ang, b, tol):
        d = abs((ang - b + math.pi) % math.tau - math.pi)
        return d <= tol

    def _fire_radial(self, weapon, direction, enemies):
        """焚天 / 极寒射线：三道 120° 的光束同时射出。"""
        px, py = weapon.player.world_x, weapon.player.world_y
        reach = float(weapon.current_stats.get(WeaponStatType.RANGE, 400))
        base = math.atan2(direction[1], direction[0])
        color = self.cfg.get("color", (190, 150, 240))
        dmg = weapon.current_stats.get(WeaponStatType.DAMAGE, 20)
        width = float(self.cfg.get("width", 10))
        for i in range(3):
            ang = base + math.tau * i / 3
            x2 = px + math.cos(ang) * reach
            y2 = py + math.sin(ang) * reach
            self.beams.append((px, py, x2, y2, 0.14, color))
            for enemy in list(enemies):
                if not enemy.alive():
                    continue
                ex, ey = enemy.rect.centerx, enemy.rect.centery
                dx, dy = x2 - px, y2 - py
                length2 = dx * dx + dy * dy or 1
                t = max(0.0, min(1.0, ((ex - px) * dx + (ey - py) * dy) / length2))
                cx, cy = px + dx * t, py + dy * t
                if math.hypot(ex - cx, ey - cy) <= width / 2 + enemy.rect.width / 2:
                    weapon.deal_damage(enemy, dmg)

    def render(self, weapon, screen, camera_x, camera_y):
        evolved = getattr(weapon, "evolved", False)
        for sw in self.sweeps:
            px, py = weapon.player.world_x, weapon.player.world_y
            sx = int(px - camera_x + screen.get_width() // 2)
            sy = int(py - camera_y + screen.get_height() // 2)
            a = max(0.0, min(1.0, sw["life"] / max(0.01, sw["total"])))
            r = int(sw["radius"])
            color = sw["color"]
            for base in (sw["angle"], sw["angle"] + math.pi):
                # 两段都从玩家外侧起笔，中间留空——玩家不能被自己的特效糊住
                ox = sx + math.cos(base) * BEAM_GAP
                oy = sy + math.sin(base) * BEAM_GAP
                ex = sx + math.cos(base) * r
                ey = sy + math.sin(base) * r
                pygame.draw.line(screen, tuple(int(c * 0.5) for c in color),
                                 (ox, oy), (ex, ey), max(2, int(22 * a)))
                pygame.draw.line(screen, color, (ox, oy), (ex, ey), max(2, int(13 * a)))
                pygame.draw.line(screen, (255, 255, 255), (ox, oy), (ex, ey), max(1, int(5 * a)))
                # 起笔处点一个小光点，看起来像"从身上射出去"
                pygame.draw.circle(screen, color, (int(ox), int(oy)), max(2, int(6 * a)))
        for (x1, y1, x2, y2, life, color) in self.beams:
            a = max(0.0, min(1.0, life / 0.12))
            # 起点往外推 BEAM_GAP，露出玩家
            vx, vy = x2 - x1, y2 - y1
            vlen = math.hypot(vx, vy) or 1.0
            x1 = x1 + vx / vlen * BEAM_GAP
            y1 = y1 + vy / vlen * BEAM_GAP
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
