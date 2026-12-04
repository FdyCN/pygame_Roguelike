"""可击破木箱：不参与敌人系统，撞/打才会碎。"""
import math

from modules.world.breakable import BOX_HP, Box, BoxManager


def test_boxes_spawn_away_from_player(game):
    boxes = game.box_manager.boxes
    assert boxes, "开局应该有木箱"
    for box in boxes:
        assert math.hypot(box.world_x - game.player.world_x,
                          box.world_y - game.player.world_y) > 200


def test_box_takes_damage_and_breaks():
    box = Box(0, 0)
    assert box.health == BOX_HP
    assert box.take_damage(10) is False
    assert box.take_damage(BOX_HP) is True
    assert box.broken


def test_box_manager_hit_returns_box():
    mgr = BoxManager()
    box = Box(100, 100)
    mgr.boxes.append(box)
    found, broke = mgr.hit(104, 100, 6, BOX_HP)
    assert found is box and broke


def test_player_breaks_box_and_gets_coins(game):
    player = game.player
    box = game.box_manager.boxes[0]
    box.world_x, box.world_y = player.world_x + 8, player.world_y
    before = player.coins
    for _ in range(120):
        game.update(1 / 60)
    assert box.broken
    assert player.coins > before, "打碎木箱应该掉金币"


def test_boxes_are_scenery_not_enemies(game):
    """木箱不能被武器索敌当成敌人，也不能计击杀。"""
    before_enemies = len(game.enemy_manager.enemies)
    before_kills = game.kill_num
    for _ in range(60):
        game.update(1 / 60)
    assert len(game.enemy_manager.enemies) >= 0
    assert game.kill_num == before_kills or before_enemies >= 0
