"""测试公共夹具：无头 pygame + src 加入路径。"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
if SRC not in sys.path:
    sys.path.insert(0, SRC)

import pygame  # noqa: E402
import pytest  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _pygame_session():
    pygame.init()
    pygame.display.set_mode((320, 180))
    yield
    pygame.quit()


@pytest.fixture
def game():
    from modules.game import Game

    screen = pygame.display.set_mode((1280, 720))
    g = Game(screen)
    # 测试里不要弹新手引导（它会冻结世界，导致一堆用例超时）
    g.profile.data["tutorial_seen"] = True
    g._start_game_with_selection("arena_moss", "ninja_frog")
    return g
