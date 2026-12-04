"""数值与升级系统测试。"""
from modules.upgrade_system import UpgradeManager, WeaponUpgradeLevel
from modules.weapons.weapon_stats import WeaponStatType
from modules.weapons.weapons_data import WEAPONS_CONFIG, get_weapon_base_stats


def test_knife_level1_damage_is_sane():
    """飞刀 1 级伤害曾经被打成 200（2 级是 20），这里钉死。"""
    dmg = get_weapon_base_stats("knife")[WeaponStatType.DAMAGE]
    # 这里只拦「量级错了」（历史上被打成过 200），具体数值允许调平衡
    assert 10 <= dmg <= 80, f"飞刀 1 级伤害量级不对: {dmg}"


def test_weapon_damage_grows_with_level():
    for weapon_type, cfg in WEAPONS_CONFIG.items():
        damages = [lvl["effects"].get(WeaponStatType.DAMAGE, 0) for lvl in cfg["levels"]]
        assert damages == sorted(damages), f"{weapon_type} 的伤害没有随等级上升: {damages}"


def test_all_weapons_have_attack_speed():
    for weapon_type, cfg in WEAPONS_CONFIG.items():
        for lvl in cfg["levels"]:
            assert WeaponStatType.ATTACK_SPEED in lvl["effects"], \
                f"{weapon_type} Lv{lvl['level']} 缺 ATTACK_SPEED，冷却会退化成默认 1 秒"


def test_upgrade_pool_never_empty(game):
    mgr = UpgradeManager()
    pool = mgr.get_random_upgrades(game.player)
    assert len(pool) >= 1
    assert all(hasattr(p, "effects") for p in pool)


def test_attack_power_is_not_compounding(game):
    """攻击力加成必须从基准值重算，不能在结果上反复乘。"""
    player = game.player
    weapon = player.weapons[0]
    base = weapon.level_base_damage

    weapon._apply_player_attack_power(1.0)
    d1 = weapon.current_stats[WeaponStatType.DAMAGE]

    weapon._apply_player_attack_power(1.2)
    weapon._apply_player_attack_power(1.2)
    d2 = weapon.current_stats[WeaponStatType.DAMAGE]

    assert d1 == base
    assert d2 == round(base * 1.2), "攻击力被反复叠乘了"


def test_level_curve_is_reachable(game):
    player = game.player
    assert player.exp_to_next_level <= 100
    for _ in range(10):
        player.add_experience(player.exp_to_next_level)
        player.level_up()
    assert player.level == 11


def test_weapon_slot_limit(game):
    player = game.player
    assert len(player.weapons) <= 3


def test_passive_slot_limit(game):
    player = game.player
    for name in ("health", "speed", "heal", "luck"):
        pass
    from modules.upgrade_system import UpgradeManager

    mgr = UpgradeManager()
    for i, (key, upgrade) in enumerate(mgr.passive_upgrades.items()):
        if key == "coins":
            continue
        player.apply_passive_upgrade(key, 1, upgrade.levels[0].effects)
    assert len(player.passives) <= player.passive_manager.max_passives
    assert player.passive_manager.max_passives == 6
