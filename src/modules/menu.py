import random

import pygame

from .resource_manager import resource_manager
from .utils import PALETTE, draw_panel, render_text
from .upgrade_system import WeaponUpgradeLevel
from .weapons.evolution import EvolutionOption
from .menus.widgets import OptionList, dim

STAT_LABELS = {
    "max_health": "生命上限",
    "health": "生命",
    "speed": "移动速度",
    "defense": "防御",
    "health_regen": "生命回复",
    "exp_multiplier": "经验获取",
    "pickup_range": "拾取范围",
    "attack_power": "攻击力",
    "luck": "幸运",
    "coins": "金币",
    "crit_chance": "暴击率",
    "element_power": "元素伤害",
    "shield": "护盾",
    "radius": "范围",
    "damage_mult": "伤害",
    "range": "射程",
    "slow_percent": "减速",
    "freeze_duration": "冰冻时长",
    "damage": "伤害",
    "attack_speed": "攻速",
    "projectile_speed": "弹速",
    "projectiles_per_cast": "弹数",
    "spread_angle": "散射角",
    "can_penetrate": "穿透",
    "max_penetration": "穿透数",
    "penetration_damage_reduction": "穿透衰减",
    "lifetime": "存活时间",
    "explosion_radius": "爆炸范围",
    "burn_duration": "燃烧时长",
    "burn_damage": "燃烧伤害",
    "freeze_duration": "冰冻时长",
    "slow_percent": "减速",
    "cooldown": "冷却",
    "radius": "范围",
    "damage_mult": "伤害",
}

VALUE_SUFFIX = {
    "attack_speed": " 次/秒",
    "speed": "",
    "cooldown": " 秒",
    "burn_duration": " 秒",
    "freeze_duration": " 秒",
    "lifetime": " 秒",
    "spread_angle": "°",
    "slow_percent": "%",
    "explosion_radius": " 像素",
}


def _fmt_effect(stat, value):
    key = getattr(stat, "value", str(stat))
    key = str(key).lower()
    label = STAT_LABELS.get(key, key)
    if isinstance(value, bool):
        return f"{label}: {'是' if value else '否'}"
    if key == "damage_mult":
        return f"{label} ×{value:g}"
    # 这几种是「0.15 = 15%」的比率，显示成百分比更好读
    if key in ("crit_chance", "element_power", "defense", "luck", "attack_power",
               "speed") and isinstance(value, (int, float)):
        return f"{label}: {value * 100:g}%"
    suffix = VALUE_SUFFIX.get(key, "")
    if isinstance(value, float):
        return f"{label}: {value:g}{suffix}"
    return f"{label}: {value}{suffix}"


class Menu:
    """菜单基类：统一遮罩 + 面板 + 选项列表。"""

    width = 460
    height = 380

    def __init__(self, screen):
        self.screen = screen
        self.is_active = False
        self.rect = pygame.Rect((screen.get_width() - self.width) // 2,
                                (screen.get_height() - self.height) // 2,
                                self.width, self.height)

    def show(self):
        self.is_active = True

    def hide(self):
        self.is_active = False

    def _layout(self):
        self.rect = pygame.Rect((self.screen.get_width() - self.width) // 2,
                                (self.screen.get_height() - self.height) // 2,
                                self.width, self.height)


class PauseMenu(Menu):
    """暂停界面：左边武器/被动，右边属性（基础 → 含加成），底部按钮。"""

    OPTIONS = ["继续", "保存", "重开", "主菜单", "退出"]
    ACTIONS = ["continue", "save", "restart", "main_menu", "exit"]

    STAT_ROWS = [
        ("max_health", "生命上限", "int"),
        ("speed", "移动速度", "int"),
        ("defense", "防御减伤", "pct"),
        ("health_regen", "生命回复", "per_s"),
        ("attack_power", "攻击力", "pct_bonus"),
        ("luck", "幸运", "float"),
        ("pickup_range", "拾取范围", "int"),
        ("exp_multiplier", "经验获取", "pct_bonus"),
    ]

    def __init__(self, screen):
        super().__init__(screen)
        self.width = min(980, screen.get_width() - 80)
        self.height = min(640, screen.get_height() - 60)
        self._layout()
        self.player = None
        self.game = None
        self.list = OptionList(self.OPTIONS, self.rect.x + 24, self.rect.bottom - 66,
                               self.rect.width - 48, 46, 10, font_size=24, horizontal=True)
        self._icon_cache = {}

    def show(self, player=None, game=None):
        super().show()
        self.player = player
        self.game = game
        self._layout()
        self.list.x = self.rect.x + 24
        self.list.y = self.rect.bottom - 66
        self.list.width = self.rect.width - 48
        self.list.index = 0

    def handle_event(self, event):
        if not self.is_active:
            return None
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return "continue"
        i = self.list.handle_event(event)
        return self.ACTIONS[i] if i is not None else None

    # ---------------- 渲染 ----------------

    def _icon(self, path, size=32):
        key = (path, size)
        if key not in self._icon_cache:
            try:
                self._icon_cache[key] = pygame.transform.scale(
                    resource_manager.load_image(path), (size, size))
            except Exception:
                self._icon_cache[key] = None
        return self._icon_cache[key]

    def render(self):
        if not self.is_active:
            return
        dim(self.screen, 165)
        draw_panel(self.screen, self.rect, PALETTE["panel"], PALETTE["line_bright"], 2)

        title = render_text("暂 停", PALETTE["gold"], 36)
        self.screen.blit(title, (self.rect.x + 28, self.rect.y + 16))

        if self.player and self.game:
            info = (f"存活 {int(self.game.game_time // 60):02d}:{int(self.game.game_time % 60):02d}"
                    f"    等级 {self.player.level}    击杀 {self.game.kill_num}")
            t = render_text(info, PALETTE["text_dim"], 24, shadow=False)
            self.screen.blit(t, t.get_rect(right=self.rect.right - 28, top=self.rect.y + 26))

        split_x = self.rect.x + int(self.rect.width * 0.53)
        pygame.draw.line(self.screen, PALETTE["line"],
                         (split_x, self.rect.y + 74), (split_x, self.rect.bottom - 80), 1)

        self._render_loadout(self.rect.x + 28, self.rect.y + 86)
        y2 = self._render_stats(split_x + 26, self.rect.y + 86)
        self._render_run_info(split_x + 26, y2 + 10,
                              self.rect.right - 30 - (split_x + 26))

        self.list.render(self.screen)

    def _render_loadout(self, x, y):
        """6 武器 + 6 被动的两列网格。"""
        if not self.player:
            return
        mgr = self.game.upgrade_manager if self.game else None
        total_w = int(self.rect.width * 0.53) - 52
        gap = 8
        col_w = (total_w - gap) // 2
        row_h = 36
        row_gap = 5
        max_slots = getattr(self.player.weapon_manager, "max_weapons", 6)

        y = self._render_slot_grid(x, y, "武器", col_w, row_h, row_gap, gap, max_slots,
                                   [(("weapon", w)) for w in self.player.weapons], mgr)
        y += 10
        y = self._render_slot_grid(x, y, "被动", col_w, row_h, row_gap, gap, max_slots,
                                   [(("passive", k)) for k in self.player.passives.keys()], mgr)
        y += 8
        self._render_elements(x, y, total_w)

    def _render_slot_grid(self, x, y, title, col_w, row_h, row_gap, gap, max_slots, entries, mgr):
        head = render_text(title, PALETTE["text_dim"], 24, shadow=False)
        self.screen.blit(head, (x, y))
        y += 28

        per_col = (max_slots + 1) // 2
        for i in range(max_slots):
            col, row = divmod(i, per_col)
            rect = pygame.Rect(x + col * (col_w + gap), y + row * (row_h + row_gap),
                               col_w, row_h)
            draw_panel(self.screen, rect, PALETTE["panel_light"], PALETTE["line"], 1)
            if i >= len(entries):
                continue
            kind, obj = entries[i]
            if kind == "weapon":
                icon_path = getattr(obj, "icon_path", None)
                name = obj.name
                level = obj.level
                evolved = getattr(obj, "evolved", False)
                element = getattr(obj, "element", None)
            else:
                upgrade = mgr.passive_upgrades.get(obj) if mgr else None
                level = self.player.passive_levels.get(obj, 1)
                icon_path = None
                if upgrade and level <= len(upgrade.levels):
                    icon_path = None
                name = upgrade.name if upgrade else obj
                evolved = False
                element = None

            if kind == "weapon":
                icon = self._icon(icon_path, 26) if icon_path else None
                if icon:
                    self.screen.blit(icon, icon.get_rect(center=(rect.x + 20, rect.centery)))
            else:
                upgrade = mgr.passive_upgrades.get(obj) if mgr else None
                if upgrade and level <= len(upgrade.levels) and upgrade.levels[level - 1].icon:
                    icon = pygame.transform.scale(upgrade.levels[level - 1].icon, (24, 24))
                    self.screen.blit(icon, icon.get_rect(center=(rect.x + 20, rect.centery)))

            name_color = PALETTE["gold"] if evolved else PALETTE["text"]
            text_x = rect.x + 36
            label = render_text(name, name_color, 24, shadow=False)
            self.screen.blit(label, (text_x, rect.centery - 12))

            lv = render_text(f"Lv.{level}", PALETTE["gold"], 24, shadow=False)
            self.screen.blit(lv, lv.get_rect(right=rect.right - 8, centery=rect.centery))

        return y + per_col * (row_h + row_gap)

    def _render_elements(self, x, y, width):
        """当前武器带哪些元素、两两之间能触发什么反应。"""
        from .elements import REACTIONS, element_color, element_name

        elements = []
        for weapon in self.player.weapons:
            if weapon.element and weapon.element not in elements:
                elements.append(weapon.element)

        head = render_text("元素组合", PALETTE["text_dim"], 24, shadow=False)
        self.screen.blit(head, (x, y))
        y += 28

        if not elements:
            tip = render_text("纯物理，无元素", PALETTE["text_dim"], 24, shadow=False)
            self.screen.blit(tip, (x, y))
            return

        row = x
        for e in elements:
            tag = render_text(element_name(e), element_color(e), 24, shadow=False)
            self.screen.blit(tag, (row, y))
            row += tag.get_width() + 10
        y += 28

        pairs = []
        for i in range(len(elements)):
            for j in range(i + 1, len(elements)):
                reaction = REACTIONS.get(frozenset((elements[i], elements[j])))
                if reaction:
                    pairs.append((elements[i], elements[j], reaction))

        if not pairs:
            tip = render_text("再加一种元素就能触发反应", PALETTE["text_dim"], 24, shadow=False)
            self.screen.blit(tip, (x, y))
            return

        for a, b, reaction in pairs[:3]:
            text = render_text(f"{element_name(a)} + {element_name(b)} → {reaction['name']}",
                               reaction["color"], 24, shadow=False)
            self.screen.blit(text, (x, y))
            y += 26

    def _render_run_info(self, x, y, width):
        """本局进度：金币、击杀、当前阶段、下一个精英/BOSS 还有多久。"""
        if not self.game:
            return
        head = render_text("本局", PALETTE["text_dim"], 24, shadow=False)
        self.screen.blit(head, (x, y))
        y += 34

        from .enemies.spawn_director import BOSS_FIRST, phase_at

        manager = self.game.enemy_manager
        t = self.game.game_time
        rows = [
            ("金币", str(self.player.coins), PALETTE["gold"]),
            ("击杀", str(self.game.kill_num), PALETTE["text"]),
            ("阶段", phase_at(t)["name"], PALETTE["text"]),
        ]
        next_elite = manager.director.next_elite - t
        if next_elite > 0:
            rows.append(("下个精英", f"{int(next_elite)} 秒后", (255, 210, 120)))
        next_boss = manager.director.next_boss - t
        if next_boss > 0 and t < BOSS_FIRST + 1:
            rows.append(("首个 BOSS", f"{int(next_boss)} 秒后", (255, 140, 140)))

        for label, value, color in rows:
            name = render_text(label, PALETTE["text_dim"], 24, shadow=False)
            self.screen.blit(name, (x, y))
            val = render_text(value, color, 24, shadow=False)
            self.screen.blit(val, val.get_rect(right=x + width - 12, top=y))
            y += 30

    def _render_stats(self, x, y):
        if not self.player:
            return y
        head = render_text("属性（含被动加成）", PALETTE["text_dim"], 24, shadow=False)
        self.screen.blit(head, (x, y))
        y += 34

        base = self.player.hero_config["base_stats"]
        final = self.player.passive_manager.calculate_stats(base)
        right = self.rect.right - 30

        for key, label, fmt in self.STAT_ROWS:
            b = base.get(key, 0)
            f = final.get(key, 0)
            name = render_text(label, PALETTE["text_dim"], 24, shadow=False)
            self.screen.blit(name, (x, y))

            if abs(f - b) < 1e-6:
                value = render_text(self._fmt(f, fmt), PALETTE["text"], 24, shadow=False)
                self.screen.blit(value, value.get_rect(right=right, top=y))
            else:
                delta = f - b
                color = (140, 230, 150) if delta > 0 else (235, 130, 130)
                value = render_text(f"{self._fmt(b, fmt)} → {self._fmt(f, fmt)}", color, 24,
                                    shadow=False)
                self.screen.blit(value, value.get_rect(right=right, top=y))
            y += 28
        return y

    @staticmethod
    def _fmt(value, kind):
        if kind == "pct":
            return f"{value * 100:.0f}%"
        if kind == "per_s":
            return f"{value:g}/秒"
        if kind == "pct_bonus":
            return f"+{(value - 1) * 100:.0f}%"
        if kind == "float":
            return f"{value:g}"
        return f"{int(round(value))}"


class GameOverMenu(Menu):
    OPTIONS = ["重新开始", "返回主菜单", "退出游戏"]
    ACTIONS = ["restart", "main_menu", "exit"]

    def __init__(self, screen):
        super().__init__(screen)
        self.width, self.height = 480, 360
        self._layout()
        self.list = OptionList(self.OPTIONS, self.rect.x + 40, self.rect.y + 110,
                               self.rect.width - 80, 54, 14)
        self.stats = None
        self.victory = False

    def show(self, stats=None, victory=False):
        self.stats = stats
        self.victory = victory
        lines = max(1, len(str(stats or "").split("\n")))
        # 面板高度跟着统计行数涨，别让按钮超出面板
        self.width = 480
        self.height = 62 + lines * 28 + 18 + (54 * len(self.OPTIONS) + 14 * (len(self.OPTIONS) - 1)) + 24
        super().show()
        self._layout()
        self.list.x = self.rect.x + 40
        self.list.y = self.rect.top + 62 + lines * 28 + 18
        self.list.width = self.rect.width - 80
        self.list.index = 0

    def update(self, mouse_pos):
        pass

    def handle_event(self, event):
        if not self.is_active:
            return None
        i = self.list.handle_event(event)
        return self.ACTIONS[i] if i is not None else None

    def render(self):
        if not self.is_active:
            return
        dim(self.screen, 170)
        border = PALETTE["gold"] if self.victory else PALETTE["hp"]
        draw_panel(self.screen, self.rect, PALETTE["panel"], border, 2)
        t = render_text("通 关 !" if self.victory else "你 挂 了", border, 36)
        self.screen.blit(t, t.get_rect(centerx=self.rect.centerx, top=self.rect.top + 18))
        if self.stats:
            y = self.rect.top + 60
            for line in str(self.stats).split("\n"):
                info = render_text(line, PALETTE["text_dim"], 24, shadow=False)
                self.screen.blit(info, info.get_rect(centerx=self.rect.centerx, top=y))
                y += 28
        self.list.render(self.screen)


class UpgradeMenu(Menu):
    """升级三选一。卡片高度按可用空间算，不再溢出面板。"""

    def __init__(self, screen):
        super().__init__(screen)
        self.width = min(900, screen.get_width() - 120)
        self.height = min(560, screen.get_height() - 100)
        self._layout()
        self.options = []
        self.player = None
        self.game = None
        self.index = 0
        self.rerolls = 0
        self.reroll_base = 20
        self.reroll_step = 10
        self.mode = "level"

    def show(self, player, game):
        self.is_active = True
        self.player = player
        self.game = game
        if player:
            player.movement.moving = {"up": False, "down": False, "left": False, "right": False}
            player.movement.direction.x = 0
            player.movement.direction.y = 0
        self.options = game.upgrade_manager.get_random_upgrades(player)
        self.index = 0
        self.rerolls = 0
        self.mode = "level"

    def show_chest(self, player, game, cards_left=1):
        """宝箱：有可进化的武器就必给一个进化位，否则随机升级武器/被动。"""
        from .weapons.evolution import available_evolutions

        self.is_active = True
        self.player = player
        self.game = game
        self.mode = "chest"
        self.cards_left = cards_left
        self.index = 0
        self.rerolls = 0
        if player:
            player.movement.moving = {"up": False, "down": False, "left": False, "right": False}

        options = []
        evolutions = available_evolutions(player)
        if evolutions:
            weapon, spec = random.choice(evolutions)
            options.append(EvolutionOption(weapon, spec))

        pool = game.upgrade_manager.get_random_upgrades(player, count=6) if game else []
        for opt in pool:
            if len(options) >= 3:
                break
            options.append(opt)
        self.options = options[:3]

    def hide(self):
        super().hide()
        if self.player:
            self.player.movement.moving = {"up": False, "down": False, "left": False, "right": False}
            self.player.movement.direction.x = 0
            self.player.movement.direction.y = 0

    def reroll_cost(self):
        return min(60, self.reroll_base + self.reroll_step * self.rerolls)

    def try_reroll(self):
        """花金币重掷一次三选一。金币唯一的用途。"""
        if not self.player or not self.game:
            return False
        cost = self.reroll_cost()
        if self.player.coins < cost:
            resource_manager.play_sound("menu_move")
            return False
        self.player.coins -= cost
        self.rerolls += 1
        self.options = self.game.upgrade_manager.get_random_upgrades(self.player)
        self.index = 0
        resource_manager.play_sound("menu_select")
        return True

    def _reaction_hint(self, upgrade):
        """武器卡片上标一句「和现有武器能触发什么反应」，引导玩家凑元素。"""
        from .elements import ELEMENTS, ELEMENT_NAMES, REACTIONS
        from .upgrade_system import WeaponUpgradeLevel
        from .weapons.weapons_data import get_weapon_config

        if not self.player or not isinstance(upgrade, WeaponUpgradeLevel):
            return None
        wtype = getattr(upgrade, "weapon_type", None)
        cfg = get_weapon_config(wtype) if wtype else None
        element = (cfg or {}).get("element")
        if not element:
            return None
        owned = {w.element for w in self.player.weapons if getattr(w, "element", None)}
        owned.discard(element)
        names = []
        for other in owned:
            reaction = REACTIONS.get(frozenset((element, other)))
            if reaction:
                names.append(reaction["name"])
        if not names:
            return None
        return ("★ " + " / ".join(names[:2]), (255, 214, 120))

    def _render_reroll_hint(self):
        if not self.player or self.mode == "chest":
            return
        cost = self.reroll_cost()
        enough = self.player.coins >= cost
        color = PALETTE["gold"] if enough else PALETTE["text_dim"]
        icon = pygame.transform.scale(
            resource_manager.load_image("images/ui/icons/coin.png"), (20, 20))
        text = render_text(f"重掷 {cost}  [{self.player.coins} 金币]   按 R",
                           color if enough else (150, 120, 120), 24, shadow=False)
        total = icon.get_width() + 6 + text.get_width()
        x = self.rect.centerx - total // 2
        y = self.rect.bottom - 34
        self.screen.blit(icon, (x, y))
        self.screen.blit(text, (x + icon.get_width() + 6, y - 2))

    def _card_rects(self):
        top = self.rect.y + 78
        bottom = self.rect.bottom - 46
        n = max(1, len(self.options))
        gap = 10
        h = (bottom - top - gap * (n - 1)) // n
        return [pygame.Rect(self.rect.x + 18, top + i * (h + gap),
                            self.rect.width - 36, h) for i in range(n)]

    def handle_event(self, event):
        if not self.is_active or not self.options:
            return None
        cards = self._card_rects()
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w):
                self.index = (self.index - 1) % len(self.options)
                resource_manager.play_sound("menu_move")
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.index = (self.index + 1) % len(self.options)
                resource_manager.play_sound("menu_move")
            elif event.key == pygame.K_r:
                self.try_reroll()
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
                resource_manager.play_sound("menu_select")
                return self.options[self.index]
        elif event.type == pygame.MOUSEMOTION:
            for i, r in enumerate(cards):
                if r.collidepoint(event.pos):
                    if self.index != i:
                        resource_manager.play_sound("menu_move")
                    self.index = i
                    break
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, r in enumerate(cards):
                if r.collidepoint(event.pos):
                    self.index = i
                    resource_manager.play_sound("menu_select")
                    return self.options[i]
        return None

    def render(self):
        if not self.is_active:
            return
        dim(self.screen, 165)
        draw_panel(self.screen, self.rect, PALETTE["panel"], PALETTE["line_bright"], 2)
        if self.mode == "chest":
            left = getattr(self, "cards_left", 1)
            title = "宝 箱" if left <= 1 else f"宝 箱　（还能开 {left} 张）"
        else:
            title = f"升级！选择一项  (Lv.{self.player.level if self.player else 1})"
        t = render_text(title, PALETTE["gold"], 36)
        self.screen.blit(t, t.get_rect(centerx=self.rect.centerx, top=self.rect.top + 18))

        for i, (upgrade, card) in enumerate(zip(self.options, self._card_rects())):
            selected = i == self.index
            is_evo = isinstance(upgrade, EvolutionOption)
            is_weapon = isinstance(upgrade, WeaponUpgradeLevel)
            if is_evo:
                accent = PALETTE["gold"]
            else:
                accent = PALETTE["fire"] if is_weapon else PALETTE["exp"]
            fill = PALETTE["line"] if selected else PALETTE["panel_light"]
            draw_panel(self.screen, card, fill, PALETTE["gold"] if selected else PALETTE["line"], 2)

            # 图标
            icon_box = pygame.Rect(card.x + 14, card.y + (card.height - 64) // 2, 64, 64)
            draw_panel(self.screen, icon_box, PALETTE["ink"], accent, 2)
            if getattr(upgrade, "icon", None):
                icon = pygame.transform.scale(upgrade.icon, (56, 56))
                self.screen.blit(icon, icon.get_rect(center=icon_box.center))

            x = icon_box.right + 16
            kind = "进化" if is_evo else ("武器" if is_weapon else "被动")
            name = render_text(f"{kind} · {upgrade.name}", accent, 30)
            self.screen.blit(name, (x, card.y + 12))

            lv_text = "MAX → 进化" if is_evo else f"Lv.{upgrade.level}"
            lv = render_text(lv_text, PALETTE["gold"], 24, shadow=False)
            self.screen.blit(lv, (x, card.y + 50))

            desc = render_text(upgrade.description, PALETTE["text"], 24, shadow=False)
            self.screen.blit(desc, (x + lv.get_width() + 12, card.y + 50))

            effects = "  ".join(_fmt_effect(k, v) for k, v in list(upgrade.effects.items())[:3])
            eff = render_text(effects, PALETTE["text_dim"], 24, shadow=False)
            self.screen.blit(eff, (x, card.y + 82))

            hint = self._reaction_hint(upgrade)
            if hint:
                text, color = hint
                tag = render_text(text, color, 24, shadow=False)
                self.screen.blit(tag, tag.get_rect(right=card.right - 14, centery=card.centery))

        self._render_reroll_hint()
