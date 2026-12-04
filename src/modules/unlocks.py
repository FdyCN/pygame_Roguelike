"""解锁表：哪些内容一开始就有，哪些要用跨局金币买。

默认开放「基础包」，剩下的靠攒金币解锁 —— 这是肉鸽的长期动力：
一局打不长没关系，金币会留下来换新东西。
"""

# 英雄：第一个默认解锁
HERO_UNLOCKS = {
    "ninja_frog": 0,
    "mask_dude": 150,
    "pink_man": 220,
    "virtual_guy": 320,
}

# 武器：前 6 把是基础包，后 6 把要解锁
WEAPON_UNLOCKS = {
    "knife": 0,
    "fireball": 0,
    "frost_nova": 0,
    "poison_cloud": 0,
    "orbit_blade": 0,
    "thunder_beam": 0,
    "axe": 120,
    "poison_dart": 120,
    "frost_ring": 160,
    "thunder_orb": 160,
    "ice_beam": 220,
    "storm_cloud": 220,
}

# 成就达成后额外解锁的内容（和金币解锁不冲突）
ACHIEVEMENT_UNLOCKS = {
    "survive_10": "pink_man",
    "evolve_three": "ice_beam",
    "clear_15": "virtual_guy",
    "killer_1500": "storm_cloud",
}


def hero_cost(profile, hero_id):
    """返回 (是否已解锁, 价格)。"""
    if hero_id in profile.data["unlocked_heroes"]:
        return True, 0
    return False, HERO_UNLOCKS.get(hero_id, 0)


def weapon_cost(profile, weapon_type):
    if weapon_type in profile.data["unlocked_weapons"]:
        return True, 0
    if WEAPON_UNLOCKS.get(weapon_type, 0) == 0:
        return True, 0
    return False, WEAPON_UNLOCKS[weapon_type]


def buy_hero(profile, hero_id):
    unlocked, cost = hero_cost(profile, hero_id)
    if unlocked:
        return False, "已解锁"
    if profile.coins < cost:
        return False, f"还差 {cost - profile.coins} 金币"
    profile.spend(cost)
    profile.unlock_hero(hero_id)
    profile.save()
    return True, ""


def buy_weapon(profile, weapon_type):
    unlocked, cost = weapon_cost(profile, weapon_type)
    if unlocked:
        return False, "已解锁"
    if profile.coins < cost:
        return False, f"还差 {cost - profile.coins} 金币"
    profile.spend(cost)
    if weapon_type not in profile.data["unlocked_weapons"]:
        profile.data["unlocked_weapons"].append(weapon_type)
    profile.save()
    return True, ""


def available_weapons(profile):
    """本局能出现在升级池里的武器。"""
    out = set()
    for weapon_type in WEAPON_UNLOCKS:
        unlocked, _ = weapon_cost(profile, weapon_type)
        if unlocked:
            out.add(weapon_type)
    return out


def available_heroes(profile):
    return [h for h in HERO_UNLOCKS if h in profile.data["unlocked_heroes"]]


def grant_from_achievement(profile, ach_id):
    """成就解锁内容：英雄进 unlocked_heroes，武器进 unlocked_weapons。"""
    target = ACHIEVEMENT_UNLOCKS.get(ach_id)
    if not target:
        return None
    if target in HERO_UNLOCKS:
        profile.unlock_hero(target)
        return ("hero", target)
    if target not in profile.data["unlocked_weapons"]:
        profile.data["unlocked_weapons"].append(target)
    return ("weapon", target)
