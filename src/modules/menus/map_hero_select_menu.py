import pygame

from ..hero_config import get_hero_list
from ..maps_config import get_map_list
from ..resource_manager import resource_manager
from ..utils import PALETTE, draw_panel, render_text
from .main_menu import tiled_background


class MapHeroSelectMenu:
    """选地图 + 选英雄。这张界面完全是「数据驱动」的：
    地图来自 maps_config，英雄来自 hero_config，缩略图/立绘都从真实素材取。
    """

    def __init__(self, screen, on_start_game=None, on_back=None, profile=None):
        self.screen = screen
        self.on_start_game = on_start_game
        self.on_back = on_back
        self.active = False

        self.maps = get_map_list()
        self.heroes = get_hero_list()
        self.selected_map = self.maps[0]["id"] if self.maps else None
        self.selected_hero = self.heroes[0]["id"] if self.heroes else None

        # 点击 = 锁定该项；锁定后鼠标划过不会改动选择，再点一次解锁
        self.pinned = {"map": False, "hero": False}
        self.profile = profile
        self.map_rects = []
        self.hero_rects = []
        self.hover_start = False
        self.hover_back = False
        self._preview_cache = {}

        w, h = screen.get_size()
        self.start_btn = pygame.Rect(w // 2 - 210, h - 92, 200, 54)
        self.back_btn = pygame.Rect(w // 2 + 10, h - 92, 200, 54)

    # ---------------- 素材 ----------------

    def _map_preview(self, map_info, size):
        key = (map_info["id"], size)
        if key in self._preview_cache:
            return self._preview_cache[key]
        try:
            img = resource_manager.load_image(map_info["preview"])
            img = pygame.transform.scale(img, size)
        except Exception:
            img = pygame.Surface(size)
            img.fill(map_info.get("accent", (60, 60, 60)))
        self._preview_cache[key] = img
        return img

    def _hero_portrait(self, hero, size):
        key = (hero["id"], size)
        if key in self._preview_cache:
            return self._preview_cache[key]
        surf = pygame.Surface(size, pygame.SRCALPHA)
        try:
            cfg_dir = hero["sprite_dir"]
            path = f"packs/pixel_adventure/Main Characters/{cfg_dir}/Idle (32x32).png"
            img = resource_manager.load_image(path)
            frame = img.subsurface((0, 0, 32, 32))
            frame = pygame.transform.scale(frame, (size[0] - 8, size[1] - 8))
            surf.blit(frame, (4, 4))
        except Exception:
            pygame.draw.circle(surf, PALETTE["line"], (size[0] // 2, size[1] // 2), size[0] // 2)
        self._preview_cache[key] = surf
        return surf

    # ---------------- 输入 ----------------

    def show(self):
        self.active = True
        # 进界面先校正一次：选择项可能来自上次会话或未解锁的默认值
        if self.profile is not None:
            self._ensure_valid()
        resource_manager.play_sound("menu_select")

    def hide(self):
        self.active = False

    def handle_event(self, event):
        if not self.active:
            return None

        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_LEFT, pygame.K_a) and not self.pinned["map"]:
                self._step("map", -1)
            elif event.key in (pygame.K_RIGHT, pygame.K_d) and not self.pinned["map"]:
                self._step("map", 1)
            elif event.key in (pygame.K_UP, pygame.K_w) and not self.pinned["hero"]:
                self._step("hero", -1)
            elif event.key in (pygame.K_DOWN, pygame.K_s) and not self.pinned["hero"]:
                self._step("hero", 1)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
                resource_manager.play_sound("menu_select")
                if self.on_start_game:
                    self.on_start_game(*self.valid_selection())
            elif event.key == pygame.K_ESCAPE:
                if self.on_back:
                    self.on_back()
            return None

        if event.type == pygame.MOUSEMOTION:
            self.hover_start = self.start_btn.collidepoint(event.pos)
            self.hover_back = self.back_btn.collidepoint(event.pos)
            # 锁定的那一栏不吃 hover，避免鼠标一飘就改了选择
            if not self.pinned["map"]:
                for mid, rect in self.map_rects:
                    if rect.collidepoint(event.pos) and self.selected_map != mid \
                            and self._unlocked("map", mid):
                        self.selected_map = mid
                        resource_manager.play_sound("menu_move")
            if not self.pinned["hero"]:
                for hid, rect in self.hero_rects:
                    if rect.collidepoint(event.pos) and self.selected_hero != hid \
                            and self._unlocked("hero", hid):
                        self.selected_hero = hid
                        resource_manager.play_sound("menu_move")
            return None

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for mid, rect in self.map_rects:
                if rect.collidepoint(event.pos):
                    self._click("map", mid)
                    return "map_selected"
            for hid, rect in self.hero_rects:
                if rect.collidepoint(event.pos):
                    self._click("hero", hid)
                    return "hero_selected"
            if self.start_btn.collidepoint(event.pos):
                resource_manager.play_sound("menu_select")
                if self.on_start_game:
                    self.on_start_game(*self.valid_selection())
                return "start_game"
            if self.back_btn.collidepoint(event.pos):
                resource_manager.play_sound("menu_select")
                if self.on_back:
                    self.on_back()
                return "back"
        return None

    def _step(self, kind, delta):
        """只在已解锁的条目之间循环，锁着的直接跳过。"""
        entries = [m["id"] for m in self.maps] if kind == "map" \
            else [h["id"] for h in self.heroes]
        unlocked = [e for e in entries if self._unlocked(kind, e)]
        if not unlocked:
            return
        current = self.selected_map if kind == "map" else self.selected_hero
        idx = unlocked.index(current) if current in unlocked else 0
        nxt = unlocked[(idx + delta) % len(unlocked)]
        if kind == "map":
            self.selected_map = nxt
        else:
            self.selected_hero = nxt
        resource_manager.play_sound("menu_move")

    def valid_selection(self):
        """返回 (map_id, hero_id)，保证都是已解锁的。

        兜底用：就算选择被其它路径改成了锁着的内容，也不能真拿它开局。
        """
        self._ensure_valid()
        return self.selected_map, self.selected_hero

    def _ensure_valid(self):
        if not self._map_unlocked(self.selected_map):
            for m in self.maps:
                if self._map_unlocked(m["id"]):
                    self.selected_map = m["id"]
                    break
        if not self._hero_unlocked(self.selected_hero):
            for h in self.heroes:
                if self._hero_unlocked(h["id"]):
                    self.selected_hero = h["id"]
                    break

    def _click(self, kind, item_id):
        """点一下：选中并锁定；点已锁定的那一项：解锁。"""
        if kind == "map":
            if not self._map_unlocked(item_id):
                from ..unlocks import buy
                ok, _ = buy(self.profile, "map", item_id) if self.profile else (False, "")
                resource_manager.play_sound("upgrade" if ok else "menu_move")
                if not ok:
                    return
            if self.pinned["map"] and self.selected_map == item_id:
                self.pinned["map"] = False
                resource_manager.play_sound("menu_select")
                return
            self.selected_map = item_id
            self.pinned["map"] = True
        else:
            if not self._hero_unlocked(item_id):
                from ..unlocks import buy
                ok, _ = buy(self.profile, "hero", item_id) if self.profile else (False, "")
                resource_manager.play_sound("upgrade" if ok else "menu_move")
                if not ok:
                    return
            if self.pinned["hero"] and self.selected_hero == item_id:
                self.pinned["hero"] = False
                resource_manager.play_sound("menu_select")
                return
            self.selected_hero = item_id
            self.pinned["hero"] = True
        resource_manager.play_sound("menu_select")

    def _unlocked(self, kind, item_id):
        if self.profile is None:
            return True
        from ..unlocks import status
        return status(self.profile, kind, item_id)[0]

    def _hero_unlocked(self, hero_id):
        return self._unlocked("hero", hero_id)

    def _map_unlocked(self, map_id):
        return self._unlocked("map", map_id)

    # ---------------- 渲染 ----------------

    def render(self):
        if not self.active:
            return
        w, h = self.screen.get_size()
        self.screen.blit(tiled_background((w, h)), (0, 0))

        title = render_text("选择地图与英雄", PALETTE["gold"], 48)
        self.screen.blit(title, title.get_rect(centerx=w // 2, top=28))

        # 地图
        self.map_rects = []
        pw, ph = 208, 132
        gap = 24
        total = len(self.maps) * pw + (len(self.maps) - 1) * gap
        x = (w - total) // 2
        y = 108
        label = render_text("地图", PALETTE["text_dim"], 24)
        self.screen.blit(label, (x, y - 32))
        for m in self.maps:
            rect = pygame.Rect(x, y, pw, ph)
            self.map_rects.append((m["id"], rect))
            selected = m["id"] == self.selected_map
            draw_panel(self.screen, rect.inflate(8, 8),
                       PALETTE["panel_light"] if selected else PALETTE["panel"],
                       PALETTE["gold"] if selected else PALETTE["line"], 3 if selected else 2)
            self.screen.blit(self._map_preview(m, (pw, ph)), rect)
            if not self._map_unlocked(m["id"]):
                veil = pygame.Surface((pw, ph), pygame.SRCALPHA)
                veil.fill((8, 10, 16, 195))
                self.screen.blit(veil, rect)
                from ..unlocks import status
                _, reason, cost = status(self.profile, "map", m["id"])
                self._draw_lock(rect, reason, cost)
            if selected and self.pinned["map"]:
                self._draw_pin(rect)
            if not selected:
                veil = pygame.Surface((pw, ph), pygame.SRCALPHA)
                veil.fill((0, 0, 0, 90))
                self.screen.blit(veil, rect)
            name = render_text(m["name"], PALETTE["text"] if selected else PALETTE["text_dim"], 24)
            self.screen.blit(name, name.get_rect(centerx=rect.centerx, top=rect.bottom + 8))
            x += pw + gap

        # 英雄
        self.hero_rects = []
        hw, hh = 132, 132
        gap = 20
        total = len(self.heroes) * hw + (len(self.heroes) - 1) * gap
        x = (w - total) // 2
        y = 348
        label = render_text("英雄", PALETTE["text_dim"], 24)
        self.screen.blit(label, (x, y - 32))
        for hero in self.heroes:
            rect = pygame.Rect(x, y, hw, hh)
            self.hero_rects.append((hero["id"], rect))
            selected = hero["id"] == self.selected_hero
            draw_panel(self.screen, rect.inflate(8, 8),
                       PALETTE["panel_light"] if selected else PALETTE["panel"],
                       hero["accent"] if selected else PALETTE["line"], 3 if selected else 2)
            self.screen.blit(self._hero_portrait(hero, (hw, hh)), rect)
            if not self._hero_unlocked(hero["id"]):
                veil = pygame.Surface((hw, hh), pygame.SRCALPHA)
                veil.fill((8, 10, 16, 190))
                self.screen.blit(veil, rect)
                from ..unlocks import status
                _, reason, cost = status(self.profile, "hero", hero["id"])
                self._draw_lock(rect, reason, cost)
            if selected and self.pinned["hero"]:
                self._draw_pin(rect)
            name = render_text(hero["name"], PALETTE["text"] if selected else PALETTE["text_dim"], 24)
            self.screen.blit(name, name.get_rect(centerx=rect.centerx, top=rect.bottom + 8))
            x += hw + gap

        # 选中英雄：初始武器 + 属性
        self._render_hero_info(self.selected_hero, w)

        hint = render_text("点击锁定选择 · 再点解锁 · 方向键切换 · Enter 开始",
                           PALETTE["text_dim"], 24)
        self.screen.blit(hint, hint.get_rect(centerx=w // 2, top=592))

        # 按钮
        for rect, text, hover in ((self.start_btn, "开始游戏", self.hover_start),
                                  (self.back_btn, "返回", self.hover_back)):
            fill = PALETTE["line"] if hover else PALETTE["panel"]
            draw_panel(self.screen, rect, fill, PALETTE["gold"] if hover else PALETTE["line"], 2)
            t = render_text(text, (255, 240, 200) if hover else PALETTE["text"], 24)
            self.screen.blit(t, t.get_rect(center=rect.center))

    def _draw_lock(self, rect, reason, cost):
        """锁着的格子：未解锁 + 条件 + 价格。格子窄，文字要短。"""
        title = render_text("未解锁", PALETTE["text_dim"], 24)
        self.screen.blit(title, title.get_rect(center=(rect.centerx, rect.centery - 26)))

        label, color = "", PALETTE["text"]
        if reason.startswith("需要成就："):
            label, color = "★ " + reason.split("：", 1)[1], PALETTE["gold"]
        elif cost:
            enough = self.profile.coins >= cost
            label = f"{cost} 金币"
            color = PALETTE["gold"] if enough else (150, 120, 120)
        if label:
            cond = render_text(label, color, 24)
            self.screen.blit(cond, cond.get_rect(center=(rect.centerx, rect.centery)))

        # 成就 + 金币双条件：金币另起一行
        if reason.startswith("需要成就：") and cost:
            enough = self.profile.coins >= cost
            price = render_text(f"{cost} 金币", PALETTE["gold"] if enough else (150, 120, 120), 24)
            self.screen.blit(price, price.get_rect(center=(rect.centerx, rect.centery + 24)))

    def _draw_pin(self, rect):
        """右上角一枚「已锁定」的勾选徽章。"""
        cx, cy = rect.right - 13, rect.top - 9
        pygame.draw.circle(self.screen, PALETTE["gold"], (cx, cy), 13)
        pygame.draw.circle(self.screen, PALETTE["ink"], (cx, cy), 13, 2)
        pygame.draw.lines(self.screen, PALETTE["ink"], False,
                          [(cx - 6, cy), (cx - 1, cy + 5), (cx + 7, cy - 5)], 3)

    def _render_hero_info(self, hero_id, screen_w):
        """两行：初始武器（带图标）+ 英雄定位；下面一行属性。"""
        from ..hero_config import get_hero_config
        from ..weapons.weapons_data import get_weapon_config

        cfg = get_hero_config(hero_id)
        weapon_type = cfg.get("starting_weapon")
        wcfg = get_weapon_config(weapon_type) or {}
        s = cfg["base_stats"]

        icon = None
        icon_path = wcfg.get("icon_path")
        if icon_path:
            try:
                icon = pygame.transform.scale(resource_manager.load_image(icon_path), (26, 26))
            except Exception:
                icon = None

        label = render_text("初始武器", PALETTE["text_dim"], 24, shadow=False)
        name = render_text(wcfg.get("name", weapon_type or "—"),
                           PALETTE["gold"], 24, shadow=False)
        element = wcfg.get("element")
        elem_txt = None
        elem_color = None
        if element:
            from ..elements import element_color, element_name
            elem_txt = render_text(f"[{element_name(element)}]", element_color(element), 24,
                                   shadow=False)
            elem_color = element_color(element)

        desc = render_text(cfg["description"], PALETTE["text_dim"], 24, shadow=False)

        icon_w = (icon.get_width() + 6) if icon else 0
        total = icon_w + label.get_width() + 8 + name.get_width() + 8 \
            + (elem_txt.get_width() + 12 if elem_txt else 0) + desc.get_width()
        x = (screen_w - total) // 2
        y = 522
        if icon:
            self.screen.blit(icon, (x, y + 2))
            x += icon_w
        self.screen.blit(label, (x, y))
        x += label.get_width() + 8
        self.screen.blit(name, (x, y))
        x += name.get_width() + 8
        if elem_txt:
            self.screen.blit(elem_txt, (x, y))
            x += elem_txt.get_width() + 12
        self.screen.blit(desc, (x, y))

        stats_text = (f"生命 {s['max_health']}  ·  速度 {s['speed']}  ·  防御 {s['defense']:g}"
                      f"  ·  攻击 {s['attack_power']:g}  ·  幸运 {s['luck']:g}")
        stat = render_text(stats_text, PALETTE["text"], 24, shadow=False)
        self.screen.blit(stat, stat.get_rect(centerx=screen_w // 2, top=556))

    def _hero_stats_text(self, hero_id):
        from ..hero_config import get_hero_config

        cfg = get_hero_config(hero_id)
        s = cfg["base_stats"]
        return (f"{cfg['description']}    生命 {s['max_health']}  ·  速度 {s['speed']}"
                f"  ·  防御 {s['defense']:g}  ·  攻击 {s['attack_power']:g}"
                f"  ·  幸运 {s['luck']:g}")
