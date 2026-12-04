"""从代码里抽取「设计事实」，和 docs/GDD.md 里的数据块比对。

为什么要有这个：这个项目已经栽过好几次「文档和代码对不上」——
README 写 28 个测试（实际 100）、写 6 把武器（实际 10）、v1 年份写错。
人工维护表格必然过期，所以把关键数字做成机器校验。

用法：
    python tools/doc_facts.py            # 打印当前事实
    python tools/doc_facts.py --check    # 和 GDD 里的事实块比对，不一致退出码 1
    python tools/doc_facts.py --write    # 把当前事实写回 GDD
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

GDD = os.path.join(ROOT, "docs", "GDD.md")
START = "<!-- FACTS:START -->"
END = "<!-- FACTS:END -->"


def collect():
    # 这些模块要么是纯数据，要么只依赖 resource_manager 的路径常量
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    import pygame
    pygame.init()
    pygame.display.set_mode((64, 64))

    from modules.components.passive_manager import PassiveManager
    from modules.components.weapon_manager import WeaponManager
    from modules.weapons.weapons_data import WEAPONS_CONFIG
    from modules.enemies.enemy_config import ENEMY_CONFIGS
    from modules.enemies import spawn_director as sd
    from modules.elements import ELEMENTS, REACTIONS
    from modules.hero_config import HERO_CONFIGS
    from modules.maps_config import MAPS
    from modules.upgrade_system import PASSIVE_TABLE

    archetypes = {cfg["archetype"] for cfg in WEAPONS_CONFIG.values()}
    return {
        "heroes": len(HERO_CONFIGS),
        "weapon_slots": WeaponManager(None).max_weapons,
        "passive_slots": PassiveManager(None).max_passives,
        "weapons": len(WEAPONS_CONFIG),
        "weapon_max_level": max(cfg["max_level"] for cfg in WEAPONS_CONFIG.values()),
        "weapon_archetypes": len(archetypes),
        "evolutions": sum(1 for cfg in WEAPONS_CONFIG.values() if cfg.get("evolution")),
        "passives": len(PASSIVE_TABLE),
        "passive_max_level": max(len(rows) for *_, rows in PASSIVE_TABLE),
        "elements": len(ELEMENTS),
        "reactions": len(REACTIONS),
        "enemies": len(ENEMY_CONFIGS),
        "maps": len(MAPS),
        "phases": len(sd.PHASES),
        "run_duration": int(sd.RUN_DURATION),
        "elite_first": int(sd.ELITE_FIRST),
        "elite_interval": int(sd.ELITE_INTERVAL),
        "boss_first": int(sd.BOSS_FIRST),
        "boss_interval": int(sd.BOSS_INTERVAL),
        "encircle_count": len(sd.ENCIRCLE_TIMES),
    }


def _block(text):
    if START not in text or END not in text:
        return None
    body = text.split(START, 1)[1].split(END, 1)[0]
    match = re.search(r"```json\s*(.*?)```", body, re.S)
    if not match:
        return None
    return json.loads(match.group(1))


def main():
    facts = collect()
    pretty = json.dumps(facts, ensure_ascii=False, indent=2)

    if "--write" in sys.argv:
        text = open(GDD, encoding="utf-8").read()
        new_body = f"{START}\n```json\n{pretty}\n```\n{END}"
        head = text.split(START, 1)[0]
        tail = text.split(END, 1)[1] if END in text else ""
        open(GDD, "w", encoding="utf-8").write(head + new_body + tail)
        print("已写回 docs/GDD.md")
        return 0

    print(pretty)

    if "--check" in sys.argv:
        if not os.path.exists(GDD):
            print("找不到 docs/GDD.md")
            return 1
        documented = _block(open(GDD, encoding="utf-8").read())
        if documented is None:
            print("GDD 里没有找到 FACTS 数据块")
            return 1
        diffs = []
        for key, value in facts.items():
            old = documented.get(key)
            if old != value:
                diffs.append(f"  {key}: 文档写 {old}, 代码是 {value}")
        if diffs:
            print("\n文档和代码对不上：\n" + "\n".join(diffs))
            print("\n改完数值后跑一次: python tools/doc_facts.py --write")
            return 1
        print("\n文档与代码一致 ✔")
    return 0


if __name__ == "__main__":
    sys.exit(main())
