"""解锁表：英雄 / 地图 / 武器。

分工原则（玩家反馈）：
  - **金币**只用来买永久强化（攻击、生命、防御……），全英雄共享
  - **英雄 / 地图 / 武器**用「金币」和「成就」混合解锁：
    有的花钱就行，有的必须先把某个成就打出来，有的要两者都满足

每条解锁：{"coins": N, "achievement": "id"}，两个条件同时满足才能买
（coins 缺省 0 = 免费；achievement 缺省 None = 不需要成就）
"""

# ---------------- 解锁表 ----------------

UNLOCKS = {
    # 英雄
    "hero:ninja_frog": {"coins": 0},
    "hero:mask_dude": {"coins": 150},
    "hero:pink_man": {"coins": 200, "achievement": "survive_10"},
    "hero:virtual_guy": {"achievement": "killer_1500"},

    # 地图
    "map:arena_moss": {"coins": 0},
    "map:arena_frost": {"coins": 120, "achievement": "survive_5"},
    "map:arena_ember": {"achievement": "clear_15"},

    # 武器
    "weapon:knife": {"coins": 0},
    "weapon:fireball": {"coins": 0},
    "weapon:frost_nova": {"coins": 0},
    "weapon:poison_cloud": {"coins": 0},
    "weapon:orbit_blade": {"coins": 0},
    "weapon:thunder_beam": {"coins": 0},
    "weapon:axe": {"coins": 120},
    "weapon:poison_dart": {"coins": 120},
    "weapon:frost_ring": {"coins": 160, "achievement": "survive_5"},
    "weapon:thunder_orb": {"coins": 160},
    "weapon:flame_ring": {"coins": 140},
    "weapon:fire_beam": {"coins": 180, "achievement": "survive_3"},
    "weapon:ice_beam": {"achievement": "evolve_three"},
    "weapon:storm_cloud": {"achievement": "killer_500"},
}

KIND_HERO = "hero"
KIND_MAP = "map"
KIND_WEAPON = "weapon"


def entry(kind, item_id):
    return UNLOCKS.get(f"{kind}:{item_id}", {"coins": 0})


# ---------------- 状态查询 ----------------

def _owned(profile, kind, item_id):
    rule = entry(kind, item_id)
    if int(rule.get("coins", 0)) == 0 and not rule.get("achievement"):
        return True          # 免费项：默认就有，不用进列表
    if kind == KIND_HERO:
        return item_id in profile.data["unlocked_heroes"]
    if kind == KIND_MAP:
        return item_id in profile.data.get("unlocked_maps", [])
    return item_id in profile.data.get("unlocked_weapons", [])


def _grant(profile, kind, item_id):
    if kind == KIND_HERO:
        profile.unlock_hero(item_id)
    elif kind == KIND_MAP:
        maps = profile.data.setdefault("unlocked_maps", [])
        if item_id not in maps:
            maps.append(item_id)
    else:
        weapons = profile.data.setdefault("unlocked_weapons", [])
        if item_id not in weapons:
            weapons.append(item_id)


def status(profile, kind, item_id):
    """返回 (是否已解锁, 还差什么, 价格)。

    第二个返回值是给 UI 用的一句话，比如「需要成就：五分钟」或「还差 40 金币」。
    """
    if _owned(profile, kind, item_id):
        return True, "", 0

    rule = entry(kind, item_id)
    cost = int(rule.get("coins", 0))
    ach = rule.get("achievement")
    has_ach = profile.has_achievement(ach) if ach else True

    if ach and not has_ach:
        from .achievements import ACH_BY_ID
        name = ACH_BY_ID.get(ach, {}).get("name", ach)
        return False, f"需要成就：{name}", cost
    if profile.coins < cost:
        return False, f"还差 {cost - profile.coins} 金币", cost
    return False, "可以解锁", cost


def buy(profile, kind, item_id):
    unlocked, reason, cost = status(profile, kind, item_id)
    if unlocked:
        return False, "已解锁"
    if reason != "可以解锁":
        return False, reason
    if cost and not profile.spend(cost):
        return False, "金币不足"
    _grant(profile, kind, item_id)
    profile.save()
    return True, ""


# ---------------- 成就解锁 ----------------

def grant_from_achievement(profile, ach_id):
    """成就达成时，把所有「需要这个成就且不要钱」的内容直接送出去。"""
    granted = []
    for key, rule in UNLOCKS.items():
        if rule.get("achievement") != ach_id:
            continue
        if int(rule.get("coins", 0)) > 0:
            # 还要花钱的，只等玩家自己去买
            continue
        kind, item_id = key.split(":", 1)
        if not _owned(profile, kind, item_id):
            _grant(profile, kind, item_id)
            granted.append((kind, item_id))
    return granted


# ---------------- 列表 ----------------

def available_weapons(profile):
    return {wid for wid in (k.split(":", 1)[1] for k in UNLOCKS if k.startswith("weapon:"))
            if _owned(profile, KIND_WEAPON, wid)}


def available_heroes(profile):
    return [hid for hid in (k.split(":", 1)[1] for k in UNLOCKS if k.startswith("hero:"))
            if _owned(profile, KIND_HERO, hid)]


def available_maps(profile):
    return [mid for mid in (k.split(":", 1)[1] for k in UNLOCKS if k.startswith("map:"))
            if _owned(profile, KIND_MAP, mid)]
