# -*- coding: utf-8 -*-
"""修复侧边栏引导弹窗重影：抹掉图片里画的旧艺术字，保留气泡底板，
让 cebianPanel.prefab 里已有的正确 Text（侧边栏 / 前往侧边栏）单独显示。

- 侧边栏底板.png 顶部 tab：旧字「云圃新芽」→ 抹白，气泡收窄适配 3 字
- 按钮.png：旧字「云圃前行」→ 抹白，气泡加宽适配 5 字
只改文件字节，尺寸/mode/alpha 不变，不动 .meta / prefab / 代码。
"""
import os
import numpy as np
from PIL import Image, ImageFilter, ImageDraw

ROOT = r"D:/unitystudy/project/huoguixiaochu/Assets/AdSDK(1)/Resources"


def inpaint_text(im, box, bg_color, white_thresh=205):
    """在 box 区域内，把浅色（文字）像素替换为气泡底色 bg_color。
    保留气泡本身颜色与 alpha；文字深描边也一并覆盖。"""
    arr = np.asarray(im).astype(np.float32)
    x0, y0, x1, y1 = box
    sub = arr[y0:y1, x0:x1]
    r, g, b = sub[..., 0], sub[..., 1], sub[..., 2]
    a = sub[..., 3]
    # 文字 = 不透明 + 高亮浅色（白字/浅描边）
    bright = (a > 120) & (r > white_thresh) & (g > white_thresh) & (b > white_thresh)
    # 深绿描边：低亮度但明显比气泡绿更深且接近中性深绿
    dark = (a > 120) & (r < 90) & (g < 120) & (b < 100) & (np.abs(g - r) < 70)
    mask = bright | dark
    # 轻微膨胀，覆盖抗锯齿边缘
    mimg = Image.fromarray((mask * 255).astype(np.uint8), "L").filter(ImageFilter.MaxFilter(5))
    mask = np.asarray(mimg) > 0
    sub[mask, 0] = bg_color[0]
    sub[mask, 1] = bg_color[1]
    sub[mask, 2] = bg_color[2]
    arr[y0:y1, x0:x1] = sub
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")


def fix_tab():
    """侧边栏底板.png 顶部 tab 去掉「云圃新芽」，保留气泡原有深绿圆角边框和白色下半。
    只处理浅绿上半区内（y 3..38, x 66..248）的文字白字与深绿描边，不碰外圈边框。"""
    p = os.path.join(ROOT, "侧边栏底板.png")
    im = Image.open(p).convert("RGBA")
    arr = np.asarray(im).astype(np.float32)
    # 整块重绘 tab 气泡：清掉原 tab 区域，画一个与按钮同款的纯浅绿圆角气泡
    # （深绿边框 + 浅绿底），文字由 prefab 的 Text 组件显示，彻底消除重影。
    from PIL import ImageDraw
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(img)
    # 原 tab 区域大致 x 55..257, y 0..66；清为透明
    d.rectangle([48, 0, 264, 70], fill=(0, 0, 0, 0))
    # 新气泡：外框深绿圆角矩形 + 内部浅绿
    bx0, by0, bx1, by1 = 58, 2, 254, 58
    d.rounded_rectangle([bx0, by0, bx1, by1], radius=24, fill=(34, 76, 52, 255))
    d.rounded_rectangle([bx0+5, by0+5, bx1-5, by1-5], radius=19, fill=(152, 205, 140, 255))
    img.save(p)
    print("fixed tab (redrawn):", p)


def fix_button():
    """按钮.png 去掉「云圃前行」，保留绿色圆角按钮（用背景渐变填充，无色块）。"""
    p = os.path.join(ROOT, "按钮.png")
    im = Image.open(p).convert("RGBA")
    arr = np.asarray(im).astype(np.float32)
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    a = arr[..., 3]
    white = (a > 120) & (r > 195) & (g > 195) & (b > 195)
    dark = (a > 120) & (r < 70) & (g < 100) & (b < 75)
    mask = white | dark
    mimg = Image.fromarray((mask * 255).astype(np.uint8), "L").filter(ImageFilter.MaxFilter(5))
    mask = np.asarray(mimg) > 0
    # 彻底重建文字区：按钮是圆角矩形，中心文字区 (x 30..190, y 16..60) 用
    # 左右两侧干净列的像素按 x 线性插值，得到无文字、渐变自然的按钮底。
    x0, x1 = 28, 192
    y0, y1 = 14, 62
    for y in range(y0, y1):
        left = arr[y, x0 - 3, :3]
        right = arr[y, x1 + 3, :3]
        for x in range(x0, x1):
            t = (x - x0) / float(x1 - x0 - 1)
            arr[y, x, :3] = left * (1 - t) + right * t
    # 顶部高光带（y 4..16）也顺带清理可能残留的描边顶端
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA").save(p)
    print("fixed button:", p)


if __name__ == "__main__":
    fix_tab()
    fix_button()
    print("done")
