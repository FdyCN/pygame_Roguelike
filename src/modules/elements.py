"""元素与元素反应。

规则很短：
1. 玩家武器带元素（火/冰/毒/雷），命中会给敌人**挂一个元素标记**（4 秒）。
2. 敌人身上已有别的标记时，再挂新标记 → **触发反应**，两边的标记都清掉。
3. 敌人自己也有元素属性（调色板换肤用的就是它）：同元素伤害 -30%（抗性）。

反应表（4x4 一共 6 种组合，全部实现）：

    火 + 冰  = 蒸汽    小范围蒸发伤害 + 减速
    火 + 毒  = 爆燃    单体高伤 + 小范围溅射
    火 + 雷  = 超载    范围爆炸，最痛
    冰 + 雷  = 感电    范围伤害 + 连锁到附近敌人
    冰 + 毒  = 凝结    冻住（强减速）
    毒 + 雷  = 扩散    把毒传给周围的敌人

这张表就是「构筑深度」的来源：单元素武器只能叠伤害，双元素配合才吃反应。
"""
import math

import pygame

from .effects import fx

ELEMENTS = {
    "fire": {"name": "火", "color": (236, 138, 66), "short": "火"},
    "ice": {"name": "冰", "color": (140, 200, 235), "short": "冰"},
    "poison": {"name": "毒", "color": (150, 210, 100), "short": "毒"},
    "thunder": {"name": "雷", "color": (200, 160, 255), "short": "雷"},
}

ELEMENT_NAMES = {k: v["name"] for k, v in ELEMENTS.items()}

MARK_DURATION = 4.0
REACTION_COOLDOWN = 0.6

# 反应名 / 主色 / 效果参数
REACTIONS = {
    frozenset(("fire", "ice")): {
        "name": "蒸汽", "color": (210, 230, 245),
        "damage": 0.55, "radius": 58, "slow": (0.35, 2.0),
    },
    frozenset(("fire", "poison")): {
        "name": "爆燃", "color": (255, 150, 60),
        "damage": 1.20, "radius": 52, "burn": (10, 3.0),
    },
    frozenset(("fire", "thunder")): {
        "name": "超载", "color": (255, 210, 120),
        "damage": 0.85, "radius": 76, "shake": 0.35,
    },
    frozenset(("ice", "thunder")): {
        "name": "感电", "color": (190, 220, 255),
        "damage": 0.70, "radius": 70, "chain": 2,
    },
    frozenset(("ice", "poison")): {
        "name": "凝结", "color": (170, 230, 180),
        "damage": 0.40, "radius": 50, "slow": (0.75, 3.0),
    },
    frozenset(("poison", "thunder")): {
        "name": "扩散", "color": (180, 220, 120),
        "damage": 0.45, "radius": 84, "spread_poison": True,
    },
}

_manager = None


def bind(enemy_manager):
    """把敌人列表接进来（反应要做范围查询，但不想让 Enemy 反过来依赖 Manager）。"""
    global _manager
    _manager = enemy_manager


def _nearby(enemy, radius):
    if _manager is None:
        return []
    out = []
    for other in _manager.enemies:
        if other is enemy or not other.alive():
            continue
        if math.hypot(other.rect.centerx - enemy.rect.centerx,
                      other.rect.centery - enemy.rect.centery) <= radius:
            out.append(other)
    return out


def apply_element(enemy, element, player=None, source_damage=0):
    """给敌人挂元素；已有不同元素就触发反应。返回触发的反应名或 None。"""
    if element not in ELEMENTS or not getattr(enemy, "alive", lambda: False)():
        return None
    if getattr(enemy, "reaction_cooldown", 0) > 0:
        return None

    current = getattr(enemy, "element_mark", None)
    if current is None:
        enemy.element_mark = element
        enemy.element_timer = MARK_DURATION
        return None
    if current == element:
        enemy.element_timer = MARK_DURATION
        return None

    reaction = REACTIONS.get(frozenset((current, element)))
    enemy.element_mark = None
    enemy.element_timer = 0.0
    if not reaction:
        return None

    enemy.reaction_cooldown = REACTION_COOLDOWN
    _trigger(enemy, reaction, source_damage, pair=(current, element))
    return reaction["name"]


REACTION_HOOK = None   # Game 会挂上去，用来统计「本局触发了多少次反应」


def _trigger(enemy, reaction, base_damage, pair=None):
    name = reaction["name"]
    color = reaction["color"]
    radius = reaction["radius"]
    damage = max(4, int(base_damage * reaction["damage"]))
    if REACTION_HOOK is not None:
        try:
            REACTION_HOOK(reaction, damage)
        except Exception:
            pass
    _announce_first_time(reaction, pair)
    cx, cy = enemy.rect.centerx, enemy.rect.centery

    # 反应本体打在主目标上
    enemy.take_damage(damage)

    if reaction.get("burn"):
        dps, dur = reaction["burn"]
        enemy.apply_burn_effect(dps, dur)
    if reaction.get("slow"):
        pct, dur = reaction["slow"]
        enemy.apply_slow_effect(pct, dur)

    # 范围效果
    for other in _nearby(enemy, radius):
        other.take_damage(max(2, int(damage * 0.7)))
        if reaction.get("burn"):
            other.apply_burn_effect(*reaction["burn"])
        if reaction.get("slow"):
            other.apply_slow_effect(*reaction["slow"])
        if reaction.get("spread_poison"):
            other.element_mark = "poison"
            other.element_timer = MARK_DURATION

    if reaction.get("chain"):
        chained = 0
        for other in _nearby(enemy, radius * 1.4):
            other.take_damage(max(2, int(damage * 0.5)))
            chained += 1
            if chained >= reaction["chain"]:
                break

    # 表现：粒子 + 反应名 + 一点震屏
    fx.spawn_particles(cx, cy, color, 22, 170, (2, 3), (0.25, 0.55))
    # 反应名要做大：这是玩家唯一能"看见"元素系统的入口
    fx.add_number(cx, enemy.rect.top - 34, name, color, 26, crit=True, label=True)
    fx.add_trauma(reaction.get("shake", 0.18))
    fx.add_hitstop(0.05)
    if name == "超载":
        fx.add_flash(0.18, color)

    _spawn_burst(enemy, radius)


_profile = None


def bind_profile(profile):
    """挂上档案，用来做「首次发现某个反应」的一次性教学播报。"""
    global _profile
    _profile = profile


def _announce_first_time(reaction, pair=None):
    """第一次触发某个反应时，屏幕中央播报一次，把机制直接教给玩家。"""
    if _profile is None:
        return
    seen = _profile.data.setdefault("seen_reactions", [])
    if reaction["name"] in seen:
        return
    seen.append(reaction["name"])
    try:
        _profile.save()
    except Exception:
        pass
    labels = " + ".join(ELEMENT_NAMES.get(k, k) for k in (pair or ()))
    text = f"发现反应：{reaction['name']}"
    if labels:
        text += f"（{labels}）"
    fx.add_banner(text, reaction["color"], 2.6)


_BURST_BY_ELEMENT = {
    "fire": "images/effects/fire_burst.png",
    "ice": "images/effects/ice_burst.png",
    "poison": "images/effects/poison_burst.png",
    "thunder": "images/effects/thunder_burst.png",
}


def _spawn_burst(enemy, radius):
    """反应的范围爆炸贴图，让"这一下打到一片"看得见。"""
    from .weapons.weapon import ExplosionBurst

    mark = getattr(enemy, "reaction_element", None) or getattr(enemy, "element", None)
    path = _BURST_BY_ELEMENT.get(mark, _BURST_BY_ELEMENT["fire"])
    try:
        fx.explosions.append(ExplosionBurst(path, enemy.rect.centerx,
                                            enemy.rect.centery, radius))
    except Exception:
        pass


def element_color(element):
    return ELEMENTS.get(element, {"color": (200, 200, 200)})["color"]


def element_name(element):
    return ELEMENTS.get(element, {"name": "无"})["name"]
