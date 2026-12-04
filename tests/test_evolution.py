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
        # 只要求「持有」对应被动，不要求被动满级
        assert evo["passive_level"] == 1, f"{wtype} 的进化只要求持有被动"


def test_evolution_needs_weapon_max_and_passive_owned(game):
    player = game.player
    # 武器没满级：不给
    game.upgrade_manager.passive_upgrades["attack_power"]
    player.apply_passive_upgrade("attack_power", 1,
                                 game.upgrade_manager.passive_upgrades["attack_power"].levels[0].effects)
    assert available_evolutions(player) == [], "武器没满级不该给进化"

    # 武器满级 + 被动只需 1 级
    _max_weapon(player, "knife")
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


def test_chest_pickup_queues_cards(game):
    player = game.player
    game.chest_queue.clear()
    game.item_manager.items.append(Item(player.world_x, player.world_y, "chest", value=3))
    for _ in range(30):
        game.item_manager.update(1 / 60, player)
    assert game.chest_queue == [3], "宝箱要带着「能开几张」进队列"


def test_every_evolution_icon_exists(game):
    """进化卡片的图标路径要和 Weapon.evolve 用同一套推导，否则会缺图。"""
    from modules.weapons.evolution import EvolutionOption

    player = game.player
    for wtype, cfg in WEAPONS_CONFIG.items():
        player.weapons.clear()
        player.weapon_manager.weapon_levels.clear()
        player.add_weapon(wtype)
        weapon = player.weapons[0]
        option = EvolutionOption(weapon, cfg["evolution"])
        assert option.icon is not None, f"{wtype} 的进化卡片没有图标"


def test_chest_cards_roll():
    from modules.items.item_manager import ItemManager

    mgr = ItemManager()
    for _ in range(200):
        assert mgr.roll_chest_cards(boss=False) in (1, 3)
        assert mgr.roll_chest_cards(boss=True) in (1, 3, 5)


def test_chest_gives_multiple_picks(game):
    """一个 3 张卡的宝箱要能连开三次。"""
    game.chest_queue.clear()
    game._on_chest_collected(3)
    assert game.chest_queue == [3]
    game._open_next_chest()
    assert game.upgrade_menu.is_active and game.upgrade_menu.cards_left == 3
    for expected in (2, 1):
        game.choose_upgrade(game.upgrade_menu.options[0])
        assert game.upgrade_menu.cards_left == expected
    game.choose_upgrade(game.upgrade_menu.options[0])
    assert not game.upgrade_menu.is_active
    assert game.chest_queue == []


def test_evolution_card_shows_damage_multiplier(game):
    """进化卡片必须写清楚伤害倍率，不然玩家不知道强在哪。"""
    from modules.weapons.evolution import EvolutionOption

    player = game.player
    player.add_weapon("thunder_beam")
    weapon = next(w for w in player.weapons if w.type == "thunder_beam")
    option = EvolutionOption(weapon, WEAPONS_CONFIG["thunder_beam"]["evolution"])
    assert "damage_mult" in option.effects
    assert option.effects["damage_mult"] > 1.0


def test_evolved_weapon_is_visually_marked(game):
    from modules.weapons.weapons_data import get_weapon_config

    player = game.player
    player.add_weapon("thunder_beam")
    weapon = next(w for w in player.weapons if w.type == "thunder_beam")
    cfg = get_weapon_config("thunder_beam")
    for lv in range(1, 6):
        player.apply_weapon_upgrade("thunder_beam", lv, cfg["levels"][lv - 1]["effects"])
    before = weapon.current_stats[WeaponStatType.DAMAGE]
    weapon.evolve(cfg["evolution"])
    assert weapon.evolved is True
    assert weapon.current_stats[WeaponStatType.DAMAGE] > before
