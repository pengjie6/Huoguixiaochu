# -*- coding: utf-8 -*-
"""
花间漫拾甜香 —— 全量换皮生成器 v5
- 水彩花卉 / 奶油纸感 / 玫瑰金描边 / 花瓣点缀
- 全部程序化，0 AI 消耗
- 每张图做「平均亮度对齐」，保证原有白色文字依然可读
- 只覆盖已使用图片，保留 .meta 与原始尺寸/通道
"""
import os, json, math, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

WB = r"D:/unitystudy/project/huoguixiaochu/.workbuddy"
ROOT = r"D:/unitystudy/project/huoguixiaochu/Assets"
BACKUP = os.path.join(WB, "backup_ui")
PREVIEW = os.path.join(WB, "preview5")
FONT = r"C:/Windows/Fonts/msyhbd.ttc"
DRY = "--write" not in sys.argv
LIMIT = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--limit=")), 10**9))
ONLY = next((a.split("=")[1] for a in sys.argv if a.startswith("--only=")), None)

def font(sz):
    return ImageFont.truetype(FONT, max(6, int(sz)))

# ---------------- 调色板：花间漫拾甜香 ----------------
ROSE = (234, 126, 148)
DEEP = (176, 68, 92)
BLUSH = (247, 197, 205)
PEACH = (250, 186, 148)
SAGE = (150, 192, 142)
HONEY = (240, 190, 104)
PERI = (152, 176, 228)
LILAC = (194, 166, 216)
CREAM = (255, 246, 234)
PAPER = (255, 250, 242)
STONE = (201, 190, 184)
GOLD = (211, 160, 84)
INK = (122, 75, 90)
LEAF = (128, 165, 122)

TILE = {"green": PEACH, "coral": ROSE, "lemon": HONEY, "sky": PERI,
        "lavender": LILAC, "peach": PEACH, "gray": STONE, "cream": CREAM}

def seed_of(s):
    return abs(hash(s)) % (2**31)

# ---------------- 基础工具 ----------------
def load_orig(rel):
    p = os.path.join(BACKUP, rel.replace("/", os.sep))
    return Image.open(p).convert("RGBA")

def cur_path(rel):
    return os.path.join(ROOT, rel.replace("/", os.sep))

def mean_luma(arr, alpha):
    m = alpha > 8
    if m.sum() < 10:
        return None
    rgb = arr[..., :3]
    l = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    return float(l[m].mean())

def match_luma(arr, alpha, target, lo=0.82, hi=1.18):
    rgb = arr[..., :3] if arr.ndim == 3 else arr
    if target is None:
        return rgb
    cur = mean_luma(arr, alpha)
    if not cur or cur < 1:
        return rgb
    k = min(hi, max(lo, target / cur))
    return np.clip(rgb * k, 0, 255)

def wc(size, color, seed, amp=0.11, blur_ratio=0.02):
    """水彩晕染底色"""
    w, h = size
    rng = np.random.default_rng(seed % (2**31))
    base = np.array(color, dtype=np.float32)
    sw, sh = max(6, w // 14), max(6, h // 14)
    n = rng.normal(0, 1, (sh, sw)).astype(np.float32)
    n = (n - n.min()) / (float(np.ptp(n)) + 1e-6)
    ni = Image.fromarray((n * 255).astype(np.uint8), "L").resize((w, h), Image.BICUBIC)
    ni = ni.filter(ImageFilter.GaussianBlur(max(2, int(min(w, h) * blur_ratio))))
    nn = np.asarray(ni).astype(np.float32) / 255.0 - 0.5
    arr = base[None, None, :] * (1.0 + nn[..., None] * amp * 2)
    grad = np.linspace(1.05, 0.95, h, dtype=np.float32)[:, None, None]
    arr = np.clip(arr * grad, 0, 255)
    # 纸纹
    grain = rng.normal(0, 2.0, (h, w, 1)).astype(np.float32)
    return np.clip(arr + grain, 0, 255)

def edge_ring(alpha, width_px):
    """沿 alpha 轮廓内侧生成描边蒙版"""
    a = Image.fromarray(alpha.astype(np.uint8), "L")
    er = a
    remain = int(width_px)
    while remain > 0:
        k = 9 if remain >= 4 else (2 * remain + 1)
        er = er.filter(ImageFilter.MinFilter(k))
        remain -= 4 if remain >= 4 else remain
    return np.clip(alpha.astype(np.int16) - np.asarray(er).astype(np.int16), 0, 255).astype(np.float32)

def bevel(rgb, alpha, strength=1.3, sigma_div=30):
    a_img = Image.fromarray(alpha.astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(max(2, min(alpha.shape) // sigma_div)))
    b = np.asarray(a_img).astype(np.float32) / 255.0
    gx = np.roll(b, 1, axis=1) - np.roll(b, -1, axis=1)
    gy = np.roll(b, 1, axis=0) - np.roll(b, -1, axis=0)
    shade = 1.0 + strength * (gx + gy) + 0.30 * (b - alpha.astype(np.float32) / 255.0)
    shade = np.clip(shade, 0.62, 1.34)[..., None]
    return np.clip(rgb * shade, 0, 255)

def flower_img(px, petal, center, petals=5, rot=0.0, ss=3):
    px = max(3, int(px))
    S = px * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = S / 2.0
    R = S / 2.0 * 0.92
    for i in range(petals):
        a = rot + i * 2 * math.pi / petals
        pxx, pyy = c + math.cos(a) * R * 0.52, c + math.sin(a) * R * 0.52
        d.ellipse([pxx - R * 0.46, pyy - R * 0.46, pxx + R * 0.46, pyy + R * 0.46], fill=petal + (255,))
    d.ellipse([c - R * 0.30, c - R * 0.30, c + R * 0.30, c + R * 0.30], fill=center + (255,))
    return img.resize((px, px), Image.LANCZOS)

def leaf_img(px, color, rot=35, ss=3):
    px = max(4, int(px))
    S = px * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([S * 0.28, S * 0.08, S * 0.72, S * 0.92], fill=color + (255,))
    img = img.rotate(rot, resample=Image.BICUBIC, expand=False)
    return img.resize((px, px), Image.LANCZOS)

def scatter_flowers(img, areas, color_main, count, rmin, rmax, alpha=210, with_leaves=True, clusters=4):
    """按簇散布花朵，更像自然花丛"""
    w, h = img.size
    rng = random.Random(seed_of(str(areas) + str(count) + str(color_main)))
    shade = [color_main,
             tuple(min(255, int(c * 1.10)) for c in color_main),
             tuple(max(0, int(c * 0.88)) for c in color_main)]
    area = areas[0] if (isinstance(areas, list) and len(areas[0]) == 4) else (0, 0, w, h)
    x0, y0, x1, y1 = area
    centres = [(rng.uniform(x0, x1), rng.uniform(y0, y1)) for _ in range(max(1, clusters))]
    for i in range(count):
        ccx, ccy = centres[i % len(centres)]
        spread = max(rmin * 2, (x1 - x0) / max(2.0, clusters * 1.6))
        for _try in range(14):
            cx = min(max(ccx + rng.gauss(0, spread * 0.45), x0), x1)
            cy = min(max(ccy + rng.gauss(0, spread * 0.35), y0), y1)
            r = rng.randint(rmin, rmax)
            if cx - r < 0 or cx + r > w or cy - r < 0 or cy + r > h:
                continue
            col = rng.choice(shade)
            if with_leaves and rng.random() < 0.5:
                lf = leaf_img(int(r * 1.15), LEAF, rng.uniform(10, 170))
                img.alpha_composite(lf, (int(cx - r * 0.25), int(cy + r * 0.30)))
            fl = flower_img(r, col, HONEY, petals=rng.choice([5, 5, 6, 5]), rot=rng.uniform(0, 1.2))
            fl.putalpha(fl.getchannel("A").point(lambda v: int(v * alpha / 255)))
            img.alpha_composite(fl, (int(cx - r / 2), int(cy - r / 2)))
            break
    return img

def text_sticker(text, w, h, fill, stroke, rot=0, stroke_ratio=0.09, shadow=True):
    w, h = int(w), int(h)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    lo, hi, best = 8, max(h * 2, 24), 8
    while lo <= hi:
        mid = (lo + hi) // 2
        f = font(mid)
        sw = max(2, int(mid * stroke_ratio))
        bbox = d.textbbox((0, 0), text, font=f, stroke_width=sw)
        if bbox[2] - bbox[0] <= w * 0.92 and bbox[3] - bbox[1] <= h * 0.86:
            best = mid; lo = mid + 1
        else:
            hi = mid - 1
    f = font(best)
    sw = max(2, int(best * stroke_ratio))
    bbox = d.textbbox((0, 0), text, font=f, stroke_width=sw)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = (w - tw) // 2 - bbox[0]; y = (h - th) // 2 - bbox[1]
    if shadow:
        d.text((x + sw * 0.7, y + sw * 0.9), text, font=f, fill=(110, 60, 75, 120),
               stroke_width=sw, stroke_fill=(110, 60, 75, 120))
    d.text((x, y), text, font=f, fill=fill + (255,), stroke_width=sw, stroke_fill=stroke + (255,))
    if rot:
        img = img.rotate(rot, resample=Image.BICUBIC, expand=False)
    return img

# ---------------- 各类渲染 ----------------
def grad_map(rgb, c_dark, c_mid, c_light):
    """按亮度做三色渐变映射：保留原图明暗结构，只换配色"""
    l = (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]) / 255.0
    l = np.clip(l, 0, 1)[..., None]
    cd = np.array(c_dark, dtype=np.float32); cm = np.array(c_mid, dtype=np.float32); cl = np.array(c_light, dtype=np.float32)
    low = cd + (cm - cd) * (l / 0.5)
    high = cm + (cl - cm) * ((l - 0.5) / 0.5)
    return np.where(l < 0.5, low, high)

def render_bouquet(rel):
    """横幅类插画：奶油底 + 花束（替代原来的金币堆/宝箱堆）"""
    orig = load_orig(rel)
    w, h = orig.size
    alpha = np.asarray(orig)[:, :, 3].copy()
    base = wc((w, h), (255, 238, 230), seed_of(rel), amp=0.06, blur_ratio=0.05)
    img = Image.fromarray(base.astype(np.uint8), "RGB").convert("RGBA")
    rng = random.Random(seed_of(rel))
    # 光晕
    gm = Image.new("L", (w, h), 0)
    ImageDraw.Draw(gm).ellipse([w * .12, h * .05, w * .88, h * .95], fill=120)
    gm = gm.filter(ImageFilter.GaussianBlur(max(6, min(w, h) // 12)))
    warm = Image.new("RGBA", (w, h), (255, 247, 234, 255)); warm.putalpha(gm.point(lambda v: int(v * 0.7)))
    img.alpha_composite(warm)
    # 叶片基底
    for k in range(7):
        a = math.pi * (0.08 + 0.14 * k)
        lf = leaf_img(int(min(w, h) * rng.uniform(0.28, 0.40)), LEAF, rng.uniform(0, 180))
        lf.putalpha(lf.getchannel("A").point(lambda v: int(v * 0.85)))
        img.alpha_composite(lf, (int(w * .5 + math.cos(a) * w * .18 - lf.width / 2),
                                 int(h * .58 + math.sin(a) * h * .22 - lf.height / 2)))
    # 主花
    for k, (fx, fy, fr, col) in enumerate([(0.50, 0.46, 0.30, ROSE), (0.30, 0.55, 0.22, PEACH),
                                          (0.70, 0.55, 0.22, LILAC), (0.40, 0.35, 0.18, (255, 255, 255)),
                                          (0.62, 0.34, 0.18, HONEY), (0.20, 0.42, 0.15, HONEY),
                                          (0.80, 0.42, 0.15, ROSE)]):
        fl = flower_img(int(min(w, h) * fr), col, (255, 246, 220), 5, k * 0.7)
        img.alpha_composite(fl, (int(w * fx - fl.width / 2), int(h * fy - fl.height / 2)))
    # 星星点缀
    d = ImageDraw.Draw(img, "RGBA")
    for _ in range(5):
        xx, yy = rng.uniform(w * .08, w * .92), rng.uniform(h * .10, h * .90)
        rr = min(w, h) * rng.uniform(0.008, 0.018)
        d.ellipse([xx - rr, yy - rr, xx + rr, yy + rr], fill=(240, 200, 140, 210))
    return np.dstack([np.asarray(img.convert("RGB")).astype(np.float32), alpha.astype(np.float32)])

def render_structure(rel):
    """保留原结构（如转盘扇区线）的染色：玫瑰金/丁香调，线条保留"""
    orig = load_orig(rel)
    w, h = orig.size
    oarr = np.asarray(orig).astype(np.float32)
    alpha = oarr[:, :, 3].copy()
    rgb = grad_map(oarr[..., :3], (168, 96, 74), (236, 160, 150), (255, 248, 236))
    # 扇形线上加一点金
    ring = (edge_ring(alpha, max(1, int(min(w, h) * 0.006))) / 255.0)[..., None]
    rgb = rgb * (1 - ring * 0.25) + np.array(GOLD, dtype=np.float32) * ring * 0.25
    # 中心小花
    img = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), alpha]).astype(np.uint8), "RGBA")
    fr = max(8, int(min(w, h) * 0.16))
    fl = flower_img(fr, ROSE, (255, 248, 232), 6, 0.3)
    img.alpha_composite(fl, (int(w / 2 - fr / 2), int(h / 2 - fr / 2)))
    return np.asarray(img).astype(np.float32)

def render_panel(rel, tile, strength=1.0):
    """通用面板/按钮/条：水彩底色 + 金色内描边 + 四角花饰（切图安全）"""
    orig = load_orig(rel)
    w, h = orig.size
    alpha = np.asarray(orig)[:, :, 3].copy()
    if tile == "cream" and min(w, h) <= 160 and (alpha > 32).mean() < 0.55:
        oarr = np.asarray(orig).astype(np.float32)
        rgb = grad_map(oarr[..., :3], (150, 90, 70), (222, 158, 96), (255, 246, 226))
        return np.dstack([np.clip(rgb, 0, 255), alpha.astype(np.float32)])
    base = TILE.get(tile, CREAM)
    arr = wc((w, h), base, seed_of(rel), amp=0.06 if base != CREAM else 0.04, blur_ratio=0.035)
    # 顶部柔光（9宫格拉伸也安全）
    if h > 24:
        n = max(2, int(h * 0.45))
        hl = np.linspace(1.16, 1.0, n, dtype=np.float32)[:, None, None]
        arr[:n] = np.clip(arr[:n] * hl, 0, 255)
    # 四角花饰：只落在 9 宫格保留区内，避免中段拉伸变形
    if min(w, h) >= 40:
        img = Image.fromarray(np.dstack([arr, alpha]).astype(np.uint8), "RGBA")
        cr = int(min(w, h) * 0.13)
        areas = [(2, 2, cr, cr), (w - cr, 2, w - 2, cr), (2, h - cr, cr, h - 2), (w - cr, h - cr, w - 2, h - 2)]
        r = max(4, int(min(w, h) * 0.075))
        for i, (x0, y0, x1, y1) in enumerate(areas):
            if i in (2, 3) and h < 60:
                continue
            fl = flower_img(r, (255, 255, 255), (255, 246, 232), 5, i * 0.7)
            fl.putalpha(fl.getchannel("A").point(lambda v: int(v * 0.75)))
            img.alpha_composite(fl, (int((x0 + x1) / 2 - r / 2), int((y0 + y1) / 2 - r / 2)))
        arr = np.asarray(img.convert("RGB")).astype(np.float32)
    # 金色内描边
    if min(w, h) > 26:
        gw = max(1, int(min(w, h) * 0.035))
        ring = (edge_ring(alpha, gw) / 255.0)[..., None]
        arr = arr * (1 - ring * 0.75) + np.array(GOLD, dtype=np.float32) * ring * 0.75
    if min(w, h) > 150:
        yy, xx = np.mgrid[0:h, 0:w]
        rr = np.sqrt(((xx - w * 0.34) / max(1, w * 0.5)) ** 2 + ((yy - h * 0.30) / max(1, h * 0.5)) ** 2)
        shine = np.clip(1.0 - rr, 0, 1) ** 2 * 26
        arr = np.clip(arr + shine[..., None], 0, 255)
    rgb = bevel(arr, alpha, strength * 0.8)
    return np.dstack([rgb, alpha.astype(np.float32)])

def render_panel_arr(alpha, size, color, seed, strength=1.0, corner_flowers=False):
    """用给定 alpha 轮廓渲染面板（供外部复用）"""
    w, h = size
    alpha = alpha.astype(np.float32)
    arr = wc((w, h), color, seed, amp=0.05, blur_ratio=0.035)
    if h > 24:
        n = max(2, int(h * 0.45))
        hl = np.linspace(1.16, 1.0, n, dtype=np.float32)[:, None, None]
        arr[:n] = np.clip(arr[:n] * hl, 0, 255)
    if min(w, h) > 26:
        gw = max(1, int(min(w, h) * 0.035))
        ring = (edge_ring(alpha, gw) / 255.0)[..., None]
        arr = arr * (1 - ring * 0.75) + np.array(GOLD, dtype=np.float32) * ring * 0.75
    rgb = bevel(arr, alpha, strength * 0.8)
    return np.dstack([rgb, alpha])

def render_icon(rel):
    """图标：保留原有明暗雕刻感，改为「玫瑰金 / 奶油」配色"""
    orig = load_orig(rel)
    w, h = orig.size
    oarr = np.asarray(orig).astype(np.float32)
    alpha = oarr[:, :, 3].copy()
    rgb = grad_map(oarr[..., :3], (188, 88, 110), (226, 132, 152), (255, 248, 236))
    # 边缘加一道深玫瑰轮廓，增强可读性
    if min(w, h) > 24:
        ring = (edge_ring(alpha, max(1, int(min(w, h) * 0.03))) / 255.0)[..., None]
        rgb = rgb * (1 - ring * 0.45) + np.array(DEEP, dtype=np.float32) * ring * 0.45
    return np.dstack([np.clip(rgb, 0, 255), alpha])


def render_bg(rel, mode="garden"):
    """全屏/大幅背景：水彩花园"""
    orig = load_orig(rel)
    w, h = orig.size
    alpha = np.asarray(orig)[:, :, 3].copy()
    rng = random.Random(seed_of(rel))
    top = np.array([255, 243, 236], dtype=np.float32)
    midc = np.array([252, 222, 220], dtype=np.float32)
    bot = np.array([214, 231, 208], dtype=np.float32)
    ys = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    arr = np.where(ys < 0.55, top + (midc - top) * (ys / 0.55), midc + (bot - midc) * ((ys - 0.55) / 0.45))
    arr = np.repeat(arr, w, axis=1)
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    # 柔和暖光晕（alpha 单独模糊，避免边缘发灰）
    cx, cy = int(w * 0.5), int(h * 0.15)
    rr = int(min(w, h) * 0.34)
    gm = Image.new("L", (w, h), 0)
    ImageDraw.Draw(gm).ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=110)
    gm = gm.filter(ImageFilter.GaussianBlur(max(14, min(w, h) // 9)))
    warm = Image.new("RGBA", (w, h), (255, 250, 236, 255))
    warm.putalpha(gm)
    img.alpha_composite(warm)
    gd2 = ImageDraw.Draw(img, "RGBA")
    sr = int(min(w, h) * 0.05)
    gd2.ellipse([cx - sr, cy - sr, cx + sr, cy + sr], fill=(255, 249, 232, 190))
    # 远山/花田
    d = ImageDraw.Draw(img, "RGBA")
    for i, (col, base_y, amp) in enumerate([((206, 226, 202, 190), int(h * 0.60), int(h * 0.05)),
                                            ((176, 205, 172, 210), int(h * 0.76), int(h * 0.04))]):
        pts = [(0, h)]
        for x in range(0, w + 1, max(8, w // 24)):
            pts.append((x, base_y + int(math.sin(x / max(1.0, w) * math.pi * 2.4 + i) * amp)))
        pts.append((w, h))
        d.polygon(pts, fill=col)
    img = img.filter(ImageFilter.GaussianBlur(max(2, min(w, h) // 150)))
    # 花丛（近处密集、远处稀疏）
    scatter_flowers(img, [(0, int(h * 0.52), w, int(h * 0.82))], BLUSH, max(8, int(w * h / 150000)),
                    int(min(w, h) * 0.025), int(min(w, h) * 0.05))
    scatter_flowers(img, [(0, int(h * 0.66), w, h)], ROSE, max(12, int(w * h / 78000)),
                    int(min(w, h) * 0.035), int(min(w, h) * 0.085))
    scatter_flowers(img, [(0, int(h * 0.72), w, h)], (255, 255, 255), max(8, int(w * h / 140000)),
                    int(min(w, h) * 0.02), int(min(w, h) * 0.05))
    # 顶部垂挂花枝（左右两角）
    img = _hanging_branch(img, left=True)
    img = _hanging_branch(img, left=False)
    # 飘落花瓣
    for _ in range(max(6, int(w * h / 200000))):
        px, py = rng.randint(0, w - 1), rng.randint(0, h - 1)
        r = rng.randint(max(3, int(min(w, h) * 0.007)), max(5, int(min(w, h) * 0.017)))
        pf = flower_img(r, BLUSH, (255, 240, 225), petals=5, rot=rng.uniform(0, 1.5))
        pf.putalpha(pf.getchannel("A").point(lambda v: int(v * 0.75)))
        img.alpha_composite(pf, (px, py))
    arr = np.asarray(img.convert("RGB")).astype(np.float32)
    return np.dstack([arr, alpha.astype(np.float32)])

def _hanging_branch(img, left=True, n=6):
    """背景角落花簇（无硬茎，纯柔和花团）"""
    w, h = img.size
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    rng = random.Random(7 if left else 11)
    ax = w * (0.02 if left else 0.98)
    for i in range(n):
        t = i / (n - 1)
        cx = ax + (1 if left else -1) * w * (0.02 + 0.20 * t)
        cy = h * (-0.02 + 0.20 * t ** 1.4)
        r = int(min(w, h) * (0.085 - 0.035 * t))
        lf = leaf_img(int(r * 1.6), LEAF, 40 if left else 140)
        lf.putalpha(lf.getchannel("A").point(lambda v: int(v * 0.85)))
        layer.alpha_composite(lf, (int(cx - r * 0.3), int(cy - r * 0.2)))
        lf2 = leaf_img(int(r * 1.3), LEAF, 110 if left else 70)
        lf2.putalpha(lf2.getchannel("A").point(lambda v: int(v * 0.7)))
        layer.alpha_composite(lf2, (int(cx - r * 1.1), int(cy + r * 0.3)))
        fl = flower_img(r, [ROSE, BLUSH, (255, 255, 255), PEACH, LILAC][i % 5], (255, 246, 226), 5, i * 0.9)
        layer.alpha_composite(fl, (int(cx - r / 2), int(cy - r * 0.4)))
    img.alpha_composite(layer)
    return img

def floral_pattern(size, color, seed, scale=None, contrast=0.42):
    """可平铺的花卉图案（3D 贴图用）：大朵花 + 深浅两色 + 叶片"""
    w, h = size
    sc = scale or max(64, min(w, h) // 5)
    rng = random.Random(seed)
    base = tuple(int(c + (255 - c) * 0.30) for c in color)
    tile = Image.new("RGB", (sc, sc), base)
    ta = np.asarray(tile).astype(np.float32)
    ns = np.random.default_rng(seed % (2**31)).normal(0, 2.2, (sc, sc, 1))
    tile = Image.fromarray(np.clip(ta + ns, 0, 255).astype(np.uint8), "RGB")
    rng = random.Random(seed)
    # 2x2 区域布花，保证跨边界平铺无缝
    big = Image.new("RGBA", (sc * 2, sc * 2), (0, 0, 0, 0))
    accent = [color, tuple(int(c * 0.88) for c in color),
              (252, 244, 232), tuple(int(c + (255 - c) * 0.55) for c in color)]
    fr = int(sc * 0.32)
    for gy in range(2):
        for gx in range(2):
            cx = gx * sc + sc * 0.5 + rng.uniform(-sc * .05, sc * .05)
            cy = gy * sc + sc * 0.5 + rng.uniform(-sc * .05, sc * .05)
            for k in range(3):
                a = rng.uniform(0, 6.28)
                lf = leaf_img(int(fr * 0.85), tuple(max(0, int(c * 0.72)) for c in LEAF), rng.uniform(0, 180))
                lf.putalpha(lf.getchannel("A").point(lambda v: int(v * min(1.0, contrast * 1.1))))
                big.alpha_composite(lf, (int(cx - fr / 2 + math.cos(a) * fr * 0.55),
                                         int(cy - fr / 2 + math.sin(a) * fr * 0.55)))
            pc = accent[(gx + gy * 2) % len(accent)]
            fl = flower_img(fr, pc, (255, 250, 240), 5, rng.uniform(0, 1.2))
            fl.putalpha(fl.getchannel("A").point(lambda v: int(v * min(1.0, contrast + 0.55))))
            big.alpha_composite(fl, (int(cx - fr / 2), int(cy - fr / 2)))
            sr = int(fr * 0.52)
            sf = flower_img(sr, accent[(gx + gy + 1) % len(accent)], (255, 250, 240), 6, rng.uniform(0, 1.2))
            sf.putalpha(sf.getchannel("A").point(lambda v: int(v * min(1.0, contrast * 1.05))))
            big.alpha_composite(sf, (int(cx + fr * 0.60), int(cy - fr * 0.10)))
    tile = tile.convert("RGBA")
    # 2x2 区域布花，保证跨边界平铺无缝
    big = Image.new("RGBA", (sc * 2, sc * 2), (0, 0, 0, 0))
    accent = [color, tuple(min(255, int(c + (255 - c) * 0.28)) for c in color),
              (250, 240, 228), tuple(max(0, int(c * 0.82)) for c in color)]
    fr = int(sc * 0.30)
    for gy in range(2):
        for gx in range(2):
            cx = gx * sc + sc * 0.5 + rng.uniform(-sc * .05, sc * .05)
            cy = gy * sc + sc * 0.5 + rng.uniform(-sc * .05, sc * .05)
            for k in range(3):
                a = rng.uniform(0, 6.28)
                lf = leaf_img(int(fr * 0.85), tuple(max(0, int(c * 0.7)) for c in LEAF), rng.uniform(0, 180))
                lf.putalpha(lf.getchannel("A").point(lambda v: int(v * contrast * 0.85)))
                big.alpha_composite(lf, (int(cx - fr / 2 + math.cos(a) * fr * 0.55),
                                         int(cy - fr / 2 + math.sin(a) * fr * 0.55)))
            pc = accent[(gx + gy * 2) % len(accent)]
            fl = flower_img(fr, pc, (255, 250, 240), 5, rng.uniform(0, 1.2))
            fl.putalpha(fl.getchannel("A").point(lambda v: int(v * min(1.0, contrast + 0.55))))
            big.alpha_composite(fl, (int(cx - fr / 2), int(cy - fr / 2)))
            sr = int(fr * 0.55)
            sf = flower_img(sr, accent[(gx + gy + 1) % len(accent)], (255, 250, 240), 6, rng.uniform(0, 1.2))
            sf.putalpha(sf.getchannel("A").point(lambda v: int(v * contrast * 0.9)))
            big.alpha_composite(sf, (int(cx + fr * 0.55), int(cy - fr * 0.15)))
    tile.alpha_composite(big.crop((0, 0, sc, sc)))
    canvas = Image.new("RGBA", (w, h))
    for y in range(0, h, sc):
        for x in range(0, w, sc):
            canvas.paste(tile, (x, y))
    return canvas

def product_pack(rel, w, h):
    """商品包装贴图：奶油纸盒 + 花束插画 + 品牌字条"""
    rng = random.Random(seed_of(rel))
    hues = [(ROSE, (206, 84, 112)), (PEACH, (206, 118, 78)), (LILAC, (150, 112, 176)),
            (HONEY, (196, 142, 52)), (PERI, (100, 132, 186))]
    main, accent = hues[abs(hash(rel)) % len(hues)]
    base = tuple(int(c + (255 - c) * 0.80) for c in main)
    arr = wc((w, h), base, seed_of(rel), amp=0.05, blur_ratio=0.06)
    img = Image.fromarray(arr.astype(np.uint8), "RGB").convert("RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    # 内细框
    m = int(min(w, h) * 0.05)
    d.rectangle([m, m, w - m, h - m], outline=tuple(GOLD) + (170,), width=max(2, int(min(w, h) * 0.008)))
    # 花束
    cx, cy = w * 0.5, h * 0.56
    for k in range(6):
        a = -math.pi / 2 + (k - 2.5) * 0.42
        dist = min(w, h) * rng.uniform(0.10, 0.19)
        fx, fy = cx + math.cos(a) * dist, cy + math.sin(a) * dist * 0.85
        lf = leaf_img(int(min(w, h) * 0.14), LEAF, rng.uniform(0, 180))
        img.alpha_composite(lf, (int(cx + math.cos(a) * dist * 0.7), int(cy + math.sin(a) * dist * 0.55)))
        fl = flower_img(int(min(w, h) * rng.uniform(0.14, 0.20)),
                        [main, accent, (255, 255, 255)][k % 3], (255, 246, 220), 5, rng.uniform(0, 1.2))
        img.alpha_composite(fl, (int(fx - fl.width / 2), int(fy - fl.height / 2)))
    # 包装带 + 品名
    band_h = int(h * 0.14)
    band = Image.new("RGBA", (int(w * 0.86), band_h), (0, 0, 0, 0))
    bd = ImageDraw.Draw(band, "RGBA")
    bd.rounded_rectangle([0, 0, band.width, band.height], radius=band_h // 3, fill=tuple(main) + (245,))
    band.alpha_composite(text_sticker("花间", band.width * 0.42, band_h * 0.72, (255, 250, 242), accent, 0),
                         (int(band.width * 0.05), int(band_h * 0.14)))
    band.alpha_composite(text_sticker("甜香", band.width * 0.34, band_h * 0.62, (255, 250, 242), accent, 0),
                         (int(band.width * 0.55), int(band_h * 0.20)))
    img.alpha_composite(band, (int(w * 0.07), int(h * 0.10)))
    # 底部小字
    sub = text_sticker("· 鲜花满满 ·", w * 0.56, h * 0.075, accent, (255, 250, 242), 0, stroke_ratio=0.06)
    img.alpha_composite(sub, (int(w * 0.22), int(h * 0.83)))
    return np.asarray(img).astype(np.float32)

FLOWER_TINTS = [((226, 118, 142), (252, 226, 230)),   # 玫瑰粉
               ((243, 160, 118), (253, 233, 220)),    # 蜜桃橙
               ((188, 156, 214), (243, 234, 250)),    # 丁香紫
               ((146, 190, 140), (231, 244, 226)),    # 鼠尾草绿
               ((238, 186, 96), (252, 240, 214)),     # 蜜金
               ((150, 176, 226), (230, 238, 252))]    # 雾蓝

def render_atlas(rel):
    """UV 图集类 3D 贴图：按花色重染 + 花卉图案（每件不同颜色）"""
    orig = load_orig(rel)
    w, h = orig.size
    alpha = np.asarray(orig)[:, :, 3].copy()
    main, light = FLOWER_TINTS[abs(hash(rel)) % len(FLOWER_TINTS)]
    dark = tuple(int(c * 0.72) for c in main)
    oarr = np.asarray(orig).astype(np.float32)
    tinted = grad_map(oarr[..., :3], dark, main, light)
    pat = floral_pattern((w, h), light, seed_of(rel), contrast=0.72)
    parr = np.asarray(pat.convert("RGB")).astype(np.float32)
    arr = np.clip(tinted * 0.40 + parr * 0.78, 0, 243)
    return np.dstack([arr, alpha.astype(np.float32)])

def render_ware(rel, idx=0):
    """3D 商品贴图：包装类画花束，UV 图集类做花卉染色"""
    orig = load_orig(rel)
    w, h = orig.size
    alpha = np.asarray(orig)[:, :, 3].copy()
    name = os.path.basename(rel).lower()
    is_pack = name.startswith(("p2_", "p5_", "p7_")) or "shop_model" in name or "envelope" in name
    if is_pack:
        arr = product_pack(rel, w, h)[..., :3]
    else:
        return render_atlas(rel)
    return np.dstack([np.clip(arr, 0, 255), alpha.astype(np.float32)])

def render_texture(rel):
    """场景/家具 3D 贴图"""
    orig = load_orig(rel)
    w, h = orig.size
    alpha = np.asarray(orig)[:, :, 3].copy()
    name = os.path.basename(rel).lower()
    if "background_1" in rel.lower():      # 房间墙面：奶油墙 + 花卉壁纸 + 护墙板
        img = floral_pattern((w, h), (250, 228, 222), seed_of(rel), scale=max(72, w // 4), contrast=0.34)
        d = ImageDraw.Draw(img, "RGBA")
        d.rectangle([0, int(h * 0.80), w, h], fill=(243, 222, 212, 235))  # 护墙板
        for k in range(3):
            x = w * (0.22 + k * 0.28)
            d.line([(x, int(h * 0.80)), (x, h)], fill=(255, 248, 240, 150), width=max(2, w // 60))
        d.line([0, int(h * 0.80), w, int(h * 0.80)], fill=tuple(GOLD) + (170,), width=max(2, h // 100))
    elif "shelve" in name:          # 货架：奶油白烤漆 + 细腻竖纹
        img = Image.new("RGBA", (w, h), (250, 242, 232, 255))
        rng = random.Random(seed_of(rel))
        d = ImageDraw.Draw(img, "RGBA")
        for i in range(30):
            x = rng.randint(0, w)
            c = (236, 222, 206, rng.randint(40, 95))
            d.line([(x, 0), (x + rng.randint(-3, 3), h)], fill=c, width=rng.randint(1, max(2, w // 120)))
        img = img.filter(ImageFilter.GaussianBlur(1.0))
        d = ImageDraw.Draw(img, "RGBA")
        for k in range(5):          # 淡淡的花纹浮雕
            cx, cy = rng.randint(int(w * .08), int(w * .92)), rng.randint(int(h * .08), int(h * .92))
            r = int(min(w, h) * 0.045)
            fl = flower_img(r, (240, 226, 208), (250, 240, 226), 5, k)
            img.alpha_composite(fl, (cx - r // 2, cy - r // 2))
    elif "table" in name:           # 桌面：奶油大理石
        img = Image.new("RGBA", (w, h), (252, 246, 238, 255))
        d = ImageDraw.Draw(img, "RGBA")
        rng = random.Random(seed_of(rel))
        for i in range(14):
            pts = [(x, int(h * 0.5 + math.sin(x / w * 6 + i) * h * 0.16)) for x in range(0, w + 1, max(6, w // 12))]
            d.line(pts, fill=(228, 214, 206, 90), width=max(1, h // 160))
        img = img.filter(ImageFilter.GaussianBlur(1.5))
    elif name.startswith(("p2_", "p5_", "p7_")) or "envelope" in name:
        return product_pack(rel, w, h)
    else:
        return render_atlas(rel)
    arr = np.asarray(img.convert("RGB")).astype(np.float32)
    return np.dstack([arr, alpha.astype(np.float32)])

def render_stamp(rel, number=None):
    """相册/关卡卡：奶油纸卡 + 金框 + 花架小景 + 编号"""
    orig = load_orig(rel)
    w, h = orig.size
    alpha = np.asarray(orig)[:, :, 3].copy()
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    pad = max(3, int(min(w, h) * 0.03))
    rad = int(min(w, h) * 0.11)
    paper = Image.fromarray(wc((w, h), PAPER, seed_of(rel)).astype(np.uint8), "RGB").convert("RGBA")
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([pad, pad, w - pad, h - pad], radius=rad, fill=255)
    img.paste(paper, (0, 0), mask)
    # 内景：花瓶静物画（圆角裁切）
    ix, iy = int(pad * 3.0), int(pad * 3.0)
    iw, ih = int(w - pad * 6), int(h - pad * 6)
    irad = max(3, rad - pad * 2)
    sub = Image.new("RGBA", (iw, ih), (255, 250, 244, 255))
    sd = ImageDraw.Draw(sub, "RGBA")
    for yy in range(ih):
        t = yy / max(1, ih)
        c = (int(253 - 4 * t), int(240 - 14 * t), int(236 - 26 * t), 255)
        sd.line([(0, yy), (iw, yy)], fill=c)
    sd.ellipse([-iw * .30, ih * .50, iw * 1.20, ih * 1.55], fill=(219, 233, 212, 255))   # 远坡
    sd.ellipse([iw * .66, ih * .08, iw * .88, ih * .26], fill=(255, 246, 226, 200))       # 暖光
    scatter_flowers(sub, [(0, int(ih * .52), iw, int(ih * .78))], BLUSH,
                    max(3, int(iw * ih / 30000)), max(3, int(min(iw, ih) * .045)), max(5, int(min(iw, ih) * .08)))
    # 桌面
    ty = int(ih * 0.74)
    sd.rectangle([0, ty, iw, ih], fill=(246, 233, 219, 255))
    sd.line([0, ty, iw, ty], fill=(232, 212, 192, 255), width=max(1, ih // 90))
    # 花瓶
    vw, vh = int(iw * 0.20), int(ih * 0.20)
    vx, vy = int(iw * 0.5 - vw / 2), ty - int(vh * 0.88)
    sd.polygon([(vx, vy), (vx + vw, vy), (vx + vw * 0.84, vy + vh), (vx + vw * 0.16, vy + vh)],
               fill=(255, 251, 245, 255), outline=tuple(GOLD) + (255,))
    sd.ellipse([vx - vw * .06, vy - vh * .12, vx + vw * 1.06, vy + vh * .12], fill=(255, 251, 245, 255),
               outline=tuple(GOLD) + (255,), width=max(1, w // 220))
    # 花束
    for k in range(7):
        a = -math.pi / 2 + (k - 3) * 0.38
        dist = min(iw, ih) * (0.185 + 0.03 * math.sin(k))
        fx = iw * 0.5 + math.cos(a) * dist
        fy = vy - ih * 0.02 + math.sin(a) * dist * 0.7
        lf = leaf_img(int(min(iw, ih) * 0.13), LEAF, 20 + k * 26)
        sub.alpha_composite(lf, (int(iw * 0.5 + math.cos(a) * dist * 0.8 - lf.width / 2),
                                 int(vy - ih * 0.02 + math.sin(a) * dist * 0.55)))
        fr = int(min(iw, ih) * (0.155 if k % 2 == 0 else 0.125))
        fl = flower_img(fr, [ROSE, PEACH, LILAC, HONEY, (255, 255, 255)][k % 5], (255, 248, 226), 5, k * 0.7)
        sub.alpha_composite(fl, (int(fx - fr / 2), int(fy - fr / 2)))
    # 画布颗粒
    sa = np.asarray(sub).astype(np.float32)
    n = np.random.default_rng(seed_of(rel)).normal(0, 3.0, (ih, iw, 1))
    sa[..., :3] = np.clip(sa[..., :3] + n, 0, 255)
    sub = Image.fromarray(sa.astype(np.uint8), "RGBA").filter(ImageFilter.GaussianBlur(max(1, int(min(iw, ih) / 400))))
    sub_mask = Image.new("L", (iw, ih), 0)
    ImageDraw.Draw(sub_mask).rounded_rectangle([0, 0, iw - 1, ih - 1], radius=irad, fill=255)
    img.paste(sub, (ix, iy), sub_mask)
    d = ImageDraw.Draw(img, "RGBA")
    # 双层金框
    d.rounded_rectangle([pad, pad, w - pad, h - pad], radius=rad, outline=tuple(GOLD) + (255,), width=max(2, int(min(w, h) * 0.020)))
    d.rounded_rectangle([pad * 2, pad * 2, w - pad * 2, h - pad * 2], radius=max(2, rad - pad), outline=(238, 206, 166, 220), width=max(1, int(min(w, h) * 0.008)))
    # 编号徽章
    if number:
        rr = int(min(w, h) * 0.155)
        cx, cy = int(w * 0.215), int(h * 0.195)
        d.ellipse([cx - rr - rr * .12, cy - rr - rr * .12, cx + rr + rr * .12, cy + rr + rr * .12], fill=(255, 250, 242, 255))
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=(206, 84, 112, 255))
        f = font(rr * 1.15)
        tb = d.textbbox((0, 0), str(number), font=f)
        d.text((cx - (tb[2] - tb[0]) / 2 - tb[0], cy - (tb[3] - tb[1]) / 2 - tb[1]), str(number), font=f,
               fill=(255, 250, 242, 255))
    return np.asarray(img).astype(np.float32)

def render_logo(rel):
    """主 LOGO：透明底 + 柔光 + 花环 + 花间漫拾甜香"""
    orig = load_orig(rel)
    w, h = orig.size
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    # 柔光底：中心亮、边缘透明，可自然融入背景
    glow = Image.new("L", (w, h), 0)
    gd = ImageDraw.Draw(glow)
    gd.ellipse([w * .06, h * .10, w * .94, h * .90], fill=255)
    glow = glow.filter(ImageFilter.GaussianBlur(max(4, int(min(w, h) * 0.09))))
    cream = Image.new("RGBA", (w, h), (255, 251, 244, 255))
    cream.putalpha(glow.point(lambda v: int(v * 0.85)))
    img.alpha_composite(cream)
    # 金色细弧
    arc = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ad = ImageDraw.Draw(arc, "RGBA")
    ad.arc([w * .10, h * .13, w * .90, h * .87], 200, 340, fill=tuple(GOLD) + (170,), width=max(2, int(h * 0.010)))
    ad.arc([w * .10, h * .13, w * .90, h * .87], 20, 160, fill=tuple(GOLD) + (170,), width=max(2, int(h * 0.010)))
    img.alpha_composite(arc)
    # 花环：下方密、上方疏
    ring = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for i in range(16):
        t = i / 16 * 2 * math.pi
        cx = w / 2 + math.cos(t) * (w * 0.455)
        cy = h / 2 + math.sin(t) * (h * 0.40)
        big = math.sin(t) > 0.1  # 下半
        r = int(h * ((0.085 if big else 0.058)))
        col = [ROSE, PEACH, LILAC, HONEY][i % 4]
        if big:
            lf = leaf_img(int(r * 1.1), LEAF, (i * 47) % 180)
            ring.alpha_composite(lf, (int(cx - r * .3), int(cy - r * .1)))
        fl = flower_img(r, col, (255, 250, 240), 5 if big else 6, i * 0.4)
        ring.alpha_composite(fl, (int(cx - r / 2), int(cy - r / 2)))
    img.alpha_composite(ring)
    # 主标题（两行）+ 金色外发光，保证在深浅背景都清楚
    t1 = text_sticker("花间漫拾", w * 0.78, h * 0.29, (255, 251, 245), DEEP, rot=0)
    t2 = text_sticker("甜香", w * 0.50, h * 0.25, (255, 251, 245), DEEP, rot=-3)
    halo = Image.new("RGBA", t1.size, (0, 0, 0, 0))
    halo.putalpha(t1.getchannel("A").point(lambda v: int(v * 0.5)))
    hd = ImageDraw.Draw(halo)
    halo = halo.filter(ImageFilter.GaussianBlur(max(2, int(h * 0.012))))
    halo = Image.composite(Image.new("RGBA", t1.size, (255, 236, 205, 255)), Image.new("RGBA", t1.size, (0, 0, 0, 0)), halo.getchannel("A"))
    img.alpha_composite(halo, (int(w * .11), int(h * .24)))
    img.alpha_composite(t1, (int(w * .11), int(h * .24)))
    img.alpha_composite(t2, (int(w * .26), int(h * .52)))
    sub = text_sticker("· 花 间 小 铺 ·", w * 0.42, h * 0.10, DEEP, (255, 251, 245), rot=0, stroke_ratio=0.07)
    img.alpha_composite(sub, (int(w * .29), int(h * .155)))
    # 金色点缀
    d = ImageDraw.Draw(img, "RGBA")
    for x, y, r in [(w * .095, h * .50, h * .018), (w * .905, h * .52, h * .014), (w * .80, h * .82, h * .011)]:
        d.ellipse([x - r, y - r, x + r, y + r], fill=(238, 198, 130, 230))
    return np.asarray(img).astype(np.float32)

def render_packtitle(rel):
    """封面主标题：竖版花卉面板"""
    orig = load_orig(rel)
    w, h = orig.size
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    pad = int(w * 0.035)
    rad = int(w * 0.10)
    paper = Image.fromarray(wc((w, h), (255, 247, 240), seed_of(rel)).astype(np.uint8), "RGB").convert("RGBA")
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([pad, pad, w - pad, h - pad], radius=rad, fill=255)
    img.paste(paper, (0, 0), mask)
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle([pad, pad, w - pad, h - pad], radius=rad, outline=tuple(GOLD) + (255,), width=max(3, int(w * 0.012)))
    d.rounded_rectangle([pad * 1.7, pad * 1.7, w - pad * 1.7, h - pad * 1.7], radius=max(2, rad - pad // 2), outline=(238, 206, 166, 170), width=max(2, int(w * 0.005)))
    # 顶部标签
    band_h = int(h * 0.185)
    band = Image.new("RGBA", (w - pad * 4, band_h), (0, 0, 0, 0))
    bd = ImageDraw.Draw(band, "RGBA")
    bd.rounded_rectangle([0, 0, band.width, band.height], radius=band_h // 3, fill=tuple(ROSE) + (255,))
    band.alpha_composite(text_sticker("花间小铺", band.width * 0.78, band_h * 0.80, (255, 250, 242), DEEP, 0), (int(band.width * 0.11), int(band_h * 0.10)))
    img.alpha_composite(band, (pad * 2, int(pad * 2.6)))
    # 主标题竖排
    txt = text_sticker("花间漫拾甜香", w * 0.76, h * 0.38, (255, 250, 242), DEEP, 0)
    img.alpha_composite(txt, (int(w * 0.12), int(h * 0.40)))
    sub = text_sticker("甜 香 花 语", w * 0.58, h * 0.12, DEEP, (255, 250, 242), 0, stroke_ratio=0.07)
    img.alpha_composite(sub, (int(w * 0.21), int(h * 0.735)))
    # 花饰
    for i, (fx, fy, fr) in enumerate([(0.14, 0.30, 0.055), (0.86, 0.30, 0.05), (0.16, 0.90, 0.045), (0.84, 0.90, 0.05)]):
        fl = flower_img(int(w * fr), [ROSE, PEACH, LILAC, HONEY][i], (255, 248, 232), 5, i)
        img.alpha_composite(fl, (int(w * fx - fl.width / 2), int(h * fy - fl.height / 2)))
    return np.asarray(img).astype(np.float32)

COMBO = {
    "Amazing.png": ("花漾!", (255, 250, 242), ROSE),
    "Cool.png": ("甜香!", (255, 250, 242), PEACH),
    "Great.png": ("漫拾!", (255, 250, 242), SAGE),
    "Pretty.png": ("好美!", (255, 250, 242), LILAC),
    "Wow.png": ("哇哦!", (255, 250, 242), HONEY),
}

def render_badge(rel, text, color):
    orig = load_orig(rel)
    w, h = orig.size
    alpha = np.asarray(orig)[:, :, 3].copy()
    arr = wc((w, h), color, seed_of(rel), amp=0.10)
    rgb = bevel(arr, alpha, 1.1)
    img = Image.fromarray(np.dstack([rgb, alpha.astype(np.float32)]).astype(np.uint8), "RGBA")
    spr = text_sticker(text, w * 0.66, h * 0.5, (255, 250, 242), color, 0)
    img.alpha_composite(spr, ((w - spr.width) // 2, (h - spr.height) // 2))
    return np.asarray(img).astype(np.float32)

def render_recolor(tile_rel):
    """粒子/光效：改为暖金色调"""
    orig = load_orig(tile_rel)
    arr = np.asarray(orig).astype(np.float32)
    rgb = arr[..., :3]
    g = rgb.mean(axis=2, keepdims=True) / 255.0
    tint = np.array([255, 226, 186], dtype=np.float32)[None, None, :]
    out = rgb * 0.35 + (tint * g) * 0.85
    return np.dstack([np.clip(out, 0, 255), arr[..., 3]])

# ---------------- 主流程 ----------------
def save_out(rel, arr, target_luma=None):
    cur = Image.open(cur_path(rel))
    ow, oh = cur.size
    alpha = arr[..., 3]
    arr = arr.astype(np.float32)
    if arr.shape[0] != oh or arr.shape[1] != ow:
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA").resize((ow, oh), Image.LANCZOS)
        arr = np.asarray(im).astype(np.float32)
        alpha = arr[..., 3]
    lo, hi = (0.40, 1.60) if target_luma is not None and _STRAT_HINT.get("bg") else (0.82, 1.18)
    arr[..., :3] = match_luma(arr, alpha, target_luma, lo=lo, hi=hi)
    if cur.mode == "RGB":
        a = arr[..., 3:4] / 255.0
        out = (arr[..., :3] * a + 255 * (1 - a)).astype(np.uint8)
        im = Image.fromarray(out, "RGB")
    else:
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    if DRY:
        os.makedirs(PREVIEW, exist_ok=True)
        p = os.path.join(PREVIEW, rel.replace("/", "__"))
        im.save(p, "PNG")
    else:
        im.save(cur_path(rel), "PNG")

_STRAT_HINT = {}

def main():
    man = {x["path"].replace("\\", "/"): x for x in json.load(open(os.path.join(WB, "manifest.json"), encoding="utf-8"))}
    used = [p.replace("\\", "/") for p in json.load(open(os.path.join(WB, "used_images_full.json"), encoding="utf-8"))]
    # 允许只跑指定关键词
    if ONLY:
        used = [p for p in used if ONLY in p]
    done = 0
    for rel in used:
        if done >= LIMIT:
            break
        e = man.get(rel)
        if not e:
            continue
        strat = e["strategy"]
        _STRAT_HINT["bg"] = (strat == "bg")
        base = os.path.basename(rel)
        orig = load_orig(rel)
        ow, oh = orig.size
        tgt = mean_luma(np.asarray(orig).astype(np.float32), np.asarray(orig)[:, :, 3]) \
            if strat in ("fill", "icon", "bg", "stamp", "adbadge", "received") else None
        try:
            if base in COMBO:
                txt, fill, stroke = COMBO[base]
                arr = np.asarray(text_sticker(txt, ow, oh, fill, stroke, rot=-5)).astype(np.float32)
            elif strat == "logo":
                arr = render_logo(rel)
            elif strat == "packtitle":
                arr = render_packtitle(rel)
            elif strat == "bg":
                aspect = max(ow, oh) / max(1.0, min(ow, oh))
                if ow * oh < 70000 or aspect > 3.5 or min(ow, oh) < 48:
                    arr = render_panel(rel, "cream" if min(ow, oh) < 48 else "coral")
                elif ow * oh < 220000 and 0.9 < aspect < 3.2:
                    arr = render_bouquet(rel)
                else:
                    arr = render_bg(rel)
            elif strat == "icon":
                arr = render_icon(rel)
            elif strat == "ware":
                arr = render_ware(rel)
            elif strat == "stamp":
                stem = os.path.splitext(base)[0]
                arr = render_stamp(rel, stem if stem.isdigit() else None)
            elif strat == "fill":
                if any(k in base.lower() for k in ("wheel", "roulette")):
                    arr = render_structure(rel)
                else:
                    arr = render_panel(rel, e.get("tile") or "cream")
            elif strat == "adbadge":
                arr = render_badge(rel, "花礼", DEEP)
            elif strat == "received":
                arr = render_badge(rel, "已领取", LILAC)
            elif strat == "recolor3d":
                arr = render_texture(rel)
            elif strat == "recolor_hue":
                arr = render_recolor(rel)
            else:
                continue
            save_out(rel, arr, tgt)
            done += 1
        except Exception as ex:
            import traceback; traceback.print_exc()
            print("ERR", rel, repr(ex), flush=True)
    print("rendered", done, "dry" if DRY else "written")

if __name__ == "__main__":
    main()
