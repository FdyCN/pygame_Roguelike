"""音频：所有音效/音乐都注册了，且文件真实存在。"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOUND_DIR = os.path.join(ROOT, "assets", "sounds")


def test_every_sound_file_is_registered():
    """assets/sounds 里的每个文件都要在 resource_manager 里注册过。"""
    import inspect

    from modules import resource_manager as rm_module

    source = inspect.getsource(rm_module)
    files = [f for f in os.listdir(SOUND_DIR)
             if f.endswith((".wav", ".ogg")) and not f.startswith(".")]
    missing = [f for f in files if f"sounds/{f}" not in source]
    assert not missing, f"这些音效没在 resource_manager 里注册: {missing}"


def test_registered_files_exist():
    import inspect

    from modules import resource_manager as rm_module

    source = inspect.getsource(rm_module)
    import re
    for rel in re.findall(r'"(sounds/[^"]+\.(?:wav|ogg))"', source):
        assert os.path.exists(os.path.join(ROOT, "assets", rel)), f"注册了不存在的音频: {rel}"


def test_bgm_tracks_exist():
    for name in ("bgm_field.ogg", "bgm_battle.ogg"):
        path = os.path.join(SOUND_DIR, name)
        assert os.path.exists(path), f"缺 BGM: {name}"
        assert os.path.getsize(path) > 10_000, f"{name} 太小了，可能生成失败"


def test_music_switches_at_four_minutes(game):
    game._music_stage = 0
    game.game_time = 0
    game._tick_music()
    assert game._music_stage == 0
    game.game_time = 240.5
    game._tick_music()
    assert game._music_stage == 1
