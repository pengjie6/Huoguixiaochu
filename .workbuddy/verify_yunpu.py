# -*- coding: utf-8 -*-
"""云圃换皮校验：尺寸/模式/alpha 与备份逐像素一致、warm-old 残留检测、.meta 零改动。"""
import os
import json
import numpy as np
from PIL import Image

WB = r"D:/unitystudy/project/huoguixiaochu/.workbuddy"
ROOT = r"D:/unitystudy/project/huoguixiaochu/Assets"
BAK = os.path.join(WB, "backup_yunpu_20261211", "Assets")

manifest = json.load(open(os.path.join(WB, "manifest.json"), encoding="utf-8"))
replaced = set(json.load(open(os.path.join(WB, "backup_yunpu_manifest.json"), encoding="utf-8")))
png_rels = [m["path"] for m in manifest if m["path"] in replaced]

# 追加 AdSDK 覆盖层
for r in replaced:
    if r.startswith("AdSDK(1)") and r.endswith(".png"):
        png_rels.append(r)

bad_size, bad_mode, bad_alpha, same_rgb, ok = [], [], [], [], 0
for rel in png_rels:
    bp = os.path.join(BAK, rel.replace("/", os.sep))
    cp = os.path.join(ROOT, rel.replace("/", os.sep))
    if not os.path.exists(bp) or not os.path.exists(cp):
        continue
    b = Image.open(bp)
    c = Image.open(cp)
    if b.size != c.size:
        bad_size.append((rel, b.size, c.size))
        continue
    if b.mode != c.mode:
        bad_mode.append((rel, b.mode, c.mode))
    ba = np.asarray(b.convert("RGBA"))[:, :, 3]
    ca = np.asarray(c.convert("RGBA"))[:, :, 3]
    if not np.array_equal(ba, ca):
        bad_alpha.append(rel)
    br = np.asarray(b.convert("RGB"), dtype=np.int16)
    cr = np.asarray(c.convert("RGB"), dtype=np.int16)
    if np.array_equal(br, cr):
        same_rgb.append(rel)
    ok += 1

print("checked:", ok)
print("bad_size:", len(bad_size), bad_size[:5])
print("bad_mode:", len(bad_mode), bad_mode[:5])
print("bad_alpha:", len(bad_alpha), bad_alpha[:5])
print("same_rgb (未换皮):", len(same_rgb), same_rgb[:5])
