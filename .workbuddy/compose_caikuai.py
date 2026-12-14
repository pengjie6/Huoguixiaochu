# -*- coding: utf-8 -*-
"""彩块逐光消碎：琉璃棱光 / 冰蓝紫晶 / 磨砂白 的通透消光风换皮合成器。

沿用项目成熟管线：新 RGB + 旧 alpha 保轮廓；尺寸与模式与原图逐像素一致。
全部纯程序化 PIL 绘制：0 积分、无水印、可重复，与「云圃轻种新芽」青绿版彻底割裂。
不改动任何代码逻辑 / .meta / .unity / .prefab / .mat。

核心视觉：
- 货架 → 水晶棱镜托架（三棱柱 + 折射横板）
- 商品 → 内透光琉璃彩块（切面 + 内发光 + 高光）
- 消除 → 棱光碎裂（折射光棱 + 细碎光点）
- 背景 → 冰蓝紫渐变晶体空间
- 主角 → 棱光小精灵（2D 重绘）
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
BAK = os.path.join(WB, "backup_caikuai_20261214")
FONT_PATH = r"C:/Windows/Fonts/msyhbd.ttc"

# ---------- 彩块调色板（彻底避开嫩芽青绿 / 木架 / 陶盆 / 花） ----------
FROST = (234, 241, 250)      # 磨砂白（主底）
ICE = (150, 205, 238)        # 冰蓝
ICE_D = (104, 164, 216)      # 深冰蓝
LILAC = (178, 160, 228)      # 淡晶紫
AMETHYST = (126, 102, 202)   # 紫晶（主色）
PRISM = (108, 224, 232)      # 棱光青
DEEP = (38, 40, 92)          # 深靛（描边 / 文字，浅底用）
NAVY = (26, 28, 70)          # 更深靛
WHITE = (255, 255, 255)
ROSE = (234, 138, 190)       # 玫晶点缀
GOLD = (242, 216, 146)       # 淡金光点
COOL_GRAY = (194, 202, 220)

THEME_LABELS = {
    "1": "初光晶域", "2": "棱镜回廊", "3": "冰晶穹顶", "4": "紫晶秘境",
    "5": "流光工坊", "6": "碎星晶田", "7": "澄光之境", "8": "极光晶渊",
    "900": "棱光盛典",
}

COMBO = {
    "Amazing.png": ("碎晶!", PRISM),
    "Cool.png": ("透亮!", ICE),
    "Great.png": ("棱光!", AMETHYST),
    "Pretty.png": ("绚烂!", ROSE),
    "Wow.png": ("极光碎裂!", LILAC),
}

# 6 色琉璃彩块辨识色（沿用 ID→颜色映射，色相保留以便消除辨识，质感全改琉璃）
GEM_KINDS = [
    dict(name="rose", rgb=(236, 118, 166), deep=(176, 56, 112)),
    dict(name="amber", rgb=(246, 188, 108), deep=(190, 122, 44)),
    dict(name="lemon", rgb=(248, 226, 122), deep=(196, 158, 46)),
    dict(name="sky", rgb=(112, 200, 242), deep=(52, 132, 196)),
    dict(name="lilac", rgb=(172, 130, 234), deep=(108, 70, 180)),
    dict(name="prism", rgb=(112, 230, 214), deep=(46, 158, 148)),
]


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
        # 净化 PIL / bevel 抗锯齿偶发的伪影（品红 R高/G低/B高；黄绿 G高/B极低）；
        # 合法玫晶/淡紫/淡金不受影响（玫晶 B 高、淡金 G≈216 但 B≈146 且非纯黄绿）
        bad = (arr[..., 0] > 170) & (arr[..., 1] < 100) & (arr[..., 2] > 170) & (oa > 0)
        arr[bad, :3] = np.array(FROST, dtype=np.float32)
        # 黄绿伪影：B≈0 且 G-R≈3~12（淡金 B≈112 / 琥珀 B≈108 / 淡黄 B≈122 均不受影响）
        gr = arr[..., 1] - arr[..., 0]
        bad2 = (arr[..., 0] > 180) & (gr > 2) & (gr < 15) & (arr[..., 2] < 30) & (oa > 0)
        arr[bad2, :3] = np.array(FROST, dtype=np.float32)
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
def hsv_to_rgb(h, s, v):
    h6 = (h % 1.0) * 6
    i = int(math.floor(h6)) % 6
    f = h6 - math.floor(h6)
    c = v * s
    x = c * (1 - abs(f % 2 - 1))
    m = v - c
    tab = [(c, x, 0), (x, c, 0), (0, c, x), (0, x, c), (x, 0, c), (c, 0, x)]
    rr, gg, bb = tab[i]
    return ((rr + m) * 255.0, (gg + m) * 255.0, (bb + m) * 255.0)


def remap_crystal(rgb, seed=0):
    """把任意旧色相压到冰蓝紫晶区间（h 0.66-0.76），彻底去除青绿/橘黄/荧光青。

    关键修复（2026-12-14）：原版中心 h=0.615 会把奶油/淡黄原图映射到青蓝，
    叠加亮度增益后 G/B 顶到 255 形成荧光青条带，与冰蓝紫场景割裂。
    新版：色相中心移到紫晶 0.70；低饱和（近白/奶油）走磨砂白偏冰蓝紫，
    只保留很弱的色偏；亮度上限 0.94 防过曝。
    """
    mx = rgb.max(axis=2)
    mn = rgb.min(axis=2)
    v = np.clip(mx, 0, 255) / 255.0
    sat = np.clip((mx - mn) / (mx + 1e-8), 0, 1)
    rng = np.random.default_rng(seed % (2 ** 32))
    jitter = rng.uniform(-0.012, 0.012)
    # 紫晶中心 0.70；低饱和时色相仍落紫蓝区，但由下面的低饱和混合主导成磨砂白
    h = np.clip(0.70 + sat * 0.045 + jitter, 0.66, 0.77)
    s = np.clip(0.16 + sat * 0.42, 0.08, 0.72)
    v2 = np.clip(v * 0.92 + 0.04, 0.34, 0.94)   # 上限 0.94，防 G/B 顶 255
    h6 = h * 6
    i = np.floor(h6).astype(int) % 6
    f = h6 - np.floor(h6)
    c = v2 * s
    x = c * (1 - np.abs(f % 2 - 1))
    m = v2 - c
    rr = np.choose(i, [c, x, 0, 0, x, c]) + m
    gg = np.choose(i, [x, c, c, x, 0, 0]) + m
    bb = np.choose(i, [0, 0, x, c, c, x]) + m
    out = np.dstack([rr, gg, bb])
    # 低饱和原图（奶油/淡黄/浅绿，sat 低）→ 混入磨砂白，得到通透的淡冰蓝紫白
    low = np.clip((0.30 - sat) / 0.30, 0, 1)[..., None]
    frost = np.array(FROST, dtype=np.float32) / 255.0 * np.clip(v2 * 1.02, 0, 1)[..., None]
    out = out * (1 - low * 0.72) + frost * (low * 0.72)
    return out * 255.0


def bevel(rgb, alpha, strength=1.15):
    a = np.asarray(alpha, dtype=np.float32)
    if a.ndim == 3:
        a = a[..., 0]
    blur = max(2, min(a.shape) // 30)
    b = np.asarray(Image.fromarray(a.astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(blur)), dtype=np.float32) / 255.0
    bp = np.pad(b, 1, mode="edge")   # 边缘复制求梯度，避免 np.roll 环绕伪影
    gx = bp[1:-1, 2:] - bp[1:-1, :-2]
    gy = bp[2:, 1:-1] - bp[:-2, 1:-1]
    shade = np.clip(1.0 + strength * 0.5 * (gx + gy), 0.90, 1.10)
    return rgb * shade[..., None]


def crystal_tile(shape_color, w, h, seed, amp=0.03):
    """磨砂白底 + 冰蓝紫晶体微噪 + 极淡竖向渐变。"""
    rng = np.random.default_rng(seed)
    base = np.array(shape_color, dtype=np.float32)
    noise = rng.normal(0, amp * 70, (h, w, 1))
    arr = base[None, None, :] + noise
    g = np.linspace(-5, 5, h, dtype=np.float32)[:, None, None]
    arr = np.clip(arr + g, 40, 255).astype(np.uint8)
    # 先边缘复制扩展再模糊，避免 PIL 0 填充在边界产生黑/品红伪影
    pad = 3
    ext = np.pad(arr, ((pad, pad), (pad, pad), (0, 0)), mode="edge")
    im = Image.fromarray(ext, "RGB").filter(ImageFilter.GaussianBlur(0.6)).crop((pad, pad, pad + w, pad + h))
    return im


def fill_alpha(shape_color, alpha, w, h, seed, strength=1.15):
    tile = crystal_tile(shape_color, w, h, seed)
    rgb = bevel(np.asarray(tile, dtype=np.float32), alpha, strength)
    return np.dstack([rgb, alpha.astype(np.float32)])


# ---------- 彩块装饰组件 ----------
def mix(c1, c2, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


def draw_prism_shelf(d, x, y, w, h):
    """水晶棱镜托架：两根半透明三棱柱 + 折射横板 + 深靛棱线。"""
    # 立柱（三棱柱剪影）
    for px in (x + w * 0.06, x + w * 0.90):
        pw = w * 0.055
        d.polygon([(px, y), (px + pw * 0.5, y - h * 0.02), (px + pw, y),
                   (px + pw, y + h), (px + pw * 0.5, y + h + h * 0.02), (px, y + h)],
                  fill=ICE + (150,), outline=DEEP + (170,), width=max(1, int(h * 0.012)))
        d.line([px + pw * 0.5, y, px + pw * 0.5, y + h], fill=WHITE + (150,), width=max(1, int(pw * 0.25)))
    # 两层折射横板（上表面浅、前立面深）
    for yy, th in ((y, h * 0.10), (y + h * 0.52, h * 0.10)):
        d.polygon([(x + w * 0.03, yy + th), (x + w * 0.97, yy + th),
                   (x + w * 0.90, yy - th * 0.5), (x + w * 0.10, yy - th * 0.5)],
                  fill=LILAC + (210,), outline=DEEP + (200,), width=max(1, int(th * 0.28)))
        d.line([x + w * 0.10, yy - th * 0.4, x + w * 0.90, yy - th * 0.4],
               fill=WHITE + (210,), width=max(1, int(th * 0.18)))


def draw_gem(d, cx, cy, s, color, deep=None, alpha=255, facet=True):
    """内透光琉璃彩块：六边形切面 + 内发光 + 高光 + 深靛描边。"""
    deep = deep or mix(color, DEEP, 0.35)
    # 外发光
    d.ellipse([cx - s * 1.15, cy - s * 1.15, cx + s * 1.15, cy + s * 1.15], fill=color + (int(alpha * 0.20),))
    # 主体六边形
    pts = [(cx + math.cos(math.pi / 6 + k * math.pi / 3) * s,
            cy + math.sin(math.pi / 6 + k * math.pi / 3) * s) for k in range(6)]
    d.polygon(pts, fill=mix(color, WHITE, 0.22) + (alpha,), outline=deep + (alpha,), width=max(1, int(s * 0.09)))
    if facet:
        # 顶部切面（内透光）
        d.polygon([pts[0], pts[1], pts[2], (cx, cy)], fill=mix(color, WHITE, 0.42) + (alpha,))
        d.polygon([pts[3], pts[4], pts[5], (cx, cy)], fill=mix(color, deep, 0.30) + (alpha,))
        # 棱线
        for p in pts[::1]:
            d.line([cx, cy, p[0], p[1]], fill=WHITE + (int(alpha * 0.42),), width=max(1, int(s * 0.05)))
    # 高光点
    d.ellipse([cx - s * 0.52, cy - s * 0.60, cx - s * 0.10, cy - s * 0.24], fill=WHITE + (int(alpha * 0.85),))


def draw_shard(d, x, y, length, ang, color=PRISM, alpha=210):
    """棱光碎片：细长折射光棱（三角楔形）+ 尖端高光。"""
    ca, sa = math.cos(ang), math.sin(ang)
    nx, ny = -sa, ca
    w = length * 0.16
    tip = (x + ca * length, y + sa * length)
    a = (x + nx * w, y + ny * w)
    b = (x - nx * w, y - ny * w)
    mid = (x + ca * length * 0.45, y + sa * length * 0.45)
    d.polygon([a, tip, b], fill=color + (alpha,))
    d.polygon([a, mid, (x, y)], fill=mix(color, WHITE, 0.45) + (alpha,))
    d.line([x, y, tip[0], tip[1]], fill=WHITE + (int(alpha * 0.9),), width=max(1, int(length * 0.035)))


def sparkle_field(img, seed, w, h, count=26):
    """细碎光点场：消除时的细碎光点 / 晶体空间的浮尘。"""
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay, "RGBA")
    rng = random.Random(seed)
    for _ in range(count):
        px, py = rng.uniform(0, w), rng.uniform(0, h)
        r = rng.uniform(1.2, 3.6)
        col = rng.choice([WHITE, PRISM, LILAC, GOLD])
        d.ellipse([px - r, py - r, px + r, py + r], fill=col + (rng.randint(90, 190),))
        if r > 2.2:
            d.line([px - r * 2, py, px + r * 2, py], fill=col + (110,), width=1)
            d.line([px, py - r * 2, px, py + r * 2], fill=col + (110,), width=1)
    img.alpha_composite(lay)


def crystal_shards(img, cx, cy, s, seed, color=ICE):
    """棱光碎裂：中心向外的一圈折射光棱 + 细碎光点。"""
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay, "RGBA")
    rng = random.Random(seed)
    for k in range(9):
        ang = k / 9 * math.tau + rng.uniform(-0.15, 0.15)
        ln = s * rng.uniform(0.7, 1.5)
        col = rng.choice([PRISM, LILAC, ICE, WHITE])
        draw_shard(d, cx, cy, ln, ang, col, 200)
    sparkle_field(img, seed + 7, img.width, img.height, count=14)
    img.alpha_composite(lay)


def draw_mascot(img, cx, cy, s, seed=0):
    """2D 主角「棱光小精灵」：冰晶棱角身体、棱镜冠、透明光翼、深靛描边。"""
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay, "RGBA")
    # 光晕
    d.ellipse([cx - s * 1.10, cy - s * 1.10, cx + s * 1.10, cy + s * 1.15], fill=LILAC + (78,))
    # 透明光翼（左右棱镜片）
    d.polygon([(cx - s * 0.42, cy - s * 0.30), (cx - s * 1.02, cy - s * 0.62),
               (cx - s * 0.88, cy + s * 0.18), (cx - s * 0.40, cy + s * 0.30)],
              fill=PRISM + (95,), outline=DEEP + (150,), width=max(1, int(s * 0.035)))
    d.polygon([(cx + s * 0.42, cy - s * 0.30), (cx + s * 1.02, cy - s * 0.62),
               (cx + s * 0.88, cy + s * 0.18), (cx + s * 0.40, cy + s * 0.30)],
              fill=ICE + (95,), outline=DEEP + (150,), width=max(1, int(s * 0.035)))
    # 身体（倒菱冰晶）
    d.polygon([(cx, cy + s * 0.95), (cx + s * 0.55, cy + s * 0.18),
               (cx + s * 0.44, cy - s * 0.40), (cx, cy - s * 0.62),
               (cx - s * 0.44, cy - s * 0.40), (cx - s * 0.55, cy + s * 0.18)],
              fill=AMETHYST + (255,), outline=DEEP + (255,), width=max(2, int(s * 0.055)))
    d.polygon([(cx, cy + s * 0.85), (cx, cy - s * 0.58), (cx - s * 0.44, cy - s * 0.40),
               (cx - s * 0.55, cy + s * 0.18)], fill=mix(AMETHYST, WHITE, 0.30) + (235,))
    # 脸（磨砂白圆面）
    d.ellipse([cx - s * 0.44, cy - s * 0.62, cx + s * 0.44, cy + s * 0.10], fill=FROST + (255,), outline=DEEP + (255,), width=max(2, int(s * 0.05)))
    # 棱镜冠（三根彩棱）
    for k, col in enumerate([ROSE, PRISM, LILAC]):
        bx = cx + (k - 1) * s * 0.30
        d.polygon([(bx - s * 0.13, cy - s * 0.56), (bx, cy - s * (1.05 + 0.12 * (k == 1))),
                   (bx + s * 0.13, cy - s * 0.56)], fill=col + (255,), outline=DEEP + (235,), width=max(1, int(s * 0.04)))
        d.ellipse([bx - s * 0.05, cy - s * 1.02, bx + s * 0.02, cy - s * 0.94], fill=WHITE + (230,))
    # 表情
    er = max(1, int(s * 0.072))
    d.ellipse([cx - s * 0.20 - er, cy - s * 0.30 - er, cx - s * 0.20 + er, cy - s * 0.30 + er], fill=DEEP + (255,))
    d.ellipse([cx + s * 0.20 - er, cy - s * 0.30 - er, cx + s * 0.20 + er, cy - s * 0.30 + er], fill=DEEP + (255,))
    d.arc([cx - s * 0.18, cy - s * 0.20, cx + s * 0.18, cy + s * 0.02], 20, 160, fill=DEEP + (255,), width=max(1, int(s * 0.04)))
    d.ellipse([cx - s * 0.38, cy - s * 0.18, cx - s * 0.26, cy - s * 0.09], fill=ROSE + (190,))
    d.ellipse([cx + s * 0.26, cy - s * 0.18, cx + s * 0.38, cy - s * 0.09], fill=ROSE + (190,))
    img.alpha_composite(lay)


def text_sprite(text, w, h, fill=DEEP, stroke=FROST, rot=0, pad=0.94):
    """深靛描边文字：fill 为主色，stroke 为描边；先铺深靛底影保证浅底上清晰。"""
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
    d.text((x + sw * 0.42, y + sw * 0.42), text, font=f, fill=NAVY + (130,), stroke_width=sw, stroke_fill=NAVY + (100,))
    d.text((x, y), text, font=f, fill=tuple(fill) + (255,), stroke_width=sw, stroke_fill=tuple(stroke) + (255,))
    if rot:
        img = img.rotate(rot, resample=Image.BICUBIC, expand=False)
    return img


def draw_prism_glow(d, w, h, cx, cy, r):
    """冰紫棱镜光（不是暖阳/晨光太阳）。"""
    for k, (mul, al) in enumerate([(1.7, 24), (1.25, 40), (0.85, 68)]):
        rr = r * mul
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=mix(LILAC, WHITE, 0.5) + (al,))


def crystal_space(img, w, h, seed, light=True):
    """晶体空间底：远景晶簇剪影 + 折射光棱 + 细碎光点。"""
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay, "RGBA")
    rng = random.Random(seed)
    # 远景晶簇（半透明多边形，高低错落）
    n = max(6, (w * h) // 240000)
    for _ in range(n):
        bx = rng.uniform(0, w)
        by = h * rng.uniform(0.55, 1.02)
        ch = h * rng.uniform(0.10, 0.34)
        cw = ch * rng.uniform(0.28, 0.52)
        col = rng.choice([ICE, LILAC, PRISM])
        top = (bx + rng.uniform(-cw * 0.2, cw * 0.2), by - ch)
        d.polygon([(bx - cw / 2, by), top, (bx + cw / 2, by)],
                  fill=mix(col, WHITE, 0.25) + (rng.randint(30, 70),),
                  outline=mix(col, DEEP, 0.25) + (rng.randint(60, 110),), width=1)
        d.line([top[0], top[1], bx, by], fill=WHITE + (90,), width=1)
    if light:
        for _ in range(max(3, n // 3)):
            draw_shard(d, rng.uniform(0, w * 0.9), rng.uniform(0, h * 0.7),
                       min(w, h) * rng.uniform(0.10, 0.24), rng.uniform(0, math.tau),
                       rng.choice([PRISM, LILAC, ICE]), rng.randint(40, 90))
    img.alpha_composite(lay)
    sparkle_field(img, seed + 3, w, h, count=max(12, (w * h) // 42000))


# ---------- 具体策略 ----------
def make_scene_bg(rel, w, h):
    base = os.path.basename(rel)
    seed = seed_of(rel)
    rng = random.Random(seed)
    top = np.array(ICE, dtype=np.float32)
    bot = np.array(FROST if "Loading" not in base else WHITE, dtype=np.float32)
    g = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    arr = top[None, None, :] * (1 - g) + bot[None, None, :] * g
    arr = np.broadcast_to(arr, (h, w, 3)).copy()
    # 紫晶径向辉光
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = w * 0.74, h * 0.14
    rad = np.sqrt(((xx - cx) / (w * 0.9)) ** 2 + ((yy - cy) / (h * 0.8)) ** 2)
    glow = np.clip(1 - rad, 0, 1)[..., None] ** 2
    arr = arr * (1 + glow * 0.06) + np.array(LILAC, dtype=np.float32) * glow * 0.10
    arr = np.clip(arr + np.random.default_rng(seed).normal(0, 1.4, (h, w, 1)), 0, 255)
    img = Image.fromarray(arr.astype(np.uint8), "RGB").convert("RGBA")

    # 按钮底板类：磨砂白 + 晶棱描边 + 彩块点缀
    if base in {"NameBox.png", "levelBarBg.png", "StampLoadingBg_160.png", "Popup_Frame03.png",
                "CillectitionTitleBg.png", "ShopBattlePassBounsBank.png", "LevelLoading1.png",
                "CubeOfTreasureBarBg.png", "BlueReceived.png"}:
        img = crystal_tile(FROST, w, h, seed, amp=0.026).convert("RGBA")
        crystal_space(img, w, h, seed, light=False)
        d = ImageDraw.Draw(img, "RGBA")
        d.rounded_rectangle([4, 4, w - 5, h - 5], radius=int(min(w, h) * 0.10), outline=AMETHYST + (190,), width=max(2, int(min(w, h) * 0.02)))
        for _ in range(4):
            fx = rng.uniform(0.10, 0.90) * w
            fy = rng.uniform(0.15, 0.85) * h
            draw_gem(d, fx, fy, min(w, h) * 0.045, rng.choice([ICE, LILAC, PRISM, ROSE]), alpha=155)
        return np.asarray(img).astype(np.float32)

    crystal_space(img, w, h, seed)
    d = ImageDraw.Draw(img, "RGBA")
    draw_prism_glow(d, w, h, cx, cy, min(w, h) * 0.10)
    # 水晶棱镜托架 + 琉璃彩块
    sx, sy = w * 0.56, h * 0.40
    sw = w * 0.44
    draw_prism_shelf(d, sx, sy, sw, h * 0.42)
    for k in range(3):
        gx = sx + sw * (0.26 + k * 0.24)
        gy = sy + h * 0.06
        draw_gem(d, gx, gy, min(w, h) * 0.055, GEM_KINDS[[3, 4, 0][k]]["rgb"], GEM_KINDS[[3, 4, 0][k]]["deep"])
    # 前景棱光碎裂（体现"消碎"主题）
    crystal_shards(img, w * 0.20, h * 0.62, min(w, h) * 0.10, seed + 11, ICE)
    if base in {"HomeBg2.png", "LoadingBG.png", "LevelLoadingBg1.png", "WiningStreakBanner.png"}:
        draw_mascot(img, w * 0.24, h * 0.78, min(w, h) * 0.13, seed)
    return np.asarray(img.convert("RGBA")).astype(np.float32)


def make_logo(w, h):
    """游戏 logo「彩块逐光消碎」：晶体底板融入环境，logo 清晰显示。"""
    seed = seed_of("logo-caikuai")
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    # 冰蓝紫晶体空间衬底
    bg = crystal_tile(FROST, w, h, seed, amp=0.022).convert("RGBA")
    crystal_space(bg, w, h, seed, light=True)
    mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle([5, 10, w - 6, h - 6], radius=int(h * 0.16), fill=255)
    img.paste(bg, (0, 0), mask)
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle([6, 11, w - 7, h - 7], radius=int(h * 0.16), outline=AMETHYST + (240,), width=max(3, int(h * 0.022)))
    d.rounded_rectangle([11, 16, w - 12, h - 12], radius=int(h * 0.14), outline=PRISM + (150,), width=max(1, int(h * 0.010)))
    # 顶部小牌「彩块」
    tw, th = int(w * 0.25), int(h * 0.22)
    tx, ty = (w - tw) // 2, int(h * 0.02)
    tm = Image.new("L", (tw, th), 0)
    ImageDraw.Draw(tm).rounded_rectangle([2, 2, tw - 2, th - 2], radius=th // 3, fill=255)
    img.paste(crystal_tile(AMETHYST, tw, th, seed + 1), (tx, ty), tm)
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle([tx + 2, ty + 2, tx + tw - 2, ty + th - 2], radius=th // 3, outline=DEEP + (255,), width=max(2, th // 10))
    d.text((tx + tw / 2, ty + th / 2), "彩块", font=font(th * 0.60), fill=WHITE + (255,), anchor="mm",
           stroke_width=max(1, th // 16), stroke_fill=DEEP + (255,))
    # 主标题「逐光消碎」
    title = text_sprite("逐光消碎", int(w * 0.80), int(h * 0.40), DEEP, WHITE, rot=0, pad=0.97)
    img.alpha_composite(title, (int((w - title.width) / 2), int(h * 0.30)))
    # 融入环境：主角 + 彩块 + 棱光碎裂
    draw_mascot(img, int(w * 0.11), int(h * 0.70), h * 0.13, seed)
    draw_gem(d, w * 0.90, h * 0.72, h * 0.10, GEM_KINDS[4]["rgb"], GEM_KINDS[4]["deep"])
    draw_gem(d, w * 0.80, h * 0.84, h * 0.065, GEM_KINDS[0]["rgb"], GEM_KINDS[0]["deep"])
    crystal_shards(img, w * 0.52, h * 0.86, h * 0.07, seed + 5, PRISM)
    return np.asarray(img).astype(np.float32)


def make_packtitle(w, h):
    """PackTitle 左右两片 sprite（372x256 横版）：彩块 / 逐光 / 消碎。"""
    seed = seed_of("packtitle-caikuai")
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([4, 4, w - 5, h - 5], radius=int(w * 0.07), fill=255)
    bg = crystal_tile(FROST, w, h, seed, amp=0.022).convert("RGBA")
    crystal_space(bg, w, h, seed, light=False)
    img.paste(bg, (0, 0), mask)
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle([5, 5, w - 6, h - 6], radius=int(w * 0.07), outline=AMETHYST + (240,), width=max(3, int(w * 0.012)))
    draw_prism_glow(d, w, h, w * 0.86, h * 0.14, min(w, h) * 0.09)
    # 顶部小牌「彩块」
    tw, th = int(w * 0.40), int(h * 0.17)
    tx, ty = (w - tw) // 2, int(h * 0.03)
    tm = Image.new("L", (tw, th), 0)
    ImageDraw.Draw(tm).rounded_rectangle([2, 2, tw - 2, th - 2], radius=th // 3, fill=255)
    img.paste(crystal_tile(AMETHYST, tw, th, seed + 3), (tx, ty), tm)
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle([tx + 2, ty + 2, tx + tw - 2, ty + th - 2], radius=th // 3, outline=DEEP + (255,), width=max(2, th // 12))
    d.text((tx + tw / 2, ty + th / 2), "彩 块", font=font(th * 0.58), fill=WHITE + (255,), anchor="mm",
           stroke_width=max(1, th // 18), stroke_fill=DEEP + (255,))
    t1 = text_sprite("逐光", int(w * 0.62), int(h * 0.20), DEEP, WHITE, rot=0, pad=0.98)
    t2 = text_sprite("消碎", int(w * 0.62), int(h * 0.20), AMETHYST, WHITE, rot=0, pad=0.98)
    img.alpha_composite(t1, (int((w - t1.width) / 2), int(h * 0.26)))
    img.alpha_composite(t2, (int((w - t2.width) / 2), int(h * 0.47)))
    draw_mascot(img, w * 0.50, h * 0.84, min(w, h) * 0.15, seed)
    draw_gem(d, w * 0.13, h * 0.66, min(w, h) * 0.075, GEM_KINDS[3]["rgb"], GEM_KINDS[3]["deep"])
    draw_gem(d, w * 0.87, h * 0.66, min(w, h) * 0.075, GEM_KINDS[4]["rgb"], GEM_KINDS[4]["deep"])
    return np.asarray(img).astype(np.float32)


def make_combo(text, color, w, h):
    # 彩色填充 + 磨砂白描边 + 深靛底影；配合碎裂光棱
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    spr = text_sprite(text, w, h, mix(color, WHITE, 0.18), DEEP, rot=-5, pad=0.95)
    lay.alpha_composite(spr)
    d = ImageDraw.Draw(lay, "RGBA")
    draw_shard(d, w * 0.10, h * 0.80, min(w, h) * 0.22, -0.7, PRISM, 190)
    draw_shard(d, w * 0.90, h * 0.20, min(w, h) * 0.22, 2.4, LILAC, 190)
    return np.asarray(lay).astype(np.float32)


def make_stamp(rel, number, w, h):
    folder = os.path.basename(os.path.dirname(rel.replace("/", os.sep)))
    seed = seed_of(rel + "-caikuai")
    tile_col = [FROST, ICE, LILAC, AMETHYST, WHITE][seed % 5]
    img = crystal_tile(tile_col, w, h, seed, amp=0.028).convert("RGBA")
    crystal_space(img, w, h, seed, light=False)
    d = ImageDraw.Draw(img, "RGBA")
    m = int(min(w, h) * 0.05)
    d.rounded_rectangle([m, m, w - m, h - m], radius=int(min(w, h) * 0.12), outline=AMETHYST + (215,), width=max(2, m))
    draw_prism_shelf(d, w * 0.55, h * 0.20, w * 0.38, h * 0.48)
    draw_gem(d, w * 0.70, h * 0.26, min(w, h) * 0.12, GEM_KINDS[4]["rgb"], GEM_KINDS[4]["deep"])
    draw_gem(d, w * 0.84, h * 0.28, min(w, h) * 0.10, GEM_KINDS[0]["rgb"], GEM_KINDS[0]["deep"])
    draw_mascot(img, w * 0.32, h * 0.56, min(w, h) * 0.19, seed)
    label = THEME_LABELS.get(folder, "澄光之境")
    lt = text_sprite(label, w * 0.72, h * 0.16, DEEP, WHITE, rot=0, pad=0.96)
    img.alpha_composite(lt, (int((w - lt.width) / 2), int(h * 0.84)))
    if number:
        r = int(min(w, h) * 0.15)
        cx, cy = int(w * 0.14), int(h * 0.15)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=FROST + (255,), outline=AMETHYST + (255,), width=max(2, r // 5))
        f = font(r * 1.15)
        tb = d.textbbox((0, 0), str(number), font=f)
        d.text((cx - (tb[2] - tb[0]) / 2 - tb[0], cy - (tb[3] - tb[1]) / 2 - tb[1]), str(number),
               font=f, fill=DEEP + (255,), stroke_width=max(1, r // 12), stroke_fill=WHITE + (255,))
    return np.asarray(img).astype(np.float32)


def make_icon(rel, base, w, h, alpha):
    seed = seed_of(rel + "-icon")
    low = base.lower()
    if any(k in low for k in ("coin", "gold", "point6", "shopicon")):
        col = AMETHYST
    elif any(k in low for k in ("heart", "life", "recovery", "prop2", "prop20")):
        col = ROSE
    elif any(k in low for k in ("star", "medal", "slider10", "vfx_tex_star")):
        col = PRISM
    elif any(k in low for k in ("gift", "chest", "quesgift", "battlepass", "shopgift")):
        col = LILAC
    elif any(k in low for k in ("green", "check", "add")):
        col = PRISM
    elif any(k in low for k in ("red", "close", "pause", "lock")):
        col = ICE_D
    else:
        col = AMETHYST
    out = fill_alpha(col, alpha, w, h, seed, strength=1.25)
    img = Image.fromarray(out.astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    cx, cy = w / 2, h / 2
    s = min(w, h) * 0.26
    if "vfx_tex" in low:
        # 特效贴图：棱光碎裂 + 细碎光点
        crystal_shards(img, cx, cy, s * 2.4, seed, col)
    elif "details" in low or "red-tips" in low:
        mark = "?" if "details" in low else "!"
        d.text((cx, cy), mark, font=font(s * 1.5), fill=WHITE + (255,), anchor="mm",
               stroke_width=max(2, int(s * 0.14)), stroke_fill=DEEP + (255,))
    elif any(k in low for k in ("close", "pause")):
        if "pause" in low:
            d.rounded_rectangle([cx - s * 0.70, cy - s * 0.85, cx - s * 0.18, cy + s * 0.85], radius=int(s * 0.12), fill=WHITE + (255,))
            d.rounded_rectangle([cx + s * 0.18, cy - s * 0.85, cx + s * 0.70, cy + s * 0.85], radius=int(s * 0.12), fill=WHITE + (255,))
        else:
            d.line([cx - s * 0.62, cy - s * 0.62, cx + s * 0.62, cy + s * 0.62], fill=WHITE + (255,), width=max(2, int(s * 0.22)))
            d.line([cx + s * 0.62, cy - s * 0.62, cx - s * 0.62, cy + s * 0.62], fill=WHITE + (255,), width=max(2, int(s * 0.22)))
    elif any(k in low for k in ("music", "sound", "vibration")):
        d.ellipse([cx - s * 0.55, cy + s * 0.35, cx - s * 0.15, cy + s * 0.75], fill=WHITE + (255,))
        d.line([cx - s * 0.15, cy + s * 0.65, cx - s * 0.15, cy - s * 0.80], fill=WHITE + (255,), width=max(2, int(s * 0.14)))
        d.line([cx - s * 0.15, cy - s * 0.80, cx + s * 0.55, cy - s * 0.55], fill=WHITE + (255,), width=max(2, int(s * 0.14)))
    elif "prop20" in low or "adsicon" in low:
        d.text((cx, cy), "晶", font=font(s * 1.3), fill=WHITE + (255,), anchor="mm", stroke_width=max(2, int(s * 0.12)), stroke_fill=DEEP + (255,))
    elif "star" in low or "vfx_tex_star" in low:
        for i in range(8):
            a = i * math.pi / 4
            d.line([cx + math.cos(a) * s * 0.5, cy + math.sin(a) * s * 0.5,
                    cx + math.cos(a) * s * 1.15, cy + math.sin(a) * s * 1.15], fill=WHITE + (235,), width=max(2, int(s * 0.16)))
        d.ellipse([cx - s * 0.42, cy - s * 0.42, cx + s * 0.42, cy + s * 0.42], fill=WHITE + (255,), outline=DEEP + (255,), width=max(1, int(s * 0.08)))
    elif any(k in low for k in ("heart", "life", "recovery", "prop2")):
        draw_gem(d, cx, cy + s * 0.15, s * 0.62, ROSE)
    elif "coin" in low or "gold" in low or "shopicon" in low or "point6" in low:
        d.ellipse([cx - s, cy - s, cx + s, cy + s], fill=FROST + (220,), outline=DEEP + (255,), width=max(2, int(s * 0.10)))
        d.text((cx, cy), "晶", font=font(s * 1.05), fill=DEEP + (255,), anchor="mm", stroke_width=max(1, int(s * 0.08)), stroke_fill=WHITE + (255,))
    elif any(k in low for k in ("gift", "chest", "quesgift", "battlepass", "shopgift")):
        d.rounded_rectangle([cx - s * 0.8, cy - s * 0.4, cx + s * 0.8, cy + s * 0.8], radius=int(s * 0.16), fill=FROST + (245,), outline=DEEP + (255,), width=max(2, int(s * 0.10)))
        d.line([cx - s * 0.8, cy - s * 0.1, cx + s * 0.8, cy - s * 0.1], fill=DEEP + (255,), width=max(2, int(s * 0.08)))
        d.line([cx, cy - s * 0.4, cx, cy + s * 0.8], fill=DEEP + (255,), width=max(2, int(s * 0.08)))
    elif "lock" in low:
        d.arc([cx - s * 0.55, cy - s * 1.1, cx + s * 0.55, cy - s * 0.1], 180, 360, fill=DEEP + (255,), width=max(2, int(s * 0.15)))
        d.rounded_rectangle([cx - s * 0.75, cy - s * 0.2, cx + s * 0.75, cy + s * 0.9], radius=int(s * 0.15), fill=FROST + (245,), outline=DEEP + (255,), width=max(2, int(s * 0.10)))
    elif "timer" in low or "compass" in low:
        d.ellipse([cx - s, cy - s, cx + s, cy + s], fill=FROST + (235,), outline=DEEP + (255,), width=max(2, int(s * 0.10)))
        d.line([cx, cy, cx + s * 0.55, cy - s * 0.35], fill=DEEP + (255,), width=max(2, int(s * 0.10)))
    else:
        draw_gem(d, cx, cy + s * 0.15, s * 0.5, col)
    arr = np.asarray(img, dtype=np.float32)
    arr[..., 3] = alpha.astype(np.float32)
    return arr


def make_ware(rel, base, w, h, alpha):
    """商品 UI 图 → 内透光琉璃彩块。"""
    seed = seed_of(rel + "-ware")
    k = GEM_KINDS[seed % len(GEM_KINDS)]
    out = fill_alpha(mix(k["rgb"], WHITE, 0.35), alpha, w, h, seed, strength=1.15)
    img = Image.fromarray(out.astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    cx, cy = w / 2, h / 2
    s = min(w, h)
    draw_gem(d, cx, cy, s * 0.30, k["rgb"], k["deep"])
    # 伴生细碎光点
    sparkle_field(img, seed + 2, w, h, count=6)
    arr = np.asarray(img, dtype=np.float32)
    arr[..., 3] = alpha.astype(np.float32)
    return arr


def make_fill(rel, tile_name, w, h, alpha):
    mapping = {
        "green": PRISM, "coral": ROSE, "lemon": (246, 220, 126), "sky": ICE,
        "lavender": LILAC, "peach": (236, 196, 176), "gray": COOL_GRAY, "cream": FROST,
    }
    col = mapping.get(tile_name, FROST)
    out = fill_alpha(col, alpha, w, h, seed_of(rel + str(tile_name)), strength=1.18)
    edge = np.asarray(Image.fromarray(alpha.astype(np.uint8), "L").filter(ImageFilter.FIND_EDGES), dtype=np.float32) / 255.0
    ring = np.clip(edge * 1.7, 0, 1)[..., None]
    out[..., :3] = out[..., :3] * (1 - ring * 0.78) + np.array(AMETHYST, dtype=np.float32) * ring * 0.78
    return out


def make_recolor3d(rel, w, h, alpha):
    """3D 房间/货架/背景贴图：整片压到冰蓝紫晶体空间。"""
    orig, _ = get_orig(rel)
    rgb = np.asarray(orig.convert("RGB"), dtype=np.float32)
    seed = seed_of(rel + "-3d")
    out = remap_crystal(rgb, seed)
    if rel.startswith("Resources") or rel.startswith("models"):
        blur_px = max(8, int(min(w, h) * 0.055))
        out = np.asarray(Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB").filter(ImageFilter.GaussianBlur(blur_px)), dtype=np.float32)
        out = out * 1.04 + np.array(FROST, dtype=np.float32) * 0.05
    out = np.clip(out + np.random.default_rng(seed).normal(0, 1.4, (h, w, 1)), 0, 255)
    return np.dstack([out, alpha.astype(np.float32)])


def make_recolor_hue(rel, w, h, alpha):
    orig, _ = get_orig(rel)
    rgb = np.asarray(orig.convert("RGB"), dtype=np.float32)
    out = remap_crystal(rgb, seed_of(rel))
    return np.dstack([out, alpha.astype(np.float32)])


def make_badge(rel, base, w, h, alpha, text):
    seed = seed_of(rel + "-badge")
    out = fill_alpha(AMETHYST, alpha, w, h, seed, strength=1.0)
    img = Image.fromarray(out.astype(np.uint8), "RGBA")
    spr = text_sprite(text, w * 0.72, h * 0.55, WHITE, DEEP, rot=0, pad=0.96)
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
                out = make_badge(rel, base, w, h, alpha, "晶")
            elif strat == "received":
                out = make_badge(rel, base, w, h, alpha, "已领取")
            else:
                out = fill_alpha(FROST, alpha, w, h, seed_of(rel))
            save_same_mode(out, rel)
            stats[strat] += 1
        except Exception as e:
            stats["ERROR_" + str(strat)] += 1
            print("ERR", rel, repr(e), flush=True)
    print(dict(stats))
    print("caikuai compose done")


if __name__ == "__main__":
    main()
