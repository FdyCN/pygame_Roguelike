import pygame

from ..resource_manager import resource_manager
from ..utils import PALETTE, draw_panel, render_text
from .widgets import OptionList

_BG_CACHE = {}


def tiled_background(size, path="packs/pixel_adventure/Background/Blue.png", tint=None):
    """菜单背景：竖向渐变 + 极淡的 PA 底纹 + 四周压暗。

    直接用 PA 那张 64x64 背景平铺会变成「砖墙壁纸」，所以压到很淡当纹理用。
    结果缓存，不要每帧重拼。
    """
    key = (size, path)
    if key in _BG_CACHE:
        return _BG_CACHE[key]
    w, h = size
    surf = pygame.Surface(size).convert()

    top = (0x1b, 0x22, 0x30)
    bottom = (0x0d, 0x10, 0x18)
    for y in range(h):
        t = y / max(1, h - 1)
        c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        pygame.draw.line(surf, c, (0, y), (w, y))

    try:
        tile = resource_manager.load_image(path).copy()
        tile.set_alpha(16)
        tw, th = tile.get_size()
        for y in range(0, h, th):
            for x in range(0, w, tw):
                surf.blit(tile, (x, y))
    except Exception:
        pass

    # 四周压暗
    vig = pygame.Surface(size, pygame.SRCALPHA)
    for i in range(70, 0, -1):
        a = int(120 * (1 - i / 70) ** 1.4)
        if a <= 0:
            continue
        pygame.draw.rect(vig, (0, 0, 0, a), (i, i, w - i * 2, h - i * 2), 1)
    surf.blit(vig, (0, 0))

    _BG_CACHE[key] = surf
    return surf


class MainMenu:
    def __init__(self, screen):
        self.screen = screen
        self.is_active = True
        self.options = ["开始新游戏", "读取存档", "档案", "设置", "退出游戏"]
        self.actions = ["start", "load", "profile", "settings", "quit"]

        w, h = screen.get_size()
        self.list = OptionList(self.options, w // 2 - 160, h // 2 - 30, 320, 56, 14, font_size=24)
        self.option_rects = []
        self._bg = None

    def handle_event(self, event):
        i = self.list.handle_event(event)
        if i is None:
            return None
        return self.actions[i]

    def render(self):
        self.screen.fill(PALETTE["ink"])
        bg = tiled_background(self.screen.get_size())
        self.screen.blit(bg, (0, 0))

        w = self.screen.get_width()
        title = render_text("像 素 生 存", PALETTE["gold"], 72)
        self.screen.blit(title, title.get_rect(centerx=w // 2, top=110))
        sub = render_text("PIXEL SURVIVORS", PALETTE["text_dim"], 24)
        self.screen.blit(sub, sub.get_rect(centerx=w // 2, top=200))

        self.list.render(self.screen)
        self.option_rects = [self.list.rect_at(i) for i in range(len(self.options))]

        hint = render_text("WASD 移动 · ESC 暂停 · F2 显示碰撞框 · F11 全屏", PALETTE["text_dim"], 24)
        self.screen.blit(hint, hint.get_rect(centerx=w // 2,
                                            bottom=self.screen.get_height() - 30))

        from ..version import display
        ver = render_text(display(), PALETTE["line_bright"], 24, shadow=False)
        self.screen.blit(ver, (24, self.screen.get_height() - 34))
