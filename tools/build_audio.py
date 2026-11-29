"""
生成 8-bit 风格音效（原创合成，无授权问题）。

原来 assets/sounds/ 目录根本不存在，resource_manager 里的音频代码是 `return None`
的空壳——README 里写的「音效系统」其实一直没接过。
Kenney / OGA 的 CC0 音效包也可以，但既然要 $0 且统一，直接合成更省事。

运行： python tools/build_audio.py
产物： assets/sounds/*.wav
"""
import math
import os
import random
import struct
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "sounds")
SR = 44100


def _write(name, samples, gain=1.0):
    os.makedirs(OUT, exist_ok=True)
    peak = max(1e-6, max(abs(s) for s in samples))
    scale = 0.92 * gain / peak
    data = b"".join(struct.pack("<h", int(max(-1, min(1, s * scale)) * 32767)) for s in samples)
    with wave.open(os.path.join(OUT, name), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes(data)


def env(i, n, attack=0.02, power=2.0):
    a = max(1, int(n * attack))
    if i < a:
        return i / a
    return max(0.0, (1 - (i - a) / max(1, n - a)) ** power)


def square(phase, duty=0.5):
    return 1.0 if (phase % 1.0) < duty else -1.0


def tone(freq, dur, duty=0.5, power=2.0, sweep=0.0, noise=0.0, volume=1.0):
    n = int(SR * dur)
    out = []
    ph = 0.0
    rng = random.Random(7)
    for i in range(n):
        f = freq * (1 + sweep * i / n)
        ph += f / SR
        s = square(ph, duty)
        if noise:
            s = s * (1 - noise) + rng.uniform(-1, 1) * noise
        out.append(s * env(i, n, power=power) * volume)
    return out


def mix(*tracks):
    n = max(len(t) for t in tracks)
    out = [0.0] * n
    for t in tracks:
        for i, s in enumerate(t):
            out[i] += s
    return out


def seq(notes):
    """notes: [(freq, dur, duty, gain)] 顺序拼接"""
    out = []
    for freq, dur, duty, gain in notes:
        out += tone(freq, dur, duty=duty, power=1.6, volume=gain)
    return out


def build():
    sounds = {}

    # 命中最清脆：短方波 + 一点噪声
    sounds["hit.wav"] = mix(tone(1320, 0.05, duty=0.35, power=3, noise=0.25, volume=0.7),
                            tone(660, 0.06, duty=0.5, power=3, volume=0.3))
    # 敌人被打：低一点
    sounds["enemy_hit.wav"] = tone(420, 0.06, duty=0.5, power=3, noise=0.3, volume=0.6)
    # 敌人死亡：下行扫频
    sounds["enemy_death.wav"] = tone(520, 0.16, duty=0.5, power=2, sweep=-0.55, noise=0.15)
    # 玩家受伤：低沉闷响
    sounds["player_hurt.wav"] = mix(tone(180, 0.18, duty=0.5, power=2.2, sweep=-0.4),
                                    tone(90, 0.2, duty=0.25, power=2))
    sounds["player_death.wav"] = tone(300, 0.7, duty=0.5, power=1.6, sweep=-0.85)
    # 升级：上行三音
    sounds["level_up.wav"] = seq([(523, 0.09, 0.5, 0.8), (659, 0.09, 0.5, 0.8), (784, 0.16, 0.5, 0.9)])
    sounds["upgrade.wav"] = seq([(392, 0.07, 0.5, 0.7), (523, 0.07, 0.5, 0.7), (659, 0.14, 0.5, 0.8)])
    # 拾取
    sounds["collect_exp.wav"] = tone(1100, 0.045, duty=0.25, power=3, volume=0.55)
    sounds["collect_coin.wav"] = seq([(988, 0.045, 0.5, 0.7), (1319, 0.07, 0.5, 0.7)])
    sounds["heal.wav"] = seq([(660, 0.07, 0.5, 0.6), (880, 0.12, 0.4, 0.6)])
    # 菜单
    sounds["menu_move.wav"] = tone(700, 0.035, duty=0.5, power=3, volume=0.5)
    sounds["menu_select.wav"] = seq([(880, 0.05, 0.5, 0.7), (1180, 0.06, 0.4, 0.7)])
    # 武器
    sounds["knife_throw.wav"] = mix(tone(1600, 0.06, duty=0.2, power=3, noise=0.4, volume=0.5),
                                    tone(900, 0.08, duty=0.3, power=3, sweep=-0.4, volume=0.4))
    sounds["fireball_cast.wav"] = tone(300, 0.18, duty=0.5, power=1.8, sweep=0.9, noise=0.2)
    sounds["fireball_explode.wav"] = mix(tone(120, 0.3, duty=0.5, power=2, sweep=-0.6, noise=0.55),
                                         tone(70, 0.35, duty=0.25, power=2, noise=0.3))
    sounds["frost_nova_cast.wav"] = seq([(900, 0.06, 0.5, 0.6), (1400, 0.1, 0.3, 0.6)])
    sounds["frost_nova_explode.wav"] = mix(tone(1800, 0.22, duty=0.15, power=2.4, sweep=-0.75, noise=0.3),
                                           tone(900, 0.24, duty=0.5, power=2.2, sweep=-0.6))

    for name, samples in sounds.items():
        _write(name, samples)
        print("  ", name, f"{len(samples)/SR*1000:.0f}ms")


if __name__ == "__main__":
    build()
