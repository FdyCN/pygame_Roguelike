"""大 BOSS：阶段转换、召唤、地面重砸。"""
from modules.effects import fx
from modules.enemies.types.boss import ENRAGE_AT, BossEnemy


def test_boss_uses_boss_class(game):
    boss = game.enemy_manager.spawn_enemy(
        "skull", game.player.world_x + 200, game.player.world_y,
        hp_mult=5.0, scale=1.9)
    assert isinstance(boss, BossEnemy)
    assert boss.phase == 1


def test_normal_elite_is_not_boss(game):
    elite = game.enemy_manager.spawn_enemy(
        "bat", game.player.world_x + 200, game.player.world_y,
        hp_mult=2.2, scale=1.35)
    assert not isinstance(elite, BossEnemy)


def test_boss_enrages_below_threshold(game):
    boss = game.enemy_manager.spawn_enemy(
        "skull", game.player.world_x + 200, game.player.world_y,
        hp_mult=5.0, scale=1.9)
    before = boss.speed
    boss.health = boss.max_health * (ENRAGE_AT - 0.05)
    boss.update(1 / 60, game.player)
    assert boss.phase == 2
    assert boss.speed > before, "狂暴后应该更快"


def test_boss_summons_minions(game):
    fx.reset()
    game.enemy_manager.enemies.clear()
    boss = game.enemy_manager.spawn_enemy(
        "skull", game.player.world_x + 200, game.player.world_y,
        hp_mult=5.0, scale=1.9)
    before = len(game.enemy_manager.enemies)
    boss.summon_timer = 0.0
    boss.update(1 / 60, game.player)
    assert len(game.enemy_manager.enemies) > before, "BOSS 应该召唤小怪"


def test_boss_slam_telegraphs_then_damages(game):
    fx.reset()
    player = game.player
    player.health_component.max_health = 500
    player.health_component.health = 500

    boss = game.enemy_manager.spawn_enemy(
        "skull", player.world_x + 200, player.world_y,
        hp_mult=5.0, scale=1.9)
    boss.health = boss.max_health * 0.5
    boss.update(1 / 60, player)          # 进二阶段
    boss.slam_timer = 0.0
    boss.update(1 / 60, player)          # 开始重砸

    assert fx.zones, "重砸前应该有地面预警圈"
    before = player.health
    for _ in range(120):                 # 等预警圈走完
        boss.update(1 / 60, player)
    assert player.health < before, "站在圈里应该吃到伤害"


def test_boss_slam_misses_when_you_move_away(game):
    fx.reset()
    player = game.player
    player.health_component.max_health = 500
    player.health_component.health = 500

    boss = game.enemy_manager.spawn_enemy(
        "skull", player.world_x + 200, player.world_y,
        hp_mult=5.0, scale=1.9)
    boss.health = boss.max_health * 0.5
    boss.update(1 / 60, player)
    boss.slam_timer = 0.0
    boss.update(1 / 60, player)

    before = player.health
    player.world_x += 400                # 跑出圈
    for _ in range(120):
        boss.update(1 / 60, player)
    assert player.health == before, "跑出圈就不该挨打"
