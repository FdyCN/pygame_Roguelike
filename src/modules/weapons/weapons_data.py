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
# 冰锥是"丢出去就直飞"，只有火球和雷球会追踪
PROJ_ICE = {"sprite": "images/projectiles/nova.png", "homing": False, "explode": True}
PROJ_AXE = {"sprite": "images/projectiles/axe.png", "spin": True}
PROJ_THUNDER = {"sprite": "images/projectiles/orb.png", "homing": True, "explode": True}

WEAPONS_CONFIG = {
    # ---------------- 飞刀：物理、多发扇形、后期穿透 ----------------
    "knife": {
        "name": "飞刀",
        "icon_path": "images/ui/icons/knife.png",
        "archetype": "spread",
        "element": None,
        "fire_sound": "knife_throw",
        "projectile": PROJ_KNIFE,
        "evolution": {
            "special": "boomerang",
            "passive": "attack_power", "passive_level": 1, "name": "千刃",
            "damage_mult": 1.6,
            "extra": {S.PROJECTILES_PER_CAST: 4, S.MAX_PENETRATION: 8,
                      S.PENETRATION_DAMAGE_REDUCTION: 0.0},
            "desc": "四刀齐发，穿透不衰减",
        },
        "max_level": 5,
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
            {
                "level": 4,
                "effects": {
                    S.DAMAGE: 58,
                    S.ATTACK_SPEED: 2.0,
                    S.PROJECTILE_SPEED: 350,
                    S.PROJECTILES_PER_CAST: 3,
                    S.SPREAD_ANGLE: 26,
                    S.LIFETIME: 1.40,
                    S.CAN_PENETRATE: True,
                    S.MAX_PENETRATION: 3,
                    S.PENETRATION_DAMAGE_REDUCTION: 0.15,
                },
                "description": "三刀齐发，扇形更宽",
            },
            {
                "level": 5,
                "effects": {
                    S.DAMAGE: 74,
                    S.ATTACK_SPEED: 2.2,
                    S.PROJECTILE_SPEED: 360,
                    S.PROJECTILES_PER_CAST: 3,
                    S.SPREAD_ANGLE: 26,
                    S.LIFETIME: 1.45,
                    S.CAN_PENETRATE: True,
                    S.MAX_PENETRATION: 5,
                    S.PENETRATION_DAMAGE_REDUCTION: 0.10,
                },
                "description": "三刀穿透五个目标，几乎不衰减",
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
        "evolution": {
            "special": "split_burst",
            "passive": "element_power", "passive_level": 1, "name": "炼狱",
            "damage_mult": 1.5,
            "extra": {S.EXPLOSION_RADIUS: 140, S.BURN_DAMAGE: 40, S.BURN_DURATION: 8},
            "desc": "半径拉满，烧穿整块地面",
        },
        "max_level": 5,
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
            {
                "level": 4,
                "effects": {
                    S.DAMAGE: 56,
                    S.ATTACK_SPEED: 1.0,
                    S.PROJECTILE_SPEED: 290,
                    S.EXPLOSION_RADIUS: 98,
                    S.BURN_DURATION: 5,
                    S.BURN_DAMAGE: 18,
                    S.LIFETIME: 1.7,
                },
                "description": "爆炸范围大幅提升，点燃更痛",
            },
            {
                "level": 5,
                "effects": {
                    S.DAMAGE: 72,
                    S.ATTACK_SPEED: 1.0,
                    S.PROJECTILE_SPEED: 300,
                    S.PROJECTILES_PER_CAST: 2,
                    S.SPREAD_ANGLE: 16,
                    S.EXPLOSION_RADIUS: 104,
                    S.BURN_DURATION: 6,
                    S.BURN_DAMAGE: 24,
                    S.LIFETIME: 1.75,
                },
                "description": "一次两发，双份爆燃",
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
        "evolution": {
            "special": "freeze_burst",
            "passive": "element_power", "passive_level": 1, "name": "绝对零度",
            "damage_mult": 1.5,
            "extra": {S.PROJECTILES_PER_CAST: 3, S.SLOW_PERCENT: 90, S.EXPLOSION_RADIUS: 120},
            "desc": "三发冰爆，命中即冻结",
        },
        "max_level": 5,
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
            {
                "level": 4,
                "effects": {
                    S.DAMAGE: 48,
                    S.ATTACK_SPEED: 1.0,
                    S.PROJECTILE_SPEED: 310,
                    S.EXPLOSION_RADIUS: 92,
                    S.SLOW_PERCENT: 65,
                    S.FREEZE_DURATION: 5,
                    S.LIFETIME: 1.7,
                },
                "description": "冰爆范围与减速继续提升",
            },
            {
                "level": 5,
                "effects": {
                    S.DAMAGE: 62,
                    S.ATTACK_SPEED: 1.0,
                    S.PROJECTILE_SPEED: 320,
                    S.PROJECTILES_PER_CAST: 2,
                    S.SPREAD_ANGLE: 18,
                    S.EXPLOSION_RADIUS: 98,
                    S.SLOW_PERCENT: 70,
                    S.FREEZE_DURATION: 6,
                    S.LIFETIME: 1.75,
                },
                "description": "双发冰锥，命中几乎冻结",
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
        "evolution": {
            "special": "creep",
            "passive": "element_power", "passive_level": 1, "name": "瘟疫",
            "damage_mult": 1.6,
            "extra": {S.RADIUS: 130},
            "desc": "毒雾覆盖半个屏幕",
        },
        "max_level": 5,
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
            {
                "level": 4,
                "effects": {
                    S.DAMAGE: 21,
                    S.ATTACK_SPEED: 4.2,
                    S.RADIUS: 88,
                },
                "description": "毒雾几乎罩住半个屏幕",
            },
            {
                "level": 5,
                "effects": {
                    S.DAMAGE: 28,
                    S.ATTACK_SPEED: 4.5,
                    S.RADIUS: 100,
                },
                "description": "毒雾浓度拉满，站进去就是死",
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
        "evolution": {
            "special": "double_orbit",
            "passive": "crit_chance", "passive_level": 1, "name": "剑阵",
            "damage_mult": 1.6,
            "extra": {S.PROJECTILES_PER_CAST: 7},
            "desc": "七把环刃，绞肉机",
        },
        "max_level": 5,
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
            {
                "level": 4,
                "effects": {
                    S.DAMAGE: 34,
                    S.PROJECTILES_PER_CAST: 4,
                    S.ATTACK_SPEED: 1.0,
                },
                "description": "四把环刃，转速与命中率提升",
            },
            {
                "level": 5,
                "effects": {
                    S.DAMAGE: 44,
                    S.PROJECTILES_PER_CAST: 5,
                    S.ATTACK_SPEED: 1.0,
                },
                "description": "五把环刃，一圈血肉磨盘",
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
        "evolution": {
            "special": "sweep_beam",
            "passive": "crit_chance", "passive_level": 1, "name": "天罚",
            "damage_mult": 1.8,
            "extra": {S.RANGE: 420},
            "desc": "贯穿整屏的雷柱",
        },
        "max_level": 5,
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
            {
                "level": 4,
                "effects": {
                    S.DAMAGE: 112,
                    S.ATTACK_SPEED: 1.25,
                    S.RANGE: 320,
                },
                "description": "雷光更粗、射程更远",
            },
            {
                "level": 5,
                "effects": {
                    S.DAMAGE: 150,
                    S.ATTACK_SPEED: 1.4,
                    S.RANGE: 340,
                    S.MAX_PENETRATION: 99,
                },
                "description": "一道雷光贯穿整条直线",
            },
        ],
    },

    "axe": {
        "name": "战斧",
        "icon_path": "images/ui/icons/axe.png",
        "archetype": "spread",
        "element": None,
        "fire_sound": "knife_throw",
        "projectile": PROJ_AXE,
        "evolution": {
            "special": "boomerang",
            "passive": "attack_power", "passive_level": 1, "name": "处刑",
            "damage_mult": 1.7,
            "extra": {S.PROJECTILES_PER_CAST: 4, S.SPREAD_ANGLE: 36},
            "desc": "四斧横扫，一击必杀",
        },
        "max_level": 5,
        "levels": [
            {"level": 1, "effects": {
                S.DAMAGE: 90, S.ATTACK_SPEED: 0.85, S.PROJECTILE_SPEED: 290,
                S.PROJECTILES_PER_CAST: 1, S.SPREAD_ANGLE: 0, S.LIFETIME: 1.4,
                S.CAN_PENETRATE: True, S.MAX_PENETRATION: 2,
                S.PENETRATION_DAMAGE_REDUCTION: 0.2},
             "description": "又慢又重，一刀顶三刀"},
            {"level": 2, "effects": {
                S.DAMAGE: 105, S.ATTACK_SPEED: 0.9, S.PROJECTILE_SPEED: 300,
                S.PROJECTILES_PER_CAST: 2, S.SPREAD_ANGLE: 22, S.LIFETIME: 1.45,
                S.CAN_PENETRATE: True, S.MAX_PENETRATION: 2,
                S.PENETRATION_DAMAGE_REDUCTION: 0.2},
             "description": "双斧齐飞"},
            {"level": 3, "effects": {
                S.DAMAGE: 125, S.ATTACK_SPEED: 0.95, S.PROJECTILE_SPEED: 310,
                S.PROJECTILES_PER_CAST: 2, S.SPREAD_ANGLE: 22, S.LIFETIME: 1.5,
                S.CAN_PENETRATE: True, S.MAX_PENETRATION: 3,
                S.PENETRATION_DAMAGE_REDUCTION: 0.15},
             "description": "穿透三个目标"},
            {"level": 4, "effects": {
                S.DAMAGE: 150, S.ATTACK_SPEED: 1.0, S.PROJECTILE_SPEED: 320,
                S.PROJECTILES_PER_CAST: 3, S.SPREAD_ANGLE: 30, S.LIFETIME: 1.55,
                S.CAN_PENETRATE: True, S.MAX_PENETRATION: 3,
                S.PENETRATION_DAMAGE_REDUCTION: 0.15},
             "description": "三斧横扫"},
            {"level": 5, "effects": {
                S.DAMAGE: 190, S.ATTACK_SPEED: 1.05, S.PROJECTILE_SPEED: 330,
                S.PROJECTILES_PER_CAST: 3, S.SPREAD_ANGLE: 30, S.LIFETIME: 1.6,
                S.CAN_PENETRATE: True, S.MAX_PENETRATION: 5,
                S.PENETRATION_DAMAGE_REDUCTION: 0.1},
             "description": "三斧穿透五个目标，伤害爆炸"},
        ],
    },

    "poison_dart": {
        "name": "毒镖",
        "icon_path": "images/ui/icons/poison_dart.png",
        "archetype": "spread",
        "element": "poison",
        "fire_sound": "knife_throw",
        "projectile": PROJ_KNIFE,
        "evolution": {
            "special": "rain_darts",
            "passive": "speed", "passive_level": 1, "name": "毒雨",
            "damage_mult": 1.5,
            "extra": {S.PROJECTILES_PER_CAST: 4, S.SPREAD_ANGLE: 30},
            "desc": "四向泼洒，全场叠毒",
        },
        "max_level": 5,
        "levels": [
            {"level": 1, "effects": {
                S.DAMAGE: 22, S.ATTACK_SPEED: 2.2, S.PROJECTILE_SPEED: 420,
                S.PROJECTILES_PER_CAST: 1, S.SPREAD_ANGLE: 0, S.LIFETIME: 1.0},
             "description": "又快又薄的毒镖，叠毒"},
            {"level": 2, "effects": {
                S.DAMAGE: 26, S.ATTACK_SPEED: 2.4, S.PROJECTILE_SPEED: 430,
                S.PROJECTILES_PER_CAST: 2, S.SPREAD_ANGLE: 18, S.LIFETIME: 1.05},
             "description": "双镖齐射"},
            {"level": 3, "effects": {
                S.DAMAGE: 32, S.ATTACK_SPEED: 2.6, S.PROJECTILE_SPEED: 440,
                S.PROJECTILES_PER_CAST: 2, S.SPREAD_ANGLE: 18, S.LIFETIME: 1.1,
                S.CAN_PENETRATE: True, S.MAX_PENETRATION: 2,
                S.PENETRATION_DAMAGE_REDUCTION: 0.25},
             "description": "可穿透两个目标"},
            {"level": 4, "effects": {
                S.DAMAGE: 40, S.ATTACK_SPEED: 2.8, S.PROJECTILE_SPEED: 450,
                S.PROJECTILES_PER_CAST: 3, S.SPREAD_ANGLE: 24, S.LIFETIME: 1.15,
                S.CAN_PENETRATE: True, S.MAX_PENETRATION: 2,
                S.PENETRATION_DAMAGE_REDUCTION: 0.25},
             "description": "三向毒镖，铺开一片毒"},
            {"level": 5, "effects": {
                S.DAMAGE: 50, S.ATTACK_SPEED: 3.0, S.PROJECTILE_SPEED: 460,
                S.PROJECTILES_PER_CAST: 3, S.SPREAD_ANGLE: 24, S.LIFETIME: 1.2,
                S.CAN_PENETRATE: True, S.MAX_PENETRATION: 4,
                S.PENETRATION_DAMAGE_REDUCTION: 0.2},
             "description": "三向穿透，毒上加毒"},
        ],
    },

    "frost_ring": {
        "name": "冰霜领域",
        "icon_path": "images/ui/icons/frost_ring.png",
        "archetype": "aura",
        "element": "ice",
        "fire_sound": "frost_nova_cast",
        "evolution": {
            "special": "frozen_ring",
            "passive": "health", "passive_level": 1, "name": "永冻",
            "damage_mult": 1.4,
            "extra": {S.RADIUS: 140, S.SLOW_PERCENT: 90},
            "desc": "冰面铺满，敌人寸步难行",
        },
        "max_level": 5,
        "levels": [
            {"level": 1, "effects": {
                S.DAMAGE: 10, S.ATTACK_SPEED: 3.5, S.RADIUS: 64,
                S.SLOW_PERCENT: 35, S.FREEZE_DURATION: 1.5},
             "description": "脚下结霜，范围内敌人被冻慢"},
            {"level": 2, "effects": {
                S.DAMAGE: 14, S.ATTACK_SPEED: 3.8, S.RADIUS: 72,
                S.SLOW_PERCENT: 45, S.FREEZE_DURATION: 2.0},
             "description": "范围与减速提升"},
            {"level": 3, "effects": {
                S.DAMAGE: 19, S.ATTACK_SPEED: 4.1, S.RADIUS: 82,
                S.SLOW_PERCENT: 55, S.FREEZE_DURATION: 2.5},
             "description": "冰面扩大，敌人几乎挪不动"},
            {"level": 4, "effects": {
                S.DAMAGE: 25, S.ATTACK_SPEED: 4.4, S.RADIUS: 92,
                S.SLOW_PERCENT: 65, S.FREEZE_DURATION: 3.0},
             "description": "寒霜刺骨"},
            {"level": 5, "effects": {
                S.DAMAGE: 32, S.ATTACK_SPEED: 4.8, S.RADIUS: 104,
                S.SLOW_PERCENT: 75, S.FREEZE_DURATION: 3.5},
             "description": "移动的冰河时代"},
        ],
    },

    "thunder_orb": {
        "name": "雷球",
        "icon_path": "images/ui/icons/thunder_orb.png",
        "archetype": "projectile",
        "element": "thunder",
        "fire_sound": "fireball_cast",
        "projectile": PROJ_THUNDER,
        "evolution": {
            "special": "chain_bolt",
            "passive": "crit_chance", "passive_level": 1, "name": "雷暴",
            "damage_mult": 1.6,
            "extra": {S.PROJECTILES_PER_CAST: 4, S.SPREAD_ANGLE: 26},
            "desc": "四球齐发，满屏电光",
        },
        "max_level": 5,
        "levels": [
            {"level": 1, "effects": {
                S.DAMAGE: 24, S.ATTACK_SPEED: 1.6, S.PROJECTILE_SPEED: 340,
                S.EXPLOSION_RADIUS: 48, S.LIFETIME: 1.5},
             "description": "追踪雷球，命中炸开小电弧"},
            {"level": 2, "effects": {
                S.DAMAGE: 30, S.ATTACK_SPEED: 1.75, S.PROJECTILE_SPEED: 350,
                S.EXPLOSION_RADIUS: 56, S.LIFETIME: 1.55},
             "description": "电弧更密集"},
            {"level": 3, "effects": {
                S.DAMAGE: 38, S.ATTACK_SPEED: 1.9, S.PROJECTILE_SPEED: 360,
                S.PROJECTILES_PER_CAST: 2, S.SPREAD_ANGLE: 14,
                S.EXPLOSION_RADIUS: 62, S.LIFETIME: 1.6},
             "description": "双球齐发"},
            {"level": 4, "effects": {
                S.DAMAGE: 46, S.ATTACK_SPEED: 2.1, S.PROJECTILE_SPEED: 370,
                S.PROJECTILES_PER_CAST: 2, S.SPREAD_ANGLE: 14,
                S.EXPLOSION_RADIUS: 72, S.LIFETIME: 1.65},
             "description": "爆发范围扩大"},
            {"level": 5, "effects": {
                S.DAMAGE: 58, S.ATTACK_SPEED: 2.3, S.PROJECTILE_SPEED: 380,
                S.PROJECTILES_PER_CAST: 3, S.SPREAD_ANGLE: 20,
                S.EXPLOSION_RADIUS: 80, S.LIFETIME: 1.7},
             "description": "三球齐发，满屏电光"},
        ],
    },

    "ice_beam": {
        "name": "冰锥射线",
        "icon_path": "images/ui/icons/ice_beam.png",
        "archetype": "beam",
        "element": "ice",
        "beam": {"color": (170, 225, 250), "range": 260, "width": 7},
        "evolution": {
            "special": "radial_beams",
            "passive": "health", "passive_level": 1, "name": "极寒射线",
            "damage_mult": 1.5,
            "extra": {S.RANGE: 380, S.MAX_PENETRATION: 99},
            "desc": "一道冰线冻穿全场",
        },
        "max_level": 5,
        "levels": [
            {"level": 1, "effects": {S.DAMAGE: 34, S.ATTACK_SPEED: 1.1, S.RANGE: 260},
             "description": "短射程直线冰束"},
            {"level": 2, "effects": {S.DAMAGE: 46, S.ATTACK_SPEED: 1.25, S.RANGE: 270},
             "description": "更快的冰束"},
            {"level": 3, "effects": {S.DAMAGE: 60, S.ATTACK_SPEED: 1.4, S.RANGE: 280, S.MAX_PENETRATION: 99},
             "description": "【质变】贯穿一条线上的所有敌人"},
            {"level": 4, "effects": {S.DAMAGE: 78, S.ATTACK_SPEED: 1.55, S.RANGE: 300, S.MAX_PENETRATION: 99},
             "description": "冰束更远更痛"},
            {"level": 5, "effects": {S.DAMAGE: 100, S.ATTACK_SPEED: 1.7, S.RANGE: 320, S.MAX_PENETRATION: 99},
             "description": "一条线清到底"},
        ],
    },

    "storm_cloud": {
        "name": "雷暴云",
        "icon_path": "images/ui/icons/storm_cloud.png",
        "archetype": "aura",
        "element": "thunder",
        "aura": {"color": (196, 158, 246)},
        "evolution": {
            "special": "double_aura",
            "passive": "element_power", "passive_level": 1, "name": "万雷天牢",
            "damage_mult": 1.6,
            "extra": {S.RADIUS: 150, S.ATTACK_SPEED: 6.0},
            "desc": "头顶一片永不散去的雷云",
        },
        "max_level": 5,
        "levels": [
            {"level": 1, "effects": {S.DAMAGE: 12, S.ATTACK_SPEED: 2.4, S.RADIUS: 70},
             "description": "头顶常驻雷云，高频电击"},
            {"level": 2, "effects": {S.DAMAGE: 16, S.ATTACK_SPEED: 2.8, S.RADIUS: 80},
             "description": "落雷更密"},
            {"level": 3, "effects": {S.DAMAGE: 22, S.ATTACK_SPEED: 3.2, S.RADIUS: 110},
             "description": "【质变】雷云张开，罩住半个屏"},
            {"level": 4, "effects": {S.DAMAGE: 28, S.ATTACK_SPEED: 3.6, S.RADIUS: 125},
             "description": "范围与频率再提升"},
            {"level": 5, "effects": {S.DAMAGE: 36, S.ATTACK_SPEED: 4.0, S.RADIUS: 140},
             "description": "走到哪劈到哪"},
        ],
    },

    "flame_ring": {
        "name": "烈焰环",
        "icon_path": "images/ui/icons/flame_ring.png",
        "archetype": "aura",
        "element": "fire",
        "fire_sound": "fireball_cast",
        "aura": {"color": (236, 122, 58)},
        "evolution": {
            "special": "radial_ring",
            "passive": "element_power", "passive_level": 1, "name": "炼狱之环",
            "damage_mult": 1.6,
            "extra": {S.RADIUS: 150, S.ATTACK_SPEED: 6.0},
            "desc": "脚下烧成一片火海",
        },
        "max_level": 5,
        "levels": [
            {"level": 1, "effects": {S.DAMAGE: 10, S.ATTACK_SPEED: 3.0, S.RADIUS: 60,
                                     S.BURN_DAMAGE: 5, S.BURN_DURATION: 2.0},
             "description": "贴身火环，持续点燃"},
            {"level": 2, "effects": {S.DAMAGE: 14, S.ATTACK_SPEED: 3.4, S.RADIUS: 70,
                                     S.BURN_DAMAGE: 7, S.BURN_DURATION: 2.5},
             "description": "火环扩大，灼烧更痛"},
            {"level": 3, "effects": {S.DAMAGE: 20, S.ATTACK_SPEED: 3.8, S.RADIUS: 95,
                                     S.BURN_DAMAGE: 10, S.BURN_DURATION: 3.0},
             "description": "【质变】火环暴涨，点燃半个屏"},
            {"level": 4, "effects": {S.DAMAGE: 26, S.ATTACK_SPEED: 4.2, S.RADIUS: 115,
                                     S.BURN_DAMAGE: 14, S.BURN_DURATION: 3.5},
             "description": "火焰更密"},
            {"level": 5, "effects": {S.DAMAGE: 34, S.ATTACK_SPEED: 4.6, S.RADIUS: 130,
                                     S.BURN_DAMAGE: 18, S.BURN_DURATION: 4.0},
             "description": "走到哪烧到哪"},
        ],
    },

    "fire_beam": {
        "name": "炎柱",
        "icon_path": "images/ui/icons/fire_beam.png",
        "archetype": "beam",
        "element": "fire",
        "beam": {"color": (255, 150, 70), "range": 280, "width": 11},
        "evolution": {
            "special": "radial_beams",
            "passive": "crit_chance", "passive_level": 1, "name": "焚天",
            "damage_mult": 1.6,
            "extra": {S.RANGE: 400, S.MAX_PENETRATION: 99},
            "desc": "一道火柱烧穿整条线",
        },
        "max_level": 5,
        "levels": [
            {"level": 1, "effects": {S.DAMAGE: 42, S.ATTACK_SPEED: 1.0, S.RANGE: 280,
                                     S.BURN_DAMAGE: 8, S.BURN_DURATION: 2.5},
             "description": "直线火柱，命中点燃"},
            {"level": 2, "effects": {S.DAMAGE: 56, S.ATTACK_SPEED: 1.1, S.RANGE: 290,
                                     S.BURN_DAMAGE: 11, S.BURN_DURATION: 3.0},
             "description": "火柱更粗"},
            {"level": 3, "effects": {S.DAMAGE: 74, S.ATTACK_SPEED: 1.2, S.RANGE: 300,
                                     S.BURN_DAMAGE: 15, S.BURN_DURATION: 3.5,
                                     S.MAX_PENETRATION: 99},
             "description": "【质变】贯穿一条线上的所有敌人"},
            {"level": 4, "effects": {S.DAMAGE: 92, S.ATTACK_SPEED: 1.3, S.RANGE: 320,
                                     S.BURN_DAMAGE: 20, S.BURN_DURATION: 4.0,
                                     S.MAX_PENETRATION: 99},
             "description": "烧得更久"},
            {"level": 5, "effects": {S.DAMAGE: 115, S.ATTACK_SPEED: 1.4, S.RANGE: 340,
                                     S.BURN_DAMAGE: 26, S.BURN_DURATION: 4.5,
                                     S.MAX_PENETRATION: 99},
             "description": "一条火线焚尽全场"},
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


# ---------------- 3 级「质变点」 ----------------
# 每个武器在 3 级不只是加数字，而是换一种打法。
# 单独放在这里而不是散在各等级里，是为了让「谁在 3 级变强了」一眼能看完。
LEVEL3_SPIKES = {
    "knife": {
        "effects": {S.DAMAGE: 52, S.ATTACK_SPEED: 2.0, S.CAN_PENETRATE: True,
                    S.MAX_PENETRATION: 3, S.PENETRATION_DAMAGE_REDUCTION: 0.15},
        "desc": "【质变】飞刀贯穿一列敌人",
    },
    "fireball": {
        "effects": {S.PROJECTILES_PER_CAST: 2, S.SPREAD_ANGLE: 14},
        "desc": "【质变】一次两发火球",
    },
    "frost_nova": {
        "effects": {S.PROJECTILES_PER_CAST: 2, S.SPREAD_ANGLE: 16},
        "desc": "【质变】双发冰锥，钉死一片",
    },
    "poison_cloud": {
        "effects": {S.DAMAGE: 16, S.ATTACK_SPEED: 3.8, S.RADIUS: 110},
        "desc": "【质变】毒雾范围暴涨到 110",
    },
    "orbit_blade": {
        "effects": {S.DAMAGE: 26, S.PROJECTILES_PER_CAST: 3},
        "desc": "【质变】三把环刃，清场利器",
    },
    "thunder_beam": {
        "effects": {S.DAMAGE: 84, S.ATTACK_SPEED: 1.1, S.MAX_PENETRATION: 99},
        "desc": "【质变】贯穿一条线上的所有敌人",
    },
    "axe": {
        "effects": {S.DAMAGE: 125, S.ATTACK_SPEED: 0.95, S.CAN_PENETRATE: True,
                    S.MAX_PENETRATION: 3, S.PENETRATION_DAMAGE_REDUCTION: 0.15},
        "desc": "【质变】穿透三个目标",
    },
    "poison_dart": {
        "effects": {S.DAMAGE: 32, S.ATTACK_SPEED: 2.6, S.CAN_PENETRATE: True,
                    S.MAX_PENETRATION: 2, S.PENETRATION_DAMAGE_REDUCTION: 0.25},
        "desc": "【质变】可穿透两个目标",
    },
    "frost_ring": {
        "effects": {S.DAMAGE: 19, S.ATTACK_SPEED: 4.1, S.RADIUS: 82,
                    S.SLOW_PERCENT: 70, S.FREEZE_DURATION: 4.0},
        "desc": "【质变】踩进去直接冻住 4 秒",
    },
    "thunder_orb": {
        "effects": {S.DAMAGE: 38, S.ATTACK_SPEED: 1.9, S.PROJECTILES_PER_CAST: 2,
                    S.SPREAD_ANGLE: 14, S.EXPLOSION_RADIUS: 62},
        "desc": "【质变】双球齐发",
    },
    "ice_beam": {
        "effects": {S.DAMAGE: 60, S.ATTACK_SPEED: 1.4, S.RANGE: 280, S.MAX_PENETRATION: 99},
        "desc": "【质变】贯穿一条线上的所有敌人",
    },
    "storm_cloud": {
        "effects": {S.DAMAGE: 22, S.ATTACK_SPEED: 3.2, S.RADIUS: 110},
        "desc": "【质变】雷云张开，罩住半个屏",
    },
}


def _apply_level3_spikes():
    for weapon_type, spike in LEVEL3_SPIKES.items():
        config = WEAPONS_CONFIG.get(weapon_type)
        if not config or len(config["levels"]) < 3:
            continue
        level3 = config["levels"][2]
        level3["effects"].update(spike["effects"])
        level3["description"] = spike["desc"]


_apply_level3_spikes()


# ---------------- 整体节奏 ----------------
# 弹体速度降一档；寿命按比例补回来，保证「射程」不变，只是飞得更慢、看得更清。
PROJECTILE_TEMPO = 0.94

for _cfg in WEAPONS_CONFIG.values():
    for _lvl in _cfg["levels"]:
        _effects = _lvl["effects"]
        if S.PROJECTILE_SPEED in _effects:
            _effects[S.PROJECTILE_SPEED] = int(_effects[S.PROJECTILE_SPEED] * PROJECTILE_TEMPO)
        if S.LIFETIME in _effects:
            _effects[S.LIFETIME] = round(_effects[S.LIFETIME] / PROJECTILE_TEMPO, 2)
