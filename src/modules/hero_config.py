"""
英雄配置。

素材：PixelFrog「Pixel Adventure 1」（CC0 1.0），文件在 assets/packs/pixel_adventure/。

所有动画统一 20fps（原包就是 20fps）。之前代码里写死 0.0333（30fps），
导致所有角色都快了 1.5 倍——别再改回去。
"""

PA = "packs/pixel_adventure/Main Characters"


def _anims(char_dir):
    base = f"{PA}/{char_dir}"
    return {
        "idle": {"file": f"{base}/Idle (32x32).png", "count": 11, "frame": (32, 32), "fps": 20},
        "run":  {"file": f"{base}/Run (32x32).png",  "count": 12, "frame": (32, 32), "fps": 20},
        "hurt": {"file": f"{base}/Hit (32x32).png",  "count": 7,  "frame": (32, 32), "fps": 20},
    }


DEFAULT_HERO_CONFIG = {
    "name": "忍者蛙",
    "description": "平衡型，皮实好上手",
    "sprite_dir": "Ninja Frog",
    "accent": (0x72, 0xa1, 0x1d),
    "animations": _anims("Ninja Frog"),
    "base_stats": {
        "max_health": 100,
        "speed": 200,
        "defense": 0.0,
        "health_regen": 0.0,
        "exp_multiplier": 1.0,
        "pickup_range": 70,
        "attack_power": 1.0,
        "luck": 1.0,
        "crit_chance": 0.0,
        "element_power": 0.0,
        "shield": 0.0,
    },
    "starting_weapon": "knife",
    "unlock_condition": None,
}

HERO_CONFIGS = {
    "ninja_frog": DEFAULT_HERO_CONFIG,
    "mask_dude": {
        "name": "蒙面侠",
        "description": "跑得快、血薄，靠走位",
        "sprite_dir": "Mask Dude",
        "accent": (0xe1, 0xca, 0x33),
        "animations": _anims("Mask Dude"),
        "base_stats": {
            "max_health": 80,
            "speed": 250,
            "defense": 0.0,
            "health_regen": 0.0,
            "exp_multiplier": 1.15,
            "pickup_range": 80,
            "attack_power": 0.9,
            "luck": 1.2,
            "crit_chance": 0.02,
            "element_power": 0.0,
            "shield": 0.0,
        },
        "starting_weapon": "orbit_blade",
        "unlock_condition": None,
    },
    "pink_man": {
        "name": "粉红侠",
        "description": "血厚减伤，站桩也能撑",
        "sprite_dir": "Pink Man",
        "accent": (0xea, 0x71, 0xbd),
        "animations": _anims("Pink Man"),
        "base_stats": {
            "max_health": 130,
            "speed": 180,
            "defense": 0.15,
            "health_regen": 0.5,
            "exp_multiplier": 0.9,
            "pickup_range": 60,
            "attack_power": 1.1,
            "luck": 0.8,
            "crit_chance": 0.0,
            "element_power": 0.0,
            "shield": 0.0,
        },
        "starting_weapon": "poison_cloud",
        "unlock_condition": None,
    },
    "virtual_guy": {
        "name": "虚拟仔",
        "description": "运气好、拾取远，滚雪球型",
        "sprite_dir": "Virtual Guy",
        "accent": (0x8d, 0xc8, 0xe8),
        "animations": _anims("Virtual Guy"),
        "base_stats": {
            "max_health": 90,
            "speed": 210,
            "defense": 0.0,
            "health_regen": 0.2,
            "exp_multiplier": 1.0,
            "pickup_range": 100,
            "attack_power": 1.0,
            "luck": 1.5,
            "crit_chance": 0.0,
            "element_power": 0.0,
            "shield": 0.0,
        },
        "starting_weapon": "thunder_beam",
        "unlock_condition": None,
    },
}


def get_hero_config(hero_type):
    return HERO_CONFIGS.get(hero_type, DEFAULT_HERO_CONFIG)


def get_available_heroes():
    return list(HERO_CONFIGS.keys())


def get_hero_list():
    """给选人界面用：稳定顺序 + 名字/描述/主色。"""
    out = []
    for hero_id, cfg in HERO_CONFIGS.items():
        out.append({
            "id": hero_id,
            "name": cfg["name"],
            "description": cfg["description"],
            "accent": cfg.get("accent", (200, 200, 200)),
            "sprite_dir": cfg.get("sprite_dir"),
            "unlocked": True,
        })
    return out
