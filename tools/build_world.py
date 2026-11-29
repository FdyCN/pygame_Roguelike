"""
世界素材构建器（$0 路线）

做三件事：
1. 把 CraftPix 的 FieldsTileset（暖橙）重映射到角色同源色板（冷灰蓝 + 苔绿）。
2. 生成 32x32 的竞技场图集：4 个地面变体 + 10 个苔草变体 + 虚空/边框。
3. 生成 3 张地图（同一地形、不同色调）+ 地图缩略图。

运行：
    python tools/build_world.py
产物：
    assets/maps/tiles_<mood>.png      图集
    assets/maps/arena_<mood>.tmx      地图
    assets/maps/preview_<mood>.png    选图界面用缩略图
"""
import colorsys
import os
import random

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_TILES = os.path.join(ROOT, "assets", "maps", "FieldsTileset.png")
OUT_DIR = os.path.join(ROOT, "assets", "maps")

TILE = 32
MAP_W = MAP_H = 100  # 100x100 格 -> 世界 3200x3200
BORDER = 2           # 外圈 2 格虚空（=64px，和 gameplay 边界一致）

# 三套色调：key -> (石ramp, 苔ramp, 虚空色, 虚空边缘色)
# 所有色板都从同一个「冷暖中性」家族里取，保证三张图互相看起来是一个游戏
MOODS = {
    "moss": {
        "name": "苔庭",
        "warm": [(0x16, 0x18, 0x24), (0x22, 0x26, 0x34), (0x30, 0x37, 0x48),
                 (0x3d, 0x46, 0x5c), (0x4d, 0x58, 0x71), (0x62, 0x6f, 0x8a),
                 (0x7d, 0x8b, 0xa6), (0x9d, 0xaa, 0xc2), (0xc2, 0xcc, 0xdd)],
        "green": [(0x2b, 0x3b, 0x2c), (0x3b, 0x51, 0x35), (0x4e, 0x69, 0x40),
                  (0x65, 0x84, 0x4e), (0x84, 0xa5, 0x63)],
        "void": (0x12, 0x14, 0x1c),
        "void_edge": (0x2a, 0x30, 0x3e),
        "hue_stone": 0.585, "sat_stone": 0.36, "val_stone": 0.76,
        "hue_green": 0.30, "sat_green": 0.55, "val_green": 0.78,
    },
    "frost": {
        "name": "霜原",
        "warm": [(0x14, 0x18, 0x22), (0x1e, 0x24, 0x30), (0x2b, 0x33, 0x42),
                 (0x39, 0x44, 0x57), (0x4a, 0x57, 0x6e), (0x5e, 0x6d, 0x86),
                 (0x76, 0x86, 0xa0), (0x93, 0xa2, 0xba), (0xb8, 0xc5, 0xd8)],
        "green": [(0x24, 0x36, 0x38), (0x31, 0x4a, 0x4c), (0x40, 0x60, 0x5f),
                  (0x52, 0x79, 0x74), (0x6d, 0x98, 0x90)],
        "void": (0x0d, 0x11, 0x18),
        "void_edge": (0x22, 0x2b, 0x38),
        "hue_stone": 0.60, "sat_stone": 0.24, "val_stone": 0.90,
        "hue_green": 0.45, "sat_green": 0.40, "val_green": 0.80,
    },
    "ember": {
        "name": "烬土",
        "warm": [(0x14, 0x12, 0x1a), (0x1f, 0x1c, 0x27), (0x2d, 0x29, 0x37),
                 (0x3c, 0x36, 0x47), (0x4e, 0x46, 0x58), (0x63, 0x59, 0x6d),
                 (0x7b, 0x70, 0x86), (0x99, 0x8e, 0xa3), (0xbe, 0xb3, 0xc6)],
        "green": [(0x33, 0x2a, 0x1e), (0x4a, 0x38, 0x22), (0x63, 0x49, 0x2a),
                  (0x83, 0x5e, 0x33), (0xa8, 0x7a, 0x3f)],
        "void": (0x0d, 0x0b, 0x12),
        "void_edge": (0x24, 0x1e, 0x2c),
        "hue_stone": 0.76, "sat_stone": 0.24, "val_stone": 0.74,
        "hue_green": 0.09, "sat_green": 0.55, "val_green": 0.72,
    },
}


def nearest(rgb, palette):
    r, g, b = rgb
    best, bd = palette[0], 1 << 30
    for pr, pg, pb in palette:
        d = 2 * (r - pr) ** 2 + 4 * (g - pg) ** 2 + 3 * (b - pb) ** 2
        if d < bd:
            bd, best = d, (pr, pg, pb)
    return best


def recolor(src, mood):
    pal = list(mood["warm"]) + list(mood["green"])
    out = Image.new("RGBA", src.size)
    ps, po = src.load(), out.load()
    for y in range(src.height):
        for x in range(src.width):
            r, g, b, a = ps[x, y]
            if a == 0:
                po[x, y] = (0, 0, 0, 0)
                continue
            h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            warm = h < 0.16 or h > 0.85
            if warm:
                nh = mood["hue_stone"]
                ns = min(1.0, s * mood["sat_stone"])
                nv = v * mood["val_stone"]
            else:
                nh = mood["hue_green"]
                ns = min(1.0, s * mood["sat_green"])
                nv = v * mood["val_green"]
            rr, gg, bb = colorsys.hsv_to_rgb(nh, ns, nv)
            R, G, B = nearest((int(rr * 255), int(gg * 255), int(bb * 255)), pal)
            po[x, y] = (R, G, B, a)
    return out


def build_tileset(recolored, mood):
    """8x3 = 24 个 32x32 图块。

    slot 0-3   : 纯地面 4 个镜像变体（打散重复感）
    slot 4-15  : 装饰件（带透明背景：草簇 / 石子 / 裂纹 / 蘑菇）
    slot 16    : 虚空
    slot 17    : 虚空内缘
    """
    import random as _r

    def base(i):
        return recolored.crop(((i % 8) * TILE, (i // 8) * TILE,
                               (i % 8) * TILE + TILE, (i // 8) * TILE + TILE))

    ground = base(0)
    variants = [
        ground,
        ground.transpose(Image.FLIP_LEFT_RIGHT),
        ground.transpose(Image.FLIP_TOP_BOTTOM),
        ground.transpose(Image.ROTATE_180),
    ]

    decor = build_decor(mood)

    void = Image.new("RGBA", (TILE, TILE), mood["void"] + (255,))
    void_edge = Image.new("RGBA", (TILE, TILE), mood["void_edge"] + (255,))
    rim = ground.crop((0, 0, TILE, 4))
    void_edge.alpha_composite(rim, (0, TILE - 4))

    tiles = variants + decor + [void, void_edge]
    rows = (len(tiles) + 7) // 8
    sheet = Image.new("RGBA", (8 * TILE, rows * TILE), (0, 0, 0, 0))
    for i, t in enumerate(tiles):
        sheet.alpha_composite(t, ((i % 8) * TILE, (i // 8) * TILE))
    return sheet, len(tiles)


def build_decor(mood):
    """程序化生成 12 个透明背景装饰件，配色取自当前 mood 的色板。"""
    import random as _r

    green = mood["green"]
    stone = mood["warm"]
    rng = _r.Random(5)
    out = []

    def new():
        return Image.new("RGBA", (TILE, TILE), (0, 0, 0, 0))

    # 4 种草簇
    for _ in range(4):
        img = new()
        d = ImageDraw.Draw(img)
        cx = rng.randint(9, 22)
        cy = rng.randint(16, 26)
        for k in range(rng.randint(5, 9)):
            bx = cx + rng.randint(-5, 5)
            h = rng.randint(4, 9)
            col = green[rng.randint(2, len(green) - 1)]
            d.line([(bx, cy), (bx + rng.randint(-2, 2), cy - h)], fill=col + (255,), width=1)
        out.append(img)

    # 4 种石子
    for _ in range(4):
        img = new()
        d = ImageDraw.Draw(img)
        cx = rng.randint(10, 21)
        cy = rng.randint(16, 24)
        w = rng.randint(4, 8)
        h = rng.randint(3, 5)
        d.ellipse([cx - w, cy - h, cx + w, cy + h], fill=stone[3] + (255,))
        d.ellipse([cx - w + 1, cy - h + 1, cx + w - 2, cy - h + 3], fill=stone[6] + (200,))
        out.append(img)

    # 2 条裂纹
    for _ in range(2):
        img = new()
        d = ImageDraw.Draw(img)
        x, y = rng.randint(8, 14), rng.randint(10, 20)
        pts = [(x, y)]
        for _ in range(rng.randint(3, 5)):
            x += rng.randint(3, 6)
            y += rng.randint(-4, 4)
            pts.append((x, y))
        d.line(pts, fill=stone[1] + (200,), width=1)
        out.append(img)

    # 2 个小蘑菇
    for _ in range(2):
        img = new()
        d = ImageDraw.Draw(img)
        cx, cy = rng.randint(12, 20), rng.randint(20, 26)
        d.rectangle([cx - 1, cy - 1, cx + 1, cy + 3], fill=stone[7] + (255,))
        d.ellipse([cx - 4, cy - 5, cx + 4, cy + 1], fill=(0xa1, 0x47, 0x44, 255))
        d.ellipse([cx - 2, cy - 4, cx + 1, cy - 2], fill=(0xf2, 0xf6, 0xff, 220))
        out.append(img)

    return out


# 图块编号约定（0 基）：0-3 地面，4-15 装饰，16 虚空，17 虚空内缘
DECOR_FIRST_GID = 5      # 1 基 gid
DECOR_LAST_GID = 16
VOID_GID = 18
VOID_EDGE_GID = 17


def build_tmx(name, seed):
    rng = random.Random(seed)
    n = MAP_W * MAP_H
    ground = []
    detail = []
    for idx in range(n):
        x, y = idx % MAP_W, idx // MAP_W
        edge = min(x, y, MAP_W - 1 - x, MAP_H - 1 - y)
        if edge < BORDER:
            ground.append(VOID_GID if edge == 0 else VOID_EDGE_GID)
            detail.append(0)
            continue
        ground.append(rng.randint(1, 4))
        # 装饰件：低密度撒，太密会变成噪点
        r = rng.random()
        if r < 0.028:
            detail.append(rng.randint(DECOR_FIRST_GID, DECOR_LAST_GID))
        else:
            detail.append(0)

    def csv_rows(vals):
        # 单行输出：pytmx 的 CSV 解析按逗号切，换行会粘在一起
        return ",".join(str(v) for v in vals)

    xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<map version="1.10" tiledversion="1.11.2" orientation="orthogonal" renderorder="right-down" width="{MAP_W}" height="{MAP_H}" tilewidth="{TILE}" tileheight="{TILE}" infinite="0" nextlayerid="3" nextobjectid="1">
 <tileset firstgid="1" name="arena" tilewidth="{TILE}" tileheight="{TILE}" tilecount="18" columns="8">
  <image source="tiles_{name}.png" width="256" height="96"/>
 </tileset>
 <layer id="1" name="ground" width="{MAP_W}" height="{MAP_H}">
  <data encoding="csv">
{csv_rows(ground)}
</data>
 </layer>
 <layer id="2" name="detail" width="{MAP_W}" height="{MAP_H}">
  <data encoding="csv">
{csv_rows(detail)}
</data>
 </layer>
</map>
'''
    return xml


def build_preview(tileset, size=(256, 192), cols=4, rows=3, zoom=2):
    """用图集里的地面块拼一张缩略图。

    直接缩小 3200x3200 的地图会糊成一片纯色，所以改成「材质样板」：
    4x3 个随机地面块，正好能看出这张图的地面长什么样。
    """
    import random as _r
    rng = _r.Random(11)
    img = Image.new("RGBA", (cols * TILE, rows * TILE))
    for y in range(rows):
        for x in range(cols):
            gid = rng.randint(0, 3)
            t = tileset.crop((gid * TILE, 0, gid * TILE + TILE, TILE))
            img.alpha_composite(t, (x * TILE, y * TILE))
    img = img.resize((cols * TILE * zoom, rows * TILE * zoom), Image.NEAREST)
    return img.resize(size, Image.NEAREST)


def main():
    if not os.path.exists(SRC_TILES):
        print(f"找不到底图: {SRC_TILES}")
        print()
        print("这张图集是 CraftPix 的 Freebie，授权允许商用但**禁止再分发源文件**，")
        print("所以不放进仓库。自己跑这个脚本前请先：")
        print("  1. 打开 https://craftpix.net/freebies/free-fields-tileset-pixel-art-for-tower-defense/")
        print("  2. 下载 Free 版，把 FieldsTileset.png 放到 assets/maps/")
        print()
        print("（仓库里已经带了生成好的 tiles_*.png / arena_*.tmx，不跑这个脚本也能玩。）")
        return 1
    src = Image.open(SRC_TILES).convert("RGBA")
    for i, (key, mood) in enumerate(MOODS.items()):
        recolored = recolor(src, mood)
        tileset, count = build_tileset(recolored, mood)
        tileset.save(os.path.join(OUT_DIR, f"tiles_{key}.png"))

        xml = build_tmx(key, seed=1000 + i)
        with open(os.path.join(OUT_DIR, f"arena_{key}.tmx"), "w", encoding="utf-8") as f:
            f.write(xml)
        print(f"  {key}: {count} 图块, {MAP_W}x{MAP_H} 地图")

    for key in MOODS:
        ts = Image.open(os.path.join(OUT_DIR, f"tiles_{key}.png")).convert("RGBA")
        build_preview(ts).convert("RGB").save(os.path.join(OUT_DIR, f"preview_{key}.png"))
    print("  预览图完成")

    # 大图预览（方便人眼检查是否还有壁纸感）
    ts = Image.open(os.path.join(OUT_DIR, "tiles_moss.png")).convert("RGBA")
    W, H = 40, 22
    canvas = Image.new("RGBA", (W * TILE, H * TILE))
    rng = random.Random(7)
    for y in range(H):
        for x in range(W):
            gid = rng.randint(1, 4) if rng.random() > 0.055 else rng.randint(5, 14)
            t = ts.crop((((gid - 1) % 8) * TILE, ((gid - 1) // 8) * TILE,
                         ((gid - 1) % 8) * TILE + TILE, ((gid - 1) // 8) * TILE + TILE))
            canvas.alpha_composite(t, (x * TILE, y * TILE))
    canvas.convert("RGB").save("/tmp/world_preview.png")
    print("  /tmp/world_preview.png")


if __name__ == "__main__":
    import sys
    sys.exit(main() or 0)
