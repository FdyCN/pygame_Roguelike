"""宝箱与武器进化：进化条件、宝箱出什么、精英掉宝箱。"""
from modules.items.item import Item
from modules.weapons.evolution import (EvolutionOption, available_evolutions,
                                       missing_requirements)
from modules.weapons.weapon_stats import WeaponStatType
from modules.weapons.weapons_data import WEAPONS_CONFIG, get_weapon_config


def _max_weapon(player, wtype):
    cfg = get_weapon_config(wtype)
    for lv in range(1, 6):
        player.apply_weapon_upgrade(wtype, lv, cfg["levels"][lv - 1]["effects"])


def _max_passive(game, key):
    up = game.upgrade_manager.passive_upgrades[key]
    for lv in range(1, 6):
        game.player.apply_passive_upgrade(key, lv, up.levels[lv - 1].effects)


def test_every_weapon_has_an_evolution():
    for wtype, cfg in WEAPONS_CONFIG.items():
        evo = cfg.get("evolution")
        assert evo, wtype
        assert evo["name"] and evo["passive"]
        assert evo["passive_level"] == 5, f"{wtype} 的进化要求应该是被动满级"


def test_evolution_needs_both_maxed(game):
    player = game.player
    _max_weapon(player, "knife")
    assert available_evolutions(player) == [], "被动没满级不该给进化"

    _max_passive(game, "attack_power")
    evolutions = available_evolutions(player)
    assert evolutions and evolutions[0][0].type == "knife"


def test_half_maxed_gives_hint(game):
    player = game.player
    _max_passive(game, "attack_power")
    hints = missing_requirements(player)
    assert any("Lv5" in h for h in hints)


def test_chest_offers_evolution_when_available(game):
    player = game.player
    _max_weapon(player, "knife")
    _max_passive(game, "attack_power")

    game.upgrade_menu.show_chest(player, game)
    kinds = [type(o) for o in game.upgrade_menu.options]
    assert EvolutionOption in kinds
    assert game.upgrade_menu.mode == "chest"
    assert game.upgrade_menu.options[0].kind == "evolution"


def test_chest_is_normal_upgrades_without_evolution(game):
    player = game.player
    game.upgrade_menu.show_chest(player, game)
    assert len(game.upgrade_menu.options) == 3
    assert all(not isinstance(o, EvolutionOption) for o in game.upgrade_menu.options)


def test_applying_evolution_boosts_weapon(game):
    player = game.player
    _max_weapon(player, "knife")
    _max_passive(game, "attack_power")

    weapon = next(w for w in player.weapons if w.type == "knife")
    before = weapon.current_stats[WeaponStatType.DAMAGE]
    spec = WEAPONS_CONFIG["knife"]["evolution"]

    game.upgrade_menu.show_chest(player, game)
    option = next(o for o in game.upgrade_menu.options if isinstance(o, EvolutionOption))
    assert option.weapon_type == "knife"

    game.choose_upgrade(option)
    assert weapon.evolved is True
    assert weapon.name == spec["name"]
    assert weapon.current_stats[WeaponStatType.DAMAGE] > before
    assert weapon.icon_path.endswith("_evo.png")


def test_elite_drops_chest(game):
    from modules.items.item_manager import ItemManager

    mgr = ItemManager()
    before = sum(1 for i in mgr.items if i.item_type == "chest")
    mgr.spawn_item(100, 100, enemy_type="bat", player=game.player)
    after = sum(1 for i in mgr.items if i.item_type == "chest")
    assert after > before, "精英必须掉宝箱"


def test_chest_pickup_raises_pending(game):
    player = game.player
    game.item_manager.items.append(Item(player.world_x, player.world_y, "chest"))
    for _ in range(30):
        game.item_manager.update(1 / 60, player)
    assert game.pending_chests >= 1
