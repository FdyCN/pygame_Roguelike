import pygame

from ..resource_manager import resource_manager
from ..save_system import SaveSystem
from ..utils import PALETTE, draw_panel, render_text
from .widgets import dim

SLOTS = 3


class SaveMenu:
    """存档 / 读档界面。打开时读一次磁盘，之后用缓存（原来每帧读 3 个 json + 截图）。"""

    def __init__(self, screen, is_save_mode=True):
        self.screen = screen
        self.is_active = False
        self.is_save_mode = is_save_mode
        self.save_system = SaveSystem()

        self.slot_width = 620
        self.slot_height = 128
        self.slot_padding = 18
        self.screen_w, self.screen_h = screen.get_size()
        self.start_y = (self.screen_h - (self.slot_height + self.slot_padding) * SLOTS) // 2 + 20

        self.slot_rects = []
        self.selected_index = 0
        self.show_confirm = False
        self.confirm_selected = 1
        self.back_rect = pygame.Rect(28, self.screen_h - 74, 120, 46)

        self._saves = []
        self._thumbs = {}

    # ---------------- 生命周期 ----------------

    def show(self):
        self.is_active = True
        self.show_confirm = False
        self.selected_index = 0
        self.refresh()

    def hide(self):
        self.is_active = False
        self.show_confirm = False

    def refresh(self):
        self._saves = self.save_system.get_all_saves()
        self._thumbs = {}
        for save in self._saves:
            info = save.get("info")
            if not info or not info.get("screenshot_path"):
                continue
            try:
                img = pygame.image.load(info["screenshot_path"]).convert()
                self._thumbs[save["slot_id"]] = pygame.transform.scale(img, (192, 108))
            except Exception:
                pass

    # ---------------- 输入 ----------------

    def handle_event(self, event):
        if not self.is_active:
            return None
        if self.show_confirm:
            return self._handle_confirm(event)

        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w):
                self.selected_index = (self.selected_index - 1) % SLOTS
                resource_manager.play_sound("menu_move")
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.selected_index = (self.selected_index + 1) % SLOTS
                resource_manager.play_sound("menu_move")
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
                return self._choose(self.selected_index)
            elif event.key == pygame.K_ESCAPE:
                return "back"
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.back_rect.collidepoint(event.pos):
                resource_manager.play_sound("menu_select")
                return "back"
            for i, rect in enumerate(self.slot_rects):
                if rect.collidepoint(event.pos):
                    self.selected_index = i
                    resource_manager.play_sound("menu_select")
                    return self._choose(i)
        elif event.type == pygame.MOUSEMOTION:
            for i, rect in enumerate(self.slot_rects):
                if rect.collidepoint(event.pos):
                    if self.selected_index != i:
                        self.selected_index = i
                        resource_manager.play_sound("menu_move")
                    break
        return None

    def _handle_confirm(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_LEFT, pygame.K_a, pygame.K_RIGHT, pygame.K_d):
                self.confirm_selected = 1 - self.confirm_selected
                resource_manager.play_sound("menu_move")
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
                if self.confirm_selected == 0:
                    self.show_confirm = False
                    return None
                self.show_confirm = False
                return f"slot_{self.selected_index + 1}"
            elif event.key == pygame.K_ESCAPE:
                self.show_confirm = False
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            yes = pygame.Rect(self.screen_w // 2 + 10, self.screen_h // 2 + 20, 120, 46)
            no = pygame.Rect(self.screen_w // 2 - 130, self.screen_h // 2 + 20, 120, 46)
            if yes.collidepoint(event.pos):
                self.show_confirm = False
                return f"slot_{self.selected_index + 1}"
            if no.collidepoint(event.pos):
                self.show_confirm = False
        return None

    def _choose(self, index):
        info = self._saves[index].get("info") if index < len(self._saves) else None
        slot_id = index + 1
        if not self.is_save_mode:
            if not info:
                return None
            return self.save_system.load_game(slot_id)
        if info:
            self.show_confirm = True
            self.confirm_selected = 0
            return None
        return f"slot_{slot_id}"

    # ---------------- 渲染 ----------------

    def render(self):
        if not self.is_active:
            return
        dim(self.screen, 190)
        title = "保存游戏" if self.is_save_mode else "读取游戏"
        t = render_text(title, PALETTE["gold"], 48)
        self.screen.blit(t, t.get_rect(centerx=self.screen_w // 2, top=48))

        self.slot_rects = []
        for i in range(SLOTS):
            x = (self.screen_w - self.slot_width) // 2
            y = self.start_y + i * (self.slot_height + self.slot_padding)
            rect = pygame.Rect(x, y, self.slot_width, self.slot_height)
            self.slot_rects.append(rect)

            selected = i == self.selected_index
            draw_panel(self.screen, rect,
                       PALETTE["panel_light"] if selected else PALETTE["panel"],
                       PALETTE["gold"] if selected else PALETTE["line"], 2)

            info = self._saves[i].get("info") if i < len(self._saves) else None
            slot_label = render_text(f"存档 {i + 1}", PALETTE["text_dim"], 24, shadow=False)
            self.screen.blit(slot_label, (rect.x + 16, rect.y + 10))

            thumb = self._thumbs.get(i + 1)
            if thumb:
                self.screen.blit(thumb, (rect.x + 16, rect.y + 12))
            elif info:
                draw_panel(self.screen, pygame.Rect(rect.x + 16, rect.y + 12, 192, 108),
                           PALETTE["ink"], PALETTE["line"], 1)

            tx = rect.x + 224
            if info:
                minutes = int(info["game_time"] // 60)
                seconds = int(info["game_time"] % 60)
                lines = [
                    f"Lv.{info['player_level']}    {minutes:02d}:{seconds:02d}",
                    info["timestamp"],
                ]
                for k, line in enumerate(lines):
                    s = render_text(line, PALETTE["text"], 24, shadow=False)
                    self.screen.blit(s, (tx, rect.y + 22 + k * 32))
            else:
                s = render_text("— 空 —", PALETTE["text_dim"], 24, shadow=False)
                self.screen.blit(s, s.get_rect(center=(rect.centerx, rect.centery)))

        # 返回
        hover = self.back_rect.collidepoint(pygame.mouse.get_pos())
        draw_panel(self.screen, self.back_rect,
                   PALETTE["line"] if hover else PALETTE["panel"],
                   PALETTE["gold"] if hover else PALETTE["line"], 2)
        bt = render_text("返回", PALETTE["text"], 24)
        self.screen.blit(bt, bt.get_rect(center=self.back_rect.center))

        if self.show_confirm:
            self._render_confirm()

    def _render_confirm(self):
        box = pygame.Rect(0, 0, 460, 200)
        box.center = (self.screen_w // 2, self.screen_h // 2)
        draw_panel(self.screen, box, PALETTE["panel"], PALETTE["hp"], 2)
        t = render_text("该槽位已有存档，覆盖？", PALETTE["text"], 24)
        self.screen.blit(t, t.get_rect(centerx=box.centerx, top=box.top + 34))
        for i, label in enumerate(("否", "是")):
            r = pygame.Rect(box.centerx - 130 + i * 140, box.top + 110, 120, 46)
            selected = i == self.confirm_selected
            draw_panel(self.screen, r, PALETTE["line"] if selected else PALETTE["panel"],
                       PALETTE["gold"] if selected else PALETTE["line"], 2)
            tt = render_text(label, (255, 240, 200) if selected else PALETTE["text"], 24)
            self.screen.blit(tt, tt.get_rect(center=r.center))
