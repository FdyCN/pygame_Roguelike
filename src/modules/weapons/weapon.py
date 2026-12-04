"""武器基类。

现在它只做三件事：
  1. 从 weapons_data 读配置、按等级合并数值
  2. 把「怎么打」交给 archetype（projectile / spread / aura / orbit / beam）
  3. 提供统一的伤害入口 deal_damage（暴击 + 元素附着）

加一把武器 = weapons_data 加一段 + 一张图，不用再写类。
"""
import math
import os

import pygame

from ..effects import fx
from ..resource_manager import resource_manager
from .archetypes import create_archetype
from .weapon_stats import DEFAULT_WEAPON_STATS, WeaponStatType
from .weapons_data import get_weapon_base_stats, get_weapon_config

ELEMENT_BURST = {
    "fire": "images/effects/fire_burst.png",
    "ice": "images/effects/ice_burst.png",
    "poison": "images/effects/poison_burst.png",
    "thunder": "images/effects/thunder_burst.png",
}


class Weapon:
    # 暴击：基础 4%，每点幸运 +3%，上限 30%
    CRIT_BASE = 0.04
    CRIT_PER_LUCK = 0.03
    CRIT_CAP = 0.75
    CRIT_MULT = 2.0

    def __init__(self, player, weapon_type):
        self.player = player
        self.type = weapon_type

        config = get_weapon_config(weapon_type) or {}
        self.config = config
        self.name = config.get("name", weapon_type)
        self.archetype_name = config.get("archetype", "projectile")
        self.element = config.get("element")
        self.fire_sound = config.get("fire_sound")

        stats = get_weapon_base_stats(weapon_type)
        self.base_stats = stats.copy() if stats else DEFAULT_WEAPON_STATS.copy()
        self.current_stats = self.base_stats.copy()

        self.level = 1
        self.attack_timer = 0.0
        self.attack_interval = self._interval_from_stats(self.current_stats)
        self.tick_timer = 0.0

        self._damage_multiplier = getattr(player, "attack_power", 1.0)
        self.level_base_damage = self.base_stats.get(WeaponStatType.DAMAGE, 0)

        self.projectiles = []
        self.behavior = create_archetype(self.archetype_name, config.get(self.archetype_name)
                                         or config.get("projectile"))

        self.icon_path = config.get("icon_path")
        self.evolved = False
        self.special = None       # 进化后的独特机制（不是数值）

    def evolve(self, spec):
        """进化：名字/图标换掉，数值在一次满级基础上再抬一档。"""
        if self.evolved:
            return False
        self.evolved = True
        self.special = spec.get("special")
        self.name = spec.get("name", self.name)
        # 进化图标按「原图标的文件名」推导（frost_nova 用的是 nova.png）
        stem = os.path.basename(self.icon_path or "").rsplit(".", 1)[0]
        if stem:
            self.icon_path = f"images/ui/icons/{stem}_evo.png"

        mult = float(spec.get("damage_mult", 1.0))
        if mult != 1.0:
            self.current_stats[WeaponStatType.DAMAGE] = int(
                round(self.current_stats.get(WeaponStatType.DAMAGE, 0) * mult))
        # 进化后的伤害成为新基准，之后攻击力被动按这个基准重算
        self.level_base_damage = self.current_stats.get(WeaponStatType.DAMAGE, 0)

        for stat, value in spec.get("extra", {}).items():
            self.current_stats[stat] = value
        self.attack_interval = self._interval_from_stats(self.current_stats)
        return True

    # ---------------- 数值 ----------------

    @staticmethod
    def _interval_from_stats(stats):
        speed = stats.get(WeaponStatType.ATTACK_SPEED)
        if speed:
            return 1.0 / speed
        cd = stats.get(WeaponStatType.COOLDOWN)
        if cd:
            return float(cd)
        return 1.0

    def crit_chance(self):
        luck = getattr(self.player, "luck", 1.0) or 1.0
        bonus = getattr(self.player, "crit_chance", 0.0)
        return min(self.CRIT_CAP, self.CRIT_BASE + self.CRIT_PER_LUCK * max(0.0, luck - 1.0) + bonus)

    def roll_crit(self):
        import random

        return random.random() < self.crit_chance()

    def _apply_player_attack_power(self, attack_power=None):
        """攻击力加成：始终从「该等级的基准伤害」重算，不是在上次结果上再乘。"""
        if attack_power is not None:
            self._damage_multiplier = attack_power
        elif self.player is not None:
            self._damage_multiplier = getattr(self.player, "attack_power", 1.0)
        base = self.level_base_damage or self.base_stats.get(WeaponStatType.DAMAGE, 0)
        self.current_stats[WeaponStatType.DAMAGE] = int(round(base * self._damage_multiplier))

    def apply_effects(self, effects):
        for stat, value in effects.items():
            if stat == WeaponStatType.DAMAGE and not isinstance(value, dict):
                self.level_base_damage = value
            if stat in self.current_stats and isinstance(value, dict):
                if "multiply" in value:
                    self.current_stats[stat] *= value["multiply"]
                elif "add" in value:
                    self.current_stats[stat] += value["add"]
            else:
                self.current_stats[stat] = value

        self.attack_interval = self._interval_from_stats(self.current_stats)
        self._apply_player_attack_power()
        for p in self.projectiles:
            p.refresh_stats()

    # ---------------- 战斗 ----------------

    def can_attack(self):
        return self.attack_timer >= self.attack_interval

    def deal_damage(self, enemy, base_damage, crit=None, quiet=False):
        """所有伤害的唯一入口：掷暴击 → 扣血 → 挂元素 → 反应。"""
        if crit is None:
            crit = self.roll_crit()
        damage = base_damage * (self.CRIT_MULT if crit else 1.0)
        if self.element:
            # 元素亲和被动：只加成元素武器
            damage *= 1.0 + getattr(self.player, "element_power", 0.0)
            # 同元素抗性：火怪吃火伤 -30%，逼玩家换元素
            if getattr(enemy, "element", None) == self.element:
                damage *= 0.7
        dealt = enemy.take_damage(damage, crit=crit, quiet=quiet)
        if dealt and self.element:
            from ..elements import apply_element

            apply_element(enemy, self.element, self.player, source_damage=damage)
        return dealt

    def explode(self, x, y, radius, damage, enemies, exclude=None):
        """范围伤害 + 特效。"""
        for enemy in list(enemies or []):
            if enemy is exclude or not enemy.alive():
                continue
            dx = enemy.rect.centerx - x
            dy = enemy.rect.centery - y
            dist = math.hypot(dx, dy)
            if dist <= radius + enemy.rect.width / 2:
                falloff = max(0.35, 1.0 - dist / max(1.0, radius))
                self.deal_damage(enemy, int(damage * falloff))
        self.spawn_burst(x, y, radius)

    def spawn_burst(self, x, y, radius):
        fx.add_trauma(0.10)
        sprite = ELEMENT_BURST.get(self.element)
        if sprite:
            ExplosionBurst(sprite, x, y, radius)
        resource_manager.play_sound({
            "fire": "fireball_explode",
            "ice": "frost_nova_explode",
        }.get(self.element, "hit"))

    # ---------------- 索敌 ----------------

    def find_nearest_enemy(self, enemies, max_range=520.0):
        if not enemies:
            return None
        px = getattr(self.player, "world_x", 0)
        py = getattr(self.player, "world_y", 0)
        best, best_d2 = None, max_range * max_range
        for e in enemies:
            if hasattr(e, "alive") and not e.alive():
                continue
            dx = e.rect.centerx - px
            dy = e.rect.centery - py
            d2 = dx * dx + dy * dy
            if d2 < best_d2:
                best, best_d2 = e, d2
        return best

    def aim_direction(self, enemies):
        target = self.find_nearest_enemy(enemies)
        if target is not None:
            dx = target.rect.centerx - self.player.world_x
            dy = target.rect.centery - self.player.world_y
            dist = math.hypot(dx, dy)
            if dist > 1:
                return dx / dist, dy / dist
        return self.get_player_direction()

    def get_player_direction(self):
        direction_x = self.player.movement.direction.x
        direction_y = self.player.movement.direction.y
        if direction_x == 0 and direction_y == 0:
            direction_x = self.player.movement.last_movement_direction.x
            direction_y = self.player.movement.last_movement_direction.y
        magnitude = math.hypot(direction_x, direction_y)
        if magnitude > 0:
            direction_x /= magnitude
            direction_y /= magnitude
        return direction_x, direction_y

    # ---------------- 生命周期 ----------------

    def update(self, dt, enemies=None):
        self.attack_timer += dt
        self.behavior.update(self, dt, enemies or [])

    def get_projectiles(self):
        return self.projectiles

    def handle_collision(self, projectile, enemy, enemies=None):
        """Game 的碰撞循环调用这里。"""
        if hasattr(projectile, "on_hit"):
            return projectile.on_hit(enemy, enemies)
        return True

    def render(self, screen, camera_x, camera_y):
        self.behavior.render(self, screen, camera_x, camera_y)


class ExplosionBurst:
    """一次性爆炸动画。塞进 fx.explosions，由 fx 统一 update/render。"""

    def __init__(self, sprite_path, x, y, radius):
        sheet = resource_manager.load_image(sprite_path)
        count = max(1, sheet.get_width() // 64)
        frames = resource_manager.slice_frames(sprite_path, 64, 64, count)
        size = max(28, int(radius * 1.35))
        self.frames = [pygame.transform.scale(f, (size, size)) for f in frames]
        self.frame_dur = 0.028
        self.age = 0.0
        self.x = x
        self.y = y
        fx.explosions.append(self)

    @property
    def done(self):
        return self.age >= self.frame_dur * len(self.frames)

    def update(self, dt):
        self.age += dt

    def render(self, view, camera_x, camera_y):
        idx = int(self.age / self.frame_dur)
        if idx >= len(self.frames):
            return
        img = self.frames[idx]
        px = int(self.x - camera_x + view.get_width() // 2 - img.get_width() / 2)
        py = int(self.y - camera_y + view.get_height() // 2 - img.get_height() / 2)
        view.blit(img, (px, py))
