"""可选地图列表。缩略图由 tools/build_world.py 生成。"""

MAPS = [
    {
        "id": "arena_moss",
        "name": "苔庭",
        "description": "苔藓爬满旧石板的庭院",
        "preview": "maps/preview_moss.png",
        "accent": (0x65, 0x84, 0x4e),
    },
    {
        "id": "arena_frost",
        "name": "霜原",
        "description": "冻土与薄霜，视野更冷",
        "preview": "maps/preview_frost.png",
        "accent": (0x8d, 0xc8, 0xe8),
    },
    {
        "id": "arena_ember",
        "name": "烬土",
        "description": "烧尽的灰土，余温未散",
        "preview": "maps/preview_ember.png",
        "accent": (0xe6, 0x8d, 0x41),
    },
]


def get_map_list():
    return [dict(m, unlocked=True) for m in MAPS]


def get_map_info(map_id):
    for m in MAPS:
        if m["id"] == map_id:
            return m
    return MAPS[0]
