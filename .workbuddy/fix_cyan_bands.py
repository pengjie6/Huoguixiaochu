# -*- coding: utf-8 -*-
"""修复彩块换皮后 3D 场景里的荧光青条带割裂问题（2026-12-14）。

根因：初版 remap_crystal 把奶油/淡黄 3D 场景贴图（货架/平台/房间背景/道具）
映射到 h≈0.615 青蓝 + 亮度顶满，形成 RGB≈(170,252,255) 荧光青，
与冰蓝紫晶体空间割裂。已修正 compose_caikuai.remap_crystal（紫晶中心+防过曝），
本脚本仅对受影响的图用「备份原图 + 新 remap」重生成，尺寸/模式/alpha 逐像素保留，
不动 .meta/.mat/.unity/.prefab。
"""
import os
import json
import importlib.util
import numpy as np
from PIL import Image, ImageFilter

WB = r"D:/unitystudy/project/huoguixiaochu/.workbuddy"
ROOT = r"D:/unitystudy/project/huoguixiaochu/Assets"
BAK = os.path.join(WB, "backup_caikuai_20261214", "Assets")

spec = importlib.util.spec_from_file_location("cc", os.path.join(WB, "compose_caikuai.py"))
W = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W)

# 受影响的 11 张（过曝青 / 场景条带）
TARGETS = [
    "models/platforms/default/room_table_color.png",
    "models/shelves/models/default/Shop_model_shelve2_color.png",
    "models/shelves/models/default/Shop_model_shelve4_color.png",
    "models/shelves/models/gm_model_shelve1/gm_model_shelve1_color.png",
    "models/rooms/prefabs/shop_model_room_new/background_1_1.png",
    "models/rooms/prefabs/shop_model_room_new/background_1_2.png",
    "models/rooms/prefabs/shop_model_room_new/background_1_3.png",
    "models/rooms/prefabs/shop_model_room_new/background_1_4.png",
    "Textures/Point6.png",
    "Textures/light.png",
    "Resources/Wares/prefabsspecial/gm3d_prop_envelope_mod/gm3d_prop_envelope_color.png",
]


def regenerate(rel, strategy):
    bp = os.path.join(BAK, rel.replace("/", os.sep))
    orig = Image.open(bp).convert("RGBA")
    alpha = np.asarray(orig)[:, :, 3].copy()
    rgb = np.asarray(orig.convert("RGB"), dtype=np.float32)
    h, w = orig.height, orig.width
    seed = W.seed_of(rel + ("-3d" if strategy == "recolor3d" else ""))
    out = W.remap_crystal(rgb, seed)
    # 与 make_recolor3d 一致：Resources/models 下做柔化 + 磨砂白混合
    if rel.startswith("Resources") or rel.startswith("models"):
        blur_px = max(8, int(min(w, h) * 0.055))
        out = np.asarray(Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB").filter(
            ImageFilter.GaussianBlur(blur_px)), dtype=np.float32)
        out = out * 1.02 + np.array(W.FROST, dtype=np.float32) * 0.04
    out = np.clip(out + np.random.default_rng(seed).normal(0, 1.2, (h, w, 1)), 0, 250)
    arr = np.dstack([out, alpha.astype(np.float32)])
    W.save_same_mode(arr, rel)
    return tuple(arr[:, :, :3].reshape(-1, 3).mean(0).round().astype(int))


def main():
    m = json.load(open(os.path.join(WB, "manifest.json"), encoding="utf-8"))
    strat = {x["path"]: x["strategy"] for x in m}
    for rel in TARGETS:
        mean = regenerate(rel, strat.get(rel, "recolor3d"))
        print("fixed", mean, rel)


if __name__ == "__main__":
    main()
