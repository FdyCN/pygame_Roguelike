"""打击感四件套：伤害数字 / 闪白 / 屏震 / hitstop 的行为测试。"""
import pygame

from modules.effects import fx
from modules.effects.effect_manager import MAX_NUMBERS


def _reset():
    fx.reset()


def test_hit_spawns_damage_number(game):
    _reset()
    game.enemy_manager.spawning_enabled = False
    game.player.weapons.clear()
    enemy = game.enemy_manager.spawn_enemy("ghost", 900, 900)
    enemy.invincible = False
    enemy.take_damage(37)
    assert len(fx.numbers) == 1
    assert fx.numbers[0].text == "37"


def test_crit_is_bigger_and_gold(game):
    _reset()
    game.enemy_manager.spawning_enabled = False
    game.player.weapons.clear()
    enemy = game.enemy_manager.spawn_enemy("ghost", 900, 900)
    enemy.invincible = False
    enemy.take_damage(120, crit=True)
    n = fx.numbers[0]
    assert n.crit and n.size > 12


def test_hit_sets_enemy_flash(game):
    _reset()
    game.enemy_manager.spawning_enabled = False
    game.player.weapons.clear()
    enemy = game.enemy_manager.spawn_enemy("ghost", 900, 900)
    enemy.invincible = False
    enemy.take_damage(10)
    assert enemy.flash > 0
    for _ in range(20):
        enemy.update(1 / 60, game.player)
    assert enemy.flash == 0


def test_hitstop_freezes_world(game):
    """hitstop 期间世界时间不动。"""
    _reset()
    game.enemy_manager.spawning_enabled = False
    fx.add_hitstop(0.1)
    before = game.game_time
    game.update(1 / 60)
    assert game.game_time == before, "停顿期间不应该推进游戏时间"
    assert fx.hitstop < 0.1


def test_hitstop_expires(game):
    _reset()
    game.enemy_manager.spawning_enabled = False
    fx.add_hitstop(0.05)
    for _ in range(10):
        game.update(1 / 60)
    assert fx.hitstop == 0
    before = game.game_time
    game.update(1 / 60)
    assert game.game_time > before


def test_shake_decays_to_zero():
    _reset()
    fx.add_trauma(0.6)
    assert fx.shake_offset() != (0, 0) or fx.trauma > 0
    for _ in range(120):
        fx.update(1 / 60)
    assert fx.trauma == 0
    assert fx.shake_offset() == (0, 0)


def test_player_hit_triggers_flash_and_number(game):
    _reset()
    player = game.player
    player.health_component.invincible = False
    player.take_damage(11)
    assert fx.flash > 0
    assert any(n.text.startswith("-") for n in fx.numbers)


def test_kill_spawns_particles(game):
    _reset()
    game.enemy_manager.spawning_enabled = False
    game.player.weapons.clear()
    enemy = game.enemy_manager.spawn_enemy("ghost", game.player.world_x + 300,
                                           game.player.world_y)
    enemy.health = 1
    enemy.invincible = False
    enemy.take_damage(50)
    game.update(1 / 60)
    assert len(fx.particles) > 0


def test_numbers_are_capped():
    _reset()
    for i in range(MAX_NUMBERS + 40):
        fx.add_number(0, 0, str(i), (255, 255, 255), 12)
    assert len(fx.numbers) <= MAX_NUMBERS


def test_crit_chance_scales_with_luck(game):
    game.player.weapons.clear()
    game.player.add_weapon("knife")
    weapon = game.player.weapons[0]
    game.player.progression.luck = 1.0
    low = weapon.crit_chance()
    game.player.progression.luck = 3.0
    high = weapon.crit_chance()
    assert 0 < low < high <= weapon.CRIT_CAP


def test_coins_reroll_upgrade_options(game):
    """金币的唯一用途：升级时重掷三选一。"""
    menu = game.upgrade_menu
    game.player.coins = 100
    menu.show(game.player, game)
    before = list(menu.options)
    cost = menu.reroll_cost()
    assert menu.try_reroll() is True
    assert game.player.coins == 100 - cost
    assert menu.reroll_cost() > cost, "重掷一次应该变贵"
    # 选项可能撞车，但消耗一定发生
    assert menu.rerolls == 1
    del before


def test_reroll_blocked_without_coins(game):
    menu = game.upgrade_menu
    game.player.coins = 0
    menu.show(game.player, game)
    assert menu.try_reroll() is False
    assert game.player.coins == 0
    assert menu.rerolls == 0


def test_pause_menu_shows_loadout_without_error(game):
    menu = game.pause_menu
    menu.show(game.player, game)
    menu.render()
    assert menu.is_active


def test_banner_lives_multiple_frames(game):
    """播报不能只活一帧（update 里曾经每帧把它清空）。"""
    _reset()
    fx.add_banner("测试", (255, 200, 100), 1.5)
    seen = 0
    for _ in range(120):
        game.update(1 / 60)
        if fx.banner:
            seen += 1
    assert seen > 60, f"横幅只活了 {seen} 帧"


def test_hitstop_has_cooldown():
    """顿帧要限流，否则一秒十几杀会把游戏冻住。"""
    _reset()
    fx.add_hitstop(0.04)
    assert fx.hitstop > 0
    fx.hitstop = 0.0            # 假装已经消耗完
    fx.add_hitstop(0.04)        # 冷却期内不该再生效
    assert fx.hitstop == 0.0


def test_normal_kill_does_not_hitstop():
    _reset()
    fx.killed_at(0, 0, elite=False)
    assert fx.hitstop == 0.0


def test_elite_kill_does_hitstop():
    _reset()
    fx.killed_at(0, 0, elite=True)
    assert fx.hitstop > 0
