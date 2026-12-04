"""武器进化：满级武器 + 指定被动 → 更强的形态，只能从宝箱里拿。

设计参考《吸血鬼幸存者》：进化不是升级选项，而是宝箱的奖励，
这样「攒满一把武器 + 一个被动」本身就成了目标。
"""
import pygame

from ..resource_manager import resource_manager
from .weapon_stats import WeaponStatType

# 条件：武器满级 + **持有**对应被动（被动等级不限）
# 原来要求被动也满级，实际太难达成 —— 一局拿不到那么多次升级
REQUIRED_WEAPON_LEVEL = 5
REQUIRED_PASSIVE_LEVEL = 1


class EvolutionOption:
    """宝箱里的进化选项。字段和 UpgradeLevel 对齐，方便升级界面直接渲染。"""

    kind = "evolution"

    def __init__(self, weapon, spec):
        self.weapon = weapon
        self.weapon_type = weapon.type
        self.name = spec["name"]
        self.description = spec.get("desc", "")
        self.level = REQUIRED_WEAPON_LEVEL
        self.effects = dict(spec.get("extra", {}))
        # 伤害倍率也要显示出来——不然玩家根本不知道进化后强在哪
        mult = spec.get("damage_mult", 1.0)
        if mult != 1.0:
            self.effects["damage_mult"] = mult
            self._damage_mult = mult
        self.icon = None
        # 和 Weapon.evolve 用同一套推导（frost_nova 的图标文件叫 nova.png）
        import os
        stem = os.path.basename(getattr(weapon, "icon_path", "") or "").rsplit(".", 1)[0]
        if stem:
            path = f"images/ui/icons/{stem}_evo.png"
            try:
                self.icon = pygame.transform.scale(resource_manager.load_image(path), (48, 48))
            except Exception:
                self.icon = getattr(weapon, "icon", None)


def available_evolutions(player):
    """返回 [(weapon, spec)]：满足「武器满级 + 被动到位 + 还没进化」的组合。"""
    result = []
    if not player:
        return result
    for weapon in player.weapons:
        if getattr(weapon, "evolved", False):
            continue
        if weapon.level < REQUIRED_WEAPON_LEVEL:
            continue
        spec = (weapon.config or {}).get("evolution")
        if not spec:
            continue
        need = spec.get("passive")
        need_level = spec.get("passive_level", REQUIRED_PASSIVE_LEVEL)
        # 武器满级 + 身上有这个被动（任意等级）就能进化
        if player.passive_levels.get(need, 0) >= need_level:
            result.append((weapon, spec))
    return result


def missing_requirements(player):
    """给宝箱界面用：还差什么才能进化（提示玩家目标）。"""
    hints = []
    if not player:
        return hints
    for weapon in player.weapons:
        spec = (weapon.config or {}).get("evolution")
        if not spec or getattr(weapon, "evolved", False):
            continue
        need = spec.get("passive")
        need_level = spec.get("passive_level", REQUIRED_PASSIVE_LEVEL)
        have = player.passive_levels.get(need, 0)
        if weapon.level >= REQUIRED_WEAPON_LEVEL and have < need_level:
            hints.append(f"{weapon.name} 已满级，还差「{need}」被动")
        elif have >= need_level and weapon.level < REQUIRED_WEAPON_LEVEL:
            hints.append(f"「{weapon.name}」升到 Lv{REQUIRED_WEAPON_LEVEL} 即可进化")
    return hints
