"""跨局档案：金币、永久强化、成就结算。"""
import json
import pygame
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
    from modules.unlocks import UNLOCKS
    from modules.hero_config import HERO_CONFIGS
    from modules.maps_config import MAPS
    from modules.weapons.weapons_data import WEAPONS_CONFIG

    kinds = {"hero": set(HERO_CONFIGS), "map": {m["id"] for m in MAPS},
             "weapon": set(WEAPONS_CONFIG)}
    for kind, ids in kinds.items():
        listed = {k.split(":", 1)[1] for k in UNLOCKS if k.startswith(kind + ":")}
        assert listed == ids, f"{kind} 解锁表和配置对不上：{listed ^ ids}"

    # 每个类别至少留一个免费项，新玩家要有东西玩
    for kind in kinds:
        free = [k for k, v in UNLOCKS.items()
                if k.startswith(kind + ":") and not v.get("coins") and not v.get("achievement")]
        assert free, f"{kind} 至少要有一个免费项"


def test_default_available(tmp_path):
    from modules.unlocks import available_heroes, available_maps, available_weapons

    p = _fresh(tmp_path)
    assert len(available_heroes(p)) == 1
    assert len(available_maps(p)) == 1
    assert len(available_weapons(p)) >= 4


def test_buy_with_coins(tmp_path):
    from modules.unlocks import available_weapons, buy, status

    p = _fresh(tmp_path)
    before = len(available_weapons(p))
    ok, reason, _cost = status(p, "weapon", "axe")
    assert not ok and "金币" in reason

    p.add_coins(1000)
    assert buy(p, "weapon", "axe")[0]
    assert len(available_weapons(p)) == before + 1


def test_achievement_only_unlock(tmp_path):
    """有的内容只能靠成就，钱再多也买不到。"""
    from modules.unlocks import available_heroes, buy

    p = _fresh(tmp_path)
    p.add_coins(99999)
    ok, reason = buy(p, "hero", "virtual_guy")
    assert not ok and "成就" in reason
    assert "virtual_guy" not in available_heroes(p)

    p.grant_achievement("killer_1500")
    assert buy(p, "hero", "virtual_guy")[0]
    assert "virtual_guy" in available_heroes(p)


def test_dual_requirement_needs_both(tmp_path):
    """成就 + 金币双条件：缺一个都不行。"""
    from modules.unlocks import buy, status

    p = _fresh(tmp_path)
    p.add_coins(99999)
    assert not buy(p, "map", "arena_frost")[0], "没成就不能买"

    p2 = _fresh(tmp_path / "b")
    p2.grant_achievement("survive_5")
    assert not buy(p2, "map", "arena_frost")[0], "没金币不能买"

    p2.add_coins(1000)
    assert buy(p2, "map", "arena_frost")[0]


def test_achievement_grants_free_content(tmp_path):
    """成就达成时，纯成就条件的内容直接送出。"""
    from modules.unlocks import available_heroes

    p = _fresh(tmp_path)
    summary = {"kills": 2000, "seconds": 100, "victory": False, "level": 10,
               "coins": 0, "damage_taken": 1, "evolutions": 0, "reactions": 0}
    settle(p, summary)
    assert "virtual_guy" in available_heroes(p), "灾厄应该直接送虚拟仔"


def test_locked_weapons_stay_out_of_upgrade_pool(game):
    """没解锁的武器不能出现在三选一里。"""
    game.player.available_weapons = {"knife", "fireball"}
    names = set()
    for _ in range(200):
        for opt in game.upgrade_manager.get_random_upgrades(game.player):
            names.add(opt.name)
    from modules.weapons.weapons_data import WEAPONS_CONFIG
    locked = [v["name"] for k, v in WEAPONS_CONFIG.items() if k not in ("knife", "fireball")]
    assert not (set(locked) & names), f"出现了未解锁武器: {set(locked) & names}"


def test_locked_hero_cannot_be_hovered(game, tmp_path):
    """回归：锁着的英雄不能靠鼠标划过改选中（原来只有点击有校验）。"""
    from modules.profile import Profile

    game.profile = Profile(str(tmp_path / "p.json"))
    menu = game.map_hero_select_menu
    menu.profile = game.profile
    menu.show()

    from modules.hero_config import get_hero_list
    menu.hero_rects = []
    for i, h in enumerate(get_hero_list()):
        menu.hero_rects.append((h["id"], pygame.Rect(i * 100, 0, 80, 80)))

    locked = next(h["id"] for h in get_hero_list() if not menu._hero_unlocked(h["id"]))
    rect = dict(menu.hero_rects)[locked]
    menu.handle_event(pygame.event.Event(pygame.MOUSEMOTION, pos=rect.center,
                                         rel=(0, 0), buttons=(0, 0, 0)))
    assert menu.selected_hero != locked, "hover 锁着的英雄不应该改变选中"


def test_keyboard_skips_locked_heroes(game, tmp_path):
    from modules.profile import Profile

    game.profile = Profile(str(tmp_path / "p.json"))
    menu = game.map_hero_select_menu
    menu.profile = game.profile
    menu.show()
    for _ in range(12):
        menu._step("hero", 1)
        assert menu._hero_unlocked(menu.selected_hero), "方向键不能停到锁着的英雄上"


def test_start_falls_back_to_unlocked(game, tmp_path):
    from modules.profile import Profile

    game.profile = Profile(str(tmp_path / "p.json"))
    menu = game.map_hero_select_menu
    menu.profile = game.profile
    menu.show()
    menu.selected_hero = "virtual_guy"     # 直接篡改成锁着的
    menu.selected_map = "arena_ember"
    assert menu.valid_selection() == ("arena_moss", "ninja_frog")


def test_game_refuses_locked_start(game, tmp_path):
    """最后一道防线：就算 UI 被绕过，Game 也不能用锁定内容开局。"""
    from modules.profile import Profile

    game.profile = Profile(str(tmp_path / "p.json"))
    game._start_game_with_selection("arena_ember", "virtual_guy")
    assert game.current_map == "arena_moss"
    assert game.player.hero_type == "ninja_frog"
