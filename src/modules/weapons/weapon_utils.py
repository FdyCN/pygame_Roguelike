"""武器工厂：现在只按配置造实例，不再维护类映射表。"""
from .weapon import Weapon
from .weapons_data import WEAPONS_CONFIG, get_weapon_config


def create_weapon(weapon_type, player):
    if weapon_type not in WEAPONS_CONFIG:
        return None
    return Weapon(player, weapon_type)


def get_available_weapon_types():
    return list(WEAPONS_CONFIG.keys())


def get_weapon_info(weapon_type):
    return get_weapon_config(weapon_type)
