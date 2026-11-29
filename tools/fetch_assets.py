"""
从 CC0 来源拉取基础素材到 assets/packs/。

目前只拉 Pixel Adventure 1（PixelFrog，CC0 1.0）。
镜像站：https://github.com/marpor/PixelAdventure （Godot 示例工程，素材原样来自 PixelFrog 原包）

用法：
    python tools/fetch_assets.py
"""
import os
import sys
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = "https://raw.githubusercontent.com/marpor/PixelAdventure/main/PixelAdventure/"
DEST = os.path.join(ROOT, "assets", "packs", "pixel_adventure")

# 只拉本项目用得到的部分
FILES = [
    # 角色
    "Main Characters/Ninja Frog/Idle (32x32).png",
    "Main Characters/Ninja Frog/Run (32x32).png",
    "Main Characters/Ninja Frog/Hit (32x32).png",
    "Main Characters/Mask Dude/Idle (32x32).png",
    "Main Characters/Mask Dude/Run (32x32).png",
    "Main Characters/Mask Dude/Hit (32x32).png",
    "Main Characters/Pink Man/Idle (32x32).png",
    "Main Characters/Pink Man/Run (32x32).png",
    "Main Characters/Pink Man/Hit (32x32).png",
    "Main Characters/Virtual Guy/Idle (32x32).png",
    "Main Characters/Virtual Guy/Run (32x32).png",
    "Main Characters/Virtual Guy/Hit (32x32).png",
    "Main Characters/Appearing (96x96).png",
    "Main Characters/Desappearing (96x96).png",
    # 敌人：idle / run / hit / appear
    "Enemies/Ghost/Idle (44x30).png",
    "Enemies/Ghost/Appear (44x30).png",
    "Enemies/Ghost/Desappear (44x30).png",
    "Enemies/Ghost/Hit (44x30).png",
    "Enemies/Slime/Idle-Run (44x30).png",
    "Enemies/Slime/Hit (44x30).png",
    "Enemies/Radish/Idle 1 (30x38).png",
    "Enemies/Radish/Idle 2 (30x38).png",
    "Enemies/Radish/Run (30x38).png",
    "Enemies/Radish/Hit (30x38).png",
    "Enemies/Bat/Idle (46x30).png",
    "Enemies/Bat/Flying (46x30).png",
    "Enemies/Bat/Hit (46x30).png",
    "Enemies/Bat/Ceiling In (46x30).png",
    # 新敌人（$0 白送，后面加怪直接用）
    "Enemies/AngryPig/Idle (36x30).png",
    "Enemies/AngryPig/Run (36x30).png",
    "Enemies/AngryPig/Hit 1 (36x30).png",
    "Enemies/Bunny/Idle (34x44).png",
    "Enemies/Bunny/Run (34x44).png",
    "Enemies/Bunny/Hit (34x44).png",
    "Enemies/Mushroom/Idle (32x32).png",
    "Enemies/Mushroom/Run (32x32).png",
    "Enemies/Mushroom/Hit (32x32).png",
    "Enemies/Chicken/Idle (32x34).png",
    "Enemies/Chicken/Run (32x34).png",
    "Enemies/Chicken/Hit (32x34).png",
    "Enemies/Skull/Idle 1 (52x54).png",
    "Enemies/Skull/Hit (52x54).png",
    # 掉落物
    "Items/Fruits/Apple.png",
    "Items/Fruits/Bananas.png",
    "Items/Fruits/Cherries.png",
    "Items/Fruits/Kiwi.png",
    "Items/Fruits/Melon.png",
    "Items/Fruits/Orange.png",
    "Items/Fruits/Pineapple.png",
    "Items/Fruits/Strawberry.png",
    "Items/Fruits/Collected.png",
    "Items/Boxes/Box1/Idle.png",
    "Items/Boxes/Box1/Hit (28x24).png",
    "Items/Boxes/Box1/Break (28x24).png",
    # 地形（16x16 原生网格，脚本会放大 2x 拼成 32x32 图集）
    "Terrain/Terrain (16x16).png",
    # 背景
    "Background/Blue.png",
    "Background/Green.png",
    "Background/Purple.png",
    "Background/Gray.png",
    # UI 按钮
    "Menu/Buttons/Play.png",
    "Menu/Buttons/Back.png",
    "Menu/Buttons/Close.png",
    "Menu/Buttons/Restart.png",
    "Menu/Buttons/Settings.png",
    "Menu/Buttons/Next.png",
    "Menu/Buttons/Previous.png",
]


def main():
    ok = fail = 0
    for rel in FILES:
        url = RAW + urllib.parse.quote(rel)
        out = os.path.join(DEST, rel)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        if os.path.exists(out) and os.path.getsize(out) > 0:
            ok += 1
            continue
        try:
            with urllib.request.urlopen(url, timeout=30) as r, open(out, "wb") as f:
                f.write(r.read())
            ok += 1
            print("  ok  ", rel)
        except Exception as e:
            fail += 1
            print("  FAIL", rel, e)
    print(f"\n{ok} 个文件就绪, {fail} 个失败")
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
