"""设置：音乐/音效音量、全屏。

存进档案（profile.json 的 settings 段），下次启动直接生效。
"""
import pygame

from ..resource_manager import resource_manager
from ..utils import PALETTE, draw_panel, render_text

ROWS = [
    {"key": "music", "label": "音乐音量", "kind": "slider"},
    {"key": "sfx", "label": "音效音量", "kind": "slider"},
    {"key": "fullscreen", "label": "全屏", "kind": "toggle"},
]

DEFAULT_SETTINGS = {"music": 0.5, "sfx": 0.7, "fullscreen": False}
STEPS = 10


class SettingsMenu:
    def __init__(self, screen, profile):
        self.screen = screen
        self.profile = profile
        self.is_active = False
        self.index = 0
        self.hover = -1
        self._layout()

    # ---------------- 数据 ----------------

    def settings(self):
        data = self.profile.data.setdefault("settings", {})
        for key, value in DEFAULT_SETTINGS.items():
            data.setdefault(key, value)
        return data

    def apply(self):
        """把设置真正作用到资源管理器和窗口上。"""
        data = self.settings()
        resource_manager.set_music_volume(float(data["music"]))
        try:
            resource_manager.set_all_sound_volume(float(data["sfx"]))
        except Exception:
            pass
        try:
            flags = pygame.display.get_surface().get_flags()
            is_full = bool(flags & pygame.FULLSCREEN)
            if is_full != bool(data["fullscreen"]):
                pygame.display.toggle_fullscreen()
        except Exception:
            pass

    # ---------------- 生命周期 ----------------

    def _layout(self):
        w, h = self.screen.get_size()
        self.rect = pygame.Rect(0, 0, 620, 380)
        self.rect.center = (w // 2, h // 2)
        self.rows = [pygame.Rect(self.rect.x + 40, self.rect.y + 116 + i * 66, 540, 52)
                     for i in range(len(ROWS))]

    def show(self):
        self.is_active = True
        self.index = 0
        self._layout()

    def hide(self):
        self.is_active = False
        self.profile.save()

    # ---------------- 交互 ----------------

    def handle_event(self, event):
        if not self.is_active:
            return None
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.hide()
                return "back"
            if event.key in (pygame.K_UP, pygame.K_w):
                self.index = (self.index - 1) % len(ROWS)
                resource_manager.play_sound("menu_move")
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.index = (self.index + 1) % len(ROWS)
                resource_manager.play_sound("menu_move")
            elif event.key in (pygame.K_LEFT, pygame.K_a):
                self._adjust(self.index, -1)
            elif event.key in (pygame.K_RIGHT, pygame.K_d):
                self._adjust(self.index, +1)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self._adjust(self.index, +1)
        elif event.type == pygame.MOUSEMOTION:
            self.hover = -1
            for i, rect in enumerate(self.rows):
                if rect.collidepoint(event.pos):
                    self.hover = i
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, rect in enumerate(self.rows):
                if rect.collidepoint(event.pos):
                    self.index = i
                    self._adjust(i, +1)
                    break
            if self.rect.collidepoint(event.pos) is False:
                self.hide()
                return "back"
        return None

    def _adjust(self, index, delta):
        row = ROWS[index]
        data = self.settings()
        if row["kind"] == "toggle":
            data[row["key"]] = not data[row["key"]]
        else:
            step = 1.0 / STEPS
            data[row["key"]] = max(0.0, min(1.0, round(data[row["key"]] + delta * step, 2)))
        self.apply()
        self.profile.save()
        resource_manager.play_sound("menu_move")

    # ---------------- 渲染 ----------------

    def render(self):
        if not self.is_active:
            return
        dim = pygame.Surface(self.screen.get_size(), pygame.SRCALPHA)
        dim.fill((6, 8, 14, 205))
        self.screen.blit(dim, (0, 0))
        draw_panel(self.screen, self.rect, PALETTE["panel"], PALETTE["line_bright"], 2)

        title = render_text("设 置", PALETTE["gold"], 36)
        self.screen.blit(title, title.get_rect(centerx=self.rect.centerx, top=self.rect.y + 20))

        data = self.settings()
        for i, (row, rect) in enumerate(zip(ROWS, self.rows)):
            active = i == self.index or i == self.hover
            draw_panel(self.screen, rect, PALETTE["line"] if active else PALETTE["panel_light"],
                       PALETTE["gold"] if active else PALETTE["line"], 2)
            label = render_text(row["label"], PALETTE["text"], 24, shadow=False)
            self.screen.blit(label, (rect.x + 14, rect.centery - 12))

            value = data[row["key"]]
            if row["kind"] == "toggle":
                text = "开" if value else "关"
                color = PALETTE["gold"] if value else PALETTE["text_dim"]
                shown = render_text(text, color, 24, shadow=False)
                self.screen.blit(shown, shown.get_rect(right=rect.right - 14, centery=rect.centery))
            else:
                # 十格音量条
                cell_w, cell_h, gap = 22, 18, 4
                total = STEPS * (cell_w + gap) - gap
                x0 = rect.right - 14 - total
                filled = int(round(value * STEPS))
                for s in range(STEPS):
                    box = pygame.Rect(x0 + s * (cell_w + gap), rect.centery - cell_h // 2,
                                      cell_w, cell_h)
                    color = PALETTE["gold"] if s < filled else PALETTE["line"]
                    pygame.draw.rect(self.screen, color, box)
                pct = render_text(f"{int(value * 100)}%", PALETTE["text_dim"], 24, shadow=False)
                self.screen.blit(pct, (x0 - pct.get_width() - 10, rect.centery - 12))

        hint = render_text("↑↓ 选择 · ←→ 调整 · Enter 切换 · ESC 返回",
                           PALETTE["text_dim"], 24, shadow=False)
        self.screen.blit(hint, hint.get_rect(centerx=self.rect.centerx,
                                             bottom=self.rect.bottom - 16))
