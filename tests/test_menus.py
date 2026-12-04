"""新手引导与设置菜单。"""
import pygame

from modules.menus.settings_menu import DEFAULT_SETTINGS, STEPS
from modules.menus.tutorial_menu import PAGES


def test_tutorial_opens_once(game, tmp_path):
    from modules.profile import Profile

    game.profile = Profile(str(tmp_path / "p.json"))
    game.tutorial_menu.profile = game.profile
    game._start_game_with_selection("arena_moss", "ninja_frog")
    assert game.tutorial_menu.is_active, "第一次进游戏应该弹引导"

    for _ in range(len(PAGES)):
        game.tutorial_menu.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
    assert not game.tutorial_menu.is_active
    assert game.profile.data["tutorial_seen"] is True

    # 第二次开局不再弹
    game._start_game_with_selection("arena_moss", "ninja_frog")
    assert not game.tutorial_menu.is_active


def test_tutorial_freezes_world(game, tmp_path):
    from modules.profile import Profile

    game.profile = Profile(str(tmp_path / "p.json"))
    game.tutorial_menu.profile = game.profile
    game.tutorial_menu.show()
    before = game.game_time
    game.update(1 / 60)
    assert game.game_time == before, "引导期间世界应该冻结"


def test_settings_defaults_and_persist(tmp_path):
    from modules.profile import Profile
    from modules.menus.settings_menu import SettingsMenu

    pygame.init()
    screen = pygame.display.set_mode((640, 360))
    profile = Profile(str(tmp_path / "p.json"))
    menu = SettingsMenu(screen, profile)
    data = menu.settings()
    assert data == DEFAULT_SETTINGS

    menu.show()
    menu._adjust(0, -1)
    assert data["music"] < DEFAULT_SETTINGS["music"]
    menu._adjust(2, +1)
    assert data["fullscreen"] is True

    again = Profile(str(tmp_path / "p.json"))
    assert again.data["settings"]["fullscreen"] is True


def test_settings_slider_clamped(tmp_path):
    from modules.profile import Profile
    from modules.menus.settings_menu import SettingsMenu

    screen = pygame.display.set_mode((640, 360))
    profile = Profile(str(tmp_path / "p.json"))
    menu = SettingsMenu(screen, profile)
    for _ in range(STEPS * 3):
        menu._adjust(1, +1)
    assert profile.data["settings"]["sfx"] <= 1.0
    for _ in range(STEPS * 3):
        menu._adjust(1, -1)
    assert profile.data["settings"]["sfx"] >= 0.0
