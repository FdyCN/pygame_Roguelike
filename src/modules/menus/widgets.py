"""菜单通用零件：遮罩、面板、竖排选项列表。

原来 menu.py 和 menus/ 下各自重写了一遍「上下键 + 鼠标悬停 + 回车确认」，
这里收敛成一份。
"""
import pygame

from ..resource_manager import resource_manager
from ..utils import PALETTE, draw_panel, render_text

_dim_cache = {}


def dim(screen, alpha=140, color=(8, 9, 14)):
    key = (screen.get_size(), alpha, color)
    surf = _dim_cache.get(key)
    if surf is None:
        surf = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        surf.fill(color + (alpha,))
        _dim_cache[key] = surf
    screen.blit(surf, (0, 0))


def draw_backdrop(screen, alpha=170):
    dim(screen, alpha)


def panel(screen, rect, title=None, border=None):
    draw_panel(screen, rect, PALETTE["panel"], border or PALETTE["line"], 2)
    draw_panel(screen, rect.inflate(-8, -8), PALETTE["panel_light"], PALETTE["line"], 1)
    if title:
        t = render_text(title, PALETTE["gold"], 36)
        screen.blit(t, t.get_rect(centerx=rect.centerx, top=rect.top + 16))


class OptionList:
    """竖排选项：键盘上下/WS + 鼠标悬停 + 回车/空格/左键确认。"""

    def __init__(self, items, x, y, width, item_height=54, gap=8, font_size=24,
                 horizontal=False):
        self.items = list(items)
        self.horizontal = horizontal
        self.x = x
        self.y = y
        self.width = width
        self.item_height = item_height
        self.gap = gap
        self.font_size = font_size
        self.index = 0
        self.rects = []
        self.hover_index = -1

    def rect_at(self, i):
        if self.horizontal:
            n = max(1, len(self.items))
            w = (self.width - self.gap * (n - 1)) // n
            return pygame.Rect(self.x + i * (w + self.gap), self.y, w, self.item_height)
        return pygame.Rect(self.x, self.y + i * (self.item_height + self.gap),
                           self.width, self.item_height)

    def handle_event(self, event):
        count = len(self.items)
        if count == 0:
            return None
        if event.type == pygame.KEYDOWN:
            back_key = pygame.K_LEFT if self.horizontal else pygame.K_UP
            fwd_key = pygame.K_RIGHT if self.horizontal else pygame.K_DOWN
            back_alt = pygame.K_a if self.horizontal else pygame.K_w
            fwd_alt = pygame.K_d if self.horizontal else pygame.K_s
            if event.key in (back_key, back_alt):
                self.index = (self.index - 1) % count
                resource_manager.play_sound("menu_move")
            elif event.key in (fwd_key, fwd_alt):
                self.index = (self.index + 1) % count
                resource_manager.play_sound("menu_move")
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
                resource_manager.play_sound("menu_select")
                return self.index
        elif event.type == pygame.MOUSEMOTION:
            for i in range(count):
                if self.rect_at(i).collidepoint(event.pos):
                    if self.index != i:
                        self.index = i
                        resource_manager.play_sound("menu_move")
                    break
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i in range(count):
                if self.rect_at(i).collidepoint(event.pos):
                    self.index = i
                    resource_manager.play_sound("menu_select")
                    return i
        return None

    def render(self, screen):
        for i, item in enumerate(self.items):
            r = self.rect_at(i)
            selected = i == self.index
            fill = PALETTE["line"] if selected else PALETTE["panel"]
            draw_panel(screen, r, fill, PALETTE["gold"] if selected else PALETTE["line"], 2)
            color = (255, 240, 200) if selected else PALETTE["text"]
            t = render_text(item, color, self.font_size)
            screen.blit(t, t.get_rect(center=r.center))
