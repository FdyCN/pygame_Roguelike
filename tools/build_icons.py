"""
生成武器 / 被动图标（32x32）。

为什么自己画而不去下素材：
  原来用的 Raven 免费版图标授权只允许「免费项目」使用，商用要另外买。
  这 11 个图标是脚本画的，属于原创，没有授权问题，
  而且配色直接锁在游戏的全局色板里，跟角色/地图是一套的。

运行： python tools/build_icons.py
产物： assets/images/ui/icons/*.png
"""
import math
import os

from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "images", "ui", "icons")
S = 32

INK = (0x16, 0x18, 0x24)
STEEL = (0xb8, 0xc5, 0xd8)
STEEL_D = (0x7d, 0x8b, 0xa6)
WOOD = (0xbe, 0x8f, 0x61)
WOOD_D = (0x84, 0x51, 0x46)
GOLD = (0xe1, 0xca, 0x33)
GOLD_D = (0xac, 0x8a, 0x1d)
RED = (0xe4, 0x4a, 0x4a)
RED_D = (0xa1, 0x47, 0x44)
ORANGE = (0xe6, 0x8d, 0x41)
YELLOW = (0xf5, 0xd7, 0x6a)
ICE = (0x8d, 0xc8, 0xe8)
ICE_D = (0x3c, 0x6f, 0x9c)
MOSS = (0x84, 0xa5, 0x63)
MOSS_D = (0x3b, 0x51, 0x35)
GREEN = (0x72, 0xa1, 0x1d)
GREEN_D = (0x3d, 0x60, 0x12)
VIOLET = (0xa4, 0x7c, 0xe8)
VIOLET_D = (0x5b, 0x3f, 0x8c)
WHITE = (0xf2, 0xf6, 0xff)


def outlined(draw_fn, fill, outline=INK, blur=1):
    mask = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(mask)
    draw_fn(d, 255)
    big = mask.filter(ImageFilter.MaxFilter(blur * 2 + 1))
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.paste(tuple(outline) + (255,), (0, 0), big)
    img.paste(tuple(fill) + (255,), (0, 0), mask)
    return img


def layered(layers):
    """layers: [(draw_fn, color, outline?)] 从下往上叠。"""
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    for i, (fn, color) in enumerate(layers):
        part = outlined(fn, color) if i == 0 else _simple(fn, color)
        img.alpha_composite(part)
    return img


def _simple(draw_fn, fill):
    mask = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(mask)
    draw_fn(d, 255)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.paste(tuple(fill) + (255,), (0, 0), mask)
    return img


# ---------------- 武器 ----------------

def icon_knife():
    def blade(d, v):
        d.polygon([(15, 3), (21, 8), (17, 21), (13, 18)], fill=v)
    def handle(d, v):
        d.rectangle([13, 18, 19, 22], fill=v)
        d.rectangle([15, 22, 17, 28], fill=v)
    def guard(d, v):
        d.rectangle([11, 17, 21, 19], fill=v)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.alpha_composite(outlined(blade, STEEL))
    img.alpha_composite(_simple(lambda d, v: d.polygon([(15, 4), (17, 6), (15, 20), (14, 18)], fill=v), WHITE))
    img.alpha_composite(outlined(guard, GOLD_D))
    img.alpha_composite(outlined(handle, WOOD))
    return img


def icon_fireball():
    def ball(d, v):
        d.ellipse([7, 11, 25, 29], fill=v)
    def tail(d, v):
        d.polygon([(16, 1), (21, 9), (16, 13), (11, 9)], fill=v)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.alpha_composite(outlined(tail, ORANGE))
    img.alpha_composite(outlined(ball, ORANGE))
    img.alpha_composite(_simple(lambda d, v: d.ellipse([11, 15, 21, 25], fill=v), YELLOW))
    img.alpha_composite(_simple(lambda d, v: d.ellipse([13, 17, 17, 21], fill=v), WHITE))
    return img


def icon_nova():
    def star(d, v):
        pts = []
        for i in range(8):
            ang = math.pi / 4 * i - math.pi / 2
            r = 14 if i % 2 == 0 else 6
            pts.append((16 + r * math.cos(ang), 16 + r * math.sin(ang)))
        d.polygon(pts, fill=v)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.alpha_composite(outlined(star, ICE))
    img.alpha_composite(_simple(lambda d, v: d.polygon(
        [(16, 7), (19, 16), (16, 25), (13, 16)], fill=v), WHITE))
    return img


# ---------------- 被动 ----------------

def icon_heart():
    def heart(d, v):
        d.ellipse([5, 7, 16, 18], fill=v)
        d.ellipse([16, 7, 27, 18], fill=v)
        d.polygon([(5, 14), (27, 14), (16, 28)], fill=v)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.alpha_composite(outlined(heart, RED))
    img.alpha_composite(_simple(lambda d, v: d.ellipse([9, 10, 13, 14], fill=v), (255, 160, 160)))
    return img


def icon_boot():
    """速度：双箭头 chevron，比靴子更一眼看懂。"""
    def chevron(off):
        def fn(d, v):
            d.polygon([(6 + off, 8), (16 + off, 16), (6 + off, 24),
                       (2 + off, 20), (8 + off, 16), (2 + off, 12)], fill=v)
        return fn
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.alpha_composite(outlined(chevron(0), MOSS_D))
    img.alpha_composite(_simple(chevron(2), MOSS))
    img.alpha_composite(_simple(chevron(12), GREEN))
    return img


def icon_cross():
    def cross(d, v):
        d.rectangle([13, 5, 19, 27], fill=v)
        d.rectangle([5, 13, 27, 19], fill=v)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.alpha_composite(outlined(cross, (0x7d, 0xc2, 0x6a)))
    img.alpha_composite(_simple(lambda d, v: (
        d.rectangle([13, 7, 16, 13], fill=v),
        d.rectangle([7, 13, 13, 16], fill=v),
    ), (0xd6, 0xf7, 0xb8)))
    return img


def icon_star():
    def star(d, v):
        pts = []
        for i in range(10):
            ang = math.pi / 5 * i - math.pi / 2
            r = 14 if i % 2 == 0 else 6
            pts.append((16 + r * math.cos(ang), 16 + r * math.sin(ang)))
        d.polygon(pts, fill=v)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.alpha_composite(outlined(star, GOLD))
    img.alpha_composite(_simple(lambda d, v: d.polygon([(16, 6), (19, 15), (16, 13)], fill=v), YELLOW))
    return img


def icon_sword_up():
    def blade(d, v):
        d.polygon([(16, 2), (21, 12), (16, 20), (11, 12)], fill=v)
    def hilt(d, v):
        d.rectangle([10, 19, 22, 22], fill=v)
        d.rectangle([14, 22, 18, 29], fill=v)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.alpha_composite(outlined(blade, RED_D))
    img.alpha_composite(_simple(lambda d, v: d.polygon([(16, 4), (18, 10), (16, 18), (15, 11)], fill=v), RED))
    img.alpha_composite(outlined(hilt, GOLD_D))
    return img


def icon_shield():
    def shield(d, v):
        d.polygon([(16, 3), (27, 8), (27, 17), (16, 29), (5, 17), (5, 8)], fill=v)
    def inner(d, v):
        d.polygon([(16, 7), (23, 10), (23, 16), (16, 24), (9, 16), (9, 10)], fill=v)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.alpha_composite(outlined(shield, STEEL_D))
    img.alpha_composite(_simple(inner, (0x62, 0x6f, 0x8a)))
    img.alpha_composite(_simple(lambda d, v: d.rectangle([13, 10, 16, 20], fill=v), STEEL))
    img.alpha_composite(_simple(lambda d, v: d.rectangle([11, 13, 20, 16], fill=v), STEEL))
    return img


def icon_magnet():
    def magnet(d, v):
        d.arc([3, 3, 29, 29], start=200, end=340, width=6, fill=v)
        d.rectangle([3, 16, 9, 29], fill=v)
        d.rectangle([23, 16, 29, 29], fill=v)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.alpha_composite(outlined(magnet, VIOLET))
    img.alpha_composite(_simple(lambda d, v: (
        d.rectangle([3, 25, 9, 29], fill=v),
        d.rectangle([23, 25, 29, 29], fill=v),
    ), STEEL))
    return img


def icon_poison_cloud():
    def cloud(d, v):
        d.ellipse([3, 12, 17, 26], fill=v)
        d.ellipse([12, 8, 27, 24], fill=v)
        d.ellipse([7, 16, 24, 29], fill=v)
    def bubble(d, v):
        d.ellipse([8, 6, 12, 10], fill=v)
        d.ellipse([19, 3, 22, 6], fill=v)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.alpha_composite(outlined(cloud, (0x6e, 0x9a, 0x45)))
    img.alpha_composite(_simple(bubble, (0xa9, 0xd6, 0x77)))
    img.alpha_composite(_simple(lambda d, v: (
        d.ellipse([7, 17, 12, 22], fill=v),
        d.ellipse([15, 20, 19, 24], fill=v),
    ), (0xb8, 0xe0, 0x8a)))
    return img


def icon_orbit_blade():
    def ring(d, v):
        d.arc([3, 3, 29, 29], start=300, end=230, width=3, fill=v)
    def blade(d, v):
        d.polygon([(16, 6), (20, 13), (16, 20), (12, 13)], fill=v)
    def hilt(d, v):
        d.rectangle([13, 19, 19, 22], fill=v)
        d.rectangle([15, 22, 17, 27], fill=v)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.alpha_composite(outlined(blade, STEEL))
    img.alpha_composite(_simple(lambda d, v: d.polygon([(16, 7), (18, 12), (16, 18), (15, 12)], fill=v), WHITE))
    img.alpha_composite(outlined(hilt, GOLD_D))
    img.alpha_composite(_simple(ring, (0x8d, 0xc8, 0xe8)))
    return img


def icon_thunder_beam():
    def bolt(d, v):
        d.polygon([(18, 2), (8, 17), (14, 17), (11, 29), (24, 12), (17, 12)], fill=v)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.alpha_composite(outlined(bolt, VIOLET))
    img.alpha_composite(_simple(lambda d, v: d.polygon(
        [(17, 5), (12, 14), (16, 14), (14, 22), (21, 11), (16, 11)], fill=v), (0xec, 0xdc, 0xff)))
    return img


def icon_coin():
    def coin(d, v):
        d.ellipse([4, 4, 28, 28], fill=v)
    def ring(d, v):
        d.ellipse([9, 9, 23, 23], outline=v, width=2)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.alpha_composite(outlined(coin, GOLD))
    img.alpha_composite(_simple(ring, GOLD_D))
    img.alpha_composite(_simple(lambda d, v: (
        d.rectangle([8, 8, 12, 12], fill=v),
        d.rectangle([8, 13, 10, 16], fill=v),
    ), YELLOW))
    return img


ICONS = {
    "knife": icon_knife,
    "fireball": icon_fireball,
    "nova": icon_nova,
    "max_health_up": icon_heart,
    "speed_up": icon_boot,
    "heal_up": icon_cross,
    "lucky_up": icon_star,
    "damage_up": icon_sword_up,
    "defense_up": icon_shield,
    "absorb_up": icon_magnet,
    "coin": icon_coin,
    "poison_cloud": icon_poison_cloud,
    "orbit_blade": icon_orbit_blade,
    "thunder_beam": icon_thunder_beam,
}


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, fn in ICONS.items():
        img = fn()
        img.save(os.path.join(OUT, f"{name}.png"))
        print("  ", name)

    # 拼接一张总览图方便人眼检查
    cols, rows = 6, 2
    cell = S * 3
    sheet = Image.new("RGBA", (cols * cell, rows * cell + 20), (22, 26, 34, 255))
    for i, name in enumerate(ICONS):
        im = Image.open(os.path.join(OUT, f"{name}.png")).resize((cell - 8, cell - 8), Image.NEAREST)
        sheet.alpha_composite(im, ((i % cols) * cell + 4, (i // cols) * cell + 4))
    sheet.convert("RGB").save("/tmp/icons_preview.png")
    print("预览: /tmp/icons_preview.png")





# ---------------- 技能特效 ----------------
# 原来用的是 BDragon 的免费爆炸（授权仅限非商用）。这里是脚本生成的，
# 颜色锁在游戏色板里，颗粒度和角色一致。

EFFECT_DIR = os.path.join(ROOT, "assets", "images", "effects")
EF = 64
EF_FRAMES = 8


def _burst(kind):
    if kind == "fire":
        ramp = [YELLOW, ORANGE, (0xc0, 0x50, 0x2a), (0x5e, 0x22, 0x2c)]
    else:
        ramp = [(0xd8, 0xf0, 0xff), ICE, ICE_D, (0x24, 0x3c, 0x62)]

    sheet = Image.new("RGBA", (EF * EF_FRAMES, EF), (0, 0, 0, 0))
    for i in range(EF_FRAMES):
        t = i / (EF_FRAMES - 1)
        frame = Image.new("RGBA", (EF, EF), (0, 0, 0, 0))
        d = ImageDraw.Draw(frame)
        c = EF // 2
        alpha = int(190 * (1 - t) ** 0.8)

        # 冲击环（细，不要实心）
        r = 6 + 26 * t
        width = max(1, int(round(4 - 3 * t)))
        color = ramp[min(len(ramp) - 1, int(t * len(ramp)))]
        d.ellipse([c - r, c - r, c + r, c + r], outline=color + (alpha,), width=width)

        # 火花
        n = 10
        for k in range(n):
            ang = math.tau * k / n + (0.3 if kind == "ice" else 0.0)
            dist = 4 + 27 * (1 - (1 - t) ** 2)
            sx = c + dist * math.cos(ang)
            sy = c + dist * math.sin(ang)
            sz = max(1, int(round(3 - 2.2 * t)))
            sc = ramp[min(len(ramp) - 1, int(t * (len(ramp) - 1)))]
            d.ellipse([sx - sz, sy - sz, sx + sz, sy + sz], fill=sc + (alpha,))

        # 前两帧给个小亮核，别做成大白圆
        if t < 0.28:
            fr = 6 * (1 - t / 0.28) + 2
            d.ellipse([c - fr, c - fr, c + fr, c + fr],
                      fill=ramp[0] + (int(170 * (1 - t / 0.28)),))

        sheet.alpha_composite(frame, (i * EF, 0))
    return sheet


def build_effects():
    os.makedirs(EFFECT_DIR, exist_ok=True)
    for kind, name in (("fire", "fire_burst.png"), ("ice", "ice_burst.png")):
        sheet = _burst(kind)
        sheet.save(os.path.join(EFFECT_DIR, name))
        print("  ", name)





# ---------------- 投射物 ----------------
# 之前武器直接用 UI 图标当弹体（32x32、内容偏大偏居中），转起来又糊又丑。
# 这里单独画「朝右」的小弹体，武器代码按飞行角度旋转即可。

PROJ_DIR = os.path.join(ROOT, "assets", "images", "projectiles")


def _canvas(w, h):
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def proj_knife():
    w, h = 22, 8
    img = _canvas(w, h)

    def blade(d, v):
        d.polygon([(7, 2), (16, 2), (21, 4), (16, 6), (7, 6)], fill=v)

    def edge(d, v):
        d.line([(8, 3), (17, 3)], fill=v)
        d.point((20, 4), fill=v)

    def guard(d, v):
        d.rectangle([5, 1, 6, 7], fill=v)

    def handle(d, v):
        d.rectangle([0, 3, 5, 5], fill=v)

    # 逐层贴，先给刀身做描边
    base = _canvas(w, h)
    base.alpha_composite(_outline_shape(blade, (w, h)))
    base.alpha_composite(_simple_shape(blade, STEEL, (w, h)))
    base.alpha_composite(_simple_shape(edge, WHITE, (w, h)))
    img.alpha_composite(base)

    for fn, color in ((guard, GOLD_D), (handle, WOOD)):
        mask = Image.new("L", (w, h), 0)
        fn(ImageDraw.Draw(mask), 255)
        big = mask.filter(ImageFilter.MaxFilter(3))
        layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        layer.paste(tuple(INK) + (255,), (0, 0), big)
        img.alpha_composite(layer)
        img.alpha_composite(_simple_shape(fn, color, (w, h)))
    return img


def proj_fireball():
    w, h = 16, 16
    img = _canvas(w, h)
    c = 9

    def tail(d, v):
        d.polygon([(0, 8), (7, 4), (7, 12)], fill=v)

    def orb(d, v):
        d.ellipse([c - 5, c - 5, c + 5, c + 5], fill=v)

    def core(d, v):
        d.ellipse([c - 3, c - 3, c + 3, c + 3], fill=v)

    def spark(d, v):
        d.ellipse([c - 1, c - 1, c + 1, c + 1], fill=v)

    img.alpha_composite(_outline_shape(tail, (w, h)))
    img.alpha_composite(_simple_shape(tail, (0xc0, 0x50, 0x2a), (w, h)))
    img.alpha_composite(_outline_shape(orb, (w, h)))
    img.alpha_composite(_simple_shape(orb, ORANGE, (w, h)))
    img.alpha_composite(_simple_shape(core, YELLOW, (w, h)))
    img.alpha_composite(_simple_shape(spark, WHITE, (w, h)))
    return img


def proj_nova():
    w, h = 16, 12
    img = _canvas(w, h)

    def shard(d, v):
        d.polygon([(2, 6), (11, 1), (15, 6), (11, 11)], fill=v)

    def face(d, v):
        d.polygon([(8, 6), (12, 3), (12, 9)], fill=v)

    def trail(d, v):
        d.point((0, 6), fill=v)
        d.point((1, 4), fill=v)
        d.point((1, 8), fill=v)

    img.alpha_composite(_outline_shape(shard, (w, h)))
    img.alpha_composite(_simple_shape(shard, ICE, (w, h)))
    img.alpha_composite(_simple_shape(face, WHITE, (w, h)))
    img.alpha_composite(_simple_shape(trail, (0xd8, 0xf0, 0xff), (w, h)))
    return img


def _outline_shape(draw_fn, size, thickness=1):
    mask = Image.new("L", size, 0)
    draw_fn(ImageDraw.Draw(mask), 255)
    big = mask.filter(ImageFilter.MaxFilter(thickness * 2 + 1))
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    img.paste(tuple(INK) + (255,), (0, 0), big)
    return img


def _simple_shape(draw_fn, color, size):
    mask = Image.new("L", size, 0)
    draw_fn(ImageDraw.Draw(mask), 255)
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    img.paste(tuple(color) + (255,), (0, 0), mask)
    return img


PROJECTILES = {
    "knife": proj_knife,
    "fireball": proj_fireball,
    "nova": proj_nova,
}


def build_projectiles():
    os.makedirs(PROJ_DIR, exist_ok=True)
    for name, fn in PROJECTILES.items():
        fn().save(os.path.join(PROJ_DIR, f"{name}.png"))
        print("  ", f"projectiles/{name}.png")


if __name__ == "__main__":
    main()
    build_effects()
    build_projectiles()
