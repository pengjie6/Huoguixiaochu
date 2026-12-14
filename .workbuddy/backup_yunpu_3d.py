# -*- coding: utf-8 -*-
"""3D 盆栽换皮前备份：47 个花朵网格 + 6 张贴图 + 相关 prefab/mat/meta。
按 Assets 相对结构落到 backup_yunpu_3d_20261211/，保留 guid（原地替换字节策略）。
"""
import os
import glob
import shutil
import json

ROOT = r"D:/unitystudy/project/huoguixiaochu/Assets"
DEST = r"D:/unitystudy/project/huoguixiaochu/.workbuddy/backup_yunpu_3d_20261211/Assets"

rels = set()
# 花朵网格 + meta
for p in glob.glob(os.path.join(ROOT, "Mesh", "Flower_*.asset")):
    rels.add(os.path.relpath(p, ROOT).replace("\\", "/"))
    rels.add(os.path.relpath(p + ".meta", ROOT).replace("\\", "/"))
# 花贴图 + meta
for p in glob.glob(os.path.join(ROOT, "Textures", "Flower", "*.png")):
    rels.add(os.path.relpath(p, ROOT).replace("\\", "/"))
    rels.add(os.path.relpath(p + ".meta", ROOT).replace("\\", "/"))
# 所有 Wares prefab / mat / meta（保留全量便于回滚）
for p in glob.glob(os.path.join(ROOT, "Resources", "Wares", "**", "*"), recursive=True):
    if os.path.isfile(p) and p.endswith((".prefab", ".mat", ".prefab.meta", ".mat.meta")):
        rels.add(os.path.relpath(p, ROOT).replace("\\", "/"))
# 网格模板
rels.add("Mesh/Cream_jatl5h.asset")

copied = []
for rel in sorted(rels):
    src = os.path.join(ROOT, rel.replace("/", os.sep))
    if not os.path.exists(src):
        continue
    dst = os.path.join(DEST, rel.replace("/", os.sep))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)
    copied.append(rel)

json.dump(copied, open(os.path.join(os.path.dirname(DEST), "backup_yunpu_3d_manifest.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("backed up 3D files:", len(copied))
