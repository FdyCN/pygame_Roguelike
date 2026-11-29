"""素材自检：配置里引用的文件是不是都在。

用法： python tools/check_assets.py
退出码非 0 表示有缺失。
"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

ASSETS = os.path.join(ROOT, "assets")
missing = []
checked = 0


def check(rel, why=""):
    global checked
    checked += 1
    path = os.path.join(ASSETS, rel)
    if not os.path.exists(path):
        missing.append((rel, why))


def main():
    from modules.enemies.enemy_config import ENEMY_CONFIGS
    from modules.hero_config import HERO_CONFIGS
    from modules.items.item import EXP_TIERS
    from modules.maps_config import MAPS

    for hero, cfg in HERO_CONFIGS.items():
        for anim, info in cfg["animations"].items():
            check(info["file"], f"hero {hero}/{anim}")

    for etype, cfg in ENEMY_CONFIGS.items():
        for anim, info in cfg["animations"].items():
            check(info["file"], f"enemy {etype}/{anim}")

    for _, rel, _ in EXP_TIERS:
        check(f"packs/pixel_adventure/Items/{rel}", "exp item")

    for m in MAPS:
        check(f"maps/{m['id']}.tmx", f"map {m['id']}")
        check(m["preview"], f"map preview {m['id']}")

    for name in ("knife", "fireball", "nova", "max_health_up", "speed_up", "heal_up",
                 "lucky_up", "damage_up", "defense_up", "absorb_up", "coin",
                 "poison_cloud", "orbit_blade", "thunder_beam"):
        check(f"images/ui/icons/{name}.png", "icon")

    for name in ("knife", "fireball", "nova"):
        check(f"images/projectiles/{name}.png", "projectile")
    check("images/effects/fire_burst.png", "vfx")
    check("images/effects/ice_burst.png", "vfx")
    from modules.enemies.enemy_config import PA, skinned_animations
    for etype, cfg in ENEMY_CONFIGS.items():
        for element in ("fire", "ice", "poison", "thunder"):
            for anim, info in skinned_animations(cfg["animations"], element).items():
                check(info["file"], f"skin {etype}/{element}/{anim}")

    check("fonts/fusion-pixel-12px-proportional-zh_hans.ttf", "font")
    check("fonts/OFL-fusion-pixel.txt", "font license")
    for snd in ("hit", "enemy_hit", "enemy_death", "player_hurt", "player_death",
                "level_up", "upgrade", "collect_exp", "collect_coin", "heal",
                "menu_move", "menu_select", "knife_throw",
                "fireball_cast", "fireball_explode",
                "frost_nova_cast", "frost_nova_explode"):
        check(f"sounds/{snd}.wav", "sfx")

    print(f"检查了 {checked} 个文件")
    if missing:
        print(f"\n缺失 {len(missing)} 个：")
        for rel, why in missing:
            print(f"  - {rel}    ({why})")
        return 1
    print("全部就绪 ✔")
    return 0


if __name__ == "__main__":
    sys.exit(main())
