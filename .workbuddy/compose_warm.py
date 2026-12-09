# -*- coding: utf-8 -*-
"""拾朵暖阳归家：奶油橘黄 / 晨光花田 / 蜜罐小屋 治愈风换皮合成器。

沿用项目成熟管线：新 RGB + 旧 alpha 保轮廓；尺寸与模式与原图一致。
全部程序化绘制，免费、无水印，不改动代码逻辑。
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
BAK = os.path.join(WB, "backup_warm_20261209")
FONT_PATH = r"C:/Windows/Fonts/msyhbd.ttc"

# ---------- 暖阳调色板（彻底避开玫瑰粉 / 薰衣草紫 / 薄荷绿） ----------
CREAM = (255, 251, 240)
PAPER = (255, 246, 226)
BUTTER = (255, 218, 136)
HONEY = (246, 169, 68)
AMBER = (222, 124, 44)
SUN = (255, 193, 82)
APRICOT = (255, 207, 156)
SAGE = (154, 184, 112)
LEAF = (108, 146, 84)
DEEP = (126, 72, 34)
WARM_GRAY = (206, 190, 168)

THEME_LABELS = {
    "1": "晨光花田", "2": "蜜罐小屋", "3": "奶油小径", "4": "暖阳集市",
    "5": "甜蜜烘焙", "6": "向阳花园", "7": "归家小铺", "8": "金穗原野",
    "900": "暖阳庆典",
}

COMBO = {
    "Amazing.png": ("暖暖的!", HONEY),
    "Cool.png": ("阳光!", AMBER),
    "Great.png": ("拾得好!", SAGE),
    "Pretty.png": ("甜甜的!", SUN),
    "Wow.png": ("归家啦!", DEEP),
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
        # 零破坏核心：alpha 永远来自换皮前备份，轮廓 / 透明区逐像素不变
        arr[..., 3] = np.asarray(orig.convert("RGBA"))[:, :, 3].astype(np.float32)
    if orig.mode == "RGB":
        a = arr[..., 3:4].astype(np.float32) / 255.0
        rgb = arr[..., :3] * a + 255.0 * (1 - a)
        out = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")
    else:
        out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    dst = os.path.join(ROOT, rel.replace("/", os.sep))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    out.save(dst, "PNG")


# ---------- 基础颜色 / 纹理工具 ----------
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
    p = v * (1 - s)
    q = v * (1 - f * s)
    t = v * (1 - (1 - f) * s)
    rr = np.choose(i, [v, q, p, p, t, v])
    gg = np.choose(i, [t, v, v, q, p, p])
    bb = np.choose(i, [p, p, t, v, v, q])
    return np.dstack([rr, gg, bb])


def remap_warm(rgb, seed=0):
    """把任意旧色相压到暖阳橙黄区间，杜绝粉紫薄荷残留。"""
    rgb = np.asarray(rgb, dtype=np.float32) / 255.0
    h, s, v = rgb_to_hsv_np(rgb)
    rng = np.random.default_rng(seed % (2 ** 32))
    jitter = rng.uniform(-0.012, 0.012)
    nh = np.clip(0.075 + h * 0.028 + jitter, 0.06, 0.115)
    ns = np.clip(s * 0.72 + 0.14, 0.12, 0.92)
    nv = np.clip(v * 1.06 + 0.035, 0.25, 1.0)
    return hsv_to_rgb_np(nh, ns, nv) * 255.0


def bevel(rgb, alpha, strength=1.15):
    a = np.asarray(alpha, dtype=np.float32)
    if a.ndim == 3:
        a = a[..., 0]
    blur = max(2, min(a.shape) // 30)
    b = np.asarray(Image.fromarray(a.astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(blur)), dtype=np.float32) / 255.0
    gx = np.roll(b, 1, axis=1) - np.roll(b, -1, axis=1)
    gy = np.roll(b, 1, axis=0) - np.roll(b, -1, axis=0)
    shade = 1.0 + strength * (gx + gy) + 0.32 * (b - a / 255.0)
    shade = np.clip(shade, 0.62, 1.38)[..., None]
    return np.clip(rgb * shade, 0, 255)


def warm_tile(color, w, h, seed=0, amp=0.05):
    """柔和水彩/奶油质地块，免费且可重复。"""
    rng = random.Random(seed)
    tw = th = 256
    base = np.array(color, dtype=np.float32)
    img = Image.new("RGB", (tw, th), tuple(base.astype(np.uint8)))
    d = ImageDraw.Draw(img)
    for _ in range(34):
        dx = rng.randint(-60, tw)
        dy = rng.randint(-60, th)
        rr = rng.randint(22, 78)
        k = rng.uniform(-0.09, 0.09)
        c = tuple(int(np.clip(v * (1 + k), 0, 255)) for v in base)
        d.ellipse([dx, dy, dx + rr, dy + rr], fill=c)
    img = img.filter(ImageFilter.GaussianBlur(11))
    arr = np.asarray(img, dtype=np.float32)
    noise = np.random.default_rng(seed % (2 ** 32)).normal(0, amp * 255, arr.shape[:2])[..., None]
    arr = np.clip(arr + noise, 0, 255)
    arr = np.clip(arr * np.linspace(1.045, 0.955, th, dtype=np.float32)[:, None, None], 0, 255)
    t = Image.fromarray(arr.astype(np.uint8), "RGB")
    canvas = Image.new("RGB", (w, h))
    for y in range(0, h, th):
        for x in range(0, w, tw):
            canvas.paste(t, (x, y))
    return canvas


def fill_alpha(shape_color, alpha, w, h, seed, strength=1.15):
    tile = warm_tile(shape_color, w, h, seed)
    rgb = bevel(np.asarray(tile, dtype=np.float32), alpha, strength)
    return np.dstack([rgb, alpha.astype(np.float32)])


# ---------- 装饰组件 ----------
def draw_sun(d, w, h, cx, cy, r):
    for i in range(16):
        a = i * math.pi / 8
        x1 = cx + math.cos(a) * r * 0.95
        y1 = cy + math.sin(a) * r * 0.95
        x2 = cx + math.cos(a) * r * 1.55
        y2 = cy + math.sin(a) * r * 1.55
        d.line([x1, y1, x2, y2], fill=(255, 220, 150, 90), width=max(2, int(r * 0.045)))
    for k, (mul, al) in enumerate([(1.5, 45), (1.15, 80), (0.85, 150)]):
        rr = r * mul
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=(255, 226, 158, al))


def draw_honey_cottage(d, x, y, s, seed=0):
    """蜜罐小屋：圆罐身 + 蜂蜜盖 + 奶油门窗。"""
    s = float(s)
    d.ellipse([x - s * 0.50, y - s * 0.02, x + s * 0.50, y + s * 0.62],
              fill=AMBER + (255,), outline=DEEP + (255,), width=max(2, int(s * 0.045)))
    d.ellipse([x - s * 0.45, y - s * 0.18, x + s * 0.45, y + s * 0.12],
              fill=HONEY + (255,), outline=DEEP + (255,), width=max(2, int(s * 0.04)))
    d.polygon([(x - s * 0.58, y - s * 0.12), (x, y - s * 0.58), (x + s * 0.58, y - s * 0.12)],
              fill=BUTTER + (255,), outline=DEEP + (255,))
    d.line([x - s * 0.58, y - s * 0.12, x + s * 0.58, y - s * 0.12], fill=DEEP + (255,), width=max(2, int(s * 0.035)))
    d.rounded_rectangle([x - s * 0.15, y + s * 0.16, x + s * 0.15, y + s * 0.62],
                        radius=int(s * 0.08), fill=DEEP + (255,))
    d.ellipse([x + s * 0.20, y + s * 0.06, x + s * 0.38, y + s * 0.24],
              fill=CREAM + (255,), outline=DEEP + (255,), width=max(1, int(s * 0.025)))
    d.line([x + s * 0.29, y + s * 0.06, x + s * 0.29, y + s * 0.24], fill=DEEP + (255,), width=max(1, int(s * 0.018)))
    d.arc([x - s * 0.38, y + s * 0.20, x - s * 0.18, y + s * 0.48], 210, 330, fill=CREAM + (220,), width=max(1, int(s * 0.03)))


def draw_flower(d, x, y, s, color, seed=0):
    s = float(s)
    for i in range(5):
        a = i * 2 * math.pi / 5 + seed * 0.3
        px = x + math.cos(a) * s * 0.6
        py = y + math.sin(a) * s * 0.6
        d.ellipse([px - s * 0.45, py - s * 0.45, px + s * 0.45, py + s * 0.45], fill=color + (255,))
    d.ellipse([x - s * 0.38, y - s * 0.38, x + s * 0.38, y + s * 0.38], fill=HONEY + (255,))


def draw_flower_field(d, w, h, seed=0, horizon=0.62):
    rng = random.Random(seed)
    y_base = h * horizon
    for row in range(4):
        t = row / 3.0
        y0 = y_base + (h - y_base) * (t ** 1.35)
        s = max(3, min(w, h) * (0.018 + t * 0.030))
        count = max(8, int(w / max(18, s * 5)))
        for _ in range(count):
            x = rng.uniform(-s, w + s)
            y = y0 + rng.uniform(-s * 0.6, s * 0.6)
            d.line([x, y + s * 1.8, x + rng.uniform(-s * 0.3, s * 0.3), y], fill=SAGE + (235,), width=max(1, int(s * 0.18)))
            col = [CREAM, BUTTER, APRICOT, SUN][rng.randrange(4)]
            draw_flower(d, x, y, s, col, seed + row)


def draw_mascot(img, cx, cy, s, seed=0):
    """2D 主角：暖阳花帽小蜂 / 蜜罐小旅人，贯穿所有关键画面。"""
    s = float(s)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay, "RGBA")
    # 翅膀
    d.ellipse([cx - s * 0.92, cy - s * 0.30, cx - s * 0.18, cy + s * 0.42], fill=(255, 251, 240, 175), outline=CREAM + (230,), width=max(1, int(s * 0.035)))
    d.ellipse([cx + s * 0.18, cy - s * 0.30, cx + s * 0.92, cy + s * 0.42], fill=(255, 251, 240, 175), outline=CREAM + (230,), width=max(1, int(s * 0.035)))
    # 蜜罐身体
    d.ellipse([cx - s * 0.46, cy - s * 0.05, cx + s * 0.46, cy + s * 0.78], fill=HONEY + (255,), outline=DEEP + (255,), width=max(2, int(s * 0.055)))
    d.rounded_rectangle([cx - s * 0.30, cy + s * 0.30, cx + s * 0.30, cy + s * 0.62], radius=int(s * 0.10), fill=CREAM + (235,))
    # 脸
    d.ellipse([cx - s * 0.52, cy - s * 0.62, cx + s * 0.52, cy + s * 0.22], fill=CREAM + (255,), outline=DEEP + (255,), width=max(2, int(s * 0.05)))
    # 向日葵帽
    for i in range(10):
        a = i * math.pi / 5
        px = cx + math.cos(a) * s * 0.56
        py = cy - s * 0.50 + math.sin(a) * s * 0.30
        d.ellipse([px - s * 0.19, py - s * 0.19, px + s * 0.19, py + s * 0.19], fill=BUTTER + (255,), outline=AMBER + (255,), width=max(1, int(s * 0.022)))
    d.ellipse([cx - s * 0.40, cy - s * 0.82, cx + s * 0.40, cy - s * 0.34], fill=AMBER + (255,), outline=DEEP + (255,), width=max(1, int(s * 0.035)))
    # 表情
    er = max(1, int(s * 0.075))
    d.ellipse([cx - s * 0.22 - er, cy - s * 0.20 - er, cx - s * 0.22 + er, cy - s * 0.20 + er], fill=DEEP + (255,))
    d.ellipse([cx + s * 0.22 - er, cy - s * 0.20 - er, cx + s * 0.22 + er, cy - s * 0.20 + er], fill=DEEP + (255,))
    d.arc([cx - s * 0.22, cy - s * 0.12, cx + s * 0.22, cy + s * 0.14], 20, 160, fill=DEEP + (255,), width=max(1, int(s * 0.04)))
    d.ellipse([cx - s * 0.38, cy - s * 0.08, cx - s * 0.24, cy + s * 0.01], fill=APRICOT + (190,))
    d.ellipse([cx + s * 0.24, cy - s * 0.08, cx + s * 0.38, cy + s * 0.01], fill=APRICOT + (190,))
    img.alpha_composite(lay)


def text_sprite(text, w, h, fill=DEEP, stroke=CREAM, rot=0, pad=0.94):
    """奶白描边文字：小尺寸也清晰。"""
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
    d.text((x + sw * 0.35, y + sw * 0.35), text, font=f, fill=DEEP + (110,), stroke_width=sw, stroke_fill=DEEP + (80,))
    d.text((x, y), text, font=f, fill=tuple(fill) + (255,), stroke_width=sw, stroke_fill=tuple(stroke) + (255,))
    if rot:
        img = img.rotate(rot, resample=Image.BICUBIC, expand=False)
    return img


def hex_bg(w, h, seed):
    """淡淡蜂蜜六边形纹理。"""
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay, "RGBA")
    r = max(10, int(min(w, h) * 0.10))
    dx = r * 1.5
    dy = r * math.sqrt(3)
    for row in range(-1, int(h / dy) + 2):
        for col in range(-1, int(w / dx) + 2):
            cx = col * dx + (row % 2) * dx * 0.5
            cy = row * dy
            pts = [(cx + r * math.cos(i * math.pi / 3), cy + r * math.sin(i * math.pi / 3)) for i in range(6)]
            d.line(pts + [pts[0]], fill=(222, 160, 78, 42), width=max(1, r // 18))
    return lay


# ---------- 具体策略 ----------
def make_scene_bg(rel, w, h):
    base = os.path.basename(rel)
    seed = seed_of(rel)
    rng = random.Random(seed)
    top = np.array(CREAM, dtype=np.float32)
    bot = np.array(PAPER if "Loading" not in base else BUTTER, dtype=np.float32)
    g = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    arr = top[None, None, :] * (1 - g) + bot[None, None, :] * g
    arr = np.broadcast_to(arr, (h, w, 3)).copy()
    # 晨光径向晕染
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = w * 0.78, h * 0.18
    rad = np.sqrt(((xx - cx) / (w * 0.9)) ** 2 + ((yy - cy) / (h * 0.8)) ** 2)
    glow = np.clip(1 - rad, 0, 1)[..., None] ** 2
    arr = arr * (1 + glow * 0.10) + np.array(SUN, dtype=np.float32) * glow * 0.10
    noise = np.random.default_rng(seed).normal(0, 1.7, (h, w, 1))
    arr = np.clip(arr + noise, 0, 255)
    img = Image.fromarray(arr.astype(np.uint8), "RGB").convert("RGBA")

    if base in {"NameBox.png", "levelBarBg.png", "StampLoadingBg_160.png", "Popup_Frame03.png",
                "CillectitionTitleBg.png", "ShopBattlePassBounsBank.png", "LevelLoading1.png",
                "CubeOfTreasureBarBg.png", "BlueReceived.png"}:
        tile = warm_tile(PAPER, w, h, seed, amp=0.035)
        img = tile.convert("RGBA")
        d = ImageDraw.Draw(img, "RGBA")
        img.alpha_composite(hex_bg(w, h, seed))
        d.rounded_rectangle([4, 4, w - 5, h - 5], radius=int(min(w, h) * 0.10), outline=AMBER + (170,), width=max(2, int(min(w, h) * 0.02)))
        for _ in range(5):
            fx = rng.uniform(0.06, 0.94) * w
            fy = rng.uniform(0.10, 0.90) * h
            draw_flower(d, fx, fy, min(w, h) * 0.035, [BUTTER, APRICOT, CREAM][rng.randrange(3)], seed)
        return np.asarray(img).astype(np.float32)

    d = ImageDraw.Draw(img, "RGBA")
    draw_sun(d, w, h, cx, cy, min(w, h) * 0.11)
    # 远山 / 云
    for i in range(3):
        cyc = h * (0.30 + i * 0.07)
        d.ellipse([w * (0.05 + i * 0.28), cyc - h * 0.035, w * (0.42 + i * 0.28), cyc + h * 0.045], fill=(255, 252, 238, 150))
    # 小屋
    cs = min(w, h) * (0.30 if "Loading" in base else 0.26)
    draw_honey_cottage(d, w * 0.74, h * 0.40, cs, seed)
    draw_flower_field(d, w, h, seed, horizon=0.68)
    if base in {"HomeBg2.png", "LoadingBG.png", "LevelLoadingBg1.png", "WiningStreakBanner.png"}:
        draw_mascot(img, w * 0.24, h * 0.74, min(w, h) * 0.13, seed)
    return np.asarray(img.convert("RGBA")).astype(np.float32)


def make_logo(w, h):
    seed = seed_of("logo-warm")
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    tile = warm_tile(HONEY, w - 8, h - 8, seed, amp=0.04)
    mask = Image.new("L", (w - 8, h - 8), 0)
    ImageDraw.Draw(mask).rounded_rectangle([3, 3, w - 11, h - 11], radius=int(h * 0.20), fill=255)
    img.paste(tile, (4, 4), mask)
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle([4, 4, w - 5, h - 5], radius=int(h * 0.20), outline=DEEP + (255,), width=max(3, int(h * 0.025)))
    # 顶部小标
    tw, th = int(w * 0.30), int(h * 0.23)
    tx, ty = (w - tw) // 2, int(h * 0.03)
    tmask = Image.new("L", (tw, th), 0)
    ImageDraw.Draw(tmask).rounded_rectangle([2, 2, tw - 2, th - 2], radius=th // 3, fill=255)
    img.paste(warm_tile(BUTTER, tw, th, seed + 1), (tx, ty), tmask)
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle([tx + 2, ty + 2, tx + tw - 2, ty + th - 2], radius=th // 3, outline=AMBER + (255,), width=max(2, th // 12))
    d.text((tx + tw / 2, ty + th / 2), "拾朵", font=font(th * 0.62), fill=DEEP + (255,), anchor="mm", stroke_width=max(1, th // 16), stroke_fill=CREAM + (255,))
    # 主标题
    title = text_sprite("暖阳归家", int(w * 0.70), int(h * 0.44), CREAM, DEEP, rot=0, pad=0.98)
    img.alpha_composite(title, (int((w - title.width) / 2), int(h * 0.32)))
    draw_mascot(img, int(w * 0.10), int(h * 0.68), h * 0.13, seed)
    draw_honey_cottage(d, w * 0.91, h * 0.75, h * 0.12, seed)
    for fx in (0.06, 0.94):
        draw_flower(d, w * fx, h * 0.20, h * 0.045, CREAM, seed)
    return np.asarray(img).astype(np.float32)


def make_packtitle(w, h):
    seed = seed_of("packtitle-warm")
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    tile = warm_tile(CREAM, w - 8, h - 8, seed, amp=0.035)
    mask = Image.new("L", (w - 8, h - 8), 0)
    ImageDraw.Draw(mask).rounded_rectangle([3, 3, w - 11, h - 11], radius=int(w * 0.08), fill=255)
    img.paste(tile, (4, 4), mask)
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle([4, 4, w - 5, h - 5], radius=int(w * 0.08), outline=AMBER + (255,), width=max(3, int(w * 0.02)))
    draw_sun(d, w, h, w * 0.78, h * 0.12, min(w, h) * 0.09)
    # 顶部拾朵
    tw, th = int(w * 0.54), int(h * 0.17)
    tx, ty = (w - tw) // 2, int(h * 0.05)
    tm = Image.new("L", (tw, th), 0)
    ImageDraw.Draw(tm).rounded_rectangle([2, 2, tw - 2, th - 2], radius=th // 3, fill=255)
    img.paste(warm_tile(BUTTER, tw, th, seed + 3), (tx, ty), tm)
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle([tx + 2, ty + 2, tx + tw - 2, ty + th - 2], radius=th // 3, outline=AMBER + (255,), width=max(2, th // 12))
    d.text((tx + tw / 2, ty + th / 2), "拾 朵", font=font(th * 0.62), fill=DEEP + (255,), anchor="mm", stroke_width=max(1, th // 18), stroke_fill=CREAM + (255,))
    # 暖阳归家 两行
    t1 = text_sprite("暖阳", int(w * 0.78), int(h * 0.20), HONEY, CREAM, rot=0, pad=0.98)
    t2 = text_sprite("归家", int(w * 0.78), int(h * 0.20), AMBER, CREAM, rot=0, pad=0.98)
    img.alpha_composite(t1, (int((w - t1.width) / 2), int(h * 0.27)))
    img.alpha_composite(t2, (int((w - t2.width) / 2), int(h * 0.47)))
    draw_mascot(img, w * 0.50, h * 0.80, min(w, h) * 0.15, seed)
    draw_honey_cottage(d, w * 0.13, h * 0.70, min(w, h) * 0.12, seed)
    draw_flower_field(d, w, h, seed + 7, horizon=0.88)
    return np.asarray(img).astype(np.float32)


def make_combo(text, color, w, h):
    spr = text_sprite(text, w, h, color, CREAM, rot=-5, pad=0.96)
    return np.asarray(spr).astype(np.float32)


def make_stamp(rel, number, w, h):
    folder = os.path.basename(os.path.dirname(rel.replace("/", os.sep)))
    seed = seed_of(rel + "-warm")
    tile_col = [PAPER, BUTTER, APRICOT, CREAM, SUN][seed % 5]
    img = warm_tile(tile_col, w, h, seed, amp=0.035).convert("RGBA")
    img.alpha_composite(hex_bg(w, h, seed))
    d = ImageDraw.Draw(img, "RGBA")
    m = int(min(w, h) * 0.05)
    d.rounded_rectangle([m, m, w - m, h - m], radius=int(min(w, h) * 0.12), outline=AMBER + (200,), width=max(2, m))
    draw_honey_cottage(d, w * 0.72, h * 0.28, min(w, h) * 0.22, seed)
    draw_flower_field(d, w, h, seed + 2, horizon=0.72)
    draw_mascot(img, w * 0.50, h * 0.60, min(w, h) * 0.19, seed)
    label = THEME_LABELS.get(folder, "暖阳小屋")
    lt = text_sprite(label, w * 0.72, h * 0.16, DEEP, CREAM, rot=0, pad=0.96)
    img.alpha_composite(lt, (int((w - lt.width) / 2), int(h * 0.84)))
    if number:
        r = int(min(w, h) * 0.15)
        cx, cy = int(w * 0.14), int(h * 0.15)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=CREAM + (255,), outline=HONEY + (255,), width=max(2, r // 5))
        f = font(r * 1.15)
        tb = d.textbbox((0, 0), str(number), font=f)
        d.text((cx - (tb[2] - tb[0]) / 2 - tb[0], cy - (tb[3] - tb[1]) / 2 - tb[1]), str(number),
               font=f, fill=DEEP + (255,), stroke_width=max(1, r // 12), stroke_fill=CREAM + (255,))
    return np.asarray(img).astype(np.float32)


def make_icon(rel, base, w, h, alpha):
    seed = seed_of(rel + "-icon")
    low = base.lower()
    if any(k in low for k in ("coin", "gold", "point6", "shopicon")):
        col = HONEY
    elif any(k in low for k in ("heart", "life", "recovery", "prop2", "prop20")):
        col = AMBER
    elif any(k in low for k in ("star", "medal", "slider10", "vfx_tex_star")):
        col = SUN
    elif any(k in low for k in ("gift", "chest", "quesgift", "battlepass", "shopgift")):
        col = BUTTER
    elif any(k in low for k in ("green", "check", "add")):
        col = SAGE
    elif any(k in low for k in ("red", "close", "pause", "lock")):
        col = AMBER
    else:
        col = AMBER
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
        d.text((cx, cy), "蜜", font=font(s * 1.3), fill=CREAM + (255,), anchor="mm", stroke_width=max(2, int(s * 0.12)), stroke_fill=DEEP + (255,))
    elif "star" in low or "vfx_tex_star" in low:
        for i in range(8):
            a = i * math.pi / 4
            d.line([cx + math.cos(a) * s * 0.5, cy + math.sin(a) * s * 0.5,
                    cx + math.cos(a) * s * 1.15, cy + math.sin(a) * s * 1.15], fill=CREAM + (235,), width=max(2, int(s * 0.16)))
        d.ellipse([cx - s * 0.42, cy - s * 0.42, cx + s * 0.42, cy + s * 0.42], fill=CREAM + (255,), outline=DEEP + (255,), width=max(1, int(s * 0.08)))
    elif any(k in low for k in ("heart", "life", "recovery", "prop2")):
        draw_flower(d, cx, cy, s * 0.8, CREAM, seed)
    elif "coin" in low or "gold" in low or "shopicon" in low or "point6" in low:
        d.ellipse([cx - s, cy - s, cx + s, cy + s], fill=CREAM + (200,), outline=DEEP + (255,), width=max(2, int(s * 0.10)))
        d.text((cx, cy), "蜜", font=font(s * 1.1), fill=DEEP + (255,), anchor="mm", stroke_width=max(1, int(s * 0.08)), stroke_fill=CREAM + (255,))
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
        draw_flower(d, cx, cy, s * 0.55, CREAM, seed)
    arr = np.asarray(img, dtype=np.float32)
    arr[..., 3] = alpha.astype(np.float32)
    return arr


def make_ware(rel, base, w, h, alpha):
    seed = seed_of(rel + "-ware")
    rng = random.Random(seed)
    col = [PAPER, BUTTER, APRICOT, SAGE, CREAM, HONEY][seed % 6]
    out = fill_alpha(col, alpha, w, h, seed, strength=1.2)
    img = Image.fromarray(out.astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    cx, cy = w / 2, h / 2
    s = min(w, h) * 0.12
    draw_flower(d, cx + rng.uniform(-w * 0.2, w * 0.2), cy + rng.uniform(-h * 0.2, h * 0.2), s, CREAM, seed)
    arr = np.asarray(img, dtype=np.float32)
    arr[..., 3] = alpha.astype(np.float32)
    return arr


def make_fill(rel, tile_name, w, h, alpha):
    mapping = {
        "green": SAGE, "coral": HONEY, "lemon": BUTTER, "sky": SUN,
        "lavender": APRICOT, "peach": APRICOT, "gray": WARM_GRAY, "cream": CREAM,
    }
    col = mapping.get(tile_name, CREAM)
    out = fill_alpha(col, alpha, w, h, seed_of(rel + str(tile_name)), strength=1.2)
    # 浅色面板必须保留暖橘描边，否则在浅底上看不见轮廓
    edge = np.asarray(Image.fromarray(alpha.astype(np.uint8), "L").filter(ImageFilter.FIND_EDGES), dtype=np.float32) / 255.0
    ring = np.clip(edge * 1.7, 0, 1)[..., None]
    out[..., :3] = out[..., :3] * (1 - ring * 0.78) + np.array(AMBER, dtype=np.float32) * ring * 0.78
    return out


def make_recolor3d(rel, w, h, alpha):
    orig, _ = get_orig(rel)
    rgb = np.asarray(orig.convert("RGB"), dtype=np.float32)
    seed = seed_of(rel + "-3d")
    out = remap_warm(rgb, seed)
    if rel.startswith("Resources") or rel.startswith("models"):
        # 旧包装文字 / 品牌图案需彻底糊掉
        blur_px = max(8, int(min(w, h) * 0.055))
        out = np.asarray(Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB").filter(ImageFilter.GaussianBlur(blur_px)), dtype=np.float32)
        out = out * 1.05 + np.array(HONEY, dtype=np.float32) * 0.06
    noise = np.random.default_rng(seed).normal(0, 1.5, (h, w, 1))
    out = np.clip(out + noise, 0, 255)
    return np.dstack([out, alpha.astype(np.float32)])


def make_recolor_hue(rel, w, h, alpha):
    orig, _ = get_orig(rel)
    rgb = np.asarray(orig.convert("RGB"), dtype=np.float32)
    out = remap_warm(rgb, seed_of(rel))
    return np.dstack([out, alpha.astype(np.float32)])


def make_badge(rel, base, w, h, alpha, text):
    seed = seed_of(rel + "-badge")
    out = fill_alpha(AMBER, alpha, w, h, seed, strength=1.0)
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
            elif base == "PackTitle.png":
                out = make_packtitle(w, h)
            elif strat == "bg":
                out = make_scene_bg(rel, w, h)
            elif strat == "icon":
                out = make_icon(rel, base, w, h, alpha)
            elif strat == "ware":
                out = make_ware(rel, base, w, h, alpha)
            elif strat == "stamp":
                folder = os.path.basename(os.path.dirname(rel.replace("/", os.sep)))
                num = m.get("number")
                out = make_stamp(rel, num, w, h)
            elif strat == "fill":
                out = make_fill(rel, m.get("tile", "cream"), w, h, alpha)
            elif strat == "recolor3d":
                out = make_recolor3d(rel, w, h, alpha)
            elif strat == "recolor_hue":
                out = make_recolor_hue(rel, w, h, alpha)
            elif strat == "adbadge":
                out = make_badge(rel, base, w, h, alpha, "蜜")
            elif strat == "received":
                out = make_badge(rel, base, w, h, alpha, "已领取")
            else:
                out = fill_alpha(CREAM, alpha, w, h, seed_of(rel))
            save_same_mode(out, rel)
            stats[strat] += 1
        except Exception as e:
            stats["ERROR_" + str(strat)] += 1
            print("ERR", rel, repr(e), flush=True)
    print(dict(stats))
    print("warm compose done")


if __name__ == "__main__":
    main()
