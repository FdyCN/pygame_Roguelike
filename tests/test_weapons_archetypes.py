"""武器原型：加武器只改数据，不用写类。"""
import pygame

from modules.weapons.archetypes import ARCHETYPES
from modules.weapons.weapon_utils import create_weapon, get_available_weapon_types
from modules.weapons.weapons_data import WEAPONS_CONFIG


def _quiet(game):
    game.enemy_manager.spawning_enabled = False
    game.enemy_manager.enemies.clear()
    game.player.weapons.clear()
    game.item_manager.items.clear()


def test_every_weapon_has_valid_archetype():
    for weapon_type, cfg in WEAPONS_CONFIG.items():
        assert cfg.get("archetype") in ARCHETYPES, f"{weapon_type} 的原型不合法"
        assert cfg.get("element") in (None, "fire", "ice", "poison", "thunder")
        assert cfg.get("levels"), f"{weapon_type} 没有等级配置"


def test_all_documented_archetypes_exist():
    for name in ("projectile", "spread", "aura", "orbit", "beam"):
        assert name in ARCHETYPES


def test_creating_any_weapon_does_not_need_a_class(game):
    _quiet(game)
    for weapon_type in get_available_weapon_types():
        weapon = create_weapon(weapon_type, game.player)
        assert weapon is not None
        assert weapon.type == weapon_type
        assert weapon.behavior is not None


def test_every_archetype_runs_without_error(game):
    """每种原型都空跑 1 秒，不能崩。"""
    _quiet(game)
    game.enemy_manager.spawn_enemy("ghost", game.player.world_x + 120,
                                   game.player.world_y).speed = 0
    for weapon_type in get_available_weapon_types():
        weapon = create_weapon(weapon_type, game.player)
        for _ in range(60):
            weapon.update(1 / 60, game.enemy_manager.enemies)
            weapon.render(game.view, game.camera_x, game.camera_y)
        weapon.projectiles.clear()


def test_projectile_pierce_does_not_hit_same_enemy_twice(game):
    _quiet(game)
    player = game.player
    player.pickup_range = 1
    weapon = create_weapon("knife", player)
    weapon.apply_effects(WEAPONS_CONFIG["knife"]["levels"][2]["effects"])
    enemy = game.enemy_manager.spawn_enemy("radish", player.world_x + 200,
                                           player.world_y)
    enemy.speed = 0
    enemy.health = enemy.max_health = 9999
    weapon.update(1 / 60, [enemy])
    for _ in range(240):
        weapon.update(1 / 60, [enemy])
    hits = 0
    from modules.weapons.projectile import Projectile
    for p in weapon.projectiles:
        assert isinstance(p, Projectile)
        hits += len(p.hit_ids)
    # 每个弹体对同一个敌人只记一次
    for p in weapon.projectiles:
        assert len(p.hit_ids) == len(set(p.hit_ids))


def test_aura_hits_enemies_in_radius(game):
    _quiet(game)
    player = game.player
    weapon = create_weapon("poison_cloud", player)
    near = game.enemy_manager.spawn_enemy("radish", player.world_x + 30, player.world_y)
    near.speed = 0
    near.invincible = False
    far = game.enemy_manager.spawn_enemy("radish", player.world_x + 500, player.world_y)
    far.speed = 0
    hp_near, hp_far = near.health, far.health
    for _ in range(120):
        weapon.update(1 / 60, [near, far])
    assert near.health < hp_near
    assert far.health == hp_far


def test_orbit_blade_hits_enemy(game):
    _quiet(game)
    player = game.player
    weapon = create_weapon("orbit_blade", player)
    enemy = game.enemy_manager.spawn_enemy("radish", player.world_x + 46, player.world_y)
    enemy.speed = 0
    enemy.invincible = False
    hp = enemy.health
    for _ in range(180):
        weapon.update(1 / 60, [enemy])
    assert enemy.health < hp


def test_beam_hits_along_line(game):
    _quiet(game)
    player = game.player
    weapon = create_weapon("thunder_beam", player)
    enemy = game.enemy_manager.spawn_enemy("radish", player.world_x + 120,
                                           player.world_y)
    enemy.speed = 0
    enemy.invincible = False
    hp = enemy.health
    fired = False
    for _ in range(180):
        weapon.update(1 / 60, [enemy])
        if weapon.behavior.beams:
            fired = True
    assert enemy.health < hp
    assert fired, "雷光应该真的放出去过"
