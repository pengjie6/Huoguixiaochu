# -*- coding: utf-8 -*-
"""
修复首页顶部游戏名 logo（Textures/PackTitle.png）。

问题根源：
  该图是 **sprite sheet**，.meta 里切成两块：
    LogoL  rect x=0   w=189 h=256
    logoR  rect x=189 w=183 h=256
  两块分别显示在场景里 x=-95.8 / x=+90 的位置，拼成一整条。
  但当前文件被写成了 378x512 的竖版，Unity 只从「下半部分」裁出 372x256，
  于是文字被切、卡片边缘被裁、副标题挤成一团。

修法：
  重新输出 372x256（= 189+183 宽，256 高）的横版 PNG，透明底，
  按原版「上小牌 + 下大字」的结构排版，两块拼起来正好是「花间 / 漫拾甜香」。
  不改 .meta，sprite 切分与显示尺寸都不变。
"""
import sys, os

WB = r"D:/unitystudy/project/huoguixiaochu/.workbuddy"
sys.path.insert(0, WB)

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import compose5 as C

W, H = 372, 256
OUT = r"D:/unitystudy/project/huoguixiaochu/Assets/Textures/PackTitle.png"
PREVIEW = os.path.join(WB, "preview_packtitle.png")
PREVIEW_BG = os.path.join(WB, "preview_packtitle_bg.png")


def rounded_plate(w, h, fill, outline, radius, ss=4):
    """超采样画圆角牌，避免小尺寸锯齿。"""
    img = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w * ss - 1, h * ss - 1], radius=radius * ss, fill=fill)
    if outline:
        lw = max(2, int(h * ss * 0.06))
        d.rounded_rectangle([lw // 2, lw // 2, w * ss - 1 - lw // 2, h * ss - 1 - lw // 2],
                            radius=radius * ss, outline=outline, width=lw)
    return img.resize((w, h), Image.LANCZOS)


def build():
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    # 奶油水彩纸底：挡住背后穿过的木梁，边缘保持柔和
    paper = Image.fromarray(
        C.wc((W, H), (255, 249, 240), C.seed_of("packtitle_fix"), amp=0.045).astype(np.uint8), "RGB"
    ).convert("RGBA")
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle([7, 7, W - 8, H - 8], radius=46, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(1.1))
    paper.putalpha(mask.point(lambda v: int(v * 0.97)))
    img.alpha_composite(paper)

    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle([7, 7, W - 8, H - 8], radius=46, outline=C.GOLD + (240,), width=3)
    d.rounded_rectangle([14, 14, W - 15, H - 15], radius=39, outline=(238, 206, 166, 160), width=2)

    # 顶部小牌「花间」
    pw, ph = 186, 84
    px, py = (W - pw) // 2, 24
    plate = rounded_plate(pw, ph, C.ROSE + (255,), (255, 250, 242, 240), ph // 2)
    img.alpha_composite(plate, (px, py))

    t1 = C.text_sticker("花间", int(pw * 0.68), int(ph * 0.60),
                        C.CREAM, (203, 92, 118), rot=0, stroke_ratio=0.10)
    img.alpha_composite(t1, (px + (pw - t1.width) // 2, py + (ph - t1.height) // 2))

    # 左右花簇，压在小牌两侧的木框上
    flowers = [
        (14, 30, 34, C.ROSE, 0.3),
        (36, 62, 24, C.PEACH, 1.1),
        (12, 92, 20, C.LILAC, 2.0),
        (322, 26, 32, C.PEACH, 0.7),
        (330, 60, 22, C.ROSE, 1.6),
        (312, 90, 18, C.HONEY, 2.4),
    ]
    for fx, fy, r, col, rot in flowers:
        fl = C.flower_img(r, col, (255, 248, 232), 5, rot)
        img.alpha_composite(fl, (fx, fy))

    # 主标题「漫拾甜香」：深玫瑰字 + 奶油白粗描边
    t2 = C.text_sticker("漫拾甜香", int(W * 0.79), int(H * 0.38),
                        C.DEEP, C.PAPER, rot=0, stroke_ratio=0.09)
    img.alpha_composite(t2, ((W - t2.width) // 2, 120))

    return img


if __name__ == "__main__":
    img = build()
    arr = np.asarray(img)
    print("size", img.size, "alpha nonzero", (arr[:, :, 3] > 8).sum(),
          "x range", np.where(arr[:, :, 3].max(axis=0) > 8)[0][[0, -1]],
          "y range", np.where(arr[:, :, 3].max(axis=1) > 8)[0][[0, -1]])

    # 两块 sprite 的拼接预览（模拟 Unity 里的显示）
    left = img.crop((0, 0, 189, 256))
    right = img.crop((189, 0, 372, 256))
    joined = Image.new("RGBA", (372, 256), (246, 214, 216, 255))
    joined.alpha_composite(left, (0, 0))
    joined.alpha_composite(right, (189, 0))
    joined.resize((W * 2, H * 2), Image.LANCZOS).save(PREVIEW_BG)

    on_pink = Image.new("RGBA", (W, H), (250, 224, 226, 255))
    on_pink.alpha_composite(img)
    on_pink.resize((W * 2, H * 2), Image.LANCZOS).save(PREVIEW)

    if "--write" in sys.argv:
        img.save(OUT, "PNG")
        print("written", OUT)
    else:
        print("dry-run，加 --write 落地")
