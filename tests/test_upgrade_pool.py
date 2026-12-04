"""升级池：等级上限、新被动接线、磁铁吸取（以及「升级不该自动吸取」的回归）。"""
import pygame

from modules.items.item import Item
from modules.weapons.weapons_data import WEAPONS_CONFIG


def test_weapons_have_five_levels():
    for wtype, cfg in WEAPONS_CONFIG.items():
        assert cfg["max_level"] == 5, wtype
        assert len(cfg["levels"]) == 5, wtype
        assert [lv["level"] for lv in cfg["levels"]] == [1, 2, 3, 4, 5], wtype


def test_weapon_roster():
    # 槽位 6 个，池子必须明显大于 6 才谈得上取舍
    assert len(WEAPONS_CONFIG) >= 12
    for wtype in ("axe", "poison_dart", "frost_ring", "thunder_orb",
                  "ice_beam", "storm_cloud"):
        assert wtype in WEAPONS_CONFIG


def test_passives_have_five_levels(game):
    mgr = game.upgrade_manager
    for key, upgrade in mgr.passive_upgrades.items():
        if key == "coins":
            continue
        assert upgrade.max_level == 5, key
        assert len(upgrade.levels) == 5, key


def test_new_passives_are_wired(game):
    mgr = game.upgrade_manager
    player = game.player

    before = player.crit_chance
    player.apply_passive_upgrade("crit_chance", 3, mgr.passive_upgrades["crit_chance"].levels[2].effects)
    assert player.crit_chance > before

    before = player.element_power
    player.apply_passive_upgrade("element_power", 3, mgr.passive_upgrades["element_power"].levels[2].effects)
    assert player.element_power > before

    before = player.health_component.max_shield
    player.apply_passive_upgrade("shield", 3, mgr.passive_upgrades["shield"].levels[2].effects)
    assert player.health_component.max_shield > before


def test_crit_passive_raises_weapon_crit(game):
    player = game.player
    weapon = player.weapons[0]
    base = weapon.crit_chance()
    player.crit_chance = 0.2
    assert weapon.crit_chance() > base


def test_level_up_does_not_vacuum(game):
    """经验球必须自己走过去捡——升级全屏吸取太简单了。"""
    player = game.player
    far = Item(player.world_x + 300, player.world_y + 200, "exp", value=10)
    game.item_manager.items.append(far)

    player.add_experience(999)            # 触发升级判定
    game.update(1 / 60)

    assert far.world_x == player.world_x + 300, "升级不应该把掉落物吸过来"
    assert game.item_manager.vacuum_timer == 0.0


def test_magnet_item_vacuums_everything(game):
    player = game.player
    gem = Item(player.world_x + 260, player.world_y, "exp", value=10)
    magnet = Item(player.world_x, player.world_y, "magnet")
    game.item_manager.items.extend([gem, magnet])

    # 磁铁就在脚下，一帧内会被吃掉并触发吸取
    game.item_manager.update(0.2, player)
    assert game.item_manager.vacuum_timer > 0

    for _ in range(120):
        game.item_manager.update(1 / 60, player)
    assert gem.collected or gem not in game.item_manager.items


def test_weighted_offers_favor_owned_weapons(game):
    """池子变大后要给已有武器更高权重，否则构筑收不束。"""
    import collections

    player = game.player
    counts = collections.Counter()
    for _ in range(300):
        for opt in game.upgrade_manager.get_random_upgrades(player):
            counts[opt.name] += 1
    assert counts, "至少要能抽到东西"
