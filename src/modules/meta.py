"""永久强化：花跨局金币，让下一局开局就强一点。

这是肉鸽的核心循环之一 —— 打不过不是白打，金币会留下来。
"""

# key, 名称, 说明, 每级加成, 最大等级, 基础价格
META_UPGRADES = [
    {"key": "max_health", "name": "体魄", "desc": "生命上限 +10", "per_level": 10,
     "max_level": 10, "base_cost": 60, "stat": "max_health", "mode": "add"},
    {"key": "attack_power", "name": "锋芒", "desc": "攻击力 +4%", "per_level": 0.04,
     "max_level": 10, "base_cost": 80, "stat": "attack_power", "mode": "add"},
    {"key": "pickup_range", "name": "磁力", "desc": "拾取范围 +10", "per_level": 10,
     "max_level": 5, "base_cost": 50, "stat": "pickup_range", "mode": "add"},
    {"key": "luck", "name": "厄运", "desc": "幸运 +5%", "per_level": 0.05,
     "max_level": 5, "base_cost": 90, "stat": "luck", "mode": "add"},
    {"key": "health_regen", "name": "自愈", "desc": "每秒回血 +0.3", "per_level": 0.3,
     "max_level": 5, "base_cost": 100, "stat": "health_regen", "mode": "add"},
]

META_BY_KEY = {item["key"]: item for item in META_UPGRADES}


def cost_of(item, current_level):
    """每级涨价：基础价 × (1 + 已有等级 × 0.6)"""
    return int(item["base_cost"] * (1 + current_level * 0.6))


def can_buy(profile, key):
    item = META_BY_KEY.get(key)
    if not item:
        return False, "未知强化"
    level = profile.level_of(key)
    if level >= item["max_level"]:
        return False, "已满级"
    cost = cost_of(item, level)
    if profile.coins < cost:
        return False, f"还差 {cost - profile.coins} 金币"
    return True, ""


def buy(profile, key):
    ok, reason = can_buy(profile, key)
    if not ok:
        return False, reason
    item = META_BY_KEY[key]
    level = profile.level_of(key)
    profile.spend(cost_of(item, level))
    profile.set_level(key, level + 1)
    profile.save()
    return True, ""


def apply_to_base_stats(profile, base_stats):
    """把永久强化叠到英雄的基础属性上（开新局时调用）。"""
    stats = dict(base_stats)
    for item in META_UPGRADES:
        level = profile.level_of(item["key"])
        if level <= 0:
            continue
        stats[item["stat"]] = stats.get(item["stat"], 0) + item["per_level"] * level
    return stats
