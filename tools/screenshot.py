"""无头跑一段游戏并截图，用来快速验证画面（不依赖人工开窗口）。

用法： python tools/screenshot.py [秒数] [输出目录]
"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

import pygame  # noqa: E402

def _pick_upgrade(game, options):
    """测试机器人选升级：维持武器/被动的平衡，别全堆武器。"""
    from modules.upgrade_system import WeaponUpgradeLevel

    player = game.player
    owned = {w.type: w.level for w in player.weapons}
    offense = {"attack_power", "crit_chance", "element_power", "speed", "element_power"}
    defense = {"max_health", "health_regen", "defense", "shield"}

    n_weapons = len(player.weapons)
    n_passives = len(player.passives)
    # 先保证 3 把武器再补被动，否则前期没输出
    wants_passive = n_weapons >= 3 and n_passives < n_weapons and n_passives < 6

    def score(opt):
        if isinstance(opt, WeaponUpgradeLevel):
            for t, lv in owned.items():
                if opt.level == lv + 1:
                    return 100
            if n_weapons < 6:
                return 70 if not wants_passive else 45
            return 30

        effects = getattr(opt, "effects", {})
        bonus = 25 if wants_passive else 0
        if any(k in offense for k in effects):
            return 55 + bonus
        if any(k in defense for k in effects):
            low_hp = player.health < player.max_health * 0.5
            return (70 if low_hp else 45) + bonus
        return 25 + bonus

    return max(options, key=score)


def _kite(game):
    """很笨的自动走位：离敌人远，安全时去捡东西。只为截图别站着挨打。"""
    import math

    player = game.player
    if not player or not game.enemy_manager:
        return
    nearest, best = None, 1e9
    push_x = push_y = 0.0
    for e in game.enemy_manager.enemies:
        dx = player.world_x - e.rect.centerx
        dy = player.world_y - e.rect.centery
        d = math.hypot(dx, dy)
        if d < best:
            best, nearest = d, e
        if 0 < d < 190:
            # 距离越近权重越大，躲开「一群」而不是只躲一只
            w = (190 - d) / 190
            push_x += dx / d * w
            push_y += dy / d * w

    moving = {"up": False, "down": False, "left": False, "right": False}

    # 安全时优先捡东西
    item = None
    if best > 170 and game.item_manager:
        nearest_item, idist = None, 1e9
        for it in game.item_manager.items:
            d = math.hypot(it.world_x - player.world_x, it.world_y - player.world_y)
            if d < idist:
                idist, nearest_item = d, it
        if nearest_item is not None and idist < 320:
            item = nearest_item

    if item is not None:
        dx = item.world_x - player.world_x
        dy = item.world_y - player.world_y
        moving["left"] = dx < -12
        moving["right"] = dx > 12
        moving["up"] = dy < -12
        moving["down"] = dy > 12
    elif nearest and best < 300:
        moving["left"] = push_x < -0.15
        moving["right"] = push_x > 0.15
        moving["up"] = push_y < -0.15
        moving["down"] = push_y > 0.15

    if not moving["left"] and not moving["right"] and not moving["up"] and not moving["down"]:
        # 没威胁也没东西捡时，往地图中心晃，别一直贴边
        cx, cy = 1600, 1600
        moving["left"] = player.world_x > cx + 60
        moving["right"] = player.world_x < cx - 60
        moving["up"] = player.world_y > cy + 60
        moving["down"] = player.world_y < cy - 60
        if not any(moving.values()):
            moving["left"] = True
    player.movement.moving = moving


def main():
    seconds = float(sys.argv[1]) if len(sys.argv) > 1 else 30
    outdir = sys.argv[2] if len(sys.argv) > 2 else "/tmp/shots"
    os.makedirs(outdir, exist_ok=True)

    pygame.init()
    screen = pygame.display.set_mode((1280, 720))
    from modules.game import Game
    from modules.resource_manager import resource_manager

    game = Game(screen)

    game.render()
    pygame.image.save(screen, os.path.join(outdir, "01_main_menu.png"))

    game.start_new_game()
    game.render()
    pygame.image.save(screen, os.path.join(outdir, "02_select.png"))

    game._start_game_with_selection("arena_moss", "ninja_frog")
    steps = int(seconds * 60)
    opened = 0
    for i in range(steps):
        _kite(game)
        game.update(1 / 60)
        if game.upgrade_menu.is_active:
            opened += 1
            if opened == 1:
                game.render()
                pygame.image.save(screen, os.path.join(outdir, "03_upgrade.png"))
            picked = game.upgrade_menu.options[game.upgrade_menu.index]
            game.choose_upgrade(picked)
        if game.player.health <= 0:
            break

    if game.player:
        game.player.animation.blinking = False
        game.player.animation.visible = True
    game.upgrade_menu.hide()
    game.enemy_manager.spawn_timer = -99
    game.render()
    pygame.image.save(screen, os.path.join(outdir, "04_gameplay.png"))

    # 再跑一遍，存一张「状态最好」的画面（武器多、等级高、还活着）
    game._reset_world("arena_moss", "ninja_frog")
    best_score, best_shot = -1, None
    for i in range(int(seconds * 60)):
        _kite(game)
        game.update(1 / 60)
        if game.upgrade_menu.is_active:
            from modules.upgrade_system import WeaponUpgradeLevel
            opts = game.upgrade_menu.options
            pick = next((o for o in opts if isinstance(o, WeaponUpgradeLevel)), opts[0])
            game.choose_upgrade(pick)
        p = game.player
        if p and p.health > p.max_health * 0.35:
            score = (len(p.weapons) * 100 + p.level * 10 + len(p.passives) * 20
                     + int(min(1.0, len(game.enemy_manager.enemies) / 12) * 40))
            if score > best_score:
                best_score = score
                p.animation.blinking = False
                p.animation.visible = True
                game.upgrade_menu.hide()
                game.render()
                best_shot = screen.copy()
    if best_shot is not None:
        pygame.image.save(best_shot, os.path.join(outdir, "05_showcase.png"))

    print(f"enemies={len(game.enemy_manager.enemies)} items={len(game.item_manager.items)} "
          f"kill={game.kill_num} lv={game.player.level} hp={game.player.health:.0f} "
          f"weapons={[w.type for w in game.player.weapons]} "
          f"passives={list(game.player.passive_levels)}")
    print("missing:", sorted(resource_manager.missing) or "无")
    print("saved to", outdir)


if __name__ == "__main__":
    main()
