# -*- coding: utf-8 -*-
"""二分定位洋红伪影来源：逐步重建侧边栏底板各层，找出哪一层产生 RGB(250,0,248)。"""
import os
import sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, r"D:/unitystudy/project/huoguixiaochu/.workbuddy")
import compose_yunpu as Y

name = "侧边栏底板.png"
im, alpha = Y.get_orig("AdSDK(1)/Resources/" + name)
w, h = im.size


def magenta_count(arr):
    a = arr.astype(int)
    m = (a[..., 0] > 180) & (a[..., 2] > 120) & (a[..., 1] < 120) & (a[..., 3] > 20)
    return int(m.sum())


def check(tag, img):
    arr = np.asarray(img.convert("RGBA"))
    print("  %-24s magenta(alpha>20)=%d" % (tag, magenta_count(arr)))


# 层1 fill_alpha
out = Y.fill_alpha(Y.MIST, alpha, w, h, Y.seed_of(name + "2"), 0.85)
img = Image.fromarray(out.astype("uint8"), "RGBA")
check("1 fill_alpha", img)

# 层2 dew
img2 = img.copy()
img2.alpha_composite(Y.dew_bg(w, h, Y.seed_of(name)))
check("2 +dew", img2)

# 层3 tab
d = ImageDraw.Draw(img2, "RGBA")
tab_w, tab_h = int(w * 0.56), int(h * 0.17)
tx, ty = (w - tab_w) // 2, int(-tab_h * 0.08)
tm = Image.new("L", (tab_w, tab_h), 0)
ImageDraw.Draw(tm).rounded_rectangle([2, 2, tab_w - 2, int(tab_h * 1.5)], radius=tab_h // 2, fill=255)
img2.paste(Y.mist_tile(Y.SPROUT, tab_w, tab_h, Y.seed_of(name + "tab")), (tx, ty), tm)
check("3 +tab paste", img2)

# 层4 mascot
img3 = img2.copy()
Y.draw_mascot(img3, w * 0.18, h * 0.78, min(w, h) * 0.13, 7)
check("4 +mascot", img3)

# 层5 seedling
img4 = img3.copy()
d = ImageDraw.Draw(img4, "RGBA")
Y.draw_seedling(d, w * 0.82, h * 0.80, min(w, h) * 0.15, 9, bloom=Y.BLOOM_P)
check("5 +seedling", img4)

# 层6 leaves
Y.draw_leaf(d, w * 0.10, h * 0.30, min(w, h) * 0.05, 0.1 * 6, Y.LEAF)
check("6 +leaves", img4)
