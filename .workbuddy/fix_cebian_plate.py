# -*- coding: utf-8 -*-
"""重绘「侧边栏底板.png」：保留粉色标签带与花饰，去掉烤进图里的「花间小铺」四个字。
   预制体里本来就有 Text 组件显示「侧边栏」，贴图再烤一层字就会重叠。"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, r"D:/unitystudy/project/huoguixiaochu/.workbuddy")
import compose5 as C

ADS = r"D:/unitystudy/project/huoguixiaochu/Assets/AdSDK(1)/Resources"
BACK = r"D:/unitystudy/project/huoguixiaochu/.workbuddy/backup_adsdk"
NAME = "侧边栏底板.png"


def wc(size, color, seed, amp=0.07):
    return C.wc(size, color, seed, amp=amp, blur_ratio=0.04)


def build(w, h):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    pad = 3
    rad = int(min(w, h) * 0.10)

    paper = Image.fromarray(wc((w, h), C.PAPER, 11).astype(np.uint8), "RGB").convert("RGBA")
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([pad, pad, w - pad, h - pad], radius=rad, fill=255)
    img.paste(paper, (0, 0), mask)

    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle([pad, pad, w - pad, h - pad], radius=rad,
                        outline=tuple(C.GOLD) + (255,), width=max(3, int(min(w, h) * 0.020)))

    # 顶部花带：只保留色带，不写字（文字交给预制体的 Text 组件）
    tab_w, tab_h = int(w * 0.52), int(h * 0.16)
    tab = Image.new("RGBA", (tab_w, tab_h), (0, 0, 0, 0))
    td = ImageDraw.Draw(tab, "RGBA")
    td.rounded_rectangle([0, 0, tab_w - 1, tab_h * 1.6], radius=tab_h // 2,
                         fill=tuple(C.ROSE) + (255,))
    img.alpha_composite(tab, (int((w - tab_w) / 2), int(-tab_h * 0.10) + pad))

    # 角落花饰
    for (fx, fy, fr, col, rot) in [(0.10, 0.12, 0.075, C.ROSE, 0.2), (0.90, 0.12, 0.065, C.PEACH, 1.1),
                                   (0.10, 0.88, 0.06, C.LILAC, 2.0), (0.90, 0.88, 0.07, C.HONEY, 0.6)]:
        fl = C.flower_img(int(min(w, h) * fr), col, (255, 246, 226), 5, rot)
        img.alpha_composite(fl, (int(w * fx - fl.width / 2), int(h * fy - fl.height / 2)))
    return img


def main(write=False):
    orig = Image.open(os.path.join(BACK, NAME)).convert("RGBA")
    w, h = orig.size
    alpha = np.asarray(orig)[:, :, 3]

    img = build(w, h)
    arr = np.asarray(img).astype(np.uint8).copy()
    arr[..., 3] = alpha          # 原 alpha 轮廓，一字不动
    out = Image.fromarray(arr, "RGBA")

    prev = Image.new("RGBA", (w + 40, h + 40), (250, 240, 232, 255))
    prev.alpha_composite(out, (20, 20))
    prev.save(r"D:/unitystudy/project/huoguixiaochu/.workbuddy/preview_cebian_plate.png")
    print("preview ok", out.size)

    if write:
        out.save(os.path.join(ADS, NAME), "PNG")
        print("written", os.path.join(ADS, NAME))


if __name__ == "__main__":
    main(write="--write" in sys.argv)
