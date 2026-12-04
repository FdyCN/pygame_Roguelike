"""战斗回归测试。

重点是一个曾经真实存在的 P0：玩家受击判定把屏幕坐标和世界坐标混算，
导致近战敌人永远打不到玩家。
"""
import pygame

from modules.player import Player
from modules.utils import apply_mask_collision


def _run(game, seconds, dt=1 / 60):
    for _ in range(int(seconds / dt)):
        game.update(dt)


def test_melee_enemy_can_hurt_player(game):
    """把幽灵放在玩家身上，2 秒内必须掉血。"""
    player = game.player
    game.enemy_manager.spawning_enabled = False
    player.weapons.clear()  # 别让武器先把怪打死
    game.enemy_manager.enemies.clear()
    ghost = game.enemy_manager.spawn_enemy("ghost", player.world_x, player.world_y)
    ghost.speed = 0
    before = player.health
    _run(game, 2.0)
    assert player.health < before, "近战敌人没有造成伤害（坐标系又对不上了）"


def test_melee_enemy_far_away_no_damage(game):
    player = game.player
    game.enemy_manager.spawning_enabled = False
    player.weapons.clear()
    game.enemy_manager.enemies.clear()
    ghost = game.enemy_manager.spawn_enemy("ghost", player.world_x + 400, player.world_y)
    ghost.speed = 0
    before = player.health
    _run(game, 1.0)
    assert player.health == before


def test_weapon_kills_enemy_and_drops(game):
    player = game.player
    game.enemy_manager.spawning_enabled = False
    game.enemy_manager.enemies.clear()
    game.item_manager.items.clear()
    kills_before = game.kill_num
    enemy = game.enemy_manager.spawn_enemy("ghost", player.world_x + 100, player.world_y)
    enemy.speed = 0
    enemy.health = enemy.max_health = 20
    _run(game, 3.0)
    assert not enemy.alive()
    assert game.kill_num > kills_before or game.item_manager.items, "击杀没有结算"


def test_burn_death_counts_as_kill(game):
    """燃烧致死也必须计入击杀并掉经验——之前会被 manager 静默吞掉。"""
    game.enemy_manager.spawning_enabled = False
    game.player.weapons.clear()
    game.enemy_manager.enemies.clear()
    game.item_manager.items.clear()
    enemy = game.enemy_manager.spawn_enemy("ghost", 1000, 1000)
    enemy.speed = 0
    enemy.health = 5
    enemy.apply_burn_effect(50, 2.0)
    kills_before = game.kill_num
    _run(game, 2.0)
    assert not enemy.alive()
    assert game.kill_num == kills_before + 1
    assert len(game.item_manager.items) > 0, "烧死的敌人没掉经验"


def test_projectile_expires_by_lifetime(game):
    """弹体必须有寿命，不能飞出去就不回来（火球曾经漏了自毁）。"""
    from modules.weapons.projectile import Projectile

    weapon = game.player.add_weapon("fireball") or game.player.weapons[-1]
    proj = Projectile(weapon, 100, 100, 1.0, 0.0, weapon.current_stats,
                      weapon.config["projectile"])
    proj.lifetime = 0.2
    for _ in range(30):
        proj.update(1 / 60, [])
    assert proj.dead


def test_mask_collision_uses_explicit_offset():
    a = pygame.Surface((10, 10), pygame.SRCALPHA)
    pygame.draw.rect(a, (255, 0, 0, 255), (0, 0, 10, 10))
    b = pygame.Surface((10, 10), pygame.SRCALPHA)
    pygame.draw.rect(b, (0, 255, 0, 255), (0, 0, 10, 10))

    class S:
        pass

    s1, s2 = S(), S()
    s1.image, s1.rect, s1.mask = a, pygame.Rect(0, 0, 10, 10), None
    s2.image, s2.rect, s2.mask = b, pygame.Rect(500, 500, 10, 10), None
    assert apply_mask_collision(s1, s2, offset=(5, 5))
    assert not apply_mask_collision(s1, s2, offset=(50, 50))


def test_slime_keeps_distance_and_keeps_firing(game):
    """回归：史莱姆原来会一路追到玩家脸上，卡在射程内既不后退也不开火。"""
    import math

    player = game.player
    player.weapons.clear()
    player.health_component.max_health = 99999
    player.health_component.health = 99999

    slime = game.enemy_manager.spawn_enemy("slime", player.world_x + 250, player.world_y)
    slime.max_health = slime.health = 999999

    shots = []
    original = slime._fire_at
    slime._fire_at = lambda pl: (shots.append(1), original(pl))[1]

    for _ in range(60 * 10):
        game.update(1 / 60)

    dist = math.hypot(slime.rect.centerx - player.world_x,
                      slime.rect.centery - player.world_y)
    assert dist > slime.min_attack_range * 0.8, f"史莱姆贴太近了：{dist:.0f}"
    assert len(shots) >= 3, f"10 秒只开了 {len(shots)} 枪，射程逻辑有问题"


def test_screen_shake_is_disabled():
    """画面震动已关闭（玩家反馈没有正反馈）。"""
    from modules.effects import fx

    fx.trauma = 1.0
    assert fx.shake_offset() == (0, 0)
    fx.trauma = 0.0
