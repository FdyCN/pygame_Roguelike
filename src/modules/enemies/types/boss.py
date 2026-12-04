"""BOSS 行为：血过半狂暴 + 轮流「召唤小怪」和「地面重砸」。

普通精英只是血厚，BOSS 要有自己的节奏：
  阶段 1（100%~60%）：慢速追击，每 8 秒召唤一圈小怪
  阶段 2（<60%）   ：移速 +40%，每 6 秒砸一次地（有预警圈），召唤间隔缩短
"""
import math
import random

from ...effects import fx
from ..enemy import Enemy

ENRAGE_AT = 0.6          # 血量低于这个比例进二阶段
SUMMON_INTERVAL = 8.0
SUMMON_COUNT = 8
SLAM_INTERVAL = 6.0
SLAM_RADIUS = 92
SLAM_DAMAGE = 22
SLAM_WARN = 1.1          # 预警圈存在时间
ENRAGE_SPEED = 1.4


class BossEnemy(Enemy):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.phase = 1
        self.summon_timer = SUMMON_INTERVAL * 0.6
        self.slam_timer = SLAM_INTERVAL * 0.8
        self.pending_slam = None     # (x, y, timer)
        self._base_speed = self.speed

    # ---------------- 主循环 ----------------

    def update(self, dt, player):
        self._check_enrage()

        self.summon_timer -= dt
        if self.summon_timer <= 0:
            self.summon_timer = SUMMON_INTERVAL * (0.7 if self.phase == 2 else 1.0)
            self._summon()

        self.slam_timer -= dt
        if self.slam_timer <= 0 and self.phase == 2:
            self.slam_timer = SLAM_INTERVAL
            self._begin_slam(player)
        self._update_slam(dt, player)

        super().update(dt, player)

    def _check_enrage(self):
        if self.phase == 2 or self.max_health <= 0:
            return
        if self.health > self.max_health * ENRAGE_AT:
            return
        self.phase = 2
        self.speed = int(self._base_speed * ENRAGE_SPEED)
        self.base_speed = self.speed
        self.flash = 0.3
        from ...resource_manager import resource_manager
        resource_manager.play_sound("boss_enrage")
        fx.add_banner("狂 暴", (255, 120, 110), 1.6)
        fx.add_trauma(0.5)

    # ---------------- 召唤 ----------------

    def _summon(self):
        manager = getattr(self, "manager", None)
        if manager is None:
            return
        for i in range(SUMMON_COUNT):
            angle = math.tau * i / SUMMON_COUNT + random.uniform(-0.12, 0.12)
            x = self.rect.centerx + 150 * math.cos(angle)
            y = self.rect.centery + 150 * math.sin(angle)
            manager.spawn_enemy(random.choice(["ghost", "chicken", "radish"]), x, y)
        fx.add_pop("召唤", self.rect.centerx, self.rect.top - 10, (220, 160, 255), 20)

    # ---------------- 地面重砸 ----------------

    def _begin_slam(self, player):
        fx.add_zone(player.world_x, player.world_y, SLAM_RADIUS, (255, 120, 60), SLAM_WARN)
        self.pending_slam = [player.world_x, player.world_y, SLAM_WARN]
        fx.add_pop("重砸", self.rect.centerx, self.rect.top - 10, (255, 150, 80), 20)

    def _update_slam(self, dt, player):
        if not self.pending_slam:
            return
        self.pending_slam[2] -= dt
        if self.pending_slam[2] > 0:
            return
        x, y, _ = self.pending_slam
        self.pending_slam = None
        if math.hypot(player.world_x - x, player.world_y - y) <= SLAM_RADIUS:
            player.take_damage(SLAM_DAMAGE)
        from ...resource_manager import resource_manager
        resource_manager.play_sound("boss_slam")
        fx.spawn_particles(x, y, (255, 150, 80), 18, 160, (2, 3), (0.2, 0.45))
        fx.add_trauma(0.4)
        fx.add_hitstop(0.06)
