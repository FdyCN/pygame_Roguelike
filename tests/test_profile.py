"""跨局档案：金币、永久强化、成就结算。"""
import json
import os

from modules.achievements import ACHIEVEMENTS, settle
from modules.meta import META_UPGRADES, apply_to_base_stats, buy, can_buy, cost_of
from modules.profile import Profile


def _fresh(tmp_path):
    return Profile(str(tmp_path / "profile.json"))


def test_profile_defaults_and_roundtrip(tmp_path):
    p = _fresh(tmp_path)
    assert p.coins == 0
    assert p.data["stats"]["runs"] == 0
    p.add_coins(120)
    p.set_level("max_health", 2)
    p.save()

    again = Profile(str(tmp_path / "profile.json"))
    assert again.coins == 120
    assert again.level_of("max_health") == 2


def test_profile_survives_broken_file(tmp_path):
    path = tmp_path / "profile.json"
    path.write_text("{ this is not json", encoding="utf-8")
    p = Profile(str(path))
    assert p.coins == 0
    p.save()
    assert json.loads(path.read_text(encoding="utf-8"))["coins"] == 0


def test_meta_buy_and_cost(tmp_path):
    p = _fresh(tmp_path)
    item = META_UPGRADES[0]
    p.add_coins(cost_of(item, 0))
    ok, why = buy(p, item["key"])
    assert ok, why
    assert p.level_of(item["key"]) == 1
    assert p.coins == 0
    # 钱不够就买不了
    ok, _ = can_buy(p, item["key"])
    assert not ok


def test_meta_max_level(tmp_path):
    p = _fresh(tmp_path)
    item = META_UPGRADES[0]
    p.add_coins(99999)
    for _ in range(item["max_level"]):
        assert buy(p, item["key"])[0]
    ok, why = can_buy(p, item["key"])
    assert not ok and "满级" in why


def test_meta_applies_to_base_stats(tmp_path):
    p = _fresh(tmp_path)
    p.set_level("max_health", 3)
    base = {"max_health": 100, "speed": 200}
    boosted = apply_to_base_stats(p, base)
    assert boosted["max_health"] == 100 + 10 * 3
    assert base["max_health"] == 100, "不要改传入的字典"


def test_achievements_grant_once(tmp_path):
    p = _fresh(tmp_path)
    summary = {"kills": 600, "seconds": 200, "victory": False, "level": 10,
               "coins": 10, "damage_taken": 5, "evolutions": 0, "reactions": 0}
    first = settle(p, summary)
    assert any(a["id"] == "killer_500" for a in first)
    coins_after = p.coins

    second = settle(p, summary)
    assert second == [], "成就不能重复发"
    assert p.coins == coins_after


def test_achievement_list_is_sane():
    ids = [a["id"] for a in ACHIEVEMENTS]
    assert len(ids) == len(set(ids)), "成就 id 不能重复"
    for a in ACHIEVEMENTS:
        assert a["reward"] > 0 and callable(a["check"])


def test_run_settlement_banks_coins(game, tmp_path):
    """一局结束要把局内金币汇进档案，并记录战绩。"""
    game.profile = _fresh(tmp_path)      # 别污染真实档案
    game._run_settled = False
    game.kill_num = 42
    game.player.coins = 33
    game.game_time = 200
    game.victory = False
    game._settle_run()

    assert game.profile.coins >= 33
    assert game.profile.data["stats"]["runs"] == 1
    assert game.profile.data["stats"]["total_kills"] == 42
    # 重复结算不应该再加一次
    before = game.profile.coins
    game._settle_run()
    assert game.profile.coins == before


def test_no_profile_written_to_repo_saves():
    """测试不能往仓库的 saves/ 里写真实档案（上面那条就是踩过这个坑）。"""
    import modules.profile as profile_module

    assert profile_module.PROFILE_PATH.replace("\\", "/").endswith("saves/profile.json")


def test_unlock_tables_are_consistent():
    from modules.unlocks import HERO_UNLOCKS, WEAPON_UNLOCKS
    from modules.hero_config import HERO_CONFIGS
    from modules.weapons.weapons_data import WEAPONS_CONFIG

    assert set(HERO_UNLOCKS) == set(HERO_CONFIGS), "英雄解锁表要和英雄表对齐"
    assert set(WEAPON_UNLOCKS) == set(WEAPONS_CONFIG), "武器解锁表要和武器表对齐"
    # 至少留一个是免费的，否则新玩家没东西玩
    assert sum(1 for c in HERO_UNLOCKS.values() if c == 0) >= 1
    assert sum(1 for c in WEAPON_UNLOCKS.values() if c == 0) >= 4


def test_buy_hero_and_weapon(tmp_path):
    from modules.unlocks import available_weapons, buy_hero, buy_weapon, hero_cost, weapon_cost

    p = _fresh(tmp_path)
    before = len(available_weapons(p))
    assert not hero_cost(p, "mask_dude")[0]

    p.add_coins(1000)
    ok, _ = buy_weapon(p, "axe")
    assert ok and len(available_weapons(p)) == before + 1
    ok, _ = buy_hero(p, "mask_dude")
    assert ok and p.is_hero_unlocked("mask_dude")

    # 没钱买不了
    poor = _fresh(tmp_path / "poor")
    ok, why = buy_hero(poor, "mask_dude")
    assert not ok and "金币" in why


def test_locked_weapons_stay_out_of_upgrade_pool(game):
    """没解锁的武器不能出现在三选一里。"""
    from modules.unlocks import available_weapons

    game.player.available_weapons = {"knife", "fireball"}
    names = set()
    for _ in range(200):
        for opt in game.upgrade_manager.get_random_upgrades(game.player):
            names.add(opt.name)
    from modules.weapons.weapons_data import WEAPONS_CONFIG
    locked = [v["name"] for k, v in WEAPONS_CONFIG.items() if k not in ("knife", "fireball")]
    assert not (set(locked) & names), f"出现了未解锁武器: {set(locked) & names}"


def test_achievement_grants_unlock(tmp_path):
    from modules.unlocks import ACHIEVEMENT_UNLOCKS

    p = _fresh(tmp_path)
    target = ACHIEVEMENT_UNLOCKS["clear_15"]
    assert not p.is_hero_unlocked(target)
    summary = {"kills": 10, "seconds": 900, "victory": True, "level": 30,
               "coins": 0, "damage_taken": 1, "evolutions": 0, "reactions": 0}
    settle(p, summary)
    assert p.is_hero_unlocked(target), "通关应该解锁对应英雄"
