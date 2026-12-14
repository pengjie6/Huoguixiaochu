# -*- coding: utf-8 -*-
import os
import numpy as np
from PIL import Image

BAK = r"D:/unitystudy/project/huoguixiaochu/.workbuddy/backup_yunpu_20261211/Assets/AdSDK(1)/Resources/侧边栏底板.png"
NOW = r"D:/unitystudy/project/huoguixiaochu/Assets/AdSDK(1)/Resources/侧边栏底板.png"

for tag, p in [("备份", BAK), ("现在", NOW)]:
    a = np.asarray(Image.open(p).convert("RGBA")).astype(int)
    h, w = a.shape[:2]
    print("===", tag, (h, w))
    # 找出品红像素 R>180, B>120, G<120
    m = (a[..., 0] > 180) & (a[..., 2] > 120) & (a[..., 1] < 120)
    ys, xs = np.where(m)
    print("  magenta count:", len(ys))
    if len(ys):
        print("  y range:", ys.min(), ys.max(), "x range:", xs.min(), xs.max())
        # 样本像素完整 RGBA
        for i in range(min(6, len(ys))):
            y, x = ys[i], xs[i]
            print("   ", (x, y), a[y, x].tolist())
    # 看最低几行的 alpha 分布
    for row in [h - 1, h - 2, h - 3, h - 5]:
        al = a[row, :, 3]
        print("   row", row, "alpha min/max", al.min(), al.max(), "count alpha in 1..200:", ((al > 0) & (al < 200)).sum())
