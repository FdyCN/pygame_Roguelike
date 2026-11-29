import os

import pygame
import pyscroll
import pytmx
from pytmx.util_pygame import load_pygame

from .resource_manager import resource_manager


class MapManager:
    """TMX 地图加载 + 渲染。

    渲染目标由外部传入（Game 用 640x360 的 view 做 2x 像素放大），
    这里不再写死 self.screen。
    """

    def __init__(self, view_w=640, view_h=360):
        self.view_w = view_w
        self.view_h = view_h
        self.current_map = None
        self.map_layer = None
        self.map_group = None
        self.tmx_data = None
        self.tile_cache = {}
        self.last_camera = None
        self.visible_tiles = []
        self.use_direct_render = False
        self.map_width = 0
        self.map_height = 0
        self.tile_width = 32
        self.tile_height = 32

    def load_map(self, map_name):
        map_path = os.path.join(resource_manager.resource_dir, "maps", f"{map_name}.tmx")
        if not os.path.exists(map_path):
            print(f"[地图] 文件不存在: {map_path}")
            return False
        try:
            self.tmx_data = load_pygame(map_path)
        except Exception as e:
            print(f"[地图] 加载 TMX 失败: {e}")
            return False

        self.tile_width = self.tmx_data.tilewidth
        self.tile_height = self.tmx_data.tileheight
        self.map_width = self.tmx_data.width * self.tile_width
        self.map_height = self.tmx_data.height * self.tile_height
        self.current_map = {"name": map_name, "tmx_data": self.tmx_data}

        self._cache_all_tiles()
        self.last_camera = None
        self.use_direct_render = True  # 直接渲染更可控，且这个分辨率下足够快
        try:
            map_data = pyscroll.data.TiledMapData(self.tmx_data)
            self.map_layer = pyscroll.orthographic.BufferedRenderer(
                map_data, (self.view_w, self.view_h), clamp_camera=True)
            self.map_layer.zoom = 1.0
            self.map_group = pyscroll.PyscrollGroup(map_layer=self.map_layer)
        except Exception:
            self.map_layer = None
            self.map_group = None
        return True

    def _cache_all_tiles(self):
        if not self.tmx_data:
            return
        self.tile_cache = {}
        for layer in self.tmx_data.visible_layers:
            if isinstance(layer, pytmx.TiledTileLayer):
                for x, y, gid in layer:
                    if gid and gid not in self.tile_cache:
                        tile = self.tmx_data.get_tile_image_by_gid(gid)
                        if tile:
                            self.tile_cache[gid] = tile

    def _calculate_visible_tiles(self, offset_x, offset_y):
        if not self.tmx_data:
            return
        tw, th = self.tile_width, self.tile_height
        left = max(0, int(-offset_x / tw))
        top = max(0, int(-offset_y / th))
        right = min(self.tmx_data.width, left + self.view_w // tw + 2)
        bottom = min(self.tmx_data.height, top + self.view_h // th + 2)

        self.visible_tiles = []
        for layer in self.tmx_data.visible_layers:
            if not isinstance(layer, pytmx.TiledTileLayer):
                continue
            layer_tiles = []
            for x in range(left, right):
                for y in range(top, bottom):
                    gid = layer.data[y][x]
                    if not gid:
                        continue
                    tile = self.tile_cache.get(gid)
                    if tile:
                        layer_tiles.append((tile, x * tw + offset_x, y * th + offset_y))
            self.visible_tiles.append(layer_tiles)

    def render(self, camera_x, camera_y, surface=None):
        target = surface
        if target is None:
            return
        offset_x = target.get_width() // 2 - int(camera_x)
        offset_y = target.get_height() // 2 - int(camera_y)

        if self.use_direct_render or not self.map_layer:
            if self.last_camera != (offset_x, offset_y):
                self._calculate_visible_tiles(offset_x, offset_y)
                self.last_camera = (offset_x, offset_y)
            for layer_tiles in self.visible_tiles:
                for tile, px, py in layer_tiles:
                    target.blit(tile, (px, py))
            return

        try:
            self.map_layer.center((camera_x, camera_y))
            self.map_group.draw(target)
        except Exception:
            self.use_direct_render = True
            self.render(camera_x, camera_y, target)

    def get_map_size(self):
        if not self.current_map:
            return (0, 0)
        return (self.map_width, self.map_height)

    def get_tile_size(self):
        return (self.tile_width, self.tile_height)

    def get_objects(self, layer_name):
        if not self.current_map:
            return []
        objects = []
        try:
            layer = self.tmx_data.get_layer_by_name(layer_name)
            for obj in layer:
                objects.append({
                    "id": obj.id,
                    "name": getattr(obj, "name", ""),
                    "type": getattr(obj, "type", ""),
                    "x": obj.x, "y": obj.y,
                    "width": getattr(obj, "width", 0),
                    "height": getattr(obj, "height", 0),
                    "properties": dict(getattr(obj, "properties", {})),
                })
        except ValueError:
            pass
        return objects
