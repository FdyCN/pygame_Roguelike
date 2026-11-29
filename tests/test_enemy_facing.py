"""敌人朝向：PixelFrog 原包精灵本身朝左，代码里的左右映射不能反。

曾经因为 R/L 映射写反，所有怪都是「倒着跑」。
"""
import pygame

from modules.resource_manager import resource_manager


def _pixels(surface):
    return pygame.image.tostring(surface, "RGBA")


def test_enemy_frames_are_mapped_by_native_facing(game):
    game.enemy_manager.spawning_enabled = False
    ghost = game.enemy_manager.spawn_enemy("ghost", game.player.world_x + 200,
                                           game.player.world_y)
    raw = resource_manager.load_image("packs/pixel_adventure/Enemies/Ghost/Idle (44x30).png")
    native = raw.subsurface((0, 0, 44, 30))
    assert _pixels(ghost.frames["idle"]["L"][0]) == _pixels(native), \
        "朝左时应该用原始帧（原包朝左）"
    assert _pixels(ghost.frames["idle"]["R"][0]) == _pixels(
        pygame.transform.flip(native, True, False)), "朝右时应该是镜像帧"


def test_enemy_uses_frame_matching_movement(game):
    game.enemy_manager.spawning_enabled = False
    game.player.weapons.clear()
    player = game.player
    right_side = game.enemy_manager.spawn_enemy("chicken", player.world_x + 140, player.world_y)
    left_side = game.enemy_manager.spawn_enemy("chicken", player.world_x - 140, player.world_y)
    right_side.speed = 40
    left_side.speed = 40
    for _ in range(20):
        game.update(1 / 60)
    assert left_side.facing_right is True, "在玩家右边的怪应该朝左…"
    # 右边那只向左跑 -> 面朝左
    assert right_side.facing_right is False
    assert _pixels(left_side.image) != _pixels(right_side.image), "左右两只怪应该是镜像帧"
