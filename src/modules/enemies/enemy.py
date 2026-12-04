import math

import pygame

from ..resource_manager import resource_manager
from ..effects import fx
from ..utils import PALETTE, create_outlined_sprite, get_shadow
from .enemy_config import get_enemy_config, skinned_animations

# 同一类型 + 同一缩放的帧只做一份，所有实例共享（避免 300 个敌人各持一份 Surface）
_FRAME_CACHE = {}
# 状态光晕缓存
_GLOW_CACHE = {}
# 受击白闪的透明度档位（0 = 不闪）
FLASH_LEVELS = (0, 70, 110, 140)


def _silhouette(surface, alpha):
    """把一帧做成纯白剪影，alpha 控制强度。"""
    mask = pygame.mask.from_surface(surface)
    return mask.to_surface(setcolor=(255, 255, 255, alpha), unsetcolor=(0, 0, 0, 0))


def _get_frames(enemy_type, scale, animations, element=None):
    key = (enemy_type, element, round(scale, 3))
    if key in _FRAME_CACHE:
        return _FRAME_CACHE[key]

    packed = {}
    for name, anim in animations.items():
        right, left = [], []
        mask_r, mask_l = [], []
        sil_r, sil_l = [], []
        for f in anim.frames:
            w = max(1, int(f.get_width() * scale))
            h = max(1, int(f.get_height() * scale))
            scaled = pygame.transform.scale(f, (w, h)) if (w, h) != f.get_size() else f
            # PixelFrog 原包的敌人精灵**本身朝左**（眼睛在身体左半边，已用像素重心核对过）。
            # 所以「朝右」要用翻转后的图，别搞反——搞反了就是怪倒着跑。
            flip = pygame.transform.flip(scaled, True, False)
            right.append(flip)
            left.append(scaled)
            mask_r.append(pygame.mask.from_surface(flip))
            mask_l.append(pygame.mask.from_surface(scaled))
            # 受击白闪：预先烘好 4 档白色剪影，运行时只 blit
            sil_r.append([_silhouette(flip, a) for a in FLASH_LEVELS])
            sil_l.append([_silhouette(scaled, a) for a in FLASH_LEVELS])
        packed[name] = {"R": right, "L": left, "MR": mask_r, "ML": mask_l,
                        "SR": sil_r, "SL": sil_l,
                        "dur": anim.frame_duration}
    _FRAME_CACHE[key] = packed
    return packed


def _get_glow(color, size):
    key = (color, size)
    if key in _GLOW_CACHE:
        return _GLOW_CACHE[key]
    w, h = size
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    steps = 6
    for i in range(steps, 0, -1):
        alpha = int(70 * (i / steps) ** 2)
        rw = int(w * i / steps)
        rh = int(h * i / steps)
        layer = pygame.Surface((rw, rh), pygame.SRCALPHA)
        pygame.draw.ellipse(layer, color + (alpha,), (0, 0, rw, rh))
        surf.blit(layer, ((w - rw) // 2, (h - rh) // 2))
    _GLOW_CACHE[key] = surf
    return surf


class Enemy(pygame.sprite.Sprite):
    """敌人基类：贴图、状态效果、血条、受伤表现都在这里。

    子类只需要覆盖 attack()，不需要再写一份 load_animations()。
    """

    def __init__(self, x, y, enemy_type, difficulty="normal", level=1, scale=None,
                 element=None):
        super().__init__()

        self.type = enemy_type
        self.element = element          # 这个敌人的元素属性（抗同元素伤害）
        self.element_mark = None        # 玩家挂上的元素标记
        self.element_timer = 0.0
        self.reaction_cooldown = 0.0
        self.config = get_enemy_config(enemy_type, difficulty, level)

        self.health = self.config["health"]
        self.max_health = self.config["health"]
        self.damage = self.config["damage"]
        self.speed = self.config["speed"]
        self.base_speed = self.speed
        self.score_value = self.config["score_value"]
        self.elite = self.config.get("elite", False)
        self.scale = scale if scale is not None else self.config.get("scale", 1.0)

        animations = skinned_animations(self.config["animations"], element)
        self.animations = resource_manager.load_animation_set(animations)
        self.frames = _get_frames(enemy_type, self.scale, self.animations, element)

        self.current_animation = "appear" if "appear" in self.frames else "idle"
        self.anim_timer = 0.0
        self.anim_index = 0
        self.facing_right = False

        fw, fh = self.config.get("frame", (32, 32))
        self.rect = pygame.Rect(0, 0, int(fw * self.scale), int(fh * self.scale))
        self.rect.center = (int(x), int(y))

        self._alive = True
        self.anchor = None            # 设了就往固定点走（合围圈收缩用）
        self.status_pop_timer = 0.0   # 状态文字的节流
        self.blocking = self.config.get("blocking", False)
        self.damage_taken_mult = self.config.get("damage_taken_mult", 1.0)
        self.spawn_anim_left = 0.0
        if self.current_animation == "appear":
            anim = self.animations["appear"]
            self.spawn_anim_left = anim.frame_duration * len(anim.frames)

        self.attack_cooldown = 0.0
        self.attack_cooldown_time = self.config.get("attack_cooldown", 0.5)
        self.has_damaged_player = False

        self.hurt_timer = 0.0
        self.hurt_duration = 0.18

        self.invincible = False
        self.invincible_timer = 0.0
        self.invincible_duration = 0.12

        self.status_effects = {}
        self.original_speed = self.speed

        self.burn_flash_timer = 0.0
        self.burn_flash_duration = 0.15

        self.flash = 0.0

        self.show_outline = False
        self.outline_color = (0, 255, 0)
        self.outline_thickness = 1

        self.image = self.frames[self.current_animation]["R"][0]
        self.mask = self.frames[self.current_animation]["MR"][0]

    # ---------------- 状态效果 ----------------

    def _pop_status(self, text, color):
        """状态文字：同一个敌人 1.2 秒内只跳一次，不然满屏都是字。"""
        if self.status_pop_timer > 0:
            return
        self.status_pop_timer = 1.2
        fx.add_pop(text, self.rect.centerx, self.rect.top - 4, color, 18)

    def apply_burn_effect(self, damage_per_second, duration):
        eff = self.status_effects.get("burn")
        if eff:
            eff["duration"] = max(eff["duration"], duration)
            eff["damage_per_sec"] = max(eff["damage_per_sec"], damage_per_second)
        else:
            self._pop_status("灼烧", (255, 150, 70))
            self.status_effects["burn"] = {
                "duration": duration,
                "damage_per_sec": damage_per_second,
                "timer": 0.0,
                "total_timer": 0.0,
            }

    def apply_poison_effect(self, damage_per_second, duration):
        eff = self.status_effects.get("poison")
        if eff:
            eff["duration"] = max(eff["duration"], duration)
            eff["damage_per_sec"] = max(eff["damage_per_sec"], damage_per_second)
        else:
            self._pop_status("中毒", (150, 220, 100))
            self.status_effects["poison"] = {
                "duration": duration,
                "damage_per_sec": damage_per_second,
                "timer": 0.0,
                "total_timer": 0.0,
            }

    def apply_slow_effect(self, slow_percent, duration):
        eff = self.status_effects.get("slow")
        if eff:
            eff["duration"] = max(eff["duration"], duration)
            if slow_percent > eff["slow_percent"]:
                eff["slow_percent"] = slow_percent
                self.speed = self.base_speed * (1 - slow_percent)
        else:
            # 减速幅度够大就叫「冻结」，读起来更爽
            if float(slow_percent) >= 0.7:
                self._pop_status("冻结", (200, 235, 255))
            else:
                self._pop_status("减速", (140, 200, 235))
            self.status_effects["slow"] = {
                "duration": duration,
                "slow_percent": slow_percent,
                "timer": 0.0,
            }
            self.speed = self.base_speed * (1 - slow_percent)

    def update_status_effects(self, dt):
        if self.status_pop_timer > 0:
            self.status_pop_timer = max(0.0, self.status_pop_timer - dt)

        if self.flash > 0:
            self.flash = max(0.0, self.flash - dt)

        if self.burn_flash_timer > 0:
            self.burn_flash_timer = max(0.0, self.burn_flash_timer - dt)

        if "burn" in self.status_effects:
            eff = self.status_effects["burn"]
            eff["total_timer"] += dt
            eff["timer"] += dt
            if eff["timer"] >= 0.5:
                self.health -= eff["damage_per_sec"] * 0.5
                eff["timer"] = 0.0
                self.burn_flash_timer = self.burn_flash_duration
                if self.health <= 0 and self._alive:
                    self.die()
            if eff["total_timer"] >= eff["duration"]:
                del self.status_effects["burn"]

        if "poison" in self.status_effects:
            eff = self.status_effects["poison"]
            eff["total_timer"] += dt
            eff["timer"] += dt
            if eff["timer"] >= 0.5:
                self.health -= eff["damage_per_sec"] * 0.5
                eff["timer"] = 0.0
                if self.health <= 0 and self._alive:
                    self.die()
            if eff["total_timer"] >= eff["duration"]:
                del self.status_effects["poison"]

        if "slow" in self.status_effects:
            eff = self.status_effects["slow"]
            eff["timer"] += dt
            if eff["timer"] >= eff["duration"]:
                self.speed = self.base_speed
                del self.status_effects["slow"]

        # 元素标记 / 反应冷却
        if self.element_timer > 0:
            self.element_timer -= dt
            if self.element_timer <= 0:
                self.element_mark = None
        if self.reaction_cooldown > 0:
            self.reaction_cooldown = max(0.0, self.reaction_cooldown - dt)

    # ---------------- 生命周期 ----------------

    def die(self):
        """统一的死亡入口：只标记，由 EnemyManager 统一收尸 + 掉落。"""
        if not self._alive:
            return
        self._alive = False
        resource_manager.play_sound("enemy_death")

    def alive(self):
        return self._alive and self.health > 0

    def kill(self):
        self._alive = False
        super().kill()

    # ---------------- 更新 ----------------

    def update(self, dt, player):
        self.update_status_effects(dt)

        if self.invincible:
            self.invincible_timer -= dt
            if self.invincible_timer <= 0:
                self.invincible = False
                self.invincible_timer = 0.0

        if self.spawn_anim_left > 0:
            self.spawn_anim_left -= dt
            if self.spawn_anim_left <= 0:
                self.set_animation("idle")

        if self.hurt_timer > 0:
            self.hurt_timer -= dt
            if self.hurt_timer <= 0:
                self.set_animation("walk")

        if self.spawn_anim_left <= 0:
            self._move(dt, player)

        self.update_animation(dt)
        self.update_image()

    def _move(self, dt, player):
        """追击（合围时改成向锚点收拢）。BOSS 会覆写这个方法来加冲锋。"""
        if self.anchor is not None:
            tx, ty = self.anchor
            if math.hypot(tx - self.rect.centerx, ty - self.rect.centery) < 70:
                self.anchor = None    # 圈收拢到位，转为正常追击
                tx, ty = player.world_x, player.world_y
        else:
            tx, ty = player.world_x, player.world_y
        dx = tx - self.rect.centerx
        dy = ty - self.rect.centery
        dist = math.hypot(dx, dy)
        if dist > 1:
            self.facing_right = dx > 0
            self.rect.x += int(dx / dist * self.speed * dt)
            self.rect.y += int(dy / dist * self.speed * dt)
            if self.hurt_timer <= 0:
                self.set_animation("walk")

    def set_animation(self, name):
        if name not in self.frames or name == self.current_animation:
            return
        self.current_animation = name
        self.anim_index = 0
        self.anim_timer = 0.0

    def update_animation(self, dt):
        if self.current_animation not in self.frames:
            return
        data = self.frames[self.current_animation]
        frames = data["R"]
        if len(frames) <= 1:
            return
        self.anim_timer += dt
        while self.anim_timer >= data["dur"]:
            self.anim_timer -= data["dur"]
            self.anim_index = (self.anim_index + 1) % len(frames)

    def update_image(self):
        data = self.frames.get(self.current_animation)
        if not data:
            return
        side = "R" if self.facing_right else "L"
        idx = self.anim_index % len(data[side])
        self.image = data[side][idx]
        self.mask = data["M" + side][idx]

    # ---------------- 伤害 ----------------

    def take_damage(self, amount, crit=False, quiet=False):
        """返回实际造成的伤害（0 表示没打中/无敌）。"""
        if self.invincible:
            return 0
        amount *= self.damage_taken_mult
        self.health -= amount
        self.invincible = True
        self.invincible_timer = self.invincible_duration
        self.hurt_timer = self.hurt_duration
        self.set_animation("hurt")
        resource_manager.play_sound("enemy_hit")
        fx.hit_enemy(self, amount, crit, quiet=quiet)
        if self.health <= 0:
            self.die()
        return amount

    def attack_player(self, player):
        return self.attack(player, 0.016)

    def attack(self, player, dt):
        return self.melee_attack(player)

    def melee_attack(self, player):
        dx = player.world_x - self.rect.centerx
        dy = player.world_y - self.rect.centery
        dist = math.hypot(dx, dy)
        reach = self.rect.width / 2 + player.rect.width / 2
        if dist >= reach:
            return False

        # 铁壁：把玩家顶回去，形成真正的「墙」——不打出缺口就出不去
        if self.blocking and dist > 0.01:
            push = reach - dist + 1
            player.world_x += dx / dist * push
            player.world_y += dy / dist * push
            bounds = getattr(player.movement, "boundaries", None)
            if bounds:
                player.world_x = max(bounds[0], min(player.world_x, bounds[2]))
                player.world_y = max(bounds[1], min(player.world_y, bounds[3]))
            # 只改世界坐标，rect 由 Player.update / sync_rect 跟着同步
            player.sync_rect()

        return player.take_damage(self.damage)

    # ---------------- 渲染 ----------------

    def toggle_outline(self, show=None, color=None, thickness=None):
        self.show_outline = (not self.show_outline) if show is None else show
        if color is not None:
            self.outline_color = color
        if thickness is not None:
            self.outline_thickness = thickness

    def render(self, screen, screen_x, screen_y):
        rect = self.image.get_rect()
        rect.center = (int(screen_x), int(screen_y))

        # 状态光晕（比每帧重建 mask 便宜得多）
        glow_status = None
        if "burn" in self.status_effects:
            glow_status = (255, 120, 40)
        elif "poison" in self.status_effects:
            glow_status = (130, 220, 90)
        elif "slow" in self.status_effects:
            glow_status = (80, 150, 255)
        if glow_status is not None:
            color = glow_status
            glow = _get_glow(color, (rect.width + 12, rect.height + 12))
            screen.blit(glow, (rect.centerx - glow.get_width() // 2,
                               rect.centery - glow.get_height() // 2))

        shadow = get_shadow(max(14, int(rect.width * 0.7)), max(5, int(rect.width * 0.22)))
        screen.blit(shadow, (rect.centerx - shadow.get_width() // 2,
                             rect.bottom - shadow.get_height() // 2 - 2))

        data = self.frames.get(self.current_animation)
        if self.flash > 0 and data:
            side = "S" + ("R" if self.facing_right else "L")
            level = min(len(FLASH_LEVELS) - 1,
                        max(1, int(round(self.flash / 0.06 * (len(FLASH_LEVELS) - 1)))))
            idx = self.anim_index % len(data["R"])
            screen.blit(self.image, rect)
            screen.blit(data[side][idx][level], rect)
        elif self.show_outline:
            outlined = create_outlined_sprite(self, outline_color=self.outline_color,
                                              outline_thickness=self.outline_thickness)
            screen.blit(outlined, rect)
        else:
            screen.blit(self.image, rect)

        # 血条：只在掉血后显示，精英怪常显
        if self.health < self.max_health or self.elite:
            w = max(20, rect.width)
            h = 4 if not self.elite else 5
            bx = rect.centerx - w // 2
            by = rect.top - (8 if not self.elite else 11)
            ratio = max(0.0, min(1.0, self.health / self.max_health))
            pygame.draw.rect(screen, PALETTE["hp_dark"], (bx - 1, by - 1, w + 2, h + 2))
            pygame.draw.rect(screen, PALETTE["ink"], (bx, by, w, h))
            if ratio > 0:
                pygame.draw.rect(screen, PALETTE["hp"], (bx, by, int(w * ratio), h))
