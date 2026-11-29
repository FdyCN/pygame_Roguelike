import sys

import pygame

from modules.game import Game
from modules.resource_manager import resource_manager

WIDTH, HEIGHT = 1280, 720


def main():
    pygame.mixer.pre_init(44100, -16, 2, 256)
    pygame.init()

    # SCALED：在 Retina / 高 DPI 屏上按整数倍放大，像素画不会被插值糊掉
    screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.SCALED)
    pygame.display.set_caption("像素生存")

    resource_manager.init_audio()

    clock = pygame.time.Clock()
    game = Game(screen)

    while game.running:
        dt = clock.tick(60) / 1000.0
        dt = min(dt, 1 / 30)  # 卡帧时限制单帧步长，避免穿模/瞬移

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                game.running = False
                break
            if event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                pygame.display.toggle_fullscreen()
                continue
            game.handle_event(event)

        if not game.running:
            break

        game.update(dt)
        game.render()
        pygame.display.flip()

    resource_manager.report_missing()
    resource_manager.stop_music()
    pygame.quit()
    sys.exit(0)


if __name__ == "__main__":
    main()
