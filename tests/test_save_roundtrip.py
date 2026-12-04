"""存档往返完整性：武器等级、被动、属性、局内进度都要一致。"""
import pygame

from modules.weapons.weapon_stats import WeaponStatType
from modules.weapons.weapons_data import get_weapon_config


def _max_weapon(player, wtype, level):
    cfg = get_weapon_config(wtype)
    player.add_weapon(wtype)
    for i in range(1, level + 1):
        player.apply_weapon_upgrade(wtype, i, cfg["levels"][i - 1]["effects"])


def _max_passive(game, key, level):
    up = game.upgrade_manager.passive_upgrades[key]
    for i in range(1, level + 1):
        game.player.apply_passive_upgrade(key, i, up.levels[i - 1].effects)


def _snapshot(player):
    return {
        "weapons": [(w.type, w.level) for w in player.weapons],
        "damage": {w.type: w.current_stats.get(WeaponStatType.DAMAGE) for w in player.weapons},
        "passives": dict(player.passive_levels),
        "max_health": player.max_health,
        "attack_power": round(player.attack_power, 4),
        "crit": round(player.crit_chance, 4),
        "level": player.level,
        "coins": player.coins,
    }


def test_save_load_roundtrip_keeps_everything(game, tmp_path):
    player = game.player
    _max_weapon(player, "fireball", 3)
    _max_weapon(player, "frost_nova", 2)
    player.apply_weapon_upgrade("knife", 3, get_weapon_config("knife")["levels"][2]["effects"])
    _max_passive(game, "health", 3)
    _max_passive(game, "attack_power", 2)
    _max_passive(game, "crit_chance", 4)
    player.progression.level = 12
    player.progression.experience = 88
    player.progression.coins = 42
    game.game_time = 123.0
    game.kill_num = 456

    before = _snapshot(player)
    game.save_system.save_game(1, game, pygame.display.get_surface())
    data = game.save_system.load_game(1)
    assert data, "存档读不出来"
    game.load_game_state(data)

    after = _snapshot(game.player)
    for key in before:
        assert before[key] == after[key], f"{key} 读档后不一致：{before[key]} -> {after[key]}"

    assert game.game_time == 123.0
    assert game.kill_num == 456


def test_starting_weapon_level_is_restored(game):
    """回归：起始武器 add_weapon 返回 None，等级曾经恢复不了。"""
    player = game.player
    starter = player.weapons[0].type
    player.apply_weapon_upgrade(starter, 4, get_weapon_config(starter)["levels"][3]["effects"])
    assert player.weapons[0].level == 4

    game.save_system.save_game(2, game, pygame.display.get_surface())
    game.load_game_state(game.save_system.load_game(2))

    restored = next(w for w in game.player.weapons if w.type == starter)
    assert restored.level == 4, "起始武器的等级必须恢复"


def test_loaded_game_keeps_running(game):
    player = game.player
    _max_weapon(player, "fireball", 3)
    game.save_system.save_game(3, game, pygame.display.get_surface())
    game.load_game_state(game.save_system.load_game(3))
    for _ in range(120):
        game.update(1 / 60)
    assert game.player.health > 0
