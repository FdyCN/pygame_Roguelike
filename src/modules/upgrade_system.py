import pygame
import random
from enum import Enum
from .resource_manager import resource_manager
from .weapons.weapon_stats import WeaponStatType
from .weapons.weapons_data import WEAPONS_CONFIG, get_weapon_config

class UpgradeType(Enum):
    WEAPON = "weapon"
    PASSIVE = "passive"

class WeaponUpgradeLevel:
    def __init__(self, name, level, effects, description, icon_path=None):
        self.name = name
        self.level = level
        self.effects = effects  # 字典，包含各种效果的变化
        self.description = description
        self.icon = None
        if icon_path:
            try:
                self.icon = resource_manager.load_image(f'weapon_upgrade_{name}_{level}', icon_path)
                self.icon = pygame.transform.scale(self.icon, (48, 48))
            except:
                print(f"无法加载图标: {icon_path}")

class WeaponUpgrade:
    def __init__(self, name, max_level, levels):
        self.name = name
        self.max_level = max_level
        self.levels = levels  # 列表，每个元素是WeaponUpgradeLevel
        self.type = UpgradeType.WEAPON

class PassiveUpgradeLevel:
    def __init__(self, name, level, effects, description, icon_path=None):
        self.name = name
        self.level = level
        self.effects = effects
        self.description = description
        self.icon = None
        if icon_path:
            try:
                self.icon = resource_manager.load_image(f'passive_upgrade_{name}_{level}', icon_path)
                self.icon = pygame.transform.scale(self.icon, (48, 48))
            except:
                print(f"无法加载图标: {icon_path}")

class PassiveUpgrade:
    def __init__(self, name, max_level, levels):
        self.name = name
        self.max_level = max_level
        self.levels = levels
        self.type = UpgradeType.PASSIVE


# 被动表：(key, 名称, 作用属性, 图标, [(数值, 描述), ...])
# 每级都是「绝对总量」，不是增量。
PASSIVE_TABLE = [
    ("health", "生命强化", "max_health", "max_health_up.png", [
        (50, "生命上限 +50"), (100, "生命上限 +100"), (200, "生命上限 +200"),
        (350, "生命上限 +350"), (550, "生命上限 +550")]),
    ("speed", "迅捷", "speed", "speed_up.png", [
        (0.06, "移动速度 +6%"), (0.12, "移动速度 +12%"), (0.19, "移动速度 +19%"),
        (0.27, "移动速度 +27%"), (0.36, "移动速度 +36%")]),
    ("health_regen", "生命回复", "health_regen", "heal_up.png", [
        (0.5, "每秒回血 +0.5"), (1.0, "每秒回血 +1.0"), (1.8, "每秒回血 +1.8"),
        (2.8, "每秒回血 +2.8"), (4.0, "每秒回血 +4.0")]),
    ("luck", "幸运", "luck", "lucky_up.png", [
        (0.10, "幸运 +10%"), (0.20, "幸运 +20%"), (0.35, "幸运 +35%"),
        (0.50, "幸运 +50%"), (0.70, "幸运 +70%")]),
    ("attack_power", "攻击力", "attack_power", "damage_up.png", [
        (0.10, "攻击力 +10%"), (0.20, "攻击力 +20%"), (0.32, "攻击力 +32%"),
        (0.45, "攻击力 +45%"), (0.60, "攻击力 +60%")]),
    ("defense", "防御力", "defense", "defense_up.png", [
        (0.05, "受到伤害 -5%"), (0.10, "受到伤害 -10%"), (0.16, "受到伤害 -16%"),
        (0.22, "受到伤害 -22%"), (0.30, "受到伤害 -30%")]),
    ("pickup_range", "拾取范围", "pickup_range", "absorb_up.png", [
        (30, "拾取范围 +30"), (60, "拾取范围 +60"), (90, "拾取范围 +90"),
        (130, "拾取范围 +130"), (180, "拾取范围 +180")]),
    ("crit_chance", "暴击", "crit_chance", "crit_up.png", [
        (0.05, "暴击率 +5%"), (0.10, "暴击率 +10%"), (0.16, "暴击率 +16%"),
        (0.22, "暴击率 +22%"), (0.30, "暴击率 +30%")]),
    ("element_power", "元素亲和", "element_power", "element_up.png", [
        (0.10, "元素伤害 +10%"), (0.20, "元素伤害 +20%"), (0.32, "元素伤害 +32%"),
        (0.45, "元素伤害 +45%"), (0.60, "元素伤害 +60%")]),
    ("exp_multiplier", "经验获取", "exp_multiplier", "exp_up.png", [
        (0.10, "经验获取 +10%"), (0.20, "经验获取 +20%"), (0.32, "经验获取 +32%"),
        (0.45, "经验获取 +45%"), (0.60, "经验获取 +60%")]),
    ("shield", "护盾", "shield", "shield_up.png", [
        (20, "护盾 +20"), (40, "护盾 +40"), (65, "护盾 +65"),
        (95, "护盾 +95"), (130, "护盾 +130")]),
]


def _build_passive(key, name, stat, icon, rows):
    return PassiveUpgrade(
        name=name, max_level=len(rows),
        levels=[PassiveUpgradeLevel(name=name, level=i + 1,
                                    effects={stat: value},
                                    description=desc,
                                    icon_path=f"images/ui/icons/{icon}")
                for i, (value, desc) in enumerate(rows)])


class UpgradeManager:
    def __init__(self):
        # 武器升级配置 - 现在从武器配置数据中加载
        self.weapon_upgrades = {}
        self._load_weapon_upgrades_from_config()
        
        # 被动升级配置：表驱动，5 级
        # effects 里记的是「这一级的绝对值」而不是增量——calculate_stats 是逐条覆盖的
        self.passive_upgrades = {key: _build_passive(key, name, stat, icon, rows)
                                 for key, name, stat, icon, rows in PASSIVE_TABLE}
        # 金币奖励是填充项：不可升级，抽到就给钱
        self.passive_upgrades["coins"] = PassiveUpgrade(
            name="金币奖励", max_level=1,
            levels=[PassiveUpgradeLevel(name="金币奖励", level=1,
                                        effects={"coins": 25},
                                        description="获得 25 金币",
                                        icon_path="images/ui/icons/coin.png")])

    def _load_weapon_upgrades_from_config(self):
        """从武器配置数据中加载武器升级信息"""
        for weapon_type, weapon_config in WEAPONS_CONFIG.items():
            upgrade_levels = []
            
            for level_data in weapon_config['levels']:
                upgrade_level = WeaponUpgradeLevel(
                    name=weapon_config['name'],
                    level=level_data['level'],
                    effects=level_data['effects'],
                    description=level_data['description'],
                    icon_path=weapon_config['icon_path']
                )
                upgrade_level.weapon_type = weapon_type
                upgrade_levels.append(upgrade_level)
                
            self.weapon_upgrades[weapon_type] = WeaponUpgrade(
                name=weapon_config['name'],
                max_level=weapon_config['max_level'],
                levels=upgrade_levels
            )
            
    def get_random_upgrades(self, player, count=3):
        """获取随机升级选项
        
        Args:
            player: 玩家对象
            count: 需要返回的升级选项数量
            
        Returns:
            list: 升级选项列表
        """
        # 构建候选池：(权重, 选项)
        # 池子从 39 涨到 85 个节点之后，纯均匀抽样会摊得太散，
        # 所以要给「手上已有的武器/被动」更高权重，让构筑能收束。
        candidate_pool = []

        # 权重会随槽位填充度变化：
        #   前期（<3 把武器）多给新武器 —— 让玩家能试到不同武器和元素组合
        #   后期（>=4 把）偏向已有武器 —— 让构筑能收束，不至于样样稀松
        # 以前是写死的 3.0 / 1.2，结果新武器只占 12.7%，玩家很难发现新东西。
        max_w = getattr(player.weapon_manager, "max_weapons", 6)
        fill = len(player.weapons) / max(1, max_w)
        if fill < 0.5:
            W_EXISTING_WEAPON, W_NEW_WEAPON = 2.0, 2.6
        elif fill < 0.84:
            W_EXISTING_WEAPON, W_NEW_WEAPON = 2.6, 1.5
        else:
            W_EXISTING_WEAPON, W_NEW_WEAPON = 3.0, 1.0

        max_p = getattr(player.passive_manager, "max_passives", 6)
        pfill = len(player.passives) / max(1, max_p)
        if pfill < 0.5:
            W_EXISTING_PASSIVE, W_NEW_PASSIVE = 1.4, 1.6
        else:
            W_EXISTING_PASSIVE, W_NEW_PASSIVE = 2.0, 1.0
        
        # 检查是否所有武器和被动都已满级
        all_weapons_maxed = True
        all_passives_maxed = True
        
        # 检查武器
        for weapon in player.weapons:
            if weapon.type in self.weapon_upgrades:
                weapon_upgrade = self.weapon_upgrades[weapon.type]
                if weapon.level < weapon_upgrade.max_level:
                    all_weapons_maxed = False
                    
        # 检查被动
        for passive_type in player.passives:
            if passive_type in self.passive_upgrades:
                passive_upgrade = self.passive_upgrades[passive_type]
                current_level = player.passive_levels.get(passive_type, 0)
                if current_level < passive_upgrade.max_level:
                    all_passives_maxed = False
        
        # 检查是否武器槽和被动槽已满且都已满级
        max_weapons = getattr(player.weapon_manager, "max_weapons", 6)
        max_passives = getattr(player.passive_manager, "max_passives", 6)
        weapons_full = len(player.weapons) >= max_weapons
        passives_full = len(player.passives) >= max_passives
        all_maxed = (weapons_full and all_weapons_maxed) and (passives_full and all_passives_maxed)
        
        # 创建一个金币奖励选项
        coin_reward = self.passive_upgrades['coins'].levels[0]

        # 如果所有武器和被动都满级了，返回金币奖励
        if all_maxed:
            return [coin_reward] * count
            
        # 如果两个槽都满了，只添加现有武器和被动的升级选项
        if weapons_full and passives_full:
            # 添加现有武器的升级选项
            for weapon in player.weapons:
                if weapon.type in self.weapon_upgrades:
                    weapon_upgrade = self.weapon_upgrades[weapon.type]
                    if weapon.level < weapon_upgrade.max_level:
                        candidate_pool.append(
                            (W_EXISTING_WEAPON, weapon_upgrade.levels[weapon.level]))
            
            # 添加现有被动的升级选项
            for passive_type in player.passives:
                if passive_type in self.passive_upgrades:
                    passive_upgrade = self.passive_upgrades[passive_type]
                    current_level = player.passive_levels.get(passive_type, 0)
                    if current_level < passive_upgrade.max_level:
                        candidate_pool.append(
                            (W_EXISTING_PASSIVE, passive_upgrade.levels[current_level]))
        else:
            # 添加所有武器选项（没解锁的武器不进池子）
            allowed = getattr(player, "available_weapons", None)
            for weapon_type, weapon_upgrade in self.weapon_upgrades.items():
                if allowed is not None and weapon_type not in allowed:
                    continue
                # 检查玩家是否已有该武器
                player_weapon = next((w for w in player.weapons if w.type == weapon_type), None)
                if player_weapon:
                    # 如果武器未达到最高级，添加下一级升级选项
                    if player_weapon.level < weapon_upgrade.max_level:
                        candidate_pool.append(
                            (W_EXISTING_WEAPON, weapon_upgrade.levels[player_weapon.level]))
                elif not weapons_full:
                    # 如果武器槽未满，添加1级选项
                    candidate_pool.append((W_NEW_WEAPON, weapon_upgrade.levels[0]))
                    
            # 添加所有被动选项
            for passive_type, passive_upgrade in self.passive_upgrades.items():
                # 检查玩家是否已有该被动
                current_level = player.passive_levels.get(passive_type, 0)
                if current_level > 0:
                    # 如果被动未达到最高级，添加下一级升级选项
                    if current_level < passive_upgrade.max_level:
                        candidate_pool.append(
                            (W_EXISTING_PASSIVE, passive_upgrade.levels[current_level]))
                elif not passives_full:
                    # 如果被动槽未满，添加1级选项
                    candidate_pool.append((W_NEW_PASSIVE, passive_upgrade.levels[0]))
        
        # 如果候选池为空，返回空列表
        if not candidate_pool:
            return []
        
        # 如果候选池数量小于count，则在空位添加金币奖励选项
        if len(candidate_pool) < count:
            candidate_pool.append((1.0, coin_reward))

        # 按权重不放回抽样
        pool = list(candidate_pool)
        selected = []
        for _ in range(min(count, len(pool))):
            weights = [w for w, _ in pool]
            idx = random.choices(range(len(pool)), weights=weights, k=1)[0]
            selected.append(pool.pop(idx)[1])
        return selected