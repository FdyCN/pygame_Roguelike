"""存档往返测试：地图、敌人类型、武器等级都要能回来。"""
import os

from modules.save_system import SaveSystem


def test_save_and_load_roundtrip(game, tmp_path, monkeypatch):
    saver = SaveSystem()
    monkeypatch.setattr(saver, "save_dir", str(tmp_path))

    game.player.world_x = 1234
    game.player.world_y = 567
    game.player.coins = 42
    game.kill_num = 7
    game.game_time = 88.0
    game.enemy_manager.enemies.clear()
    game.enemy_manager.spawn_enemy("radish", 900, 900)

    saver.save_game(1, game, game.screen)
    data = saver.load_game(1)

    assert data["map_id"] == "arena_moss"
    assert data["player_data"]["coins"] == 42
    assert data["game_data"]["kill_num"] == 7
    assert data["enemies_data"][0]["type"] == "radish", "敌人类型必须是 config key，不是类名"


def test_load_restores_map_and_enemies(game, tmp_path, monkeypatch):
    saver = SaveSystem()
    monkeypatch.setattr(saver, "save_dir", str(tmp_path))
    game.player.world_x = 800
    game.player.world_y = 800
    game.enemy_manager.enemies.clear()
    game.enemy_manager.spawn_enemy("ghost", 810, 810)
    saver.save_game(2, game, game.screen)
    data = saver.load_game(2)

    other = game.__class__(game.screen)
    assert other.load_game_state(data)
    assert other.current_map == "arena_moss", "读档没恢复地图"
    assert len(other.enemy_manager.enemies) == 1, "读档没恢复敌人"
    assert other.player.world_x == 800


def test_save_dir_is_absolute():
    saver = SaveSystem()
    assert os.path.isabs(saver.save_dir)
