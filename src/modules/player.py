import pygame
import math
from .resource_manager import resource_manager
from .effects import fx
from .upgrade_system import UpgradeType, WeaponUpgradeLevel, PassiveUpgradeLevel
from .hero_config import get_hero_config
from .utils import create_outlined_sprite, get_shadow
from .components.components import (
    MovementComponent,
    AnimationComponent,
    HealthComponent,
    WeaponManager,
    PassiveManager,
    ProgressionSystem
)

class Player(pygame.sprite.Sprite):
    def __init__(self, x, y, hero_type="ninja_frog"):
        super().__init__()
        
        # 加载英雄配置
        self.hero_config = get_hero_config(hero_type)
        self.hero_type = hero_type
        
        # 世界坐标（实际位置）
        self.world_x = x
        self.world_y = y
        
        # 初始化各组件
        self._init_components()
        
        # 设置初始图像和碰撞矩形
        self.image = self.animation.get_current_frame()
        # 世界坐标的碰撞盒，和敌人一致。**不要**拿它当屏幕坐标用：
        # 画面上的位置由 render() 的 screen_x/screen_y 决定，
        # 相机怎么跟、玩家画在哪，跟这个 rect 无关。
        self.rect = self.image.get_rect()
        self.sync_rect()
        
        # 创建遮罩
        self.mask = None
        self.update_mask()
        
        # 轮廓相关
        self.show_outline = False
        self.outline_color = (255, 0, 0)  # 默认红色轮廓
        self.outline_thickness = 1
        
        # 添加初始武器
        starting_weapon = self.hero_config.get("starting_weapon", "knife")
        self.add_weapon(starting_weapon)
        
    def _init_components(self):
        """初始化所有组件"""
        
        # 基础属性
        base_stats = self.hero_config["base_stats"]
        
        # 1. 动画组件
        self.animation = AnimationComponent(self)
        self.animation.load_animations(self.hero_config["animations"])
        
        # 2. 移动组件
        self.movement = MovementComponent(self, speed=base_stats["speed"])
        
        # 3. 生命值组件
        self.health_component = HealthComponent(
            self,
            max_health=base_stats["max_health"],
            defense=base_stats["defense"],
            health_regen=base_stats["health_regen"]
        )
        # 设置受伤回调
        self.health_component.on_damaged = self._on_damaged
        
        # 4. 武器管理器（武器类型统一由 weapon_utils 工厂注册，这里不再重复登记）
        self.weapon_manager = WeaponManager(self)
        
        # 5. 被动技能管理器
        self.passive_manager = PassiveManager(self)
        self.passive_manager.on_stats_changed = self._update_stats
        
        # 6. 进阶系统
        self.progression = ProgressionSystem(self, base_exp_multiplier=base_stats["exp_multiplier"])
        self.progression.set_luck(base_stats["luck"])
        
        # 其他属性（兼容旧接口）
        self.pickup_range = base_stats["pickup_range"]
        self.attack_power = base_stats["attack_power"]
        self.crit_chance = base_stats.get("crit_chance", 0.0)
        self.element_power = base_stats.get("element_power", 0.0)
        self.health_component.max_shield = base_stats.get("shield", 0.0)
        self.health_component.shield = self.health_component.max_shield
        
    def _on_damaged(self, amount):
        """受伤回调"""
        game = getattr(self, "game", None)
        if game is not None and hasattr(game, "run_stats"):
            game.run_stats["damage_taken"] = game.run_stats.get("damage_taken", 0) + amount
        self.animation.set_animation('hurt')
        resource_manager.play_sound("player_hurt")
        
    def _update_stats(self):
        """更新玩家属性"""
        # 获取基础属性
        base_stats = self.hero_config["base_stats"].copy()
        
        # 计算被动加成后的属性
        final_stats = self.passive_manager.calculate_stats(base_stats)
        
        # 应用属性到各组件
        self.movement.set_speed(final_stats["speed"])
        
        self.health_component.max_health = final_stats["max_health"]
        self.health_component.defense = final_stats["defense"]
        self.health_component.health_regen = final_stats["health_regen"]
        
        self.progression.set_exp_multiplier(final_stats["exp_multiplier"])
        self.progression.set_luck(final_stats["luck"])
        
        # 更新其他属性
        self.pickup_range = final_stats["pickup_range"]
        self.attack_power = final_stats["attack_power"]
        self.crit_chance = final_stats.get("crit_chance", 0.0)
        self.element_power = final_stats.get("element_power", 0.0)

        old_shield = self.health_component.max_shield
        self.health_component.max_shield = final_stats.get("shield", 0.0)
        if self.health_component.max_shield > old_shield:
            self.health_component.shield += self.health_component.max_shield - old_shield
        
        # 更新武器攻击力
        self.weapon_manager.apply_attack_power(self.attack_power)
        
    # 兼容旧接口的属性访问器
    @property
    def health(self):
        return self.health_component.health
        
    @health.setter
    def health(self, value):
        self.health_component.health = value
        
    @property
    def max_health(self):
        return self.health_component.max_health
        
    @property
    def defense(self):
        return self.health_component.defense
        
    @property
    def invincible(self):
        return self.health_component.invincible
        
    @property
    def weapons(self):
        return self.weapon_manager.weapons
        
    @property
    def weapon_levels(self):
        return self.weapon_manager.weapon_levels
        
    @property
    def passives(self):
        return self.passive_manager.passives
        
    @property
    def passive_levels(self):
        return self.passive_manager.passive_levels
        
    @property
    def level(self):
        return self.progression.level
        
    @property
    def experience(self):
        return self.progression.experience
        
    @property
    def exp_to_next_level(self):
        return self.progression.exp_to_next_level
        
    @property
    def coins(self):
        return self.progression.coins
        
    @coins.setter
    def coins(self, value):
        self.progression.coins = value
        
    @property
    def luck(self):
        return self.progression.luck
    
    # 公共方法 - 保持与旧接口兼容
    def handle_event(self, event):
        """处理输入事件"""
        self.movement.handle_event(event)
        
    def update(self, dt):
        """更新玩家状态"""
        # 更新各组件
        self.movement.update(dt)
        # rect 始终跟着世界坐标走（渲染不再依赖它）
        self.sync_rect()
        self.animation.update(dt)
        self.health_component.update(dt)
        
        # 更新动画状态
        self._update_animation_state()
        
        # 更新当前图像
        self.image = self.animation.get_current_frame(not self.movement.facing_right)
        
        # 更新遮罩
        self.update_mask()
        
    def sync_rect(self):
        """把碰撞盒同步到世界坐标。改 world_x/world_y 之后调一次。"""
        self.rect.center = (int(self.world_x), int(self.world_y))

    def update_mask(self):
        """更新精灵遮罩"""
        self.mask = pygame.mask.from_surface(self.image)
        
    def toggle_outline(self, show=None, color=None, thickness=None):
        """
        切换是否显示轮廓
        
        Args:
            show: 是否显示轮廓，None表示切换当前状态
            color: 轮廓颜色，None表示使用当前颜色
            thickness: 轮廓粗细，None表示使用当前粗细
        """
        if show is not None:
            self.show_outline = show
        else:
            self.show_outline = not self.show_outline
            
        if color is not None:
            self.outline_color = color
            
        if thickness is not None:
            self.outline_thickness = thickness
        
    def render(self, screen, screen_x, screen_y):
        """渲染玩家。screen_x / screen_y 是「画在哪」，由相机换算好传进来。"""
        rect = self.image.get_rect(center=(int(screen_x), int(screen_y)))
        shadow = get_shadow(26, 8)
        screen.blit(shadow, (rect.centerx - shadow.get_width() // 2,
                             rect.bottom - 10))
        if self.show_outline:
            # 创建带轮廓的图像
            outlined_image = create_outlined_sprite(
                self,
                outline_color=self.outline_color,
                outline_thickness=self.outline_thickness
            )
            if self.health_component.invincible and not self.animation.visible:
                outlined_image = outlined_image.copy()
                outlined_image.set_alpha(110)
            screen.blit(outlined_image, rect)
        else:
            image = self.image
            if self.health_component.invincible and not self.animation.visible:
                # 无敌闪烁：改成半透明，而不是整帧不画。
                # 原来闪烁时人物会完全消失，被合围圈顶住时会一直掉血，
                # 结果是 46% 的帧看不到自己。
                image = image.copy()
                image.set_alpha(110)
            screen.blit(image, rect)
            
    def _update_animation_state(self):
        """更新动画状态"""
        # 如果不在受伤状态
        if not self.health_component.is_hurt():
            # 根据移动状态切换动画
            if self.movement.is_moving():
                self.animation.set_animation('run')
            else:
                self.animation.set_animation('idle')
                
    def take_damage(self, amount):
        """受到伤害"""
        actual = amount * (1 - self.health_component.defense)
        took = self.health_component.take_damage(amount)
        if took:
            fx.player_hit(self, actual)
        return took
        
    def heal(self, amount):
        """治疗生命值"""
        healed = self.health_component.heal(amount)
        if healed:
            fx.player_healed(self, healed)
        return healed
        
    def apply_weapon_upgrade(self, weapon_type, level, effects):
        """应用武器升级"""
        return self.weapon_manager.apply_weapon_upgrade(weapon_type, level, effects)
            
    def apply_passive_upgrade(self, passive_type, level, effects):
        """应用被动升级"""
        return self.passive_manager.apply_passive_upgrade(passive_type, level, effects)
        
    def get_weapon_level(self, weapon_type):
        """获取指定武器的等级"""
        return self.weapon_manager.get_weapon_level(weapon_type)
        
    def get_passive_level(self, passive_type):
        """获取指定被动的等级"""
        return self.passive_manager.get_passive_level(passive_type)
        
    def add_weapon(self, weapon_type):
        """添加武器"""
        return self.weapon_manager.add_weapon(weapon_type)
        
    def update_weapons(self, dt, enemies=None):
        """更新所有武器状态"""
        self.weapon_manager.update(dt, enemies)
        
    def render_weapons(self, screen, camera_x, camera_y):
        """渲染所有武器"""
        self.weapon_manager.render(screen, camera_x, camera_y)
        
    def remove_weapon(self, weapon_type):
        """移除指定类型的武器"""
        self.weapon_manager.remove_weapon(weapon_type)
        
    def add_experience(self, amount):
        """添加经验值"""
        return self.progression.add_experience(amount)
            
    def level_up(self):
        """升级处理"""
        return self.progression.level_up()
        
    def add_coins(self, amount):
        """添加金币"""
        return self.progression.add_coins(amount) 