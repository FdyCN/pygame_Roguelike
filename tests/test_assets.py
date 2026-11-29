"""素材自检：配置里引用的每个文件都必须真实存在。

这一条测试就是为了不再出现「英雄配置写了、图没拷进来」那种静默失败。
"""
import os

import pytest

from modules.enemies.enemy_config import ENEMY_CONFIGS
from modules.hero_config import HERO_CONFIGS
from modules.items.item import EXP_TIERS
from modules.maps_config import MAPS
from modules.resource_manager import resource_manager


def _check(rel):
    path = os.path.join(resource_manager.resource_dir, rel)
    assert os.path.exists(path), f"素材缺失: {rel}"


def test_hero_sprites_exist():
    for hero_id, cfg in HERO_CONFIGS.items():
        for anim, info in cfg["animations"].items():
            _check(info["file"])


def test_enemy_sprites_exist():
    for enemy_type, cfg in ENEMY_CONFIGS.items():
        for anim, info in cfg["animations"].items():
            _check(info["file"])


def test_item_sprites_exist():
    for _, rel, _ in EXP_TIERS:
        _check(f"packs/pixel_adventure/Items/{rel}")


def test_maps_exist():
    for m in MAPS:
        _check(f"maps/{m['id']}.tmx")
        _check(m["preview"])


def test_font_installed():
    from modules.utils import FontManager

    path = FontManager._find_pixel_font()
    assert path and os.path.exists(path), "缺少随包像素字体，中文会变方块"


def test_icons_generated():
    for name in ("knife", "fireball", "nova", "max_health_up", "coin"):
        _check(f"images/ui/icons/{name}.png")


def test_sounds_load():
    resource_manager.init_audio()
    if not resource_manager.audio_enabled:
        pytest.skip("无声卡环境")
    assert resource_manager.get_sound("hit") is not None
