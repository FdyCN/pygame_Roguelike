"""
敌人配置：属性 + 动画 + 刷怪权重。

素材：PixelFrog「Pixel Adventure 1」（CC0 1.0）。
动画文件统一在 assets/packs/pixel_adventure/Enemies/ 下，20fps。

注意：PA 系列没有独立的 Death 动画，最终态就是 Hit。
死亡演出 = Hit 末帧 + 淡出，不要去找 Death.png。
"""

PA = "packs/pixel_adventure/Enemies"

DIFFICULTY_MULTIPLIERS = {
    "health": {"easy": 0.8, "normal": 1.0, "hard": 1.3, "nightmare": 1.8},
    "damage": {"easy": 0.7, "normal": 1.0, "hard": 1.5, "nightmare": 2.0},
    "speed": {"easy": 0.9, "normal": 1.0, "hard": 1.2, "nightmare": 1.5},
}

# 每 45 秒算一级。血量成长原来是 0.12/级，实测 360 秒才涨到 1.95 倍，
# 而玩家击杀速度从 1.4/秒涨到 4.4/秒 —— 怪全是一刀秒，屏幕自然留不住人。
# 一局 15 分钟，等级从 1 到 21。之前封顶 14（血量 ×4.9），
# 但那时候玩家只有 3 个武器槽，6 槽之后战力翻倍，封顶必须同步抬高。
MAX_DIFFICULTY_LEVEL = 21

LEVEL_SCALING = {
    "health_per_level": 0.34,
    "damage_per_level": 0.10,
    "speed_per_level": 0.015,
}

FPS = 20

# 元素变体：数值倾向 + 出现权重。(基础出现率, 上限)
ELEMENT_CHANCE = (0.10, 0.45)
ELEMENT_MODS = {
    "fire":    {"health": 1.0,  "damage": 1.35, "speed": 1.0,  "weight": 1.0},
    "ice":     {"health": 1.25, "damage": 0.9,  "speed": 0.85, "weight": 1.0},
    "poison":  {"health": 1.1,  "damage": 1.0,  "speed": 1.0,  "weight": 0.85},
    "thunder": {"health": 0.85, "damage": 1.1,  "speed": 1.3,  "weight": 0.85},
}


def _a(folder, name, frame):
    return {"file": f"{PA}/{folder}/{name}", "frame": frame, "fps": FPS}


ENEMY_CONFIGS = {
    # ---------------- 近战基础怪 ----------------
    "ghost": {
        "health": 40, "damage": 7, "speed": 132, "score_value": 50,
        "scale": 1.0, "frame": (44, 30),
        "animations": {
            "idle": _a("Ghost", "Idle (44x30).png", (44, 30)),
            "walk": _a("Ghost", "Idle (44x30).png", (44, 30)),
            "hurt": _a("Ghost", "Hit (44x30).png", (44, 30)),
            "appear": _a("Ghost", "Appear (44x30).png", (44, 30)),
        },
        "spawn_from": 0, "spawn_weight": 3.0,
    },
    "radish": {
        "health": 85, "damage": 11, "speed": 92, "score_value": 15,
        "scale": 1.0, "frame": (30, 38),
        "animations": {
            "idle": _a("Radish", "Idle 1 (30x38).png", (30, 38)),
            "walk": _a("Radish", "Run (30x38).png", (30, 38)),
            "hurt": _a("Radish", "Hit (30x38).png", (30, 38)),
        },
        "spawn_from": 0, "spawn_weight": 3.0,
    },
    "bunny": {
        "health": 60, "damage": 9, "speed": 150, "score_value": 40,
        "scale": 1.0, "frame": (34, 44),
        "animations": {
            "idle": _a("Bunny", "Idle (34x44).png", (34, 44)),
            "walk": _a("Bunny", "Run (34x44).png", (34, 44)),
            "hurt": _a("Bunny", "Hit (34x44).png", (34, 44)),
        },
        "spawn_from": 30, "spawn_weight": 2.0,
    },
    "angrypig": {
        "health": 120, "damage": 16, "speed": 112, "score_value": 30,
        "scale": 1.0, "frame": (36, 30),
        "animations": {
            "idle": _a("AngryPig", "Idle (36x30).png", (36, 30)),
            "walk": _a("AngryPig", "Run (36x30).png", (36, 30)),
            "hurt": _a("AngryPig", "Hit 1 (36x30).png", (36, 30)),
        },
        "spawn_from": 60, "spawn_weight": 2.0,
    },
    # 合围事件专用：慢、厚、会把人顶开，逼玩家打出一个缺口
    "wall_guard": {
        "health": 320, "damage": 22, "speed": 26, "score_value": 60,
        "scale": 1.5, "frame": (36, 30),
        "animations": {
            "idle": _a("AngryPig", "Idle (36x30).png", (36, 30)),
            "walk": _a("AngryPig", "Run (36x30).png", (36, 30)),
            "hurt": _a("AngryPig", "Hit 1 (36x30).png", (36, 30)),
        },
        "blocking": True,
        "damage_taken_mult": 0.55,   # 防御力很高：要高 DPS 才能凿开
        "spawn_from": 9999, "spawn_weight": 0,   # 不进常规刷怪池
    },
    "chicken": {
        "health": 40, "damage": 6, "speed": 175, "score_value": 25,
        "scale": 1.0, "frame": (32, 34),
        "animations": {
            "idle": _a("Chicken", "Idle (32x34).png", (32, 34)),
            "walk": _a("Chicken", "Run (32x34).png", (32, 34)),
            "hurt": _a("Chicken", "Hit (32x34).png", (32, 34)),
        },
        "spawn_from": 45, "spawn_weight": 2.5,
    },
    "mushroom": {
        "health": 55, "damage": 10, "speed": 132, "score_value": 30,
        "scale": 1.0, "frame": (32, 32),
        "animations": {
            "idle": _a("Mushroom", "Idle (32x32).png", (32, 32)),
            "walk": _a("Mushroom", "Run (32x32).png", (32, 32)),
            "hurt": _a("Mushroom", "Idle (32x32).png", (32, 32)),
        },
        "spawn_from": 90, "spawn_weight": 1.5,
    },
    # ---------------- 远程 ----------------
    "slime": {
        "health": 70, "damage": 11, "speed": 96, "score_value": 60,
        "scale": 1.0, "frame": (44, 30),
        "animations": {
            "idle": _a("Slime", "Idle-Run (44x30).png", (44, 30)),
            "walk": _a("Slime", "Idle-Run (44x30).png", (44, 30)),
            "hurt": _a("Slime", "Hit (44x30).png", (44, 30)),
        },
        "spawn_from": 0, "spawn_weight": 1.5,
        "attack_range": 430,
        "min_attack_range": 160,
        "attack_cooldown": 1.8,
        "projectile_speed": 200,
        "charge_time": 0.4,
    },
    # ---------------- 精英 / 小 BOSS ----------------
    "bat": {
        "health": 200, "damage": 18, "speed": 150, "score_value": 200,
        "scale": 1.4, "frame": (46, 30),
        "elite": True,
        "animations": {
            "idle": _a("Bat", "Flying (46x30).png", (46, 30)),
            "walk": _a("Bat", "Flying (46x30).png", (46, 30)),
            "hurt": _a("Bat", "Hit (46x30).png", (46, 30)),
            "appear": _a("Bat", "Ceiling In (46x30).png", (46, 30)),
        },
        "spawn_from": 45, "spawn_weight": 1.0,
    },
    "skull": {
        "health": 420, "damage": 24, "speed": 78, "score_value": 500,
        "scale": 1.2, "frame": (52, 54),
        "elite": True,
        "animations": {
            "idle": _a("Skull", "Idle 1 (52x54).png", (52, 54)),
            "walk": _a("Skull", "Idle 1 (52x54).png", (52, 54)),
            "hurt": _a("Skull", "Hit (52x54).png", (52, 54)),
        },
        "spawn_from": 150, "spawn_weight": 0.35,
    },
}


SKIN_PREFIX = "packs/skins/"


def skinned_animations(animations, element):
    """把动画文件路径换到元素皮肤目录。没有该皮肤时退回原图。"""
    if not element:
        return animations
    out = {}
    for name, info in animations.items():
        rel = info["file"]
        if rel.startswith(PA + "/"):
            skin_rel = SKIN_PREFIX + element + "/" + rel[len(PA) + 1:]
            out[name] = dict(info, file=skin_rel)
        else:
            out[name] = info
    return out


def get_enemy_config(enemy_type, difficulty="normal", level=1):
    if enemy_type not in ENEMY_CONFIGS:
        raise ValueError(f"未知的敌人类型: {enemy_type}")

    config = ENEMY_CONFIGS[enemy_type].copy()
    config["animations"] = ENEMY_CONFIGS[enemy_type]["animations"]

    if difficulty in DIFFICULTY_MULTIPLIERS["health"]:
        config["health"] *= DIFFICULTY_MULTIPLIERS["health"][difficulty]
        config["damage"] *= DIFFICULTY_MULTIPLIERS["damage"][difficulty]
        config["speed"] *= DIFFICULTY_MULTIPLIERS["speed"][difficulty]

    # 难度等级的成长封顶：一局 15 分钟到后期 level 会到 20+，
    # 不封顶的话敌人血量会涨到 7 倍，玩家满配也打不动
    level = min(level, MAX_DIFFICULTY_LEVEL)
    if level > 1:
        f = level - 1
        config["health"] *= 1 + LEVEL_SCALING["health_per_level"] * f
        config["damage"] *= 1 + LEVEL_SCALING["damage_per_level"] * f
        config["speed"] *= 1 + LEVEL_SCALING["speed_per_level"] * f

    config["health"] = round(config["health"])
    config["damage"] = round(config["damage"])
    config["speed"] = round(config["speed"])
    return config


def get_spawn_pool(game_time):
    """按游戏时间返回 {type: weight}。"""
    return {
        t: c["spawn_weight"]
        for t, c in ENEMY_CONFIGS.items()
        if game_time >= c.get("spawn_from", 0)
    }


# ---------------- 整体节奏 ----------------
# 玩家反馈：整体速度偏快（玩家/怪物/子弹一起快），反应时间不够。
# 用一个统一系数压一档，比逐个改数值好维护。
ENEMY_TEMPO = 0.80

for _type, _cfg in ENEMY_CONFIGS.items():
    _cfg["speed"] = max(16, int(_cfg["speed"] * ENEMY_TEMPO))
