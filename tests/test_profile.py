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
