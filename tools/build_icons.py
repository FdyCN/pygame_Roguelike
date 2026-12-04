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


def icon_crit_up():
    """暴击：准星 + 火花。"""
    def ring(d, v):
        d.arc([5, 5, 27, 27], start=0, end=360, width=3, fill=v)
    def cross(d, v):
        d.rectangle([15, 1, 17, 9], fill=v)
        d.rectangle([15, 23, 17, 31], fill=v)
        d.rectangle([1, 15, 9, 17], fill=v)
        d.rectangle([23, 15, 31, 17], fill=v)
    def core(d, v):
        d.ellipse([12, 12, 20, 20], fill=v)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.alpha_composite(outlined(ring, RED))
    img.alpha_composite(_simple(cross, GOLD))
    img.alpha_composite(_simple(core, (0xff, 0xe7, 0x9a)))
    return img


def icon_element_up():
    """元素亲和：三色宝珠。"""
    def orb(d, v):
        d.ellipse([8, 8, 24, 24], fill=v)
    def flame(d, v):
        d.polygon([(16, 3), (21, 11), (16, 15), (11, 11)], fill=v)
    def shard(d, v):
        d.polygon([(16, 29), (20, 22), (16, 18), (12, 22)], fill=v)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.alpha_composite(outlined(orb, VIOLET))
    img.alpha_composite(_simple(lambda d, v: d.ellipse([11, 11, 21, 21], fill=v), (0xd9, 0xc4, 0xff)))
    img.alpha_composite(_simple(flame, ORANGE))
    img.alpha_composite(_simple(shard, ICE))
    return img


def icon_exp_up():
    """经验：向上箭头 + 星点。"""
    def arrow(d, v):
        d.polygon([(16, 3), (27, 16), (21, 16), (21, 28), (11, 28), (11, 16), (5, 16)], fill=v)
    def spark(d, v):
        d.rectangle([25, 4, 28, 7], fill=v)
        d.rectangle([3, 24, 6, 27], fill=v)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.alpha_composite(outlined(arrow, GREEN))
    img.alpha_composite(_simple(lambda d, v: d.rectangle([13, 14, 19, 26], fill=v), (0xc6, 0xf0, 0x8a)))
    img.alpha_composite(_simple(spark, YELLOW))
    return img


def icon_shield_up():
    """护盾：六边形力场。"""
    def hexa(d, v):
        d.polygon([(16, 2), (28, 9), (28, 23), (16, 30), (4, 23), (4, 9)], fill=v)
    def inner(d, v):
        d.polygon([(16, 7), (23, 11), (23, 21), (16, 25), (9, 21), (9, 11)], fill=v)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.alpha_composite(outlined(hexa, (0x4f, 0x8f, 0xc9)))
    img.alpha_composite(_simple(inner, (0x9f, 0xd2, 0xf2)))
    img.alpha_composite(_simple(lambda d, v: d.polygon(
        [(16, 10), (20, 12), (20, 19), (16, 22), (12, 19), (12, 12)], fill=v), (0xe4, 0xf5, 0xff)))
    return img


def icon_axe():
    """战斧：单刃斧头 + 木柄，轮廓要够清楚（32px 下也要认得出）。"""
    def blade(d, v):
        d.polygon([(14, 3), (27, 8), (27, 20), (14, 25)], fill=v)
    def handle(d, v):
        d.rectangle([11, 5, 15, 29], fill=v)

    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.alpha_composite(outlined(handle, WOOD))
    img.alpha_composite(_simple(lambda d, v: d.rectangle([12, 5, 13, 28], fill=v), WOOD_D))
    img.alpha_composite(outlined(blade, STEEL))
    # 只给刃口一条亮线，别把整片刷白
    img.alpha_composite(_simple(lambda d, v: (
        d.polygon([(25, 9), (27, 14), (27, 18), (25, 21)], fill=v),
    ), WHITE))
    img.alpha_composite(_simple(lambda d, v: d.rectangle([14, 14, 27, 16], fill=v), STEEL_D))
    return img


def icon_poison_dart():
    """毒镖：细长箭身 + 绿色毒尖。"""
    def body(d, v):
        d.polygon([(28, 4), (14, 16), (10, 14), (12, 10)], fill=v)
    def tip(d, v):
        d.polygon([(28, 4), (24, 6), (26, 9)], fill=v)
    def tail(d, v):
        d.polygon([(6, 18), (12, 12), (14, 20)], fill=v)
    def drop(d, v):
        d.ellipse([2, 22, 7, 27], fill=v)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.alpha_composite(outlined(body, STEEL))
    img.alpha_composite(_simple(tip, (0x8e, 0xd8, 0x5c)))
    img.alpha_composite(outlined(tail, MOSS))
    img.alpha_composite(_simple(drop, (0xb6, 0xf0, 0x76)))
    return img


def icon_frost_ring():
    """冰霜领域：一圈冰刺围绕中心。"""
    def ring(d, v):
        d.arc([3, 3, 29, 29], start=0, end=360, width=5, fill=v)
    def core(d, v):
        d.ellipse([11, 11, 21, 21], fill=v)
    def spikes(d, v):
        d.polygon([(16, 0), (19, 7), (13, 7)], fill=v)
        d.polygon([(16, 32), (19, 25), (13, 25)], fill=v)
        d.polygon([(0, 16), (7, 13), (7, 19)], fill=v)
        d.polygon([(32, 16), (25, 13), (25, 19)], fill=v)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.alpha_composite(outlined(ring, ICE_D))
    img.alpha_composite(_simple(spikes, ICE))
    img.alpha_composite(_simple(core, (0xd8, 0xf0, 0xff)))
    return img


def icon_thunder_orb():
    """雷球：紫球 + 电弧。"""
    def orb(d, v):
        d.ellipse([7, 7, 25, 25], fill=v)
    def bolt(d, v):
        d.polygon([(16, 2), (10, 13), (15, 13), (12, 22), (22, 10), (17, 10)], fill=v)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.alpha_composite(outlined(orb, VIOLET_D))
    img.alpha_composite(_simple(lambda d, v: d.ellipse([10, 10, 22, 22], fill=v), VIOLET))
    img.alpha_composite(_simple(bolt, (0xf6, 0xef, 0xff)))
    return img


def icon_ice_beam():
    """冰锥射线：一道横向冰束 + 尖端。"""
    def bar(d, v):
        d.rectangle([3, 13, 26, 18], fill=v)
    def tip(d, v):
        d.polygon([(26, 10), (31, 15), (26, 21)], fill=v)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.alpha_composite(outlined(bar, ICE_D))
    img.alpha_composite(_simple(lambda d, v: d.rectangle([5, 14, 25, 16], fill=v), ICE))
    img.alpha_composite(_simple(tip, (0xe4, 0xf6, 0xff)))
    img.alpha_composite(_simple(lambda d, v: (
        d.polygon([(8, 4), (11, 10), (5, 10)], fill=v),
        d.polygon([(17, 22), (20, 28), (14, 28)], fill=v),
    ), (0xcf, 0xea, 0xff)))
    return img


def icon_storm_cloud():
    """雷暴云：云里劈出一道雷。"""
    def cloud(d, v):
        d.ellipse([4, 10, 20, 24], fill=v)
        d.ellipse([12, 6, 28, 22], fill=v)
        d.ellipse([8, 14, 24, 27], fill=v)
    def bolt(d, v):
        d.polygon([(19, 16), (12, 26), (16, 26), (13, 32), (23, 22), (18, 22)], fill=v)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.alpha_composite(outlined(cloud, VIOLET_D))
    img.alpha_composite(_simple(lambda d, v: (
        d.ellipse([7, 13, 17, 22], fill=v),
        d.ellipse([15, 10, 25, 20], fill=v),
    ), VIOLET))
    img.alpha_composite(outlined(bolt, (0xff, 0xf2, 0xb0)))
    return img


def icon_flame_ring():
    """烈焰环：一圈火舌。"""
    def ring(d, v):
        d.arc([3, 3, 29, 29], start=0, end=360, width=5, fill=v)
    def core(d, v):
        d.ellipse([12, 12, 20, 20], fill=v)
    def flames(d, v):
        for cx, cy in ((16, 1), (16, 27), (1, 16), (27, 16)):
            d.polygon([(cx, cy - 4), (cx + 3, cy + 3), (cx - 3, cy + 3)], fill=v)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.alpha_composite(outlined(ring, (0xb8, 0x4a, 0x2a)))
    img.alpha_composite(_simple(flames, ORANGE))
    img.alpha_composite(_simple(core, (0xff, 0xe0, 0x9a)))
    return img


def icon_fire_beam():
    """炎柱：一道横向火柱。"""
    def bar(d, v):
        d.rectangle([2, 12, 24, 19], fill=v)
    def tip(d, v):
        d.polygon([(24, 8), (31, 15), (24, 23)], fill=v)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.alpha_composite(outlined(bar, (0xa8, 0x42, 0x24)))
    img.alpha_composite(_simple(lambda d, v: d.rectangle([4, 14, 23, 17], fill=v), ORANGE))
    img.alpha_composite(_simple(tip, YELLOW))
    img.alpha_composite(_simple(lambda d, v: (
        d.polygon([(7, 3), (10, 10), (4, 10)], fill=v),
        d.polygon([(16, 21), (19, 28), (13, 28)], fill=v),
    ), ORANGE))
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
    "crit_up": icon_crit_up,
    "element_up": icon_element_up,
    "exp_up": icon_exp_up,
    "shield_up": icon_shield_up,
    "axe": icon_axe,
    "poison_dart": icon_poison_dart,
    "frost_ring": icon_frost_ring,
    "thunder_orb": icon_thunder_orb,
    "ice_beam": icon_ice_beam,
    "storm_cloud": icon_storm_cloud,
    "flame_ring": icon_flame_ring,
    "fire_beam": icon_fire_beam,
    "poison_cloud": icon_poison_cloud,
    "orbit_blade": icon_orbit_blade,
    "thunder_beam": icon_thunder_beam,
}


# 用「图标文件名」，不是武器 type（frost_nova 的图标叫 nova.png）
EVOLVABLE = ["knife", "fireball", "nova", "poison_cloud", "orbit_blade",
             "thunder_beam", "axe", "poison_dart", "frost_ring", "thunder_orb",
             "ice_beam", "storm_cloud", "flame_ring", "fire_beam"]


def build_evolutions():
    """进化版图标 = 原图标 + 金色描边 + 角上的星，一眼能看出「这是进化过的」。"""
    for name in EVOLVABLE:
        src = Image.open(os.path.join(OUT, f"{name}.png")).convert("RGBA")
        img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        img.alpha_composite(src)
        d = ImageDraw.Draw(img)
        d.rectangle([0, 0, S - 1, S - 1], outline=GOLD + (255,), width=2)
        # 右上角小星
        d.rectangle([S - 6, 2, S - 3, 4], fill=(0xff, 0xf2, 0xb0, 255))
        d.rectangle([S - 5, 0, S - 4, 6], fill=(0xff, 0xf2, 0xb0, 255))
        img.save(os.path.join(OUT, f"{name}_evo.png"))
        print("  ", f"{name}_evo.png")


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
    elif kind == "poison":
        ramp = [(0xd6, 0xf5, 0x9a), (0x8e, 0xd8, 0x5c), (0x4c, 0x8a, 0x33), (0x24, 0x46, 0x1e)]
    elif kind == "thunder":
        ramp = [(0xf6, 0xef, 0xff), VIOLET, VIOLET_D, (0x2a, 0x1c, 0x44)]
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
    for kind, name in (("fire", "fire_burst.png"), ("ice", "ice_burst.png"),
                       ("poison", "poison_burst.png"), ("thunder", "thunder_burst.png")):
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


def proj_axe():
    """飞出去的斧头：斧刃 + 短柄。"""
    w, h = 20, 20
    img = _canvas(w, h)

    def head(d, v):
        d.polygon([(6, 2), (16, 5), (14, 11), (6, 9)], fill=v)
        d.polygon([(4, 4), (9, 9), (4, 13)], fill=v)

    def handle(d, v):
        d.rectangle([8, 10, 11, 18], fill=v)

    def shine(d, v):
        d.line([(7, 4), (14, 6)], fill=v)

    img.alpha_composite(_outline_shape(head, (w, h)))
    img.alpha_composite(_simple_shape(head, STEEL, (w, h)))
    img.alpha_composite(_simple_shape(shine, WHITE, (w, h)))
    img.alpha_composite(_outline_shape(handle, (w, h)))
    img.alpha_composite(_simple_shape(handle, WOOD, (w, h)))
    return img


def proj_orb():
    """雷球：紫核 + 电弧外环。"""
    w, h = 16, 16
    img = _canvas(w, h)

    def core(d, v):
        d.ellipse([4, 4, 12, 12], fill=v)

    def glow(d, v):
        d.arc([1, 1, 15, 15], start=0, end=360, width=2, fill=v)

    def spark(d, v):
        d.point((8, 0), fill=v)
        d.point((8, 15), fill=v)
        d.point((0, 8), fill=v)
        d.point((15, 8), fill=v)

    img.alpha_composite(_outline_shape(core, (w, h)))
    img.alpha_composite(_simple_shape(core, VIOLET, (w, h)))
    img.alpha_composite(_simple_shape(glow, (0xd9, 0xc4, 0xff), (w, h)))
    img.alpha_composite(_simple_shape(spark, (0xf6, 0xef, 0xff), (w, h)))
    return img


PROJECTILES = {
    "knife": proj_knife,
    "fireball": proj_fireball,
    "nova": proj_nova,
    "axe": proj_axe,
    "orb": proj_orb,
}


def build_projectiles():
    os.makedirs(PROJ_DIR, exist_ok=True)
    for name, fn in PROJECTILES.items():
        fn().save(os.path.join(PROJ_DIR, f"{name}.png"))
        print("  ", f"projectiles/{name}.png")


if __name__ == "__main__":
    main()
    build_evolutions()
    build_effects()
    build_projectiles()
