"""元素皮肤：每个敌人的每个元素都必须有图，且和原图不一样。"""
import os

import pygame

from modules.enemies.enemy_config import ENEMY_CONFIGS, PA, skinned_animations
from modules.resource_manager import resource_manager

ELEMENTS = ("fire", "ice", "poison", "thunder")


def test_every_enemy_anim_has_all_skins():
    missing = []
    for enemy_type, cfg in ENEMY_CONFIGS.items():
        for anim, info in cfg["animations"].items():
            if not info["file"].startswith(PA + "/"):
                continue
            for element in ELEMENTS:
                rel = skinned_animations(cfg["animations"], element)[anim]["file"]
                if not os.path.exists(os.path.join(resource_manager.resource_dir, rel)):
                    missing.append(rel)
    assert not missing, f"缺皮肤: {missing[:5]}"


def test_skin_differs_from_original():
    for element in ELEMENTS:
        orig = resource_manager.load_image(f"{PA}/Ghost/Idle (44x30).png")
        skin = resource_manager.load_image(f"packs/skins/{element}/Ghost/Idle (44x30).png")
        assert orig.get_size() == skin.get_size()
        a = pygame.image.tobytes(orig, "RGBA")
        b = pygame.image.tobytes(skin, "RGBA")
        assert a != b, f"{element} 皮肤和原图一模一样"
