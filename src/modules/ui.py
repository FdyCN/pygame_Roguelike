import pygame

from .resource_manager import resource_manager
from .utils import PALETTE, FontManager, draw_panel, render_text


class UI:
    """HUD：经验条 / 时间 / 击杀 / 金币 / 生命 / 武器与被动槽。

    全部用 pygame 画 + 像素字体，不依赖任何 UI 图片素材。
    """

    def __init__(self, screen):
        self.screen = screen
        pygame.font.init()
        self.font = FontManager.get_font(24)
        self.small = FontManager.get_font(24)

        self.icon_size = 40
        self.icon_gap = 6
        self.bar_h = 14
        self.margin = 12

        self.coin_icon = pygame.transform.scale(
            resource_manager.load_image("images/ui/icons/coin.png"), (22, 22))
        self.kill_icon = self._make_skull(22)
        self.upgrade_manager = None
        self._icon_cache = {}

    def _make_skull(self, size):
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        c = (size // 2, size // 2)
        pygame.draw.circle(surf, PALETTE["text"], c, size // 2 - 1)
        pygame.draw.circle(surf, PALETTE["ink"], (c[0] - 4, c[1] - 2), 2)
        pygame.draw.circle(surf, PALETTE["ink"], (c[0] + 4, c[1] - 2), 2)
        pygame.draw.rect(surf, PALETTE["ink"], (c[0] - 4, c[1] + 4, 9, 2))
        return surf

    def set_upgrade_manager(self, mgr):
        self.upgrade_manager = mgr

    def _icon(self, source, key):
        if key not in self._icon_cache:
            self._icon_cache[key] = pygame.transform.scale(source, (self.icon_size, self.icon_size))
        return self._icon_cache[key]

    def _bar(self, rect, ratio, color, back, border=PALETTE["ink"]):
        pygame.draw.rect(self.screen, border, rect.inflate(4, 4))
        pygame.draw.rect(self.screen, back, rect)
        w = int(rect.width * max(0.0, min(1.0, ratio)))
        if w > 0:
            pygame.draw.rect(self.screen, color, (rect.x, rect.y, w, rect.height))
            pygame.draw.rect(self.screen, tuple(min(255, c + 40) for c in color),
                             (rect.x, rect.y, w, 3))

    def render(self, player, game_time, game_kill_num):
        w = self.screen.get_width()
        h = self.screen.get_height()

        # ---- 顶部经验条 ----
        exp_rect = pygame.Rect(0, 0, w, self.bar_h)
        ratio = player.experience / max(1, player.exp_to_next_level)
        self._bar(exp_rect, ratio, PALETTE["exp"], PALETTE["exp_dark"])
        lv = render_text(f"Lv.{player.level}", PALETTE["text"], 24)
        self.screen.blit(lv, lv.get_rect(centerx=w // 2, centery=self.bar_h // 2 + 1))

        # ---- 左上：时间 ----
        minutes = int(game_time // 60)
        seconds = int(game_time % 60)
        t = render_text(f"{minutes:02d}:{seconds:02d}", PALETTE["text"], 24)
        draw_panel(self.screen, pygame.Rect(self.margin - 6, self.bar_h + 6,
                                            t.get_width() + 12, t.get_height() + 4),
                   (10, 12, 18), PALETTE["line"], 1)
        self.screen.blit(t, (self.margin, self.bar_h + 8))

        # ---- 中上：击杀 ----
        kt = render_text(str(game_kill_num), PALETTE["text"], 24)
        kx = w // 2 - (self.kill_icon.get_width() + 6 + kt.get_width()) // 2
        ky = self.bar_h + 10
        self.screen.blit(self.kill_icon, (kx, ky + 2))
        self.screen.blit(kt, (kx + self.kill_icon.get_width() + 6, ky))

        # ---- 右上：金币 ----
        ct = render_text(str(player.coins), PALETTE["gold"], 24)
        cx = w - self.margin - self.coin_icon.get_width() - 6 - ct.get_width()
        self.screen.blit(ct, (cx, self.bar_h + 10))
        self.screen.blit(self.coin_icon, (cx + ct.get_width() + 6, self.bar_h + 10))

        # ---- 底部：生命条 ----
        hp_w = 260
        hp_rect = pygame.Rect(self.margin, h - self.margin - 18, hp_w, 16)
        self._bar(hp_rect, player.health / max(1, player.max_health),
                  PALETTE["hp"], PALETTE["hp_dark"])
        hp_text = render_text(f"{int(player.health)}/{int(player.max_health)}",
                              PALETTE["text"], 24, shadow=False)
        self.screen.blit(hp_text, hp_text.get_rect(center=hp_rect.center))

        # ---- 右下：武器 / 被动槽 ----
        self._render_slots(player, w, h)

    def _render_slots(self, player, w, h):
        if not self.upgrade_manager:
            return
        slot = self.icon_size
        gap = self.icon_gap
        cols = getattr(player.weapon_manager, "max_weapons", 6)
        base_y = h - self.margin - slot * 2 - gap
        total = cols * slot + (cols - 1) * gap
        x0 = w - self.margin - total

        for row, (sources, y) in enumerate((
            ([("weapon", wp.type) for wp in player.weapons], base_y),
            ([("passive", p) for p in player.passives.keys()], base_y + slot + gap),
        )):
            for i in range(cols):
                rect = pygame.Rect(x0 + i * (slot + gap), y, slot, slot)
                draw_panel(self.screen, rect, (10, 12, 18), PALETTE["line"], 1)
                if i >= len(sources):
                    continue
                kind, key = sources[i]
                mgr = self.upgrade_manager
                if kind == "weapon":
                    upgrade = mgr.weapon_upgrades.get(key)
                    level = player.weapon_levels.get(key, 1)
                else:
                    upgrade = mgr.passive_upgrades.get(key)
                    level = player.passive_levels.get(key, 1)
                if not upgrade or level > len(upgrade.levels):
                    continue
                icon = upgrade.levels[level - 1].icon
                if icon:
                    self.screen.blit(self._icon(icon, (kind, key)), rect)
                badge = render_text(str(level), PALETTE["gold"], 24, shadow=True)
                self.screen.blit(badge, (rect.right - badge.get_width() - 1, rect.bottom - 20))
