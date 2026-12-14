# -*- coding: utf-8 -*-
"""云圃轻种新芽：云上苗圃 / 嫩芽青绿 / 奶白晨雾 / 陶盆木架 治愈风换皮合成器。

沿用项目成熟管线：新 RGB + 旧 alpha 保轮廓；尺寸与模式与原图逐像素一致。
全部纯程序化 PIL 绘制：免费、无水印、可重复，与「拾朵暖阳归家」橘黄版彻底割裂。
不改动任何代码逻辑 / .meta / 场景。
"""
import os
import json
import math
import random
import hashlib
from collections import Counter

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

WB = r"D:/unitystudy/project/huoguixiaochu/.workbuddy"
ROOT = r"D:/unitystudy/project/huoguixiaochu/Assets"
BAK = os.path.join(WB, "backup_yunpu_20261211")
FONT_PATH = r"C:/Windows/Fonts/msyhbd.ttc"

# ---------- 云圃调色板（彻底避开暖阳橘黄 / 蜜色 / 玫瑰粉） ----------
MIST = (243, 249, 242)     # 奶白晨雾
CREAM = (252, 251, 241)    # 奶油白
WHITE = (255, 255, 255)
SPROUT = (146, 198, 136)   # 嫩芽青绿（主色）
LEAF = (94, 158, 110)      # 叶绿
FERN = (62, 120, 82)       # 蕨绿
DEEP = (34, 76, 52)        # 深墨绿（深色描边 / 文字）
TEAL = (118, 180, 174)     # 青
SKY = (222, 239, 234)      # 天空青白
WOOD = (186, 154, 116)     # 木架浅木
WOOD_D = (132, 100, 70)    # 木架深木
POT = (184, 116, 102)      # 陶盆（偏粉陶，避开橘黄）
POT_D = (144, 80, 70)      # 深陶
BLOOM_P = (244, 188, 204)  # 粉花点缀
BLOOM_Y = (250, 224, 150)  # 淡黄花点缀
WARM_GRAY = (198, 206, 196)

THEME_LABELS = {
    "1": "晨雾苗圃", "2": "嫩芽花架", "3": "云端花园", "4": "青蔬小院",
    "5": "陶盆工坊", "6": "露水花田", "7": "新芽小筑", "8": "常青庭院",
    "900": "丰收庆典",
}

COMBO = {
    "Amazing.png": ("发芽啦!", SPROUT),
    "Cool.png": ("清爽!", TEAL),
    "Great.png": ("长得好!", LEAF),
    "Pretty.png": ("开花啦!", BLOOM_P),
    "Wow.png": ("大丰收!", FERN),
}


def seed_of(s):
    return int(hashlib.md5(str(s).encode("utf-8")).hexdigest()[:8], 16)


def font(sz):
    return ImageFont.truetype(FONT_PATH, max(8, int(sz)))


def get_orig(rel):
    """从本次换皮前备份读取原图，作为尺寸 / 模式 / alpha 的唯一来源。"""
    p = os.path.join(BAK, "Assets", rel.replace("/", os.sep))
    im = Image.open(p).convert("RGBA")
    return im, np.asarray(im)[:, :, 3].copy()


def save_same_mode(arr, rel):
    orig = Image.open(os.path.join(BAK, "Assets", rel.replace("/", os.sep)))
    oh, ow = orig.height, orig.width
    if arr.shape[0] != oh or arr.shape[1] != ow:
        arr = np.asarray(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA").resize((ow, oh), Image.LANCZOS))
    if orig.mode == "RGBA":
        oa = np.asarray(orig.convert("RGBA"))[:, :, 3]
        arr[..., 3] = oa.astype(np.float32)
        # 净化 PIL 抗锯齿偶发的纯品红伪影（R高/G极低/B高），合法粉花/淡紫不受影响
        bad = (arr[..., 0] > 170) & (arr[..., 1] < 100) & (arr[..., 2] > 170) & (oa > 0)
        arr[bad, :3] = np.array(CREAM, dtype=np.float32)
        # 全透明像素 RGB 归一为奶白
        arr[oa == 0, :3] = 255.0
        out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    elif orig.mode == "RGB":
        a = arr[..., 3:4].astype(np.float32) / 255.0
        rgb = arr[..., :3] * a + 255.0 * (1 - a)
        out = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")
    else:
        out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    dst = os.path.join(ROOT, rel.replace("/", os.sep))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    out.save(dst, "PNG")


# ---------- 颜色 / 纹理工具 ----------
def rgb_to_hsv_np(rgb):
    mx = rgb.max(axis=2)
    mn = rgb.min(axis=2)
    diff = mx - mn + 1e-8
    h = np.zeros_like(mx)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    m = mx == r
    h[m] = ((g - b)[m] / diff[m]) % 6
    m2 = (mx == g) & ~m
    h[m2] = (b - r)[m2] / diff[m2] + 2
    m3 = (mx == b) & ~m & ~m2
    h[m3] = (r - g)[m3] / diff[m3] + 4
    s = np.clip(diff / (mx + 1e-8), 0, 1)
    return h / 6, s, mx


def hsv_to_rgb_np(h, s, v):
    h6 = h * 6
    i = np.floor(h6).astype(int) % 6
    f = h6 - np.floor(h6)
    c = v * s
    x = c * (1 - np.abs(f % 2 - 1))
    return None


def remap_sprout(rgb, seed=0):
    """把任意旧色相压到嫩芽青绿区间（h 0.29-0.45），彻底去除橘黄。"""
    mx = rgb.max(axis=2)
    mn = rgb.min(axis=2)
    v = np.clip(mx, 0, 255) / 255.0
    sat = np.clip((mx - mn) / (mx + 1e-8), 0, 1)
    rng = np.random.default_rng(seed % (2 ** 32))
    jitter = rng.uniform(-0.012, 0.012)
    h = np.clip(0.335 + sat * 0.045 + jitter, 0.28, 0.46)
    s = np.clip(0.30 + sat * 0.42, 0.18, 0.82)
    v2 = np.clip(v * 0.96 + 0.06, 0.32, 1.0)
    h6 = h * 6
    i = np.floor(h6).astype(int) % 6
    f = h6 - np.floor(h6)
    c = v2 * s
    x = c * (1 - np.abs(f % 2 - 1))
    m = v2 - c
    rr = np.choose(i, [c, x, 0, 0, x, c]) + m
    gg = np.choose(i, [x, c, c, x, 0, 0]) + m
    bb = np.choose(i, [0, 0, x, c, c, x]) + m
    return np.dstack([rr, gg, bb]) * 255.0


def bevel(rgb, alpha, strength=1.15):
    a = np.asarray(alpha, dtype=np.float32)
    if a.ndim == 3:
        a = a[..., 0]
    blur = max(2, min(a.shape) // 30)
    b = np.asarray(Image.fromarray(a.astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(blur)), dtype=np.float32) / 255.0
    # 边缘用 constant(0) 填充求梯度，避免 np.roll 环绕伪影
    bp = np.pad(b, 1, mode="edge")
    gx = bp[1:-1, 2:] - bp[1:-1, :-2]
    gy = bp[2:, 1:-1] - bp[:-2, 1:-1]
    shade = np.clip(1.0 + strength * 0.5 * (gx + gy), 0.90, 1.10)
    return rgb * shade[..., None]


def mist_tile(shape_color, w, h, seed, amp=0.03):
    """奶白晨雾底纹：柔和云雾噪点 + 极淡竖向渐变。"""
    rng = np.random.default_rng(seed)
    base = np.array(shape_color, dtype=np.float32)
    noise = rng.normal(0, amp * 70, (h, w, 1))
    arr = base[None, None, :] + noise
    g = np.linspace(-6, 6, h, dtype=np.float32)[:, None, None]
    arr = np.clip(arr + g, 40, 255).astype(np.uint8)
    im = Image.fromarray(arr, "RGB")
    # 用边缘复制扩展后再模糊，避免 PIL 默认 0 填充在边界产生黑色/品红伪影
    pad = 3
    ext = np.pad(arr, ((pad, pad), (pad, pad), (0, 0)), mode="edge")
    im = Image.fromarray(ext, "RGB").filter(ImageFilter.GaussianBlur(0.6)).crop((pad, pad, pad + w, pad + h))
    return im


def fill_alpha(shape_color, alpha, w, h, seed, strength=1.15):
    tile = mist_tile(shape_color, w, h, seed)
    rgb = bevel(np.asarray(tile, dtype=np.float32), alpha, strength)
    return np.dstack([rgb, alpha.astype(np.float32)])


# ---------- 云圃装饰组件 ----------
def draw_cloud(d, cx, cy, s, color=MIST + (235,)):
    d.ellipse([cx - s * 1.0, cy - s * 0.30, cx + s * 0.45, cy + s * 0.42], fill=color)
    d.ellipse([cx - s * 0.55, cy - s * 0.62, cx + s * 0.65, cy + s * 0.40], fill=color)
    d.ellipse([cx + s * 0.20, cy - s * 0.38, cx + s * 1.05, cy + s * 0.38], fill=color)


def draw_leaf(d, x, y, s, ang, color=LEAF, outline=DEEP):
    ca, sa = math.cos(ang), math.sin(ang)
    pts = []
    for t in np.linspace(0, 1, 12):
        wdt = math.sin(t * math.pi) * s * 0.42
        px = x + ca * (t * s * 1.6) - sa * wdt
        py = y + sa * (t * s * 1.6) + ca * wdt
        pts.append((px, py))
    for t in np.linspace(1, 0, 12):
        wdt = math.sin(t * math.pi) * s * 0.42
        px = x + ca * (t * s * 1.6) + sa * wdt
        py = y + sa * (t * s * 1.6) - ca * wdt
        pts.append((px, py))
    d.polygon(pts, fill=color + (255,))
    d.line(pts + [pts[0]], fill=outline + (210,), width=max(1, int(s * 0.10)))
    d.line([x, y, x + ca * s * 1.5, y + sa * s * 1.5], fill=outline + (150,), width=max(1, int(s * 0.07)))


def draw_seedling(d, x, y, s, seed=0, pot=True, bloom=None):
    """陶盆幼苗：陶盆 + 泥土 + 茎 + 双叶（可选小花）。"""
    rng = random.Random(seed)
    if pot:
        d.polygon([(x - s * 0.62, y), (x + s * 0.62, y),
                   (x + s * 0.46, y + s * 0.78), (x - s * 0.46, y + s * 0.78)],
                  fill=POT + (255,), outline=POT_D + (255,), width=max(1, int(s * 0.09)))
        d.rounded_rectangle([x - s * 0.68, y - s * 0.14, x + s * 0.68, y + s * 0.12],
                            radius=int(s * 0.10), fill=POT + (255,), outline=POT_D + (255,), width=max(1, int(s * 0.07)))
        d.ellipse([x - s * 0.55, y - s * 0.10, x + s * 0.55, y + s * 0.02], fill=(92, 70, 52, 255))
        d.arc([x - s * 0.40, y + s * 0.18, x - s * 0.14, y + s * 0.66], 200, 320, fill=(220, 166, 150, 170), width=max(1, int(s * 0.05)))
    stem_top = y - s * (0.95 + rng.uniform(0, 0.25))
    d.line([x, y - s * 0.06, x + rng.uniform(-s * 0.10, s * 0.10), stem_top],
           fill=FERN + (255,), width=max(2, int(s * 0.11)))
    draw_leaf(d, x, y - s * 0.42, s * 0.52, math.pi * 1.18, SPROUT)
    draw_leaf(d, x, y - s * 0.52, s * 0.50, math.pi * 1.82, LEAF)
    draw_leaf(d, x, stem_top + s * 0.18, s * 0.42, math.pi * 1.50, SPROUT)
    if bloom:
        for i in range(5):
            a = i * 2 * math.pi / 5
            bx = x + math.cos(a) * s * 0.22
            by = stem_top + math.sin(a) * s * 0.22
            d.ellipse([bx - s * 0.20, by - s * 0.20, bx + s * 0.20, by + s * 0.20], fill=bloom + (255,))
        d.ellipse([x - s * 0.14, stem_top - s * 0.14, x + s * 0.14, stem_top + s * 0.14], fill=BLOOM_Y + (255,))


def draw_wood_shelf(d, x, y, w, h):
    """木花架：立柱 + 横板，供摆放盆栽。"""
    d.rounded_rectangle([x, y, x + w, y + h * 0.10], radius=int(h * 0.03), fill=WOOD + (255,), outline=WOOD_D + (255,), width=max(1, int(h * 0.02)))
    d.rounded_rectangle([x, y + h * 0.52, x + w, y + h * 0.62], radius=int(h * 0.03), fill=WOOD + (255,), outline=WOOD_D + (255,), width=max(1, int(h * 0.02)))
    d.rounded_rectangle([x + w * 0.06, y, x + w * 0.13, y + h], radius=int(w * 0.02), fill=WOOD_D + (190,))
    d.rounded_rectangle([x + w * 0.87, y, x + w * 0.94, y + h], radius=int(w * 0.02), fill=WOOD_D + (190,))


def dew_bg(w, h, seed):
    """叶脉 / 露珠纹理（替代暖阳六边形）。"""
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay, "RGBA")
    rng = random.Random(seed)
    for _ in range(max(8, (w * h) // 9000)):
        cx = rng.uniform(0, w)
        cy = rng.uniform(0, h)
        r = rng.uniform(4, 14)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(150, 200, 168, 34), outline=(96, 158, 110, 46), width=1)
        d.ellipse([cx - r * 0.25, cy - r * 0.35, cx + r * 0.10, cy], fill=(255, 255, 255, 70))
    return lay


def draw_mascot(img, cx, cy, s, seed=0):
    """2D 主角「嫩芽小园丁」：戴双叶嫩芽帽、抱陶盆、奶白围裙的青绿小精灵。"""
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay, "RGBA")
    # 光晕
    d.ellipse([cx - s * 1.05, cy - s * 1.05, cx + s * 1.05, cy + s * 1.10], fill=(236, 249, 234, 90))
    # 身体（青绿团子）
    d.ellipse([cx - s * 0.52, cy - s * 0.05, cx + s * 0.52, cy + s * 0.82], fill=SPROUT + (255,), outline=DEEP + (255,), width=max(2, int(s * 0.055)))
    # 奶白围裙
    d.rounded_rectangle([cx - s * 0.30, cy + s * 0.28, cx + s * 0.30, cy + s * 0.66], radius=int(s * 0.10), fill=CREAM + (245,), outline=LEAF + (200,), width=max(1, int(s * 0.035)))
    # 脸
    d.ellipse([cx - s * 0.54, cy - s * 0.60, cx + s * 0.54, cy + s * 0.24], fill=CREAM + (255,), outline=DEEP + (255,), width=max(2, int(s * 0.05)))
    # 嫩芽帽（两片叶子）
    draw_leaf(d, cx - s * 0.05, cy - s * 0.58, s * 0.46, math.pi * 1.22, SPROUT)
    draw_leaf(d, cx + s * 0.05, cy - s * 0.58, s * 0.44, math.pi * 1.78, LEAF)
    d.arc([cx - s * 0.34, cy - s * 0.72, cx + s * 0.34, cy - s * 0.34], 180, 360, fill=FERN + (255,), width=max(2, int(s * 0.08)))
    # 表情
    er = max(1, int(s * 0.075))
    d.ellipse([cx - s * 0.22 - er, cy - s * 0.22 - er, cx - s * 0.22 + er, cy - s * 0.22 + er], fill=DEEP + (255,))
    d.ellipse([cx + s * 0.22 - er, cy - s * 0.22 - er, cx + s * 0.22 + er, cy - s * 0.22 + er], fill=DEEP + (255,))
    d.arc([cx - s * 0.20, cy - s * 0.12, cx + s * 0.20, cy + s * 0.14], 20, 160, fill=DEEP + (255,), width=max(1, int(s * 0.04)))
    d.ellipse([cx - s * 0.40, cy - s * 0.10, cx - s * 0.26, cy - s * 0.01], fill=BLOOM_P + (200,))
    d.ellipse([cx + s * 0.26, cy - s * 0.10, cx + s * 0.40, cy - s * 0.01], fill=BLOOM_P + (200,))
    # 抱着的小陶盆
    d.polygon([(cx - s * 0.24, cy + s * 0.30), (cx + s * 0.24, cy + s * 0.30),
               (cx + s * 0.18, cy + s * 0.60), (cx - s * 0.18, cy + s * 0.60)],
              fill=POT + (255,), outline=POT_D + (255,), width=max(1, int(s * 0.04)))
    draw_leaf(d, cx, cy + s * 0.30, s * 0.24, math.pi * 1.5, SPROUT)
    img.alpha_composite(lay)


def text_sprite(text, w, h, fill=DEEP, stroke=CREAM, rot=0, pad=0.94):
    """深色描边文字：fill 为主色，stroke 为描边；先铺深墨绿底影保证小字清晰。"""
    w, h = max(8, int(w)), max(8, int(h))
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    lo, hi = 8, max(10, int(h * 2.2))
    best = 10
    while lo <= hi:
        mid = (lo + hi) // 2
        f = font(mid)
        sw = max(2, mid // 9)
        bb = d.textbbox((0, 0), text, font=f, stroke_width=sw)
        if bb[2] - bb[0] <= w * pad and bb[3] - bb[1] <= h * 0.88:
            best = mid
            lo = mid + 1
        else:
            hi = mid - 1
    f = font(best)
    sw = max(2, best // 9)
    bb = d.textbbox((0, 0), text, font=f, stroke_width=sw)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    x = (w - tw) / 2 - bb[0]
    y = (h - th) / 2 - bb[1]
    d.text((x + sw * 0.42, y + sw * 0.42), text, font=f, fill=DEEP + (120,), stroke_width=sw, stroke_fill=DEEP + (90,))
    d.text((x, y), text, font=f, fill=tuple(fill) + (255,), stroke_width=sw, stroke_fill=tuple(stroke) + (255,))
    if rot:
        img = img.rotate(rot, resample=Image.BICUBIC, expand=False)
    return img


def draw_mist_sun(d, w, h, cx, cy, r):
    """柔和晨光（青白，不是橘黄太阳）。"""
    for k, (mul, al) in enumerate([(1.7, 26), (1.25, 42), (0.85, 70)]):
        rr = r * mul
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=(226, 244, 228, al))


# ---------- 具体策略 ----------
def make_scene_bg(rel, w, h):
    base = os.path.basename(rel)
    seed = seed_of(rel)
    rng = random.Random(seed)
    top = np.array(SKY, dtype=np.float32)
    bot = np.array(MIST if "Loading" not in base else CREAM, dtype=np.float32)
    g = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    arr = top[None, None, :] * (1 - g) + bot[None, None, :] * g
    arr = np.broadcast_to(arr, (h, w, 3)).copy()
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = w * 0.76, h * 0.16
    rad = np.sqrt(((xx - cx) / (w * 0.9)) ** 2 + ((yy - cy) / (h * 0.8)) ** 2)
    glow = np.clip(1 - rad, 0, 1)[..., None] ** 2
    arr = arr * (1 + glow * 0.05) + np.array(WHITE, dtype=np.float32) * glow * 0.06
    arr = np.clip(arr + np.random.default_rng(seed).normal(0, 1.4, (h, w, 1)), 0, 255)
    img = Image.fromarray(arr.astype(np.uint8), "RGB").convert("RGBA")

    if base in {"NameBox.png", "levelBarBg.png", "StampLoadingBg_160.png", "Popup_Frame03.png",
                "CillectitionTitleBg.png", "ShopBattlePassBounsBank.png", "LevelLoading1.png",
                "CubeOfTreasureBarBg.png", "BlueReceived.png"}:
        img = mist_tile(MIST, w, h, seed, amp=0.028).convert("RGBA")
        d = ImageDraw.Draw(img, "RGBA")
        img.alpha_composite(dew_bg(w, h, seed))
        d.rounded_rectangle([4, 4, w - 5, h - 5], radius=int(min(w, h) * 0.10), outline=LEAF + (170,), width=max(2, int(min(w, h) * 0.02)))
        for _ in range(4):
            fx = rng.uniform(0.10, 0.90) * w
            fy = rng.uniform(0.15, 0.85) * h
            draw_seedling(d, fx, fy, min(w, h) * 0.045, seed + int(fx), pot=False)
        return np.asarray(img).astype(np.float32)

    d = ImageDraw.Draw(img, "RGBA")
    draw_mist_sun(d, w, h, cx, cy, min(w, h) * 0.10)
    # 云海
    for i in range(5):
        draw_cloud(d, w * (0.10 + i * 0.20), h * (0.24 + (i % 3) * 0.10), min(w, h) * (0.16 + 0.05 * (i % 2)),
                   (255, 255, 255, 150))
    # 远处木花架 + 盆栽
    sx, sy = w * 0.58, h * 0.40
    sw = w * 0.42
    draw_wood_shelf(d, sx, sy, sw, h * 0.42)
    for k in range(3):
        draw_seedling(d, sx + sw * (0.28 + k * 0.22), sy + h * 0.03, min(w, h) * 0.06, seed + k,
                      bloom=[BLOOM_P, BLOOM_Y, WHITE][k] if k % 2 == 0 else None)
    draw_cloud(d, w * 0.16, h * 0.52, min(w, h) * 0.20, (255, 255, 255, 175))
    if base in {"HomeBg2.png", "LoadingBG.png", "LevelLoadingBg1.png", "WiningStreakBanner.png"}:
        draw_mascot(img, w * 0.24, h * 0.76, min(w, h) * 0.13, seed)
    return np.asarray(img.convert("RGBA")).astype(np.float32)


def make_logo(w, h):
    seed = seed_of("logo-yunpu")
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    # 奶白云朵底板
    mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle([6, 14, w - 7, h - 8], radius=int(h * 0.22), fill=255)
    md.ellipse([6, h * 0.02, w * 0.42, h * 0.30], fill=255)
    md.ellipse([w * 0.58, h * 0.02, w - 7, h * 0.30], fill=255)
    img.paste(mist_tile(MIST, w, h, seed), (0, 0), mask)
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle([8, 16, w - 9, h - 10], radius=int(h * 0.22), outline=LEAF + (235,), width=max(3, int(h * 0.022)))
    # 云圃小牌
    tw, th = int(w * 0.24), int(h * 0.24)
    tx, ty = (w - tw) // 2, int(h * 0.03)
    tm = Image.new("L", (tw, th), 0)
    ImageDraw.Draw(tm).rounded_rectangle([2, 2, tw - 2, th - 2], radius=th // 3, fill=255)
    img.paste(mist_tile(SPROUT, tw, th, seed + 1), (tx, ty), tm)
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle([tx + 2, ty + 2, tx + tw - 2, ty + th - 2], radius=th // 3, outline=DEEP + (255,), width=max(2, th // 10))
    d.text((tx + tw / 2, ty + th / 2), "云圃", font=font(th * 0.62), fill=CREAM + (255,), anchor="mm",
           stroke_width=max(1, th // 16), stroke_fill=DEEP + (255,))
    # 主标题
    title = text_sprite("轻种新芽", int(w * 0.66), int(h * 0.42), DEEP, CREAM, rot=0, pad=0.97)
    img.alpha_composite(title, (int((w - title.width) / 2), int(h * 0.30)))
    draw_mascot(img, int(w * 0.11), int(h * 0.68), h * 0.13, seed)
    draw_seedling(d, w * 0.90, h * 0.74, h * 0.13, seed + 3, bloom=BLOOM_P)
    for fx in (0.05, 0.95):
        draw_cloud(d, w * fx, h * 0.22, h * 0.07, (255, 255, 255, 210))
    return np.asarray(img).astype(np.float32)


def make_packtitle(w, h):
    """PackTitle 是左右两片 sprite（LogoL 189 + logoR 183），保持 372x256 横版。"""
    seed = seed_of("packtitle-yunpu")
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([4, 4, w - 5, h - 5], radius=int(w * 0.07), fill=255)
    img.paste(mist_tile(MIST, w, h, seed), (0, 0), mask)
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle([5, 5, w - 6, h - 6], radius=int(w * 0.07), outline=LEAF + (240,), width=max(3, int(w * 0.012)))
    draw_mist_sun(d, w, h, w * 0.86, h * 0.14, min(w, h) * 0.09)
    # 云圃小牌
    tw, th = int(w * 0.40), int(h * 0.17)
    tx, ty = (w - tw) // 2, int(h * 0.04)
    tm = Image.new("L", (tw, th), 0)
    ImageDraw.Draw(tm).rounded_rectangle([2, 2, tw - 2, th - 2], radius=th // 3, fill=255)
    img.paste(mist_tile(SPROUT, tw, th, seed + 3), (tx, ty), tm)
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle([tx + 2, ty + 2, tx + tw - 2, ty + th - 2], radius=th // 3, outline=DEEP + (255,), width=max(2, th // 12))
    d.text((tx + tw / 2, ty + th / 2), "云 圃", font=font(th * 0.60), fill=CREAM + (255,), anchor="mm",
           stroke_width=max(1, th // 18), stroke_fill=DEEP + (255,))
    # 轻种 / 新芽 两行
    t1 = text_sprite("轻种", int(w * 0.62), int(h * 0.20), FERN, CREAM, rot=0, pad=0.98)
    t2 = text_sprite("新芽", int(w * 0.62), int(h * 0.20), LEAF, CREAM, rot=0, pad=0.98)
    img.alpha_composite(t1, (int((w - t1.width) / 2), int(h * 0.26)))
    img.alpha_composite(t2, (int((w - t2.width) / 2), int(h * 0.47)))
    draw_mascot(img, w * 0.50, h * 0.82, min(w, h) * 0.15, seed)
    draw_seedling(d, w * 0.13, h * 0.68, min(w, h) * 0.12, seed + 5, bloom=BLOOM_Y)
    for fx in (0.06, 0.94):
        draw_cloud(d, w * fx, h * 0.78, min(w, h) * 0.06, (255, 255, 255, 190))
    return np.asarray(img).astype(np.float32)


def make_combo(text, color, w, h):
    # 彩色填充 + 奶白描边 + 深墨绿底影，任何底色上都清晰
    spr = text_sprite(text, w, h, color, DEEP, rot=-5, pad=0.95)
    return np.asarray(spr).astype(np.float32)


def make_stamp(rel, number, w, h):
    folder = os.path.basename(os.path.dirname(rel.replace("/", os.sep)))
    seed = seed_of(rel + "-yunpu")
    tile_col = [MIST, CREAM, SKY, SPROUT, WHITE][seed % 5]
    img = mist_tile(tile_col, w, h, seed, amp=0.030).convert("RGBA")
    img.alpha_composite(dew_bg(w, h, seed))
    d = ImageDraw.Draw(img, "RGBA")
    m = int(min(w, h) * 0.05)
    d.rounded_rectangle([m, m, w - m, h - m], radius=int(min(w, h) * 0.12), outline=LEAF + (205,), width=max(2, m))
    draw_wood_shelf(d, w * 0.55, h * 0.20, w * 0.38, h * 0.48)
    draw_seedling(d, w * 0.74, h * 0.24, min(w, h) * 0.14, seed, bloom=BLOOM_P)
    draw_seedling(d, w * 0.84, h * 0.24, min(w, h) * 0.12, seed + 1, bloom=BLOOM_Y)
    draw_mascot(img, w * 0.34, h * 0.56, min(w, h) * 0.19, seed)
    label = THEME_LABELS.get(folder, "云圃小筑")
    lt = text_sprite(label, w * 0.72, h * 0.16, FERN, CREAM, rot=0, pad=0.96)
    img.alpha_composite(lt, (int((w - lt.width) / 2), int(h * 0.84)))
    if number:
        r = int(min(w, h) * 0.15)
        cx, cy = int(w * 0.14), int(h * 0.15)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=CREAM + (255,), outline=LEAF + (255,), width=max(2, r // 5))
        f = font(r * 1.15)
        tb = d.textbbox((0, 0), str(number), font=f)
        d.text((cx - (tb[2] - tb[0]) / 2 - tb[0], cy - (tb[3] - tb[1]) / 2 - tb[1]), str(number),
               font=f, fill=DEEP + (255,), stroke_width=max(1, r // 12), stroke_fill=CREAM + (255,))
    return np.asarray(img).astype(np.float32)


def make_icon(rel, base, w, h, alpha):
    seed = seed_of(rel + "-icon")
    low = base.lower()
    if any(k in low for k in ("coin", "gold", "point6", "shopicon")):
        col = SPROUT
    elif any(k in low for k in ("heart", "life", "recovery", "prop2", "prop20")):
        col = TEAL
    elif any(k in low for k in ("star", "medal", "slider10", "vfx_tex_star")):
        col = LEAF
    elif any(k in low for k in ("gift", "chest", "quesgift", "battlepass", "shopgift")):
        col = BLOOM_P
    elif any(k in low for k in ("green", "check", "add")):
        col = SPROUT
    elif any(k in low for k in ("red", "close", "pause", "lock")):
        col = FERN
    else:
        col = LEAF
    out = fill_alpha(col, alpha, w, h, seed, strength=1.25)
    img = Image.fromarray(out.astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    cx, cy = w / 2, h / 2
    s = min(w, h) * 0.26
    if "details" in low or "red-tips" in low:
        mark = "?" if "details" in low else "!"
        d.text((cx, cy), mark, font=font(s * 1.5), fill=CREAM + (255,), anchor="mm",
               stroke_width=max(2, int(s * 0.14)), stroke_fill=DEEP + (255,))
    elif any(k in low for k in ("close", "pause")):
        if "pause" in low:
            d.rounded_rectangle([cx - s * 0.70, cy - s * 0.85, cx - s * 0.18, cy + s * 0.85], radius=int(s * 0.12), fill=CREAM + (255,))
            d.rounded_rectangle([cx + s * 0.18, cy - s * 0.85, cx + s * 0.70, cy + s * 0.85], radius=int(s * 0.12), fill=CREAM + (255,))
        else:
            d.line([cx - s * 0.62, cy - s * 0.62, cx + s * 0.62, cy + s * 0.62], fill=CREAM + (255,), width=max(2, int(s * 0.22)))
            d.line([cx + s * 0.62, cy - s * 0.62, cx - s * 0.62, cy + s * 0.62], fill=CREAM + (255,), width=max(2, int(s * 0.22)))
    elif any(k in low for k in ("music", "sound", "vibration")):
        d.ellipse([cx - s * 0.55, cy + s * 0.35, cx - s * 0.15, cy + s * 0.75], fill=CREAM + (255,))
        d.line([cx - s * 0.15, cy + s * 0.65, cx - s * 0.15, cy - s * 0.80], fill=CREAM + (255,), width=max(2, int(s * 0.14)))
        d.line([cx - s * 0.15, cy - s * 0.80, cx + s * 0.55, cy - s * 0.55], fill=CREAM + (255,), width=max(2, int(s * 0.14)))
    elif "prop20" in low or "adsicon" in low:
        d.text((cx, cy), "芽", font=font(s * 1.3), fill=CREAM + (255,), anchor="mm", stroke_width=max(2, int(s * 0.12)), stroke_fill=DEEP + (255,))
    elif "star" in low or "vfx_tex_star" in low:
        for i in range(8):
            a = i * math.pi / 4
            d.line([cx + math.cos(a) * s * 0.5, cy + math.sin(a) * s * 0.5,
                    cx + math.cos(a) * s * 1.15, cy + math.sin(a) * s * 1.15], fill=CREAM + (235,), width=max(2, int(s * 0.16)))
        d.ellipse([cx - s * 0.42, cy - s * 0.42, cx + s * 0.42, cy + s * 0.42], fill=CREAM + (255,), outline=DEEP + (255,), width=max(1, int(s * 0.08)))
    elif any(k in low for k in ("heart", "life", "recovery", "prop2")):
        draw_seedling(d, cx, cy + s * 0.2, s * 0.7, seed, pot=False)
    elif "coin" in low or "gold" in low or "shopicon" in low or "point6" in low:
        d.ellipse([cx - s, cy - s, cx + s, cy + s], fill=CREAM + (210,), outline=DEEP + (255,), width=max(2, int(s * 0.10)))
        d.text((cx, cy), "芽", font=font(s * 1.05), fill=DEEP + (255,), anchor="mm", stroke_width=max(1, int(s * 0.08)), stroke_fill=CREAM + (255,))
    elif any(k in low for k in ("gift", "chest", "quesgift", "battlepass", "shopgift")):
        d.rounded_rectangle([cx - s * 0.8, cy - s * 0.4, cx + s * 0.8, cy + s * 0.8], radius=int(s * 0.16), fill=CREAM + (240,), outline=DEEP + (255,), width=max(2, int(s * 0.10)))
        d.line([cx - s * 0.8, cy - s * 0.1, cx + s * 0.8, cy - s * 0.1], fill=DEEP + (255,), width=max(2, int(s * 0.08)))
        d.line([cx, cy - s * 0.4, cx, cy + s * 0.8], fill=DEEP + (255,), width=max(2, int(s * 0.08)))
    elif "lock" in low:
        d.arc([cx - s * 0.55, cy - s * 1.1, cx + s * 0.55, cy - s * 0.1], 180, 360, fill=DEEP + (255,), width=max(2, int(s * 0.15)))
        d.rounded_rectangle([cx - s * 0.75, cy - s * 0.2, cx + s * 0.75, cy + s * 0.9], radius=int(s * 0.15), fill=CREAM + (240,), outline=DEEP + (255,), width=max(2, int(s * 0.10)))
    elif "timer" in low or "compass" in low:
        d.ellipse([cx - s, cy - s, cx + s, cy + s], fill=CREAM + (230,), outline=DEEP + (255,), width=max(2, int(s * 0.10)))
        d.line([cx, cy, cx + s * 0.55, cy - s * 0.35], fill=DEEP + (255,), width=max(2, int(s * 0.10)))
    else:
        draw_seedling(d, cx, cy + s * 0.3, s * 0.6, seed, pot=False)
    arr = np.asarray(img, dtype=np.float32)
    arr[..., 3] = alpha.astype(np.float32)
    return arr


def make_ware(rel, base, w, h, alpha):
    """商品 → 盆栽幼苗 / 园艺道具。"""
    seed = seed_of(rel + "-ware")
    rng = random.Random(seed)
    low = base.lower()
    col = [MIST, CREAM, SKY, SPROUT, WHITE, TEAL][seed % 6]
    out = fill_alpha(col, alpha, w, h, seed, strength=1.15)
    img = Image.fromarray(out.astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    cx, cy = w / 2, h / 2
    s = min(w, h)
    bloom = [BLOOM_P, BLOOM_Y, WHITE, None][seed % 4]
    draw_seedling(d, cx, cy - s * 0.06, s * 0.34, seed, bloom=bloom)
    # 小园艺道具点缀：喷壶 / 小铲
    tool = seed % 2
    tx, ty = cx + s * 0.30, cy + s * 0.28
    if tool == 0:
        d.rounded_rectangle([tx - s * 0.13, ty - s * 0.06, tx + s * 0.11, ty + s * 0.12], radius=int(s * 0.03),
                            fill=TEAL + (235,), outline=DEEP + (230,), width=max(1, int(s * 0.012)))
        d.line([tx + s * 0.11, ty - s * 0.02, tx + s * 0.22, ty - s * 0.12], fill=DEEP + (230,), width=max(1, int(s * 0.018)))
    else:
        d.line([tx - s * 0.04, ty - s * 0.16, tx + s * 0.04, ty + s * 0.12], fill=WOOD_D + (235,), width=max(2, int(s * 0.025)))
        d.ellipse([tx - s * 0.09, ty + s * 0.10, tx + s * 0.09, ty + s * 0.22], fill=(200, 208, 200, 235), outline=DEEP + (210,), width=max(1, int(s * 0.012)))
    arr = np.asarray(img, dtype=np.float32)
    arr[..., 3] = alpha.astype(np.float32)
    return arr


def make_fill(rel, tile_name, w, h, alpha):
    mapping = {
        "green": SPROUT, "coral": BLOOM_P, "lemon": BLOOM_Y, "sky": TEAL,
        "lavender": (196, 190, 214), "peach": (232, 206, 190), "gray": WARM_GRAY, "cream": CREAM,
    }
    col = mapping.get(tile_name, MIST)
    out = fill_alpha(col, alpha, w, h, seed_of(rel + str(tile_name)), strength=1.18)
    edge = np.asarray(Image.fromarray(alpha.astype(np.uint8), "L").filter(ImageFilter.FIND_EDGES), dtype=np.float32) / 255.0
    ring = np.clip(edge * 1.7, 0, 1)[..., None]
    out[..., :3] = out[..., :3] * (1 - ring * 0.78) + np.array(LEAF, dtype=np.float32) * ring * 0.78
    return out


def make_recolor3d(rel, w, h, alpha):
    orig, _ = get_orig(rel)
    rgb = np.asarray(orig.convert("RGB"), dtype=np.float32)
    seed = seed_of(rel + "-3d")
    out = remap_sprout(rgb, seed)
    if rel.startswith("Resources") or rel.startswith("models"):
        blur_px = max(8, int(min(w, h) * 0.055))
        out = np.asarray(Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB").filter(ImageFilter.GaussianBlur(blur_px)), dtype=np.float32)
        out = out * 1.04 + np.array(MIST, dtype=np.float32) * 0.05
    out = np.clip(out + np.random.default_rng(seed).normal(0, 1.4, (h, w, 1)), 0, 255)
    return np.dstack([out, alpha.astype(np.float32)])


def make_recolor_hue(rel, w, h, alpha):
    orig, _ = get_orig(rel)
    rgb = np.asarray(orig.convert("RGB"), dtype=np.float32)
    out = remap_sprout(rgb, seed_of(rel))
    return np.dstack([out, alpha.astype(np.float32)])


def make_badge(rel, base, w, h, alpha, text):
    seed = seed_of(rel + "-badge")
    out = fill_alpha(LEAF, alpha, w, h, seed, strength=1.0)
    img = Image.fromarray(out.astype(np.uint8), "RGBA")
    spr = text_sprite(text, w * 0.72, h * 0.55, CREAM, DEEP, rot=0, pad=0.96)
    img.alpha_composite(spr, (int((w - spr.width) / 2), int((h - spr.height) / 2)))
    arr = np.asarray(img, dtype=np.float32)
    arr[..., 3] = alpha.astype(np.float32)
    return arr


# ---------- 主流程 ----------
def main():
    manifest = json.load(open(os.path.join(WB, "manifest.json"), encoding="utf-8"))
    stats = Counter()
    for m in manifest:
        rel = m["path"]
        bak = os.path.join(BAK, "Assets", rel.replace("/", os.sep))
        if not os.path.exists(bak):
            stats["missing"] += 1
            continue
        base = os.path.basename(rel)
        strat = m.get("strategy")
        try:
            orig, alpha = get_orig(rel)
            w, h = orig.size
            if base in COMBO:
                out = make_combo(COMBO[base][0], COMBO[base][1], w, h)
            elif base == "logo.png":
                out = make_logo(w, h)
            elif strat == "packtitle" or base == "PackTitle.png":
                out = make_packtitle(w, h)
            elif strat == "bg":
                out = make_scene_bg(rel, w, h)
            elif strat == "icon":
                out = make_icon(rel, base, w, h, alpha)
            elif strat == "ware":
                out = make_ware(rel, base, w, h, alpha)
            elif strat == "stamp":
                num = m.get("number")
                out = make_stamp(rel, num, w, h)
            elif strat == "fill":
                out = make_fill(rel, m.get("tile", "cream"), w, h, alpha)
            elif strat == "recolor3d":
                out = make_recolor3d(rel, w, h, alpha)
            elif strat == "recolor_hue":
                out = make_recolor_hue(rel, w, h, alpha)
            elif strat == "adbadge":
                out = make_badge(rel, base, w, h, alpha, "芽")
            elif strat == "received":
                out = make_badge(rel, base, w, h, alpha, "已领取")
            else:
                out = fill_alpha(MIST, alpha, w, h, seed_of(rel))
            save_same_mode(out, rel)
            stats[strat] += 1
        except Exception as e:
            stats["ERROR_" + str(strat)] += 1
            print("ERR", rel, repr(e), flush=True)
    print(dict(stats))
    print("yunpu compose done")


if __name__ == "__main__":
    main()
