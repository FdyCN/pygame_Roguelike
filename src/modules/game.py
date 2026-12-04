import math
import random

import pygame

from . import elements
from .effects import fx
from .enemies.enemy_manager import EnemyManager
from .items.item import Item
from .items.item_manager import ItemManager
from .map_manager import MapManager
from .world.breakable import BOX_COUNT, BoxManager
from .menu import GameOverMenu, PauseMenu, UpgradeMenu
from .menus.main_menu import MainMenu
from .menus.profile_menu import ProfileMenu
from .menus.tutorial_menu import TutorialMenu
from .menus.settings_menu import SettingsMenu
from .menus.map_hero_select_menu import MapHeroSelectMenu
from .menus.save_menu import SaveMenu
from .player import Player
from .profile import Profile
from .resource_manager import resource_manager
from .save_system import SaveSystem
from .ui import UI
from .upgrade_system import PassiveUpgradeLevel, UpgradeManager, WeaponUpgradeLevel
from .weapons.evolution import EvolutionOption
from .utils import PALETTE, apply_mask_collision, render_text

# 世界渲染分辨率见 utils.VIEW_W / VIEW_H（640x360，最后 2x 放大）
from .enemies.spawn_director import RUN_DURATION
from .utils import VIEW_H, VIEW_W  # noqa: E402  (放在文件顶部会打乱 import 顺序)

SCALE = 2


class Game:
    def __init__(self, screen):
        self.screen = screen
        self.running = True
        self.paused = False
        self.game_over = False
        self.victory = False
        self._music_stage = 0
        self.chest_queue = []
        self.chest_cards_left = 0
        self._pause_snapshot = None
        self.in_main_menu = True
        self.in_map_hero_select = False

        self.view = pygame.Surface((VIEW_W, VIEW_H)).convert()
        self.view_center_x = VIEW_W // 2
        self.view_center_y = VIEW_H // 2
        self.screen_center_x = self.screen.get_width() // 2
        self.screen_center_y = self.screen.get_height() // 2

        self.profile = Profile()
        self.profile_menu = ProfileMenu(screen, self.profile)
        self.tutorial_menu = TutorialMenu(screen, self.profile)
        self.settings_menu = SettingsMenu(screen, self.profile)
        self.settings_menu.apply()
        self.run_stats = {"damage_taken": 0.0, "evolutions": 0, "reactions": 0,
                          "reaction_damage": 0}
        self._run_settled = False

        self.player = None
        self.camera_x = 0
        self.camera_y = 0

        self.grid_size = 64
        self.grid_color = (30, 34, 44)

        self.enemy_manager = None
        self.item_manager = None
        self.save_system = SaveSystem()
        self.upgrade_manager = UpgradeManager()
        self.map_manager = MapManager(VIEW_W, VIEW_H)

        self.ui = UI(screen)
        self.ui.set_upgrade_manager(self.upgrade_manager)
        self.main_menu = MainMenu(screen)
        self.pause_menu = PauseMenu(screen)
        self.game_over_menu = GameOverMenu(screen)
        self.upgrade_menu = UpgradeMenu(screen)
        self.save_menu = SaveMenu(screen, True)
        self.load_menu = SaveMenu(screen, False)
        self.map_hero_select_menu = MapHeroSelectMenu(
            screen,
            on_start_game=self._start_game_with_selection,
            on_back=self._back_to_main_menu,
            profile=self.profile,
        )

        self.game_time = 0.0
        self.kill_num = 0
        self.level = 1
        self.current_map = None
        self.pending_levelups = 0

        self.fps_show = False
        self._vignette = self._make_vignette()

    @staticmethod
    def _make_vignette():
        surf = pygame.Surface((VIEW_W, VIEW_H), pygame.SRCALPHA)
        steps = 26
        for i in range(steps):
            a = int(60 * (1 - i / steps) ** 2)
            if a <= 0:
                continue
            pygame.draw.rect(surf, (6, 8, 14, a),
                             (i * 2, i * 2, VIEW_W - i * 4, VIEW_H - i * 4), 2)
        return surf

    # ---------------- 地图 / 开局 ----------------

    def _set_map_boundaries(self):
        if not self.current_map:
            return
        map_width, map_height = self.map_manager.get_map_size()
        fence = 2 * 32
        min_x, min_y = fence, fence
        max_x, max_y = map_width - fence, map_height - fence
        if self.player:
            self.player.movement.set_boundaries(min_x, min_y, max_x, max_y)
        if self.enemy_manager:
            self.enemy_manager.set_map_boundaries(min_x, min_y, max_x, max_y)

    def _reset_world(self, map_id, hero_id):
        self.load_map(map_id)
        map_width, map_height = self.map_manager.get_map_size()

        self.player = Player(map_width // 2, map_height // 2, hero_id)
        self.player.sync_rect()
        self.player.game = self
        from .unlocks import available_weapons, available_maps
        self.player.available_weapons = available_weapons(self.profile)
        self._apply_meta_upgrades()
        self.run_stats = {"damage_taken": 0.0, "evolutions": 0, "reactions": 0,
                          "reaction_damage": 0}
        self._run_settled = False

        self.enemy_manager = EnemyManager()
        self.enemy_manager.set_difficulty("normal")
        self.item_manager = ItemManager()
        self.item_manager.on_chest = self._on_chest_collected
        self.box_manager = BoxManager()
        self.box_manager.spawn_random(
            BOX_COUNT, (map_width, map_height),
            avoid=(self.player.world_x, self.player.world_y))
        elements.bind(self.enemy_manager)
        elements.REACTION_HOOK = self._on_reaction

        self._set_map_boundaries()

        self.game_time = 0.0
        self.kill_num = 0
        self.level = 1
        self.pending_levelups = 0
        self._update_camera()
        self.upgrade_menu.hide()
        self.save_menu.hide()
        self.game_over_menu.hide()
        fx.reset()

    def _start_game_with_selection(self, map_id, hero_id):
        # 最后一道防线：拿锁着的内容开局一律回退到免费项
        from .unlocks import status
        if not status(self.profile, "hero", hero_id)[0]:
            hero_id = "ninja_frog"
        if not status(self.profile, "map", map_id)[0]:
            map_id = "arena_moss"
        self.in_map_hero_select = False
        self.in_main_menu = False
        self.game_over = False
        self.paused = False
        self._reset_world(map_id, hero_id)
        resource_manager.play_music("field", loops=-1)
        if not self.profile.data.get("tutorial_seen"):
            self.tutorial_menu.show()

    def _back_to_main_menu(self):
        self.in_map_hero_select = False
        self.in_main_menu = True

    def start_new_game(self):
        self.in_main_menu = False
        self.in_map_hero_select = True
        self.map_hero_select_menu.show()

    def load_map(self, map_name):
        if self.map_manager.load_map(map_name):
            self.current_map = map_name
            return True
        print(f"加载地图 '{map_name}' 失败")
        return False

    # ---------------- 存档 ----------------

    def load_game_state(self, save_data):
        try:
            self.in_main_menu = False
            self.game_over = False
            self.paused = False

            player_data = save_data.get("player_data", {})
            if not player_data:
                print("存档数据损坏：缺少玩家数据")
                return False

            map_id = save_data.get("map_id") or save_data.get("game_data", {}).get("map_id") or "arena_moss"
            hero_type = player_data.get("hero_type", "ninja_frog")
            self._reset_world(map_id, hero_type)

            p = self.player
            p.health = player_data.get("health", p.health)
            p.progression.level = player_data.get("level", p.progression.level)
            p.progression.experience = player_data.get("experience", 0)
            p.progression.coins = player_data.get("coins", 0)
            p.world_x = player_data.get("world_x", p.world_x)
            p.world_y = player_data.get("world_y", p.world_y)
            p.sync_rect()

            comps = player_data.get("component_states", {})
            if comps:
                movement = comps.get("movement", {})
                if movement.get("speed"):
                    p.movement.speed = movement["speed"]
                health = comps.get("health", {})
                if "defense" in health:
                    p.health_component.defense = health["defense"]
                if "health_regen" in health:
                    p.health_component.health_regen = health["health_regen"]
                prog = comps.get("progression", {})
                if "exp_multiplier" in prog:
                    p.progression.exp_multiplier = prog["exp_multiplier"]
                if "luck" in prog:
                    p.progression.set_luck(prog["luck"])
                passive_levels = comps.get("passive", {}).get("passive_levels", {})
                for passive_type, lvl in passive_levels.items():
                    upgrade = self.upgrade_manager.passive_upgrades.get(passive_type)
                    if not upgrade:
                        continue
                    effects = next((l.effects for l in upgrade.levels if l.level == lvl), None)
                    if effects:
                        p.apply_passive_upgrade(passive_type, lvl, effects)
                p._update_stats()

            # 读档：先清空初始武器，再按存档重建
            # （原来直接 add_weapon 会撞上「已有该武器就返回 None」，
            #   结果起始武器的等级永远恢复不了）
            saved_weapons = player_data.get("weapons", [])
            if saved_weapons:
                p.weapon_manager.weapons.clear()
                p.weapon_manager.weapon_levels.clear()
                for weapon_type, level in saved_weapons:
                    p.add_weapon(weapon_type)
                    upgrade = self.upgrade_manager.weapon_upgrades.get(weapon_type)
                    if not upgrade:
                        continue
                    lvl = max(1, min(int(level), upgrade.max_level))
                    effects = upgrade.levels[lvl - 1].effects
                    p.apply_weapon_upgrade(weapon_type, lvl, effects)

            game_data = save_data.get("game_data", {})
            self.game_time = game_data.get("game_time", 0.0)
            self.kill_num = game_data.get("kill_num", 0)
            self.level = game_data.get("level", 1)
            self.enemy_manager.game_time = self.game_time
            self.enemy_manager.set_difficulty(game_data.get("difficulty", "normal"))
            self.enemy_manager.difficulty_level = max(1, int(self.game_time // 45) + 1)

            self.enemy_manager._opening_wave_done = True   # 读档不要再补开局那波
            for enemy in save_data.get("enemies_data", []):
                try:
                    self.enemy_manager.spawn_enemy(
                        enemy.get("type", "ghost"),
                        enemy.get("x", 0), enemy.get("y", 0),
                        enemy.get("health"),
                    )
                except Exception as e:
                    print(f"加载敌人时出错: {e}")

            self._update_camera()
            self._set_map_boundaries()
            resource_manager.play_music("field", loops=-1)
            return True

        except Exception as e:
            import traceback
            traceback.print_exc()
            print(f"加载存档时出错: {e}")
            self.in_main_menu = True
            return False

    # ---------------- 事件 ----------------

    def handle_event(self, event):
        if self.in_map_hero_select:
            self.map_hero_select_menu.handle_event(event)
            return

        if self.in_main_menu:
            if self.settings_menu.is_active:
                self.settings_menu.handle_event(event)
                return
            if self.profile_menu.is_active:
                if self.profile_menu.handle_event(event) == "back":
                    pass
                return
            if self.load_menu.is_active:
                action = self.load_menu.handle_event(event)
                if action == "back":
                    self.load_menu.hide()
                elif isinstance(action, dict):
                    if self.load_game_state(action):
                        self.in_main_menu = False
                        self.load_menu.hide()
                return
            action = self.main_menu.handle_event(event)
            if action == "start":
                self.start_new_game()
            elif action == "load":
                self.load_menu.show()
            elif action == "profile":
                self.profile_menu.show()
            elif action == "settings":
                self.settings_menu.show()
            elif action == "quit":
                self.running = False
            return

        if self.load_menu.is_active:
            action = self.load_menu.handle_event(event)
            if action == "back":
                self.load_menu.hide()
            elif isinstance(action, dict):
                if self.load_game_state(action):
                    self.load_menu.hide()
                    self.paused = False
            return

        if self.save_menu.is_active:
            action = self.save_menu.handle_event(event)
            if isinstance(action, str) and action.startswith("slot_"):
                slot_id = int(action.split("_")[1])
                self.save_system.save_game(
                    slot_id, self, getattr(self, "_pause_snapshot", None) or self.screen)
                self.save_menu.hide()
                self.pause_menu.hide()
                self.paused = False
                resource_manager.unpause_music()
            elif action == "back":
                self.save_menu.hide()
            return

        if self.game_over:
            action = self.game_over_menu.handle_event(event)
            if action == "restart":
                self.start_new_game()
            elif action == "main_menu":
                self.in_main_menu = True
                self.game_over = False
                resource_manager.stop_music()
            elif action == "exit":
                self.running = False
            return

        if self.paused:
            action = self.pause_menu.handle_event(event)
            if action == "continue":
                self.toggle_pause()
            elif action == "save":
                self.save_menu.show()
            elif action == "restart":
                self.start_new_game()
            elif action == "main_menu":
                self.in_main_menu = True
                self.paused = False
                resource_manager.stop_music()
            elif action == "exit":
                self.running = False
            return

        if self.tutorial_menu.is_active:
            self.tutorial_menu.handle_event(event)
            return

        if self.upgrade_menu.is_active:
            selected = self.upgrade_menu.handle_event(event)
            if selected:
                self.choose_upgrade(selected)
            return

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.toggle_pause()
                return
            if event.key == pygame.K_F2:
                if self.player:
                    self.player.toggle_outline()
                    for enemy in self.enemy_manager.enemies:
                        enemy.toggle_outline()
                return

        if self.player:
            self.player.handle_event(event)

    def choose_upgrade(self, upgrade):
        """选中一个升级选项。菜单和自动化脚本都走这一个入口。"""
        if not upgrade:
            return
        self._apply_upgrade(upgrade)
        self.upgrade_menu.hide()
        resource_manager.play_sound("upgrade")
        if getattr(self.upgrade_menu, "mode", "level") == "chest":
            self.chest_cards_left = max(0, self.chest_cards_left - 1)
            if self.chest_cards_left > 0:
                # 这个宝箱还有卡，重新洗一次三选一继续开
                self.upgrade_menu.show_chest(self.player, self,
                                             cards_left=self.chest_cards_left)
            else:
                self._open_next_chest()
            return
        self.pending_levelups = max(0, self.pending_levelups - 1)
        if self.pending_levelups > 0:
            self.upgrade_menu.show(self.player, self)

    def _open_next_chest(self):
        if self.upgrade_menu.is_active or not self.chest_queue:
            return
        resource_manager.play_sound("chest_open")
        self.chest_cards_left = self.chest_queue.pop(0)
        self.upgrade_menu.show_chest(self.player, self, cards_left=self.chest_cards_left)

    def _apply_meta_upgrades(self):
        """把档案里的永久强化叠到英雄基础属性上。"""
        from .meta import apply_to_base_stats

        base = self.player.hero_config["base_stats"]
        boosted = apply_to_base_stats(self.profile, base)
        self.player.hero_config = dict(self.player.hero_config)
        self.player.hero_config["base_stats"] = boosted
        self.player._update_stats()
        self.player.health_component.health = self.player.max_health

    def build_run_summary(self):
        return {
            "seconds": int(self.game_time),
            "kills": int(self.kill_num),
            "victory": bool(self.victory),
            "level": int(self.player.level) if self.player else 1,
            "coins": int(self.player.coins) if self.player else 0,
            "damage_taken": self.run_stats.get("damage_taken", 0.0),
            "evolutions": self.run_stats.get("evolutions", 0),
            "reactions": self.run_stats.get("reactions", 0),
        }

    MUSIC_SWITCH_AT = 240.0

    def _tick_music(self):
        """4 分钟之后换成战斗曲（只切一次）。"""
        if getattr(self, "_music_stage", 0) >= 1:
            return
        if self.game_time >= self.MUSIC_SWITCH_AT:
            self._music_stage = 1
            resource_manager.play_music("battle", loops=-1)

    def _result_text(self, clock=None):
        if clock is None:
            clock = f"{int(self.game_time // 60):02d}:{int(self.game_time % 60):02d}"
        lines = [f"存活 {clock}   击杀 {self.kill_num}   等级 {self.player.level}"]
        reactions = self.run_stats.get("reactions", 0)
        if reactions:
            dmg = self.run_stats.get("reaction_damage", 0)
            lines.append(f"元素反应 {reactions} 次 · 造成 {dmg} 伤害")
        if self.run_stats.get("evolutions"):
            lines.append(f"进化 {self.run_stats['evolutions']} 把武器")
        return "\n".join(lines)

    def _settle_run(self):
        """一局结束（死亡或通关）：金币入库 + 成就结算。只跑一次。"""
        if self._run_settled or not self.player:
            return
        self._run_settled = True
        from .achievements import settle

        summary = self.build_run_summary()
        earned = self.profile.add_coins(summary["coins"])
        self.profile.record_run(summary["seconds"], summary["kills"], summary["victory"])
        newly = settle(self.profile, summary)
        self.profile.save()
        self.last_run_reward = {"coins": earned, "achievements": newly}

    def _on_box_broken(self, box):
        """打碎木箱：掉金币，偶尔掉血包。"""
        from .effects import fx as _fx

        resource_manager.play_sound("box_break")
        _fx.spawn_particles(box.world_x, box.world_y, (196, 150, 96), 10, 120, (2, 3), (0.2, 0.4))
        _fx.add_trauma(0.08)
        coins = random.randint(2, 5)
        if self.item_manager:
            for _ in range(coins):
                self.item_manager.items.append(
                    Item(box.world_x + random.randint(-12, 12),
                         box.world_y + random.randint(-10, 10), "coin"))
            if random.random() < 0.35:
                self.item_manager.items.append(Item(box.world_x, box.world_y, "health"))

    def _on_reaction(self, reaction, damage=0):
        self.run_stats["reactions"] = self.run_stats.get("reactions", 0) + 1
        self.run_stats["reaction_damage"] = self.run_stats.get("reaction_damage", 0) + int(damage)

    def _on_chest_collected(self, cards=1):
        """捡到宝箱：把「能开几张」塞进队列。"""
        self.chest_queue.append(max(1, int(cards)))

    def _apply_upgrade(self, upgrade_level):
        if isinstance(upgrade_level, EvolutionOption):
            upgrade_level.weapon.evolve(self._evolution_spec(upgrade_level.weapon))
            resource_manager.play_sound("evolve")
            self.run_stats["evolutions"] = self.run_stats.get("evolutions", 0) + 1
            fx.add_banner("进 化 ！", (255, 220, 120), 2.2)
            fx.add_flash(0.4, (255, 220, 120))
            return

        if isinstance(upgrade_level, WeaponUpgradeLevel):
            weapon_type = None
            for t, upgrade in self.upgrade_manager.weapon_upgrades.items():
                if upgrade_level in upgrade.levels:
                    weapon_type = t
                    break
            if weapon_type:
                self.player.apply_weapon_upgrade(weapon_type, upgrade_level.level,
                                                 upgrade_level.effects)
                if not any(w.type == weapon_type for w in self.player.weapons):
                    self.player.add_weapon(weapon_type)
        elif isinstance(upgrade_level, PassiveUpgradeLevel):
            passive_type = None
            for t, upgrade in self.upgrade_manager.passive_upgrades.items():
                if upgrade_level in upgrade.levels:
                    passive_type = t
                    break
            if passive_type:
                self.player.apply_passive_upgrade(passive_type, upgrade_level.level,
                                                  upgrade_level.effects)

    @staticmethod
    def _evolution_spec(weapon):
        return (weapon.config or {}).get("evolution") or {}

    def toggle_pause(self):
        self.paused = not self.paused
        if self.paused:
            # 暂停前存一张「干净的」画面，存档缩略图用它，
            # 这样缩略图里不会拍到暂停面板本身
            try:
                self._pause_snapshot = self.screen.copy()
            except Exception:
                self._pause_snapshot = None
            self.pause_menu.show(self.player, self)
            resource_manager.pause_music()
        else:
            self.pause_menu.hide()
            resource_manager.unpause_music()

    # ---------------- 更新 ----------------

    def update(self, dt):
        if self.in_main_menu or self.in_map_hero_select:
            return

        if not self.game_over and self.game_time >= RUN_DURATION:
            self.game_over = True
            self.victory = True
            self._settle_run()
            self.game_over_menu.show(self._result_text("15:00"), victory=True)
            resource_manager.play_sound("level_up")
            return

        if self.player and self.player.health <= 0 and not self.game_over:
            self.game_over = True
            self._settle_run()
            self.game_over_menu.show(self._result_text())
            resource_manager.play_sound("player_death")
            return

        if self.game_over:
            self.game_over_menu.update(pygame.mouse.get_pos())
            return

        if self.paused or self.upgrade_menu.is_active or self.save_menu.is_active:
            return
        if self.tutorial_menu.is_active:
            return

        # 命中停顿：世界逻辑冻结，特效照常衰减，所以"打中瞬间"有顿挫感
        if fx.consume_hitstop(dt):
            return

        fx.update(dt)
        self.game_time += dt
        self._tick_music()

        if self.player:
            self.player.update(dt)
            self._update_camera()

        if self.enemy_manager and self.player:
            self.enemy_manager.update(dt, self.player)
            self._collect_dead_enemies()
            self.player.update_weapons(dt, self._visible_enemies())
            if self.item_manager:
                self.item_manager.update(dt, self.player)
            if getattr(self, "box_manager", None):
                self.box_manager.update(dt)
            self._check_collisions()

            # 升级判定
            self.level = self.player.level
            while self.player.add_experience(0):
                self.player.level_up()
                self.pending_levelups += 1
                fx.level_up(self.player)
            if self.pending_levelups > 0 and not self.upgrade_menu.is_active:
                self.upgrade_menu.show(self.player, self)
            elif self.chest_queue and not self.upgrade_menu.is_active:
                self._open_next_chest()

    def _update_camera(self):
        """相机跟随玩家，但夹在地图内——否则贴边时会看到地图外的黑块。"""
        cx = self.player.world_x
        cy = self.player.world_y
        if self.map_manager and self.current_map:
            map_w, map_h = self.map_manager.get_map_size()
            half_w = VIEW_W / 2
            half_h = VIEW_H / 2
            if map_w > VIEW_W:
                cx = max(half_w, min(cx, map_w - half_w))
            if map_h > VIEW_H:
                cy = max(half_h, min(cy, map_h - half_h))
        self.camera_x = cx
        self.camera_y = cy

    def _visible_enemies(self):
        """只把屏幕内（+一点余量）的敌人交给武器索敌。

        以前武器能索到 520px 外的敌人，飞刀在你还看不到怪的时候就把它打死了，
        体验上非常怪。现在「看不见的不打」。
        """
        margin = 16  # 只多一点余量：贴边可以，别隔屏 snipe
        cx, cy = self.camera_x, self.camera_y
        hw = VIEW_W / 2 + margin
        hh = VIEW_H / 2 + margin
        return [e for e in self.enemy_manager.enemies
                if abs(e.rect.centerx - cx) <= hw and abs(e.rect.centery - cy) <= hh]

    def _collect_dead_enemies(self):
        """统一处理击杀：计数 + 掉落 + 音效。**唯一入口**。"""
        for event in self.enemy_manager.pop_dead():
            enemy_type, x, y, elite, boss = event
            self.kill_num += 1
            fx.killed_at(x, y, elite)
            if boss:
                fx.add_banner("BOSS 倒下", (255, 200, 120), 2.2)
                fx.add_flash(0.35, (255, 210, 140))
                self.player.add_coins(15)
            if self.item_manager:
                self.item_manager.spawn_item(x, y, enemy_type, self.player,
                                             elite=elite, boss=boss)

    # ---------------- 渲染 ----------------

    def render(self):
        if self.in_main_menu:
            self.screen.fill(PALETTE["ink"])
            if self.settings_menu.is_active:
                self.main_menu.render()
                self.settings_menu.render()
            elif self.profile_menu.is_active:
                self.main_menu.render()
                self.profile_menu.render()
            elif self.load_menu.is_active:
                self.load_menu.render()
            else:
                self.main_menu.render()
            return

        if self.in_map_hero_select:
            self.map_hero_select_menu.render()
            return

        # ---- 世界（640x360，最后 2x 放大）----
        shake_x, shake_y = fx.shake_offset()
        cam_x = self.camera_x + shake_x
        cam_y = self.camera_y + shake_y

        self.view.fill(PALETTE["ink"])
        if self.current_map:
            self.map_manager.render(cam_x, cam_y, self.view)
        else:
            self._draw_grid(self.view)

        if self.enemy_manager:
            self.enemy_manager.render(self.view, cam_x, cam_y,
                                      self.view_center_x, self.view_center_y)
        if self.item_manager:
            self.item_manager.render(self.view, cam_x, cam_y,
                                     self.view_center_x, self.view_center_y)
        if getattr(self, "box_manager", None):
            self.box_manager.render(self.view, cam_x, cam_y,
                                    self.view_center_x, self.view_center_y)
        if self.player:
            self.player.render(
                self.view,
                self.view_center_x + (self.player.world_x - cam_x),
                self.view_center_y + (self.player.world_y - cam_y))
            self.player.render_weapons(self.view, cam_x, cam_y)

        fx.render_world(self.view, cam_x, cam_y)
        self.view.blit(self._vignette, (0, 0))
        pygame.transform.scale(self.view, self.screen.get_size(), self.screen)
        fx.render_overlay(self.screen)
        fx.render_banner(self.screen)

        # ---- UI / 菜单（原分辨率）----
        if self.player:
            self.ui.render(self.player, self.game_time, self.kill_num)

        if self.save_menu.is_active:
            # 存档界面是暂停时打开的，暂停面板不能再画一遍盖在上面
            self.save_menu.render()
        elif self.paused:
            self.pause_menu.render()
        if self.upgrade_menu.is_active:
            self.upgrade_menu.render()
        if self.game_over:
            self.game_over_menu.render()
        if self.tutorial_menu.is_active:
            self.tutorial_menu.render()

    def _draw_grid(self, surface):
        w, h = surface.get_size()
        start_x = (self.view_center_x - int(self.camera_x)) % self.grid_size
        start_y = (self.view_center_y - int(self.camera_y)) % self.grid_size
        x = start_x
        while x < w:
            pygame.draw.line(surface, self.grid_color, (x, 0), (x, h))
            x += self.grid_size
        y = start_y
        while y < h:
            pygame.draw.line(surface, self.grid_color, (0, y), (w, y))
            y += self.grid_size

    # ---------------- 碰撞 ----------------

    def _check_collisions(self):
        if not self.player or not self.enemy_manager:
            return

        player = self.player
        enemies = self.enemy_manager.enemies

        # 投射物 × 敌人
        for weapon in player.weapons:
            for projectile in weapon.get_projectiles():
                px, py = projectile.world_x, projectile.world_y
                p_half = max(projectile.rect.width, projectile.rect.height) / 2
                for enemy in list(enemies):
                    if not enemy.alive():
                        continue
                    dx = enemy.rect.centerx - px
                    dy = enemy.rect.centery - py
                    reach = enemy.rect.width / 2 + p_half
                    if dx * dx + dy * dy > reach * reach:
                        continue

                    # 投射物按「圆形」判定，不做像素级：弹体又小又细，
                    # 像素级会让命中率低得离谱（实测只有 25%）。玩家受击仍然走像素级。
                    should_destroy = weapon.handle_collision(projectile, enemy, enemies)
                    resource_manager.play_sound("hit")
                    if should_destroy:
                        projectile.kill()
                        break

        # 投射物 × 木箱（木箱不进敌人列表，单独判）
        boxes = getattr(getattr(self, "box_manager", None), "boxes", None)
        if boxes:
            for weapon in player.weapons:
                for projectile in weapon.get_projectiles():
                    if projectile.dead:
                        continue
                    box, broke = self.box_manager.hit(
                        projectile.world_x, projectile.world_y,
                        max(projectile.rect.width, projectile.rect.height) / 2,
                        projectile.damage)
                    if box is None:
                        continue
                    if broke:
                        self._on_box_broken(box)
                    resource_manager.play_sound("enemy_hit")
                    projectile.kill()

        # 玩家 × 木箱：走过去撞一下就碎（不然没有敌人时武器不开火，箱子永远打不破）
        boxes = getattr(getattr(self, "box_manager", None), "boxes", None)
        if boxes:
            for box in list(boxes):
                if box.broken:
                    continue
                if math.hypot(box.world_x - player.world_x,
                              box.world_y - player.world_y) > box.size[0] * 0.7 + player.rect.width * 0.4:
                    continue
                box.take_damage(box.health)
                self._on_box_broken(box)
                resource_manager.play_sound("enemy_hit")

        # 玩家 × 敌人（用世界坐标做像素级判定——之前用屏幕 rect，近战永远打不中）
        for enemy in list(enemies):
            if not enemy.alive():
                continue
            dx = enemy.rect.centerx - player.world_x
            dy = enemy.rect.centery - player.world_y
            reach = enemy.rect.width / 2 + player.rect.width / 2
            if dx * dx + dy * dy > reach * reach:
                continue
            # 两边现在都是世界坐标，直接相减就是 mask 偏移
            offset = (enemy.rect.left - player.rect.left,
                      enemy.rect.top - player.rect.top)
            if apply_mask_collision(player, enemy, offset=offset):
                if enemy.attack(player, 1 / 60.0):
                    break

    def _update_game_state(self):
        pass
