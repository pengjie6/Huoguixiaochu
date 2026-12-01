# -*- coding: utf-8 -*-
"""侧边栏 / 激励按钮等 AdSDK 图片换皮（保留原 alpha 轮廓与尺寸）"""
import os, sys, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, r"D:/unitystudy/project/huoguixiaochu/.workbuddy")
import compose5 as C

ADS = r"D:/unitystudy/project/huoguixiaochu/Assets/AdSDK(1)/Resources"
BACK = r"D:/unitystudy/project/huoguixiaochu/.workbuddy/backup_adsdk"
os.makedirs(BACK, exist_ok=True)

def load(name):
    p = os.path.join(ADS, name)
    im = Image.open(p).convert("RGBA")
    if not os.path.exists(os.path.join(BACK, name)):
        im.save(os.path.join(BACK, name), "PNG")
    return im

def save(name, arr):
    """按原尺寸裁切，保留原 alpha"""
    orig = Image.open(os.path.join(BACK, name)).convert("RGBA")
    w, h = orig.size
    a = np.asarray(orig)[:, :, 3].astype(np.float32)
    arr = np.asarray(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA").resize((w, h), Image.LANCZOS)).astype(np.float32)
    arr[..., 3] = a
    Image.fromarray(arr.astype(np.uint8), "RGBA").save(os.path.join(ADS, name), "PNG")
    print("saved", name, (w, h))

def wc(size, color, seed, amp=0.07):
    return C.wc(size, color, seed, amp=amp, blur_ratio=0.04)

# ---------- 1. 侧边栏开关图标 ----------
def sidebar_toggle_icon():
    name = "侧边栏 (2).png"
    orig = load(name); w, h = orig.size
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    r = min(w, h) // 2
    d.ellipse([0, 0, w - 1, h - 1], fill=(255, 252, 245, 255), outline=tuple(C.GOLD) + (255,), width=max(2, r // 6))
    for i in range(3):
        y = h * (0.32 + i * 0.18)
        d.line([(w * 0.26, y), (w * 0.74, y)], fill=tuple(C.DEEP) + (255,), width=max(2, r // 5))
    fl = C.flower_img(max(6, r // 3), C.ROSE, (255, 246, 226), 5, 0.2)
    img.alpha_composite(fl, (int(w * 0.66), 0))
    return name, np.asarray(img).astype(np.float32)

# ---------- 2. 侧边栏底板 ----------
def sidebar_panel():
    name = "侧边栏底板.png"
    orig = load(name); w, h = orig.size
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    pad = 3
    rad = int(min(w, h) * 0.10)
    paper = Image.fromarray(wc((w, h), C.PAPER, 11).astype(np.uint8), "RGB").convert("RGBA")
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([pad, pad, w - pad, h - pad], radius=rad, fill=255)
    img.paste(paper, (0, 0), mask)
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle([pad, pad, w - pad, h - pad], radius=rad, outline=tuple(C.GOLD) + (255,), width=max(3, int(min(w, h) * 0.020)))
    # 顶部花带
    tab_w, tab_h = int(w * 0.52), int(h * 0.16)
    tab = Image.new("RGBA", (tab_w, tab_h), (0, 0, 0, 0))
    td = ImageDraw.Draw(tab, "RGBA")
    td.rounded_rectangle([0, 0, tab_w - 1, tab_h * 1.6], radius=tab_h // 2, fill=tuple(C.ROSE) + (255,))
    tab.alpha_composite(C.text_sticker("花 间 小 铺", tab_w * 0.80, tab_h * 0.80, (255, 251, 245), C.DEEP, 0),
                        (int(tab_w * 0.10), int(tab_h * 0.10)))
    img.alpha_composite(tab, (int((w - tab_w) / 2), int(-tab_h * 0.10) + pad))
    # 角落花饰
    for (fx, fy, fr, col, rot) in [(0.10, 0.12, 0.075, C.ROSE, 0.2), (0.90, 0.12, 0.065, C.PEACH, 1.1),
                                   (0.10, 0.88, 0.06, C.LILAC, 2.0), (0.90, 0.88, 0.07, C.HONEY, 0.6)]:
        fl = C.flower_img(int(min(w, h) * fr), col, (255, 246, 226), 5, rot)
        img.alpha_composite(fl, (int(w * fx - fl.width / 2), int(h * fy - fl.height / 2)))
    return name, np.asarray(img).astype(np.float32)

# ---------- 3. 看广告领奖励（激励按钮） ----------
def reward_button():
    """沿原 alpha 轮廓填充，文字放在主体区域（避开顶部挂耳）"""
    name = "修改侧边栏按钮图标 (1).png"
    orig = load(name); w, h = orig.size
    arr = np.asarray(orig)
    alpha = arr[:, :, 3].copy()
    # 主体起始行：alpha 宽度突破 60% 的第一行
    cov = (alpha > 32).sum(axis=1) / float(w)
    body = int(np.argmax(cov > 0.60)) or int(h * 0.18)
    panel = C.render_panel_arr(alpha, (w, h), C.PAPER, seed=23)
    img = Image.fromarray(panel.astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    body_h = h - body
    t1 = C.text_sticker("看花语", w * 0.58, body_h * 0.30, C.DEEP, (255, 251, 245), 0)
    t2 = C.text_sticker("领花礼", w * 0.62, body_h * 0.33, C.ROSE, (255, 251, 245), 0)
    img.alpha_composite(t1, (int(w * 0.21), int(body + body_h * 0.10)))
    img.alpha_composite(t2, (int(w * 0.19), int(body + body_h * 0.42)))
    for i, (fx, col, fr) in enumerate([(0.10, C.PEACH, 0.06), (0.28, C.LILAC, 0.045),
                                      (0.72, C.HONEY, 0.045), (0.90, C.PEACH, 0.06)]):
        fl = C.flower_img(int(w * fr), col, (255, 246, 226), 5, i)
        img.alpha_composite(fl, (int(w * fx - fl.width / 2), int(h - body_h * 0.16)))
    return name, np.asarray(img).astype(np.float32)

# ---------- 4. 侧边栏按钮圆底 ----------
def sidebar_round():
    name = "修改侧边栏按钮图标.png"
    orig = load(name); w, h = orig.size
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([0, 0, w - 1, h - 1], fill=(255, 250, 242, 255))
    d.ellipse([w * 0.045, h * 0.045, w * 0.955, h * 0.955], outline=tuple(C.ROSE) + (255,), width=max(4, int(w * 0.028)))
    d.ellipse([w * 0.10, h * 0.10, w * 0.90, h * 0.90], outline=tuple(C.GOLD) + (230,), width=max(2, int(w * 0.010)))
    for i in range(3):
        y = h * (0.36 + i * 0.14)
        d.line([(w * 0.32, y), (w * 0.68, y)], fill=tuple(C.DEEP) + (255,), width=max(6, int(w * 0.035)))
    for k, (fx, fy, fr, col) in enumerate([(0.16, 0.20, 0.075, C.ROSE), (0.84, 0.24, 0.06, C.PEACH),
                                          (0.18, 0.80, 0.055, C.LILAC), (0.82, 0.77, 0.07, C.HONEY)]):
        fl = C.flower_img(int(w * fr), col, (255, 246, 226), 5, k)
        img.alpha_composite(fl, (int(w * fx - fl.width / 2), int(h * fy - fl.height / 2)))
    return name, np.asarray(img).astype(np.float32)

# ---------- 5/6. 领取按钮 / 通用按钮 ----------
def pill(name, color, seed):
    orig = load(name); w, h = orig.size
    alpha = np.asarray(orig)[:, :, 3].copy()
    arr = wc((w, h), color, seed, amp=0.05)
    # 顶部高光
    n = max(2, int(h * 0.45))
    hl = np.linspace(1.18, 1.0, n, dtype=np.float32)[:, None, None]
    arr[:n] = np.clip(arr[:n] * hl, 0, 255)
    ring = (C.edge_ring(alpha, max(2, int(min(w, h) * 0.05))) / 255.0)[..., None]
    arr = arr * (1 - ring * 0.8) + np.array(C.GOLD, dtype=np.float32) * ring * 0.8
    rgb = C.bevel(arr, alpha, 0.7)
    # 两端小花
    img = Image.fromarray(np.dstack([rgb, alpha.astype(np.float32)]).astype(np.uint8), "RGBA")
    for fx, col in [(0.06, (255, 255, 255)), (0.94, (255, 255, 255))]:
        fl = C.flower_img(max(6, int(h * 0.30)), col, (255, 240, 210), 5, fx)
        fl.putalpha(fl.getchannel("A").point(lambda v: int(v * 0.55)))
        img.alpha_composite(fl, (int(w * fx - fl.width / 2), int(h * 0.5 - fl.height / 2)))
    return name, np.asarray(img).astype(np.float32)

if __name__ == "__main__":
    jobs = [sidebar_toggle_icon(), sidebar_panel(), reward_button(), sidebar_round(),
            pill("领取按钮.png", C.ROSE, 31), pill("按钮.png", C.SAGE, 37)]
    for name, arr in jobs:
        save(name, arr)
    print("adsdk done")
