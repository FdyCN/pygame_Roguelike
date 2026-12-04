"""跨局档案：金币、解锁、永久强化、成就。

和 3 个存档位（save_system）是两回事：
  - saves/*.json 是「一局打到一半」的快照
  - profile.json 是「你这个人玩了多少、解锁了什么」，删档也还在
"""
import json
import os

PROFILE_PATH = os.path.join("saves", "profile.json")

DEFAULT_HEROES = ["ninja_frog"]


def _default():
    return {
        "version": 1,
        "coins": 0,
        "unlocked_heroes": list(DEFAULT_HEROES),
        "unlocked_weapons": [],
        "permanent": {},          # {"max_health": 3, ...}
        "achievements": {},       # {"first_blood": "2026-12-04 ..."}
        "stats": {
            "runs": 0,
            "wins": 0,
            "best_time": 0,
            "total_kills": 0,
            "total_coins": 0,
        },
    }


class Profile:
    def __init__(self, path=PROFILE_PATH):
        self.path = path
        self.data = _default()
        self.load()

    # ---------------- 读写 ----------------

    def load(self):
        try:
            with open(self.path, encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, ValueError):
            self.data = _default()
            return
        # 缺字段就补上（老档案也能读）
        merged = _default()
        merged.update({k: v for k, v in data.items() if k in merged})
        for key, value in _default().items():
            if isinstance(value, dict):
                merged.setdefault(key, {})
                for sub, sub_value in value.items():
                    merged[key].setdefault(sub, sub_value)
        self.data = merged

    def save(self):
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(self.data, fh, ensure_ascii=False, indent=2)
        os.replace(tmp, self.path)   # 原子替换，崩了也不会写坏

    # ---------------- 金币 ----------------

    @property
    def coins(self):
        return int(self.data.get("coins", 0))

    def add_coins(self, amount):
        amount = int(amount)
        if amount <= 0:
            return 0
        self.data["coins"] = self.coins + amount
        self.data["stats"]["total_coins"] += amount
        return amount

    def spend(self, amount):
        amount = int(amount)
        if amount <= 0 or self.coins < amount:
            return False
        self.data["coins"] = self.coins - amount
        return True

    # ---------------- 解锁 ----------------

    def is_hero_unlocked(self, hero_id):
        return hero_id in self.data["unlocked_heroes"]

    def unlock_hero(self, hero_id):
        if hero_id not in self.data["unlocked_heroes"]:
            self.data["unlocked_heroes"].append(hero_id)

    def is_weapon_unlocked(self, weapon_type):
        # 空列表 = 全部可用（默认行为），非空时只给列表里的
        unlocked = self.data.get("unlocked_weapons") or []
        return not unlocked or weapon_type in unlocked

    # ---------------- 永久强化 ----------------

    def level_of(self, key):
        return int(self.data["permanent"].get(key, 0))

    def set_level(self, key, level):
        self.data["permanent"][key] = int(level)

    # ---------------- 成就 ----------------

    def has_achievement(self, ach_id):
        return ach_id in self.data["achievements"]

    def grant_achievement(self, ach_id):
        if self.has_achievement(ach_id):
            return False
        import datetime
        self.data["achievements"][ach_id] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        return True

    # ---------------- 统计 ----------------

    def record_run(self, seconds, kills, victory):
        stats = self.data["stats"]
        stats["runs"] += 1
        stats["total_kills"] += int(kills)
        stats["best_time"] = max(stats["best_time"], int(seconds))
        if victory:
            stats["wins"] += 1
        self.save()
