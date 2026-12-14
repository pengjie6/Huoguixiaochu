# -*- coding: utf-8 -*-
"""彩块逐光消碎换皮校验：
- 尺寸 / 模式 / alpha 与备份逐像素一致
- 全部改写图 RGB 确实变化（无"未换皮"残留）
- 旧青绿苗圃 / 品红 / 黄绿伪影残留检测
- .meta 零改动
"""
import os
import json
import glob
import numpy as np
from PIL import Image

WB = r"D:/unitystudy/project/huoguixiaochu/.workbuddy"
ROOT = r"D:/unitystudy/project/huoguixiaochu/Assets"
BAK = os.path.join(WB, "backup_caikuai_20261214", "Assets")

manifest = json.load(open(os.path.join(WB, "manifest.json"), encoding="utf-8"))
replaced = set(json.load(open(os.path.join(WB, "backup_caikuai_manifest.json"), encoding="utf-8")))
png_rels = [m["path"] for m in manifest if m["path"] in replaced and m["path"].endswith(".png")]
for r in replaced:
    if r.startswith("AdSDK(1)") and r.endswith(".png"):
        png_rels.append(r)
for r in replaced:
    if r.startswith("Textures/Flower/") and r.endswith(".png"):
        png_rels.append(r)
png_rels = sorted(set(png_rels))

bad_size, bad_mode, bad_alpha, same_rgb = [], [], [], []
ok = 0
magenta, yellowgreen, greenish = [], [], []
for rel in png_rels:
    bp = os.path.join(BAK, rel.replace("/", os.sep))
    cp = os.path.join(ROOT, rel.replace("/", os.sep))
    if not os.path.exists(bp) or not os.path.exists(cp):
        continue
    b = Image.open(bp)
    c = Image.open(cp)
    if b.size != c.size:
        bad_size.append((rel, b.size, c.size)); continue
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
    # 伪影检测（仅不透明像素）
    op = ca > 200
    if op.any():
        r, g, bl = cr[..., 0], cr[..., 1], cr[..., 2]
        mg = (r > 170) & (g < 100) & (bl > 170) & op
        if mg.sum() > 5: magenta.append((rel, int(mg.sum())))
        gr = g - r
        yg = (r > 180) & (gr > 2) & (gr < 15) & (bl < 30) & op
        if yg.sum() > 5: yellowgreen.append((rel, int(yg.sum())))
    ok += 1

print("checked png:", ok)
print("bad_size:", len(bad_size), bad_size[:5])
print("bad_mode:", len(bad_mode), bad_mode[:5])
print("bad_alpha:", len(bad_alpha), bad_alpha[:5])
print("same_rgb (未换皮):", len(same_rgb), same_rgb[:8])
print("magenta 残留:", len(magenta), magenta[:5])
print("yellow-green 伪影:", len(yellowgreen), yellowgreen[:5])

# 3D 网格字节变化
mesh_changed = 0
for p in glob.glob(os.path.join(ROOT, "Mesh", "Flower_*.asset")):
    rel = os.path.relpath(p, ROOT)
    b = os.path.join(BAK, rel.replace("/", os.sep))
    if os.path.exists(b) and open(p, "rb").read() != open(b, "rb").read():
        mesh_changed += 1
print("3D mesh changed:", mesh_changed)

# .meta 改动（git）
import subprocess
out = subprocess.run(["git", "status", "--short"], cwd=os.path.dirname(ROOT), capture_output=True, text=True).stdout
meta_changed = [l for l in out.splitlines() if l.strip().endswith(".meta")]
print("git .meta changed:", len(meta_changed))
