"""出怪导演：梯度解锁、波次节奏、精英/BOSS 时间表。"""
import math

from modules.enemies import spawn_director as sd


def test_phase_one_is_only_weakest():
    """开局只出最基础的怪。"""
    types = {sd.pick_type(0) for _ in range(200)}
    assert types == {"ghost"}


def test_new_enemies_unlock_over_time():
    assert "radish" in {sd.pick_type(90) for _ in range(200)}
    kinds_2min = {sd.pick_type(130) for _ in range(200)}
    assert {"slime", "chicken"} & kinds_2min
    kinds_5min = {sd.pick_type(310) for _ in range(300)}
    assert "angrypig" in kinds_5min and "mushroom" in kinds_5min


def test_interval_gets_tighter_over_time():
    early = sd.current_interval(5)
    mid = sd.current_interval(200)
    late = sd.current_interval(650)
    assert early > mid > late


def test_wave_pulses():
    """同一个阶段内，波峰/波谷的刷怪间隔要明显不同。"""
    samples = [sd.current_interval(20 + i * 0.5) for i in range(44)]  # 一个 22 秒周期
    assert max(samples) / min(samples) > 1.8


def test_phase_table_is_monotonic():
    times = [p["from"] for p in sd.PHASES]
    assert times == sorted(times)
    assert sd.PHASES[0]["from"] == 0


def test_elite_and_boss_schedule_math():
    # 一局 15 分钟：小 boss 2:00 起每 90 秒（一局 9 个），大 boss 8:00 起每 4.5 分钟
    assert sd.RUN_DURATION == 900
    assert sd.ELITE_FIRST == 180
    assert sd.ELITE_INTERVAL == 90
    assert sd.BOSS_FIRST == 480
    assert sd.BOSS_INTERVAL == 270
    elite_times = [sd.ELITE_FIRST + i * sd.ELITE_INTERVAL for i in range(20)]
    elite_times = [t for t in elite_times if t < sd.RUN_DURATION]
    assert len(elite_times) >= 7, "一局应该有多个小 boss（每个掉宝箱）"

    # 合围不能和精英/大 BOSS 撞车，否则会突然堆两层压力
    boss_times = [sd.BOSS_FIRST + i * sd.BOSS_INTERVAL for i in range(5)
                  if sd.BOSS_FIRST + i * sd.BOSS_INTERVAL < sd.RUN_DURATION]
    for t in sd.ENCIRCLE_TIMES:
        for e in elite_times + boss_times:
            assert abs(t - e) >= 40, f"合围 {t}s 和 {e}s 太近了"


def test_elite_spawns_at_five_minutes(game):
    m = game.enemy_manager
    m.spawning_enabled = True
    m.enemies.clear()
    m.game_time = sd.ELITE_FIRST
    m.director.next_elite = sd.ELITE_FIRST
    m.director.next_boss = 10 ** 9
    m.director.tick(0.0, m, game.player)
    elites = [e for e in m.enemies if e.scale > 1.2]
    assert elites, "5 分钟应该刷出一只精英"
    assert m.director.next_elite == sd.ELITE_FIRST + sd.ELITE_INTERVAL


def test_boss_spawns_at_ten_minutes(game):
    m = game.enemy_manager
    m.spawning_enabled = True
    m.enemies.clear()
    m.game_time = sd.BOSS_FIRST
    m.director.next_elite = 10 ** 9
    m.director.next_boss = sd.BOSS_FIRST
    m.director.tick(0.0, m, game.player)
    bosses = [e for e in m.enemies if e.scale >= 1.8]
    assert bosses, "10 分钟应该刷出 BOSS"
    assert bosses[0].max_health > 1000, "BOSS 血量要明显更厚"


def test_director_respects_spawn_toggle(game):
    m = game.enemy_manager
    m.spawning_enabled = False
    before = len(m.enemies)
    m.game_time = 200.0
    m.director.tick(1.0, m, game.player)
    assert len(m.enemies) == before


def test_encircle_spawns_a_ring(game):
    """合围：一圈铁壁围住玩家，而且不进出怪池。"""
    m = game.enemy_manager
    m.spawning_enabled = True
    m.enemies.clear()
    m.director._encircle(m, game.player)

    guards = [e for e in m.enemies if e.type == "wall_guard"]
    assert len(guards) == sd_encircle_count()
    assert all(g.blocking for g in guards)
    assert all(g.damage_taken_mult < 1.0 for g in guards)


def sd_encircle_count():
    return sd.ENCIRCLE_COUNT


def test_wall_guard_is_not_in_normal_pool():
    from modules.enemies.enemy_config import get_spawn_pool

    for t in (0, 300, 900):
        assert "wall_guard" not in get_spawn_pool(t)


def test_wall_guard_blocks_the_player(game):
    """铁壁要把玩家顶开，不打出缺口就出不去。"""
    from modules.enemies.spawn_director import ENCIRCLE_COUNT, ENCIRCLE_RX, ENCIRCLE_RY

    m = game.enemy_manager
    m.spawning_enabled = False
    m.enemies.clear()
    player = game.player
    player.weapons.clear()
    player.health_component.max_health = 99999
    player.health_component.health = 99999
    game.enemy_manager.director._encircle(m, player)
    m.enemies = [e for e in m.enemies if e.type == "wall_guard"][:0]  # 清掉，手动摆
    import math

    for i in range(ENCIRCLE_COUNT):
        a = math.tau * i / ENCIRCLE_COUNT
        m.spawn_enemy("wall_guard", player.world_x + ENCIRCLE_RX * math.cos(a),
                      player.world_y + ENCIRCLE_RY * math.sin(a))

    start = player.world_x
    player.movement.moving["right"] = True
    for _ in range(180):
        game.update(1 / 60)
    moved_free = player.world_x - start

    # 3 秒全速是 600 像素，被墙挡住不可能走这么远
    assert moved_free < 400, f"玩家应该被铁壁挡住，实际走了 {moved_free:.0f}"


def test_wall_guard_takes_reduced_damage(game):
    m = game.enemy_manager
    guard = m.spawn_enemy("wall_guard", 1600, 1600)
    before = guard.health
    guard.take_damage(100)
    assert before - guard.health < 100


def test_wall_guard_keeps_player_rect_in_sync(game):
    """回归：player.rect 现在就是世界坐标，顶人之后必须和 world 对得上。

    （历史上 rect 曾是屏幕坐标，铁壁推人时写成了世界坐标 → 人物永久飞出画面）
    """
    m = game.enemy_manager
    m.spawning_enabled = False
    m.enemies.clear()
    player = game.player
    player.weapons.clear()
    player.health_component.max_health = 99999
    player.health_component.health = 99999

    m.spawn_enemy("wall_guard", player.world_x + 30, player.world_y)
    for _ in range(180):
        player.movement.moving["right"] = True
        game.update(1 / 60)
    assert abs(player.rect.centerx - player.world_x) <= 1
    assert abs(player.rect.centery - player.world_y) <= 1
