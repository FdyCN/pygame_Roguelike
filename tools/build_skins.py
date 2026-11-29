"""
生成敌人元素皮肤（调色板换肤）。

思路：不去找新素材，而是把现有精灵按「亮度 → 元素色阶」重映射，
一个敌人白得 4 种形态，9 种敌人 × 4 = 36 种视觉上能区分的怪，
而且一定和角色是同一套像素语言（因为用的是同一批原图）。

运行： python tools/build_skins.py
产物： assets/packs/skins/<element>/<Enemy>/<原文件名>.png
"""
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

OUT = os.path.join(ROOT, "assets", "packs", "skins")
ENEMY_DIR = "packs/pixel_adventure/Enemies/"

# 每套元素一条 6 阶色带：暗 -> 亮
RAMPS = {
    "fire": [(0x3a, 0x14, 0x10), (0x6b, 0x24, 0x18), (0xa1, 0x47, 0x44),
             (0xd2, 0x61, 0x2f), (0xe6, 0x8d, 0x41), (0xf5, 0xd7, 0x6a)],
    "ice": [(0x14, 0x22, 0x33), (0x24, 0x3c, 0x62), (0x3c, 0x6f, 0x9c),
            (0x5e, 0x9f, 0xc8), (0x8d, 0xc8, 0xe8), (0xd8, 0xf0, 0xff)],
    "poison": [(0x1b, 0x2a, 0x14), (0x2b, 0x3b, 0x2c), (0x3b, 0x51, 0x35),
               (0x4e, 0x69, 0x40), (0x65, 0x84, 0x4e), (0xa9, 0xd6, 0x77)],
    "thunder": [(0x1c, 0x16, 0x2e), (0x2e, 0x22, 0x4a), (0x4a, 0x33, 0x73),
                (0x6b, 0x4f, 0xa0), (0xa4, 0x7c, 0xe8), (0xdc, 0xc8, 0xff)],
}


def _lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def duotone(img, ramp):
    out = Image.new("RGBA", img.size)
    src = img.load()
    dst = out.load()
    n = len(ramp) - 1
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = src[x, y]
            if a == 0:
                dst[x, y] = (0, 0, 0, 0)
                continue
            lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
            # 做一点对比拉伸，别让整体糊成一片中间色
            lum = max(0.0, min(1.0, (lum - 0.5) * 1.25 + 0.5))
            pos = lum * n
            i = int(pos)
            if i >= n:
                c = ramp[n]
            else:
                c = _lerp(ramp[i], ramp[i + 1], pos - i)
            dst[x, y] = c + (a,)
    return out


def main():
    from modules.enemies.enemy_config import ENEMY_CONFIGS

    # 收集每个敌人用到的所有动画文件
    files = {}
    for enemy_type, cfg in ENEMY_CONFIGS.items():
        for info in cfg["animations"].values():
            rel = info["file"]
            if not rel.startswith(ENEMY_DIR):
                continue
            files[rel] = True

    made = 0
    for rel in sorted(files):
        src_path = os.path.join(ROOT, "assets", rel)
        if not os.path.exists(src_path):
            print("  跳过（缺原图）", rel)
            continue
        img = Image.open(src_path).convert("RGBA")
        tail = rel[len(ENEMY_DIR):]          # Ghost/Idle (44x30).png
        for element, ramp in RAMPS.items():
            dst_path = os.path.join(OUT, element, tail)
            os.makedirs(os.path.dirname(dst_path), exist_ok=True)
            duotone(img, ramp).save(dst_path)
            made += 1
    print(f"生成 {made} 张元素皮肤 -> assets/packs/skins/")


if __name__ == "__main__":
    main()
