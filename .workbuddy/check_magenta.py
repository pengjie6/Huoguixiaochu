# -*- coding: utf-8 -*-
"""检查侧边栏/激励按钮底部洋红描边来源：半透明边缘 RGB 是否残留粉色。"""
import os
import numpy as np
from PIL import Image

BAK = r"D:/unitystudy/project/huoguixiaochu/.workbuddy/backup_yunpu_20261211/Assets/AdSDK(1)/Resources"
ROOT = r"D:/unitystudy/project/huoguixiaochu/Assets/AdSDK(1)/Resources"
for name in ["侧边栏底板.png", "修改侧边栏按钮图标 (1).png"]:
    print("===", name)
    for tag, base in [("备份", BAK), ("现在", ROOT)]:
        im = Image.open(os.path.join(base, name)).convert("RGBA")
        a = np.asarray(im)
        # 半透明边缘（0<alpha<250）的平均 RGB
        edge = (a[..., 3] > 8) & (a[..., 3] < 250)
        e = a[..., :3][edge].astype(np.float32)
        # 洋红判据 R高 B高 G低
        mag = ((e[:, 0] > e[:, 1] + 25) & (e[:, 2] > e[:, 1] + 15)).sum() if len(e) else 0
        print("  %s size=%s edge_px=%d meanRGB=%s magenta_edge=%d" % (
            tag, im.size, len(e), e.mean(axis=0).round().astype(int).tolist() if len(e) else "-", mag))
