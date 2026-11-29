"""元素反应表。"""
import pytest

from modules import elements
from modules.elements import REACTIONS, apply_element
from modules.weapons.weapon_utils import create_weapon


@pytest.fixture
def arena(game):
    game.enemy_manager.spawning_enabled = False
    game.enemy_manager.enemies.clear()
    game.player.weapons.clear()
    return game


def _fresh(arena, x_offset=200, element=None):
    e = arena.enemy_manager.spawn_enemy("radish", arena.player.world_x + x_offset,
                                        arena.player.world_y, element=element)
    e.speed = 0
    e.invincible = False
    e.health = e.max_health = 5000
    return e


def test_six_reactions_defined():
    assert len(REACTIONS) == 6
    for pair in REACTIONS:
        assert len(pair) == 2


def test_first_element_only_marks(arena):
    e = _fresh(arena)
    assert apply_element(e, "fire", arena.player, 50) is None
    assert e.element_mark == "fire"


def test_same_element_refreshes_without_reaction(arena):
    e = _fresh(arena)
    apply_element(e, "ice", arena.player, 50)
    e.element_timer = 1.0
    assert apply_element(e, "ice", arena.player, 50) is None
    assert e.element_timer == elements.MARK_DURATION


@pytest.mark.parametrize("pair,expected", [
    (("fire", "ice"), "蒸汽"),
    (("fire", "poison"), "爆燃"),
    (("fire", "thunder"), "超载"),
    (("ice", "thunder"), "感电"),
    (("ice", "poison"), "凝结"),
    (("poison", "thunder"), "扩散"),
])
def test_each_reaction_triggers(arena, pair, expected):
    e = _fresh(arena)
    a, b = pair
    apply_element(e, a, arena.player, 60)
    hp = e.health
    name = apply_element(e, b, arena.player, 60)
    assert name == expected
    assert e.health < hp, "反应必须造成额外伤害"
    assert e.element_mark is None, "反应后清空标记"


def test_reaction_has_cooldown(arena):
    e = _fresh(arena)
    apply_element(e, "fire", arena.player, 60)
    assert apply_element(e, "ice", arena.player, 60) == "蒸汽"
    # 立刻再挂一次，冷却中不应该再触发
    apply_element(e, "thunder", arena.player, 60)
    assert apply_element(e, "ice", arena.player, 60) is None


def test_mark_expires(arena):
    e = _fresh(arena)
    apply_element(e, "poison", arena.player, 10)
    assert e.element_mark == "poison"
    for _ in range(int(elements.MARK_DURATION * 60) + 10):
        e.update(1 / 60, arena.player)
    assert e.element_mark is None


def test_element_affinity_resists_same_element(arena):
    e = _fresh(arena, element="fire")
    fire = create_weapon("fireball", arena.player)
    ice = create_weapon("frost_nova", arena.player)

    e.invincible = False
    before = e.health
    fire.deal_damage(e, 100, crit=False)
    fire_dmg = before - e.health

    e.invincible = False
    before = e.health
    ice.deal_damage(e, 100, crit=False)
    ice_dmg = before - e.health

    assert fire_dmg < ice_dmg, "火怪应该抗火、但怕冰"


def test_spawned_element_applies_stat_mods(game):
    game.enemy_manager.spawning_enabled = False
    game.enemy_manager.enemies.clear()
    plain = game.enemy_manager.spawn_enemy("ghost", 1000, 1000)
    tanky = game.enemy_manager.spawn_enemy("ghost", 1000, 1000, element="ice")
    assert tanky.max_health > plain.max_health, "冰属性是肉盾型"
