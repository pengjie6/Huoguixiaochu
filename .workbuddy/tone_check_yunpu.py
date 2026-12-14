# -*- coding: utf-8 -*-
"""抽查换皮后主色调：绿/青/奶白占比，暖阳橘黄残留比例。"""
import os
import json
import numpy as np
from PIL import Image

ROOT = r"D:/unitystudy/project/huoguixiaochu/Assets"
WB = r"D:/unitystudy/project/huoguixiaochu/.workbuddy"
manifest = json.load(open(os.path.join(WB, "manifest.json"), encoding="utf-8"))

warm_like = 0
green_like = 0
total = 0
samples = []
for m in manifest:
    p = os.path.join(ROOT, m["path"].replace("/", os.sep))
    if not os.path.exists(p):
        continue
    im = Image.open(p).convert("RGBA")
    a = np.asarray(im)
    rgb = a[..., :3][a[..., 3] > 128].astype(np.float32)
    if len(rgb) < 50:
        continue
    mean = rgb.mean(axis=0)
    r, g, b = mean
    total += 1
    # 暖阳橘黄判据：R 显著高于 G、G 高于 B（橙黄色相）
    if r > g + 22 and g > b + 30:
        warm_like += 1
        samples.append((m["path"], mean.round().astype(int).tolist()))
    # 青绿判据：G >= R 且 G >= B
    if g >= r - 5 and g >= b - 5:
        green_like += 1

print("total images:", total)
print("green/teal dominant:", green_like, "(%.1f%%)" % (100.0 * green_like / total))
print("warm-orange dominant:", warm_like, "(%.1f%%)" % (100.0 * warm_like / total))
for s in samples[:15]:
    print("  WARM?", s)
