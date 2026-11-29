"""地图 / 边界 / 帧率相关的基础检查。"""
from modules.maps_config import MAPS


def test_all_maps_load(game):
    from modules.map_manager import MapManager

    for m in MAPS:
        mm = MapManager(640, 360)
        assert mm.load_map(m["id"]), f"{m['id']} 加载失败"
        assert mm.get_map_size() == (3200, 3200)


def test_boundaries_set(game):
    assert game.player.movement.boundaries is not None
    assert game.enemy_manager.map_boundaries is not None


def test_enemy_spawn_stays_in_bounds(game):
    game.enemy_manager.set_map_boundaries(64, 64, 3136, 3136)
    import math
    for i in range(50):
        game.enemy_manager._spawn_at_angle(game.player, i * 0.3, 400)
    for e in game.enemy_manager.enemies:
        assert 64 - 64 <= e.rect.centerx <= 3136 + 64


def test_view_scale(game):
    from modules.game import VIEW_H, VIEW_W

    assert game.view.get_size() == (VIEW_W, VIEW_H)
    assert game.screen.get_size() == (VIEW_W * 2, VIEW_H * 2)
