"""成就：数据驱动，一局结束时统一结算。

条件用函数表达，参数是本局的统计快照（见 game.build_run_summary）。
"""


def _achievement(aid, name, desc, reward, check):
    return {"id": aid, "name": name, "desc": desc, "reward": reward, "check": check}


ACHIEVEMENTS = [
    _achievement("first_blood", "初次见血", "击杀第一个敌人", 10,
                 lambda s: s["kills"] >= 1),
    _achievement("survive_3", "站住脚", "存活 3 分钟", 30,
                 lambda s: s["seconds"] >= 180),
    _achievement("survive_5", "五分钟", "存活 5 分钟", 60,
                 lambda s: s["seconds"] >= 300),
    _achievement("survive_10", "十分钟", "存活 10 分钟", 150,
                 lambda s: s["seconds"] >= 600),
    _achievement("clear_15", "通关", "打满 15 分钟", 300,
                 lambda s: s["victory"]),
    _achievement("killer_500", "屠夫", "单局击杀 500", 80,
                 lambda s: s["kills"] >= 500),
    _achievement("killer_1500", "灾厄", "单局击杀 1500", 200,
                 lambda s: s["kills"] >= 1500),
    _achievement("evolve_one", "觉醒", "首次进化武器", 120,
                 lambda s: s["evolutions"] >= 1),
    _achievement("evolve_three", "三神器", "单局进化 3 把武器", 250,
                 lambda s: s["evolutions"] >= 3),
    _achievement("reaction_master", "元素大师", "单局触发 8 次元素反应", 120,
                 lambda s: s["reactions"] >= 8),
    _achievement("untouched", "毫发无伤", "无伤存活到 3 分钟", 200,
                 lambda s: s["seconds"] >= 180 and s["damage_taken"] <= 0),
    _achievement("rich_run", "小有积蓄", "单局攒到 200 金币", 50,
                 lambda s: s["coins"] >= 200),
]

ACH_BY_ID = {a["id"]: a for a in ACHIEVEMENTS}


def settle(profile, summary):
    """结算成就：返回本局新解锁的列表。"""
    from .effects import fx

    newly = []
    for ach in ACHIEVEMENTS:
        if profile.has_achievement(ach["id"]):
            continue
        try:
            if not ach["check"](summary):
                continue
        except (KeyError, TypeError):
            continue
        profile.grant_achievement(ach["id"])
        profile.add_coins(ach["reward"])
        # 部分成就会额外解锁英雄 / 武器
        from .unlocks import grant_from_achievement
        grant_from_achievement(profile, ach["id"])
        newly.append(ach)

    if newly:
        from .resource_manager import resource_manager
        resource_manager.play_sound("achievement")
        profile.save()
        fx.add_banner(f"成就达成：{newly[0]['name']}", (255, 214, 120), 2.4)
    return newly
