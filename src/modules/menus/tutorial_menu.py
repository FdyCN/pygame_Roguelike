"""新手引导：进游戏前的三页说明。

只弹一次（档案里记 `tutorial_seen`），之后不会再烦人。
设计上刻意做得极短 —— 生存类的教程一旦超过 30 秒，玩家就直接跳过了。
"""
import pygame

from ..resource_manager import resource_manager
from ..utils import PALETTE, draw_panel, render_text

PAGES = [
    {
        "title": "武器全自动",
        "lines": [
            "你不需要攻击。武器会自己索敌、自己开火。",
            "你要做的只有一件事：走位。",
        ],
        "hint": "WASD / 方向键移动",
    },
    {
        "title": "打怪 → 升级 → 三选一",
        "lines": [
            "怪物死后掉经验球，走过去捡起来。",
            "升级时会让你三选一：新武器、武器升级、或者被动。",
        ],
        "hint": "武器槽 6 个、被动槽 6 个，一局点不满，必须取舍",
    },
    {
        "title": "凑元素，开宝箱",
        "lines": [
            "两种不同元素打在同一只怪身上会触发反应（火+毒=爆燃）。",
            "小 boss 掉宝箱；武器满级 + 身上有对应被动，宝箱里就会出隐藏武器。",
        ],
        "hint": "开局先别贪，活到 3 分钟见第一个精英",
    },
]


class TutorialMenu:
    def __init__(self, screen, profile):
        self.screen = screen
        self.profile = profile
        self.is_active = False
        self.page = 0
        self._layout()

    def _layout(self):
        w, h = self.screen.get_size()
        self.rect = pygame.Rect(0, 0, min(780, w - 120), 320)
        self.rect.center = (w // 2, h // 2)

    def show(self):
        self.is_active = True
        self.page = 0
        self._layout()

    def hide(self):
        self.is_active = False
        self.profile.data["tutorial_seen"] = True
        self.profile.save()

    def handle_event(self, event):
        if not self.is_active:
            return None
        advance = False
        if event.type == pygame.KEYDOWN and event.key in (
                pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER, pygame.K_ESCAPE):
            advance = True
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            advance = True
        if not advance:
            return None

        self.page += 1
        resource_manager.play_sound("menu_move")
        if self.page >= len(PAGES):
            self.hide()
            return "done"
        return None

    def render(self):
        if not self.is_active:
            return
        dim = pygame.Surface(self.screen.get_size(), pygame.SRCALPHA)
        dim.fill((6, 8, 14, 215))
        self.screen.blit(dim, (0, 0))

        page = PAGES[self.page]
        draw_panel(self.screen, self.rect, PALETTE["panel"], PALETTE["gold"], 2)

        title = render_text(page["title"], PALETTE["gold"], 36)
        self.screen.blit(title, title.get_rect(centerx=self.rect.centerx, top=self.rect.y + 26))

        y = self.rect.y + 100
        for line in page["lines"]:
            text = render_text(line, PALETTE["text"], 24, shadow=False)
            self.screen.blit(text, text.get_rect(centerx=self.rect.centerx, top=y))
            y += 40

        hint = render_text(page["hint"], PALETTE["text_dim"], 24, shadow=False)
        self.screen.blit(hint, hint.get_rect(centerx=self.rect.centerx, top=y + 10))

        # 页码 + 操作提示
        dots = "  ".join("●" if i == self.page else "○" for i in range(len(PAGES)))
        dot = render_text(dots, PALETTE["gold"], 24, shadow=False)
        self.screen.blit(dot, dot.get_rect(centerx=self.rect.centerx, bottom=self.rect.bottom - 16))

        tip = render_text("Enter / 点击继续", PALETTE["text_dim"], 24, shadow=False)
        self.screen.blit(tip, tip.get_rect(right=self.rect.right - 16, bottom=self.rect.bottom - 16))
