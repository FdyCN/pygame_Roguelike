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
    assert sd.ELITE_FIRST == 120
    assert sd.ELITE_INTERVAL == 90
    assert sd.BOSS_FIRST == 480
    assert sd.BOSS_INTERVAL == 270
    elite_times = [sd.ELITE_FIRST + i * sd.ELITE_INTERVAL for i in range(20)]
    elite_times = [t for t in elite_times if t < sd.RUN_DURATION]
    assert len(elite_times) >= 8, "一局应该有多个小 boss（每个掉宝箱）"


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
