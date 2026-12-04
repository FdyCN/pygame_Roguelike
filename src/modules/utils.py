import os
import pygame

# 世界渲染分辨率（1280x720 的一半，最后 2x 放大）
VIEW_W, VIEW_H = 640, 360

ASSETS_DIR = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets")
)

# 全局色板：UI / 描边 / 特效都从这儿取色，避免又冒出第四种风格
PALETTE = {
    "ink":         (0x16, 0x18, 0x24),
    "panel":       (0x22, 0x26, 0x34),
    "panel_light": (0x2d, 0x33, 0x44),
    "line":        (0x4d, 0x58, 0x71),
    "line_bright": (0x7d, 0x8b, 0xa6),
    "text":        (0xc2, 0xcc, 0xdd),
    "text_dim":    (0x8a, 0x95, 0xac),
    "gold":        (0xe1, 0xca, 0x33),
    "hp":          (0xe4, 0x4a, 0x4a),
    "hp_dark":     (0x5e, 0x22, 0x2c),
    "exp":         (0x5c, 0xc8, 0xd8),
    "exp_dark":    (0x22, 0x46, 0x56),
    "mana":        (0xa4, 0x7c, 0xe8),
    "moss":        (0x65, 0x84, 0x4e),
    "fire":        (0xe6, 0x8d, 0x41),
    "ice":         (0x8d, 0xc8, 0xe8),
}


class FontManager:
    """统一字体入口。

    优先使用随包像素字体（Fusion Pixel，SIL OFL-1.1，含中文），
    保证任何系统上中文都不会变成方块；找不到时才回退系统字体。

    像素字体必须按 12px 整数倍渲染才是像素对齐的，
    所以传进来的任意字号会被吸附到最近的 12 的倍数。
    """

    PIXEL_BASE = 12
    _cache = {}
    _pixel_font_path = None
    _resolved = False

    @classmethod
    def _find_pixel_font(cls):
        if cls._resolved:
            return cls._pixel_font_path
        cls._resolved = True
        fonts_dir = os.path.join(ASSETS_DIR, "fonts")
        for name in (
            "fusion-pixel-12px-proportional-zh_hans.ttf",
            "fusion-pixel-12px-monospaced-zh_hans.ttf",
        ):
            p = os.path.join(fonts_dir, name)
            if os.path.exists(p):
                cls._pixel_font_path = p
                break
        return cls._pixel_font_path

    @classmethod
    def _snap(cls, size):
        base = cls.PIXEL_BASE
        return max(base, int(round(size / base)) * base)

    @classmethod
    def get_font(cls, size=36):
        path = cls._find_pixel_font()
        if path:
            size = cls._snap(size)
            key = ("pixel", size)
            if key not in cls._cache:
                cls._cache[key] = pygame.font.Font(path, size)
            return cls._cache[key]

        key = ("sys", size)
        if key in cls._cache:
            return cls._cache[key]
        candidates = [
            "/System/Library/Fonts/Hiragino Sans GB.ttc",
            "/System/Library/Fonts/STHeiti Medium.ttc",
            "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
            "C:/Windows/Fonts/msyh.ttc",
            "C:/Windows/Fonts/simhei.ttf",
            "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        ]
        for p in candidates:
            if os.path.exists(p):
                try:
                    font = pygame.font.Font(p, size)
                    cls._cache[key] = font
                    return font
                except Exception:
                    continue
        font = pygame.font.SysFont("arial", size)
        cls._cache[key] = font
        return font


def render_text(text, color, size=24, shadow=True, shadow_color=None):
    """统一文字渲染：自带 1px 阴影，复杂背景上也看得清。"""
    font = FontManager.get_font(size)
    surf = font.render(text, True, color)
    if not shadow:
        return surf
    sc = shadow_color or PALETTE["ink"]
    shadow_surf = font.render(text, True, sc)
    out = pygame.Surface((surf.get_width() + 2, surf.get_height() + 2), pygame.SRCALPHA)
    out.blit(shadow_surf, (2, 2))
    out.blit(surf, (0, 0))
    return out


def draw_panel(surface, rect, fill=None, border=None, border_width=2, radius=0):
    fill = fill or PALETTE["panel"]
    border = border or PALETTE["line"]
    pygame.draw.rect(surface, fill, rect, border_radius=radius)
    pygame.draw.rect(surface, border, rect, border_width, border_radius=radius)


def create_mask_from_surface(surface, threshold=127):
    return pygame.mask.from_surface(surface, threshold)


def apply_mask_collision(sprite1, sprite2, offset=None):
    """遮罩碰撞。

    offset 是 sprite2 相对 sprite1 的像素偏移。默认用 rect 差值——
    前提是两个精灵的 rect 都在同一个坐标系里（现在玩家和敌人都是世界坐标）。
    """
    if getattr(sprite1, "mask", None) is None:
        sprite1.mask = create_mask_from_surface(sprite1.image)
    if getattr(sprite2, "mask", None) is None:
        sprite2.mask = create_mask_from_surface(sprite2.image)

    if offset is None:
        offset = (sprite2.rect.x - sprite1.rect.x, sprite2.rect.y - sprite1.rect.y)

    return sprite1.mask.overlap(sprite2.mask, offset) is not None


def extract_sprite_outline(surface, outline_color=(255, 0, 0), outline_thickness=1):
    """取精灵的外轮廓：返回「描边 + 原图」。

    精英和 BOSS 复用普通怪模型，靠这层描边区分身份，
    所以它现在每帧都要用——走缓存，别每次重算 mask。
    """
    mask = pygame.mask.from_surface(surface)
    dilated = pygame.mask.Mask(mask.get_size())
    for dx in range(-outline_thickness, outline_thickness + 1):
        for dy in range(-outline_thickness, outline_thickness + 1):
            if dx == 0 and dy == 0:
                continue
            dilated.draw(mask, (dx, dy))   # draw 是累加的
    ring = dilated.copy()
    ring.erase(mask, (0, 0))

    tmp = ring.to_surface(setcolor=tuple(outline_color) + (255,), unsetcolor=(0, 0, 0, 0))
    out = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    out.blit(tmp, (0, 0))
    out.blit(surface, (0, 0))
    return out


_outline_cache = {}


def create_outlined_sprite(sprite, outline_color=(255, 0, 0), outline_thickness=1):
    """带缓存的描边版本。key 用图像对象的 id，并额外存一份引用防止 id 被复用。"""
    if not hasattr(sprite, "image") or sprite.image is None:
        return None
    image = sprite.image
    key = (id(image), tuple(outline_color), outline_thickness)
    hit = _outline_cache.get(key)
    if hit is not None and hit[0] is image:
        return hit[1]
    surf = extract_sprite_outline(
        image, outline_color=outline_color, outline_thickness=outline_thickness
    )
    if len(_outline_cache) > 512:
        _outline_cache.clear()
    _outline_cache[key] = (image, surf)
    return surf


_shadow_cache = {}


def get_shadow(width, height=None):
    """角色脚下一小片软阴影，预渲染后缓存。"""
    height = height or max(4, width // 3)
    key = (width, height)
    if key in _shadow_cache:
        return _shadow_cache[key]
    surf = pygame.Surface((width, height), pygame.SRCALPHA)
    steps = 3
    for i in range(steps, 0, -1):
        w = int(width * i / steps)
        h = int(height * i / steps)
        layer = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.ellipse(layer, (8, 10, 16, int(90 / i)), (0, 0, w, h))
        surf.blit(layer, ((width - w) // 2, (height - h) // 2))
    _shadow_cache[key] = surf
    return surf
