"""档案界面：永久强化 + 成就墙。

主菜单进得去，用的是跨局金币（profile.json），跟 3 个存档位无关。
"""
import pygame

from ..achievements import ACHIEVEMENTS
from ..meta import META_UPGRADES, can_buy, cost_of
from ..resource_manager import resource_manager
from ..utils import PALETTE, draw_panel, render_text


class ProfileMenu:
    def __init__(self, screen, profile):
        self.screen = screen
        self.profile = profile
        self.is_active = False
        self.index = 0
        self.hover = -1
        self.tab = 0          # 0 = 永久强化, 1 = 解锁
        self._layout()

    def _layout(self):
        w, h = self.screen.get_size()
        self.rect = pygame.Rect(0, 0, min(1080, w - 80), min(680, h - 60))
        self.rect.center = (w // 2, h // 2)
        self.rows = []
        x = self.rect.x + 28
        y = self.rect.y + 96
        for item in META_UPGRADES:
            self.rows.append(pygame.Rect(x, y, 430, 52))
            y += 58
        self.ach_rect = pygame.Rect(self.rect.x + 500, self.rect.y + 96,
                                    self.rect.width - 528, self.rect.height - 180)

    def show(self):
        self.is_active = True
        self.index = 0
        self.tab = 0
        self._layout()

    def hide(self):
        self.is_active = False

    # ---------------- 交互 ----------------

    def handle_event(self, event):
        if not self.is_active:
            return None
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.hide()
                return "back"
            if event.key in (pygame.K_TAB, pygame.K_q, pygame.K_e, pygame.K_LEFT, pygame.K_RIGHT):
                self.tab = 1 - self.tab
                self.index = 0
                resource_manager.play_sound("menu_move")
                return None
            count = self._row_count()
            if event.key in (pygame.K_UP, pygame.K_w):
                self.index = (self.index - 1) % count
                resource_manager.play_sound("menu_move")
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.index = (self.index + 1) % count
                resource_manager.play_sound("menu_move")
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self._buy(self.index)
        elif event.type == pygame.MOUSEMOTION:
            self.hover = -1
            for i, rect in enumerate(self.rows):
                if rect.collidepoint(event.pos):
                    self.hover = i
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, rect in enumerate(self.rows):
                if rect.collidepoint(event.pos):
                    self.index = i
                    self._buy(i)
                    break
        return None

    def _row_count(self):
        return len(META_UPGRADES) if self.tab == 0 else len(self._unlock_rows())

    def _unlock_rows(self):
        """解锁页：英雄 → 地图 → 武器，只列还没解锁的。"""
        from ..unlocks import UNLOCKS, entry, status
        order = {"hero": 0, "map": 1, "weapon": 2}
        rows = []
        for key in UNLOCKS:
            kind, item_id = key.split(":", 1)
            rule = entry(kind, item_id)
            if not rule.get("coins") and not rule.get("achievement"):
                continue                     # 免费项不列
            if status(self.profile, kind, item_id)[0]:
                continue                     # 已解锁不列
            rows.append((kind, item_id, rule))
        rows.sort(key=lambda r: order.get(r[0], 9))
        return rows

    def _buy(self, index):
        if self.tab == 0:
            key = META_UPGRADES[index]["key"]
            ok, _ = can_buy(self.profile, key)
            if not ok:
                resource_manager.play_sound("menu_move")
                return
            from ..meta import buy
            bought, _ = buy(self.profile, key)
        else:
            rows = self._unlock_rows()
            if index >= len(rows):
                return
            kind, key, _rule = rows[index]
            from ..unlocks import buy
            bought, _ = buy(self.profile, kind, key)
        if bought:
            resource_manager.play_sound("upgrade")

    # ---------------- 渲染 ----------------

    def render(self):
        if not self.is_active:
            return
        dim = pygame.Surface(self.screen.get_size(), pygame.SRCALPHA)
        dim.fill((6, 8, 14, 200))
        self.screen.blit(dim, (0, 0))
        draw_panel(self.screen, self.rect, PALETTE["panel"], PALETTE["line_bright"], 2)

        title = render_text("档 案", PALETTE["gold"], 36)
        self.screen.blit(title, (self.rect.x + 28, self.rect.y + 18))

        coin = render_text(f"金币 {self.profile.coins}", PALETTE["gold"], 24, shadow=False)
        self.screen.blit(coin, coin.get_rect(right=self.rect.right - 28, top=self.rect.y + 28))

        for i, name in enumerate(("强化", "解锁")):
            color = PALETTE["gold"] if i == self.tab else PALETTE["text_dim"]
            tab = render_text(("▸ " if i == self.tab else "  ") + name, color, 24, shadow=False)
            self.screen.blit(tab, (self.rect.x + 200 + i * 110, self.rect.y + 28))

        stats = self.profile.data["stats"]
        info = (f"局数 {stats['runs']}    通关 {stats['wins']}    "
                f"最远 {stats['best_time'] // 60:02d}:{stats['best_time'] % 60:02d}")
        line = render_text(info, PALETTE["text_dim"], 24, shadow=False)
        self.screen.blit(line, (self.rect.x + 28, self.rect.y + 60))

        if self.tab == 0:
            self._render_upgrades()
        else:
            self._render_unlocks()
        self._render_achievements()

        hint = render_text("↑↓ 选择 · Enter 购买 · Tab 切换页签 · ESC 返回",
                           PALETTE["text_dim"], 24, shadow=False)
        self.screen.blit(hint, hint.get_rect(centerx=self.rect.centerx,
                                             bottom=self.rect.bottom - 16))

    def _render_upgrades(self):
        head = render_text("永久强化", PALETTE["text_dim"], 24, shadow=False)
        self.screen.blit(head, (self.rect.x + 28, self.rect.y + 92))

        for i, (item, rect) in enumerate(zip(META_UPGRADES, self.rows)):
            rect.y = self.rect.y + 124 + i * 58
            level = self.profile.level_of(item["key"])
            maxed = level >= item["max_level"]
            cost = cost_of(item, level)
            affordable = self.profile.coins >= cost
            active = (i == self.index) or (i == self.hover)

            border = PALETTE["gold"] if active else PALETTE["line"]
            draw_panel(self.screen, rect, PALETTE["line"] if active else PALETTE["panel_light"],
                       border, 2)

            name = render_text(item["name"], PALETTE["text"], 24, shadow=False)
            self.screen.blit(name, (rect.x + 12, rect.y + 2))
            pips = render_text(f"{level}/{item['max_level']}", PALETTE["text_dim"], 24, shadow=False)
            self.screen.blit(pips, (rect.x + 12, rect.y + 26))

            desc = render_text(item["desc"], PALETTE["text_dim"], 24, shadow=False)
            self.screen.blit(desc, (rect.x + 96, rect.y + 14))

            if maxed:
                tag = render_text("已满级", PALETTE["gold"], 24, shadow=False)
            else:
                color = PALETTE["gold"] if affordable else (150, 120, 120)
                tag = render_text(f"{cost} 金币", color, 24, shadow=False)
            self.screen.blit(tag, tag.get_rect(right=rect.right - 12, centery=rect.centery))

    def _render_unlocks(self):
        from ..hero_config import get_hero_config
        from ..maps_config import get_map_info
        from ..weapons.weapons_data import get_weapon_config
        from ..unlocks import status

        head = render_text("解锁英雄 / 地图 / 武器", PALETTE["text_dim"], 24, shadow=False)
        self.screen.blit(head, (self.rect.x + 28, self.rect.y + 92))

        rows = self._unlock_rows()
        for i, (kind, key, _rule) in enumerate(rows):
            rect = pygame.Rect(self.rect.x + 28, self.rect.y + 124 + i * 44, 430, 40)
            if rect.bottom > self.rect.bottom - 60:
                break
            if kind == "hero":
                name = (get_hero_config(key) or {}).get("name", key)
            elif kind == "map":
                name = get_map_info(key).get("name", key)
            else:
                name = (get_weapon_config(key) or {}).get("name", key)
            _unlocked, reason, cost = status(self.profile, kind, key)

            active = i == self.index or i == self.hover
            border = PALETTE["gold"] if active else PALETTE["line"]
            draw_panel(self.screen, rect, PALETTE["line"] if active else PALETTE["panel_light"],
                       border, 2)

            tag = {"hero": "英雄", "map": "地图", "weapon": "武器"}[kind]
            label = render_text(f"{tag} · {name}", PALETTE["text"], 24, shadow=False)
            self.screen.blit(label, (rect.x + 12, rect.centery - 12))

            if reason == "可以解锁":
                right = render_text(f"{cost} 金币" if cost else "可解锁", PALETTE["gold"], 24, shadow=False)
            elif reason.startswith("需要成就：") and cost:
                # 成就 + 金币双条件，两个都要显示
                ach = reason.split("：", 1)[1]
                right = render_text(f"★{ach} +{cost}", (200, 160, 120), 24, shadow=False)
            else:
                right = render_text(reason, (150, 120, 120), 24, shadow=False)
            self.screen.blit(right, right.get_rect(right=rect.right - 12, centery=rect.centery))

    def _render_achievements(self):
        head = render_text("成就", PALETTE["text_dim"], 24, shadow=False)
        self.screen.blit(head, (self.ach_rect.x, self.rect.y + 92))

        cols = 2
        cell_w = self.ach_rect.width // cols
        cell_h = 56
        for i, ach in enumerate(ACHIEVEMENTS):
            col, row = i % cols, i // cols
            x = self.ach_rect.x + col * cell_w
            y = self.ach_rect.y + 34 + row * cell_h
            unlocked = self.profile.has_achievement(ach["id"])
            color = PALETTE["gold"] if unlocked else PALETTE["text_dim"]
            mark = "★" if unlocked else "☆"
            name = render_text(f"{mark} {ach['name']}", color, 24, shadow=False)
            self.screen.blit(name, (x, y))
            desc = render_text(ach["desc"], PALETTE["text_dim"] if unlocked else (90, 96, 110),
                               24, shadow=False)
            self.screen.blit(desc, (x, y + 24))
