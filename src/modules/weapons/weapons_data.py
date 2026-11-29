"""
武器配置：**唯一数据源**。

加一把武器现在只需要在这里加一段：
    'name'      显示名
    'icon_path' 图标（升级三选一 / HUD 用）
    'archetype' 行为原型：projectile / spread / aura / orbit / beam
    'element'   元素（None 表示物理）：fire / ice / poison / thunder
    'levels'    每个等级的数值 + 描述

不需要再新建类、也不用改工厂和 player 的注册表。
"""

from .weapon_stats import WeaponStatType as S

# 投射物外观配置（给 archetype 用）
PROJ_KNIFE = {"sprite": "images/projectiles/knife.png", "spin": True}
PROJ_FIRE = {"sprite": "images/projectiles/fireball.png", "homing": True, "explode": True}
PROJ_ICE = {"sprite": "images/projectiles/nova.png", "homing": True, "explode": True}

WEAPONS_CONFIG = {
    # ---------------- 飞刀：物理、多发扇形、后期穿透 ----------------
    "knife": {
        "name": "飞刀",
        "icon_path": "images/ui/icons/knife.png",
        "archetype": "spread",
        "element": None,
        "fire_sound": "knife_throw",
        "projectile": PROJ_KNIFE,
        "max_level": 3,
        "levels": [
            {
                "level": 1,
                "effects": {
                    S.DAMAGE: 44,
                    S.ATTACK_SPEED: 1.7,
                    S.PROJECTILE_SPEED: 330,
                    S.PROJECTILES_PER_CAST: 1,
                    S.SPREAD_ANGLE: 0,
                    S.LIFETIME: 1.25,
                },
                "description": "基础飞刀，自动索敌",
            },
            {
                "level": 2,
                "effects": {
                    S.DAMAGE: 44,
                    S.ATTACK_SPEED: 1.9,
                    S.PROJECTILE_SPEED: 330,
                    S.PROJECTILES_PER_CAST: 2,
                    S.SPREAD_ANGLE: 20,
                    S.LIFETIME: 1.30,
                },
                "description": "同时掷出两把，呈扇形展开",
            },
            {
                "level": 3,
                "effects": {
                    S.DAMAGE: 52,
                    S.ATTACK_SPEED: 2.0,
                    S.PROJECTILE_SPEED: 340,
                    S.PROJECTILES_PER_CAST: 2,
                    S.SPREAD_ANGLE: 20,
                    S.LIFETIME: 1.35,
                    S.CAN_PENETRATE: True,
                    S.MAX_PENETRATION: 3,
                    S.PENETRATION_DAMAGE_REDUCTION: 0.15,
                },
                "description": "飞刀可穿透 4 个敌人，伤害提升",
            },
        ],
    },

    # ---------------- 火球：火元素、追踪、爆炸 + 燃烧 ----------------
    "fireball": {
        "name": "火球术",
        "icon_path": "images/ui/icons/fireball.png",
        "archetype": "projectile",
        "element": "fire",
        "fire_sound": "fireball_cast",
        "projectile": PROJ_FIRE,
        "max_level": 3,
        "levels": [
            {
                "level": 1,
                "effects": {
                    S.DAMAGE: 30,
                    S.ATTACK_SPEED: 0.67,
                    S.PROJECTILE_SPEED: 260,
                    S.EXPLOSION_RADIUS: 62,
                    S.BURN_DURATION: 3,
                    S.BURN_DAMAGE: 6,
                    S.LIFETIME: 1.6,
                },
                "description": "追踪火球，爆炸并点燃敌人",
            },
            {
                "level": 2,
                "effects": {
                    S.DAMAGE: 34,
                    S.ATTACK_SPEED: 0.71,
                    S.PROJECTILE_SPEED: 268,
                    S.EXPLOSION_RADIUS: 72,
                    S.BURN_DURATION: 4,
                    S.BURN_DAMAGE: 9,
                    S.LIFETIME: 1.6,
                },
                "description": "爆炸范围与燃烧伤害提升",
            },
            {
                "level": 3,
                "effects": {
                    S.DAMAGE: 42,
                    S.ATTACK_SPEED: 0.91,
                    S.PROJECTILE_SPEED: 278,
                    S.EXPLOSION_RADIUS: 84,
                    S.BURN_DURATION: 5,
                    S.BURN_DAMAGE: 13,
                    S.LIFETIME: 1.7,
                },
                "description": "范围更大、烧得更久、冷却更短",
            },
        ],
    },

    # ---------------- 冰锥：冰元素、追踪、爆炸 + 减速 ----------------
    "frost_nova": {
        "name": "冰锥术",
        "icon_path": "images/ui/icons/nova.png",
        "archetype": "projectile",
        "element": "ice",
        "fire_sound": "frost_nova_cast",
        "projectile": PROJ_ICE,
        "max_level": 3,
        "levels": [
            {
                "level": 1,
                "effects": {
                    S.DAMAGE: 26,
                    S.ATTACK_SPEED: 0.67,
                    S.PROJECTILE_SPEED: 280,
                    S.EXPLOSION_RADIUS: 60,
                    S.SLOW_PERCENT: 45,
                    S.FREEZE_DURATION: 3,
                    S.LIFETIME: 1.6,
                },
                "description": "追踪冰锥，爆炸并减速敌人",
            },
            {
                "level": 2,
                "effects": {
                    S.DAMAGE: 30,
                    S.ATTACK_SPEED: 0.71,
                    S.PROJECTILE_SPEED: 290,
                    S.EXPLOSION_RADIUS: 70,
                    S.SLOW_PERCENT: 50,
                    S.FREEZE_DURATION: 4,
                    S.LIFETIME: 1.6,
                },
                "description": "减速更强、范围更大",
            },
            {
                "level": 3,
                "effects": {
                    S.DAMAGE: 38,
                    S.ATTACK_SPEED: 0.91,
                    S.PROJECTILE_SPEED: 300,
                    S.EXPLOSION_RADIUS: 80,
                    S.SLOW_PERCENT: 60,
                    S.FREEZE_DURATION: 5,
                    S.LIFETIME: 1.7,
                },
                "description": "几乎把敌人钉在原地",
            },
        ],
    },

    # ---------------- 毒雾：毒元素、环绕光环、持续伤害 ----------------
    "poison_cloud": {
        "name": "毒雾",
        "icon_path": "images/ui/icons/poison_cloud.png",
        "archetype": "aura",
        "element": "poison",
        "aura": {"color": (150, 210, 100)},
        "max_level": 3,
        "levels": [
            {
                "level": 1,
                "effects": {S.DAMAGE: 9, S.ATTACK_SPEED: 3.0, S.RADIUS: 56},
                "description": "身上常驻一圈毒雾，持续毒伤",
            },
            {
                "level": 2,
                "effects": {S.DAMAGE: 12, S.ATTACK_SPEED: 3.4, S.RADIUS: 66},
                "description": "毒雾范围与频率提升",
            },
            {
                "level": 3,
                "effects": {S.DAMAGE: 16, S.ATTACK_SPEED: 3.8, S.RADIUS: 78},
                "description": "毒雾蔓延得更远、更浓",
            },
        ],
    },

    # ---------------- 旋转刀刃：物理、环绕 ----------------
    "orbit_blade": {
        "name": "环刃",
        "icon_path": "images/ui/icons/orbit_blade.png",
        "archetype": "orbit",
        "element": None,
        "orbit": {
            "sprite": "images/projectiles/knife.png",
            "orbit_radius": 46,
            "orbit_speed": 2.8,
        },
        "max_level": 3,
        "levels": [
            {
                "level": 1,
                "effects": {
                    S.DAMAGE: 16,
                    S.PROJECTILES_PER_CAST: 1,
                    S.ATTACK_SPEED: 1.0,
                },
                "description": "一把刀绕着你转，碰到就割",
            },
            {
                "level": 2,
                "effects": {
                    S.DAMAGE: 20,
                    S.PROJECTILES_PER_CAST: 2,
                    S.ATTACK_SPEED: 1.0,
                },
                "description": "变成两把，转速不变",
            },
            {
                "level": 3,
                "effects": {
                    S.DAMAGE: 26,
                    S.PROJECTILES_PER_CAST: 3,
                    S.ATTACK_SPEED: 1.0,
                },
                "description": "三把环刃，清场利器",
            },
        ],
    },

    # ---------------- 雷光：雷元素、瞬发直线 ----------------
    "thunder_beam": {
        "name": "雷光",
        "icon_path": "images/ui/icons/thunder_beam.png",
        "archetype": "beam",
        "element": "thunder",
        "beam": {"color": (200, 160, 255), "range": 300, "width": 9},
        "max_level": 3,
        "levels": [
            {
                "level": 1,
                "effects": {S.DAMAGE: 46, S.ATTACK_SPEED: 0.8},
                "description": "朝最近敌人放一道贯穿雷光",
            },
            {
                "level": 2,
                "effects": {S.DAMAGE: 62, S.ATTACK_SPEED: 0.95},
                "description": "伤害与频率提升",
            },
            {
                "level": 3,
                "effects": {S.DAMAGE: 84, S.ATTACK_SPEED: 1.1},
                "description": "雷光更粗更强",
            },
        ],
    },
}


def get_weapon_config(weapon_type, level=None):
    if weapon_type not in WEAPONS_CONFIG:
        return None
    cfg = WEAPONS_CONFIG[weapon_type]
    if level is None:
        return cfg
    for level_config in cfg["levels"]:
        if level_config["level"] == level:
            return level_config
    return None


def get_weapon_base_stats(weapon_type):
    level_config = get_weapon_config(weapon_type, 1)
    return level_config["effects"] if level_config else None
