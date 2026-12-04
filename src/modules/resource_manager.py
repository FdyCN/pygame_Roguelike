import os
import pygame


class SpriteSheet:
    """精灵表：负责从一张长图里切帧。"""

    def __init__(self, image, path=""):
        self.sheet = image
        self.path = path

    def get_sprite(self, x, y, width, height):
        sprite = pygame.Surface((width, height), pygame.SRCALPHA)
        sprite.blit(self.sheet, (0, 0), (x, y, width, height))
        return sprite


class Animation:
    """一组帧的播放状态。每个实体持有自己的实例，互不干扰。"""

    __slots__ = ("frames", "frame_duration", "loop", "current_frame", "timer", "finished")

    def __init__(self, frames, frame_duration=0.1, loop=True):
        self.frames = frames
        self.frame_duration = max(0.001, frame_duration)
        self.loop = loop
        self.current_frame = 0
        self.timer = 0.0
        self.finished = False

    def update(self, dt):
        if self.finished or len(self.frames) <= 1:
            return
        self.timer += dt
        while self.timer >= self.frame_duration:
            self.timer -= self.frame_duration
            self.current_frame += 1
            if self.current_frame >= len(self.frames):
                if self.loop:
                    self.current_frame = 0
                else:
                    self.current_frame = len(self.frames) - 1
                    self.finished = True
                    break

    def get_current_frame(self):
        return self.frames[self.current_frame]

    def reset(self):
        self.current_frame = 0
        self.timer = 0.0
        self.finished = False


class ResourceManager:
    """资源管理器（全局单例）。

    缓存规则：
      - 图片/精灵表 按「绝对路径」缓存（旧版本按 name 缓存，导致不同角色串图）
      - 动画帧列表按「路径 + 帧尺寸 + 数量 + 起始行列」缓存，动画状态不共享
      - 缺失资源不抛异常，记进 self.missing，启动时可统一打印
    """

    def __init__(self):
        self.images = {}
        self.sheets = {}
        self.sounds = {}
        self.music = {}
        self.fonts = {}
        self._frames_cache = {}
        self.missing = set()
        self.audio_enabled = False
        self.music_volume = 0.5
        self.sfx_volume = 0.7

        current_file = os.path.abspath(__file__)
        # src/modules/resource_manager.py -> 项目根
        root = os.path.dirname(os.path.dirname(os.path.dirname(current_file)))
        self.resource_dir = os.path.normpath(os.path.join(root, "assets"))

    # ---------------- 路径 ----------------

    def _resolve(self, file_path):
        p = os.path.normpath(os.path.join(self.resource_dir, file_path))
        return p

    # ---------------- 图片 ----------------

    def load_image(self, name, file_path=None):
        """兼容旧签名：load_image('coin', 'images/items/coin.png')。"""
        rel = file_path if file_path is not None else name
        full = self._resolve(rel)
        if full in self.images:
            return self.images[full]
        try:
            image = pygame.image.load(full).convert_alpha()
        except Exception as e:
            self.missing.add(rel)
            print(f"[资源缺失] {rel}: {e}")
            image = self._placeholder()
        self.images[full] = image
        return image

    def _placeholder(self):
        surf = pygame.Surface((32, 32), pygame.SRCALPHA)
        surf.fill((0, 0, 0, 0))
        pygame.draw.rect(surf, (255, 0, 255), (0, 0, 32, 32), 1)
        pygame.draw.line(surf, (255, 0, 255), (0, 0), (31, 31))
        pygame.draw.line(surf, (255, 0, 255), (31, 0), (0, 31))
        return surf

    def has_image(self, rel):
        return self._resolve(rel) in self.images

    # ---------------- 音频 ----------------

    def init_audio(self):
        if self.audio_enabled:
            return
        try:
            pygame.mixer.init()
            self.audio_enabled = True
        except pygame.error as e:
            print(f"[音频] 初始化失败，静音运行: {e}")
            self.audio_enabled = False
            return
        for key, rel, vol in [
            ("hit", "sounds/hit.wav", 0.55),
            ("enemy_hit", "sounds/enemy_hit.wav", 0.45),
            ("enemy_death", "sounds/enemy_death.wav", 0.6),
            ("player_hurt", "sounds/player_hurt.wav", 0.8),
            ("player_death", "sounds/player_death.wav", 0.9),
            ("level_up", "sounds/level_up.wav", 0.8),
            ("collect_exp", "sounds/collect_exp.wav", 0.35),
            ("collect_coin", "sounds/collect_coin.wav", 0.5),
            ("heal", "sounds/heal.wav", 0.6),
            ("upgrade", "sounds/upgrade.wav", 0.7),
            ("menu_move", "sounds/menu_move.wav", 0.4),
            ("menu_select", "sounds/menu_select.wav", 0.6),
            ("knife_throw", "sounds/knife_throw.wav", 0.35),
            ("fireball_cast", "sounds/fireball_cast.wav", 0.5),
            ("fireball_explode", "sounds/fireball_explode.wav", 0.6),
            ("frost_nova_cast", "sounds/frost_nova_cast.wav", 0.5),
            ("frost_nova_explode", "sounds/frost_nova_explode.wav", 0.6),
            ("evolve", "sounds/evolve.wav", 0.6),
            ("chest_open", "sounds/chest_open.wav", 0.6),
            ("achievement", "sounds/achievement.wav", 0.6),
            ("box_break", "sounds/box_break.wav", 0.5),
            ("reaction", "sounds/reaction.wav", 0.45),
            ("boss_enrage", "sounds/boss_enrage.wav", 0.65),
            ("boss_slam", "sounds/boss_slam.wav", 0.6),
        ]:
            snd = self.load_sound(key, rel)
            if snd:
                snd.set_volume(vol)
        # 之前挂的是 music/background.ogg —— 这个文件根本不存在，所以一直是静音。
        self.load_music("field", "sounds/bgm_field.ogg")
        self.load_music("battle", "sounds/bgm_battle.ogg")
        pygame.mixer.music.set_volume(self.music_volume)

    def load_sound(self, name, file_path):
        if not self.audio_enabled:
            return None
        if name in self.sounds:
            return self.sounds[name]
        full = self._resolve(file_path)
        try:
            sound = pygame.mixer.Sound(full)
        except Exception:
            # 缺音效是常态，不刷屏
            self.sounds[name] = None
            return None
        self.sounds[name] = sound
        return sound

    def load_music(self, name, file_path):
        if not self.audio_enabled:
            return None
        full = self._resolve(file_path)
        if not os.path.exists(full):
            return None
        self.music[name] = full
        return full

    def get_sound(self, name):
        return self.sounds.get(name)

    def get_music(self, name):
        return self.music.get(name)

    def play_sound(self, name):
        if not self.audio_enabled:
            return
        snd = self.sounds.get(name)
        if snd:
            snd.play()

    def play_music(self, name, loops=-1):
        if not self.audio_enabled:
            return
        path = self.music.get(name)
        if path:
            try:
                pygame.mixer.music.load(path)
                pygame.mixer.music.play(loops)
            except pygame.error:
                pass

    def stop_music(self):
        if self.audio_enabled:
            pygame.mixer.music.stop()

    def pause_music(self):
        if self.audio_enabled:
            pygame.mixer.music.pause()

    def unpause_music(self):
        if self.audio_enabled:
            pygame.mixer.music.unpause()

    def set_music_volume(self, volume):
        self.music_volume = volume
        if self.audio_enabled:
            pygame.mixer.music.set_volume(volume)

    def set_all_sound_volume(self, volume):
        """统一设置所有音效音量（设置菜单用）。"""
        self.sfx_volume = volume
        for snd in self.sounds.values():
            try:
                snd.set_volume(volume)
            except Exception:
                pass

    def set_sound_volume(self, name, volume):
        snd = self.sounds.get(name)
        if snd:
            snd.set_volume(volume)

    # ---------------- 精灵表 / 动画 ----------------

    def load_spritesheet(self, name, file_path=None):
        rel = file_path if file_path is not None else name
        full = self._resolve(rel)
        if full in self.sheets:
            return self.sheets[full]
        sheet = SpriteSheet(self.load_image(rel), full)
        self.sheets[full] = sheet
        return sheet

    def slice_frames(self, rel, frame_width, frame_height, frame_count,
                     row=0, col=0, spacing=0):
        """切帧（带缓存）。返回的是共享的 Surface 列表，只读使用。"""
        key = (rel, frame_width, frame_height, frame_count, row, col, spacing)
        if key in self._frames_cache:
            return self._frames_cache[key]
        sheet = self.load_spritesheet(rel)
        frames = []
        for i in range(frame_count):
            x = (col + i) * (frame_width + spacing)
            y = row * (frame_height + spacing)
            frames.append(sheet.get_sprite(x, y, frame_width, frame_height))
        self._frames_cache[key] = frames
        return frames

    def create_animation(self, name, spritesheet=None, frame_width=32, frame_height=32,
                         frame_count=1, row=0, col=0, frame_duration=0.1, loop=True,
                         file_path=None, spacing=0):
        """两种用法都支持：

        - 新：create_animation('x', file_path='a/b.png', frame_width=32, ...)
        - 旧：create_animation('x', sheet, 32, 32, 3, ...)
        """
        rel = file_path
        if rel is None and spritesheet is not None:
            rel = getattr(spritesheet, "path", None)
        if rel is None:
            raise ValueError(f"create_animation({name}) 缺少 file_path")

        # path 是绝对路径时转成相对 resource_dir
        if os.path.isabs(rel):
            rel = os.path.relpath(rel, self.resource_dir)

        frames = self.slice_frames(rel, frame_width, frame_height, frame_count,
                                   row=row, col=col, spacing=spacing)
        return Animation(frames, frame_duration, loop)

    def load_animation_set(self, spec, default_fps=20.0):
        """按配置批量建动画。

        spec: {'idle': {'file': 'x.png', 'frame': [44, 30], 'count': 10, 'fps': 20}}
        count 省略时按图片宽度自动推算（推荐，避免帧数写错）。
        """
        result = {}
        for anim_name, info in spec.items():
            fw, fh = info.get("frame", (32, 32))
            fps = info.get("fps", default_fps)
            count = info.get("count")
            if count is None:
                img = self.load_image(info["file"])
                count = max(1, img.get_width() // fw)
            result[anim_name] = self.create_animation(
                f"{anim_name}",
                file_path=info["file"],
                frame_width=fw,
                frame_height=fh,
                frame_count=count,
                row=info.get("row", 0),
                col=info.get("col", 0),
                frame_duration=1.0 / fps,
                loop=info.get("loop", True),
            )
        return result

    def get_animation(self, name):
        return None

    def clear(self):
        self.images.clear()
        self.sheets.clear()
        self.sounds.clear()
        self.music.clear()
        self.fonts.clear()
        self._frames_cache.clear()
        self.missing.clear()

    def report_missing(self):
        if not self.missing:
            return
        print("\n[资源自检] 以下文件缺失，相关动画会显示成占位方块：")
        for rel in sorted(self.missing):
            print("  -", rel)
        print()


resource_manager = ResourceManager()
