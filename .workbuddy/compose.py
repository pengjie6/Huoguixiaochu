# -*- coding: utf-8 -*-
"""Compose final UI images. v2: reduced AI bases + procedural clay variations."""
import os, json, math, hashlib, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

WB = r"D:/unitystudy/project/huoguixiaochu/.workbuddy"
ROOT = r"D:/unitystudy/project/huoguixiaochu/Assets"
BACKUP = os.path.join(WB, "backup_ui")
GEN = os.path.join(WB, "gen")
FONT_PATH = r"C:/Windows/Fonts/msyhbd.ttc"  # 微软雅黑粗体：全汉字覆盖（项目字体缺 捏/遇/哇/塞/园）
rnd = random.Random(20261128)

def font(sz):
    return ImageFont.truetype(FONT_PATH, int(sz))

def load_gen(name):
    p = os.path.join(GEN, name)
    if os.path.exists(p) and os.path.getsize(p) > 3000:
        return Image.open(p).convert("RGBA")
    return None

def crop_wm(im):
    w, h = im.size
    return im.crop((0, 0, w, int(h * 0.86)))

def cover_resize(im, w, h):
    s = max(w / im.width, h / im.height)
    nw, nh = max(w, int(im.width * s + 0.5)), max(h, int(im.height * s + 0.5))
    im = im.resize((nw, nh), Image.LANCZOS)
    x = (nw - w) // 2; y = (nh - h) // 2
    return im.crop((x, y, x + w, y + h))

def rgb_to_hsv_np(rgb):
    mx = rgb.max(axis=2); mn = rgb.min(axis=2)
    diff = mx - mn + 1e-8
    h = np.zeros_like(mx)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    m = mx == r; h[m] = ((g - b)[m] / diff[m]) % 6
    m2 = (mx == g) & ~m; h[m2] = (b - r)[m2] / diff[m2] + 2
    m3 = (mx == b) & ~m & ~m2; h[m3] = (r - g)[m3] / diff[m3] + 4
    s = np.clip(diff / (mx + 1e-8), 0, 1)
    return h / 6, s, mx

def hsv_to_rgb_np(h, s, v):
    h6 = h * 6
    i = np.floor(h6).astype(int) % 6
    f = h6 - np.floor(h6)
    p = v * (1 - s); q = v * (1 - f * s); t = v * (1 - (1 - f) * s)
    rr = np.choose(i, [v, q, p, p, t, v]); gg = np.choose(i, [t, v, v, q, p, p]); bb = np.choose(i, [p, p, t, v, v, q])
    return np.dstack([rr, gg, bb])

def hue_shift(im, delta, sat=1.0, val=1.0):
    rgb = np.asarray(im.convert("RGB")).astype(np.float32) / 255.0
    h, s, v = rgb_to_hsv_np(rgb)
    hsv = hsv_to_rgb_np((h + delta) % 1.0, np.clip(s * sat, 0, 1), np.clip(v * val, 0, 1))
    out = np.dstack([hsv * 255, np.asarray(im.getchannel("A")).astype(np.float32)])
    return out

def vary(art, key, hue_amt=0.05, zoom_max=0.08):
    """Procedural variation so each derived image is distinct."""
    seed = abs(hash(key)) % (2**31)
    r = random.Random(seed)
    w, h = art.size
    z = r.uniform(0, zoom_max)
    if z > 0.01:
        dx, dy = int(w * z), int(h * z)
        art = art.crop((r.randint(0, dx), r.randint(0, dy), w - r.randint(0, dx), h - r.randint(0, dy)))
    if r.random() < 0.5:
        art = art.transpose(Image.FLIP_LEFT_RIGHT)
    arr = hue_shift(art, r.uniform(-hue_amt, hue_amt), r.uniform(0.92, 1.08), r.uniform(0.95, 1.06))
    return arr

def bevel(rgb, alpha_arr, strength=1.4):
    a_img = Image.fromarray(alpha_arr.astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(max(2, min(alpha_arr.shape) // 30)))
    b = np.asarray(a_img).astype(np.float32) / 255.0
    gx = np.roll(b, 1, axis=1) - np.roll(b, -1, axis=1)
    gy = np.roll(b, 1, axis=0) - np.roll(b, -1, axis=0)
    shade = 1.0 + strength * (gx + gy) + 0.35 * (b - alpha_arr / 255.0)
    shade = np.clip(shade, 0.55, 1.45)[..., None]
    return np.clip(rgb * shade, 0, 255)

def save_same_mode(img_arr, rel_path):
    orig = Image.open(os.path.join(BACKUP, rel_path.replace("/", os.sep)))
    ow, oh = orig.size
    if img_arr.shape[0] != oh or img_arr.shape[1] != ow:
        img_arr = np.asarray(cover_resize(Image.fromarray(np.clip(img_arr, 0, 255).astype(np.uint8), "RGBA"), ow, oh))
    arr = img_arr
    if orig.mode == "RGB":
        a = arr[..., 3:4].astype(np.float32) / 255.0
        arr = (arr[..., :3] * a + 255 * (1 - a)).astype(np.uint8)
        out = Image.fromarray(arr, "RGB")
    else:
        out = Image.fromarray(arr.astype(np.uint8), "RGBA")
    out.save(os.path.join(ROOT, rel_path.replace("/", os.sep)), "PNG")

def get_alpha(rel):
    im = Image.open(os.path.join(BACKUP, rel.replace("/", os.sep))).convert("RGBA")
    return im, np.asarray(im)[:, :, 3].copy()

def tile_image(tile_name, w, h):
    """Procedural soft-matte clay texture tile (no AI dependency)."""
    cols = {"green": (118, 196, 148), "coral": (243, 118, 106), "lemon": (248, 196, 92),
            "sky": (112, 186, 206), "lavender": (172, 150, 220), "peach": (246, 158, 102),
            "gray": (188, 188, 190), "cream": (247, 241, 226)}
    base = cols.get(tile_name, (240, 235, 220))
    tw = th = 256
    rng = random.Random(hash(tile_name) % (2**31))
    img = Image.new("RGB", (tw, th), base)
    d = ImageDraw.Draw(img)
    for _ in range(28):
        dx = rng.randint(-40, tw); dy = rng.randint(-40, th)
        rr = rng.randint(18, 70)
        k = rng.uniform(-0.075, 0.075)
        c = tuple(max(0, min(255, int(v * (1 + k)))) for v in base)
        d.ellipse([dx, dy, dx + rr, dy + rr], fill=c)
    img = img.filter(ImageFilter.GaussianBlur(10))
    arr = np.asarray(img).astype(np.float32)
    noise = np.random.default_rng(hash(tile_name) % (2**31)).normal(0, 2.2, arr.shape[:2])[..., None]
    arr = np.clip(arr + noise, 0, 255)
    # subtle top-light gradient
    grad = np.linspace(1.04, 0.96, th)[:, None, None]
    arr = np.clip(arr * grad, 0, 255)
    t = Image.fromarray(arr.astype(np.uint8), "RGB").convert("RGBA")
    canvas = Image.new("RGBA", (w, h))
    for y in range(0, h, th):
        for x in range(0, w, tw):
            canvas.paste(t, (x, y))
    return canvas

def apply_fill(rel, tile_name, strength=1.2):
    orig, alpha = get_alpha(rel)
    w, h = orig.size
    tile = tile_image(tile_name, w, h)
    rgb = bevel(np.asarray(tile.convert("RGB")).astype(np.float32), alpha.astype(np.float32), strength)
    return np.dstack([rgb, alpha.astype(np.float32)])

def apply_ai(art, rel, strength=1.4):
    orig, alpha = get_alpha(rel)
    w, h = orig.size
    art = cover_resize(crop_wm(art), w, h)
    rgb = bevel(np.asarray(art.convert("RGB")).astype(np.float32), alpha.astype(np.float32), strength)
    return np.dstack([rgb, alpha.astype(np.float32)])

def make_text_sprite(text, w, h, fill_rgb, stroke_rgb=(255, 255, 255), rot=-6):
    """Colored text + thick outline + shadow (cute sticker style)."""
    w, h = int(w), int(h)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    lo, hi = 8, max(h * 2, 16)
    best = 8
    while lo <= hi:
        mid = (lo + hi) // 2
        f = font(mid)
        bbox = d.textbbox((0, 0), text, font=f, stroke_width=max(3, mid // 8))
        if bbox[2] - bbox[0] <= w * 0.94 and bbox[3] - bbox[1] <= h * 0.88:
            best = mid; lo = mid + 1
        else:
            hi = mid - 1
    f = font(best)
    sw = max(3, best // 8)
    bbox = d.textbbox((0, 0), text, font=f, stroke_width=sw)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = (w - tw) // 2 - bbox[0]; y = (h - th) // 2 - bbox[1]
    d.text((x + sw // 2, y + sw // 2), text, font=f, fill=(45, 40, 60, 130), stroke_width=sw, stroke_fill=(45, 40, 60, 130))
    d.text((x, y), text, font=f, fill=tuple(fill_rgb) + (255,), stroke_width=sw, stroke_fill=tuple(stroke_rgb) + (255,))
    if rot:
        img = img.rotate(rot, resample=Image.BICUBIC, expand=False)
    return img

def star_poly(cx, cy, r, points=5):
    pts = []
    for i in range(points * 2):
        ang = -math.pi / 2 + i * math.pi / points
        rad = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    return pts

def draw_clay_star(d, cx, cy, r):
    d.polygon(star_poly(cx, cy, r), fill=(250, 205, 100, 255), outline=(150, 105, 35, 255))
    d.polygon(star_poly(cx - r * 0.1, cy - r * 0.12, r * 0.5), fill=(255, 236, 185, 255))

def banner_logo(w, h):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    pad = int(min(w, h) * 0.06)
    bw, bh = w - pad * 2, h - pad * 2
    tile = tile_image("green", bw, bh)
    mask = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(mask).rounded_rectangle([4, 4, bw - 4, bh - 4], radius=int(bh * 0.26), fill=255)
    img.paste(tile, (pad, pad), mask)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([4 + pad, 4 + pad, bw - 4 + pad, bh - 4 + pad], radius=int(bh * 0.26),
                        outline=(60, 110, 90, 255), width=max(3, int(bh * 0.035)))
    rw = int(bw * 0.30); rh = int(bh * 0.30)
    rx = pad + (bw - rw) // 2; ry = max(pad - int(rh * 0.45), 4)
    tile2 = tile_image("lavender", rw, rh)
    mask2 = Image.new("L", (rw, rh), 0)
    ImageDraw.Draw(mask2).rounded_rectangle([2, 2, rw - 2, rh - 2], radius=rh // 3, fill=255)
    img.paste(tile2, (rx, ry), mask2)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([rx + 2, ry + 2, rx + rw - 2, ry + rh - 2], radius=rh // 3,
                        outline=(95, 80, 140, 255), width=max(2, int(rh * 0.05)))
    f_small = font(rh * 0.6)
    tb = d.textbbox((0, 0), "捏捏乐园", font=f_small)
    d.text((rx + (rw - (tb[2] - tb[0])) / 2 - tb[0], ry + (rh - (tb[3] - tb[1])) / 2 - tb[1]),
           "捏捏乐园", font=f_small, fill=(255, 255, 255, 255))
    txt_area_y = pad + int(bh * 0.26)
    txt_img = make_text_sprite("乐捏消除奇遇", bw - int(bw * 0.2), bh - int(bh * 0.30) - pad,
                               (255, 255, 255), (60, 105, 88), rot=0)
    img.alpha_composite(txt_img, (pad + int(bw * 0.1), txt_area_y + int(bh * 0.02)))
    draw_clay_star(d, pad + int(bw * 0.055), pad + int(bh * 0.5), int(bh * 0.09))
    draw_clay_star(d, pad + bw - int(bw * 0.055), pad + int(bh * 0.5), int(bh * 0.09))
    return np.asarray(img).astype(np.float32)

def banner_packtitle(w, h):
    # 场景显示区为 189x256 竖版（Simple 拉伸），输出 2 倍分辨率 378x512 避免压扁
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    pad = int(w * 0.04)
    # 顶部薰衣草横带：乐捏乐园
    t1h = int(h * 0.22); t1w = w - pad * 2
    tile1 = tile_image("lavender", t1w, t1h)
    m1 = Image.new("L", (t1w, t1h), 0)
    ImageDraw.Draw(m1).rounded_rectangle([3, 3, t1w - 3, t1h - 3], radius=t1h // 4, fill=255)
    y1 = pad
    img.paste(tile1, (pad, y1), m1)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([pad + 3, y1 + 3, pad + t1w - 3, y1 + t1h - 3], radius=t1h // 4,
                        outline=(95, 80, 140, 255), width=max(3, int(t1h * 0.06)))
    f1 = font(t1h * 0.52)
    tb = d.textbbox((0, 0), "乐捏乐园", font=f1, stroke_width=int(t1h * 0.05))
    d.text((pad + (t1w - (tb[2] - tb[0])) / 2 - tb[0], y1 + (t1h - (tb[3] - tb[1])) / 2 - tb[1]), "乐捏乐园",
           font=f1, fill=(255, 255, 255, 255), stroke_width=int(t1h * 0.05), stroke_fill=(95, 80, 140, 255))
    # 底部大薄荷面板：乐捏消除奇遇
    y2 = y1 + int(t1h * 0.92)
    t2h = h - y2 - pad; t2w = w - pad * 2
    tile2 = tile_image("green", t2w, t2h)
    m2 = Image.new("L", (t2w, t2h), 0)
    ImageDraw.Draw(m2).rounded_rectangle([3, 3, t2w - 3, t2h - 3], radius=int(t2h * 0.14), fill=255)
    img.paste(tile2, (pad, y2), m2)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([pad + 3, y2 + 3, pad + t2w - 3, y2 + t2h - 3], radius=int(t2h * 0.14),
                        outline=(60, 110, 90, 255), width=max(3, int(t2h * 0.02)))
    txt = make_text_sprite("乐捏消除", t2w * 0.86, t2h * 0.4, (255, 255, 255), (60, 105, 88), rot=0)
    img.alpha_composite(txt, (pad + int(t2w * 0.07), y2 + int(t2h * 0.14)))
    txt2 = make_text_sprite("奇遇", t2w * 0.5, t2h * 0.3, (255, 255, 255), (60, 105, 88), rot=-3)
    img.alpha_composite(txt2, (pad + int(t2w * 0.25), y2 + int(t2h * 0.58)))
    draw_clay_star(d, pad + int(t2w * 0.14), y2 + int(t2h * 0.68), int(t2h * 0.07))
    draw_clay_star(d, pad + int(t2w * 0.86), y2 + int(t2h * 0.28), int(t2h * 0.06))
    return np.asarray(img).astype(np.float32)

COMBO = {
    "Amazing.png": ("太棒了!", (168, 96, 230)),
    "Cool.png": ("超酷!", (240, 98, 90)),
    "Great.png": ("捏得好!", (96, 200, 110)),
    "Pretty.png": ("萌翻了!", (86, 170, 235)),
    "Wow.png": ("哇塞!", (245, 180, 60)),
}

ICON_AI = {
    "Icon_Heart.png", "LifeIocn.png", "LifeLongIcon.png", "prop2.png",
    "Icon_Star.png", "Star.png", "Slider10_Icon.png",
    "Icon_Chest.png", "Icon_Gift.png", "ShopGiftImg2.png", "GM3D_Quesgift_ani copy.png",
    "BattlePassGifeIcon.png", "Icon_Compass.png", "Icon_Map.png", "Icon_ImageIcon_Lock01_l.png",
    "Icon_PictoIcon_Timer.png", "prop10.png", "prop11.png", "prop13.png",
    "Hook_160.png", "recovery-icon.png", "Medal1.png",
}
COINS = {
    "GoldIcon.png": "coin1.png", "Icon_Gold.png": "coin1.png", "prop0.png": "coin1.png",
    "AdsGold.png": "coin1.png",
    "Icon_Golds.png": "coin2.png", "Gold1.png": "coin2.png", "Gold2.png": "coin2.png",
    "Gold3.png": "coin3.png", "Gold4.png": "coin3.png", "Gold5.png": "coin3.png",
    "Gold6.png": "coin4.png", "ShopGold3.png": "coin4.png", "ShopGold4.png": "coin3.png",
    "ShopGold5.png": "coin4.png", "Icon_ShopIcon_Gold0.png": "coin2.png",
    "Icon_ShopIcon_Gold1.png": "coin3.png", "Icon_ShopIcon_Gold2.png": "coin4.png",
    "Icon_ShopIcon_Gold3.png": "coin4.png", "Icon_ShopIcon_Gold4.png": "coin3.png",
    "AdsGoldBox.png": "coin2.png", "GoldBox.png": "coin2.png", "Point6.png": "coin3.png",
}
ICON_TILE = {
    "MusicIcon.png": "cream", "MusicIconClose.png": "cream", "SoundIcon.png": "cream",
    "SoundIconClose.png": "cream", "Vibration.png": "cream", "VibrationClose.png": "cream",
    "Icon_PictoIcon_Close01.png": "cream", "Pictoicon_Control_Pause.Png": "sky",
    "Pictoicon_Home_1.Png": "green", "Pictoicon_Map_1.Png": "sky", "Pictoicon_Paper_0.Png": "cream",
    "Pictoicon_Ranking.Png": "coral", "Pictoicon_Setting.Png": "sky", "Pictoicon_Shop_0.Png": "green",
    "Pictoicon_Tap.Png": "lemon", "TabHomeIcon.png": "green",
    "Toggle_Check_Green.png": "green", "StatusBarBtn_Add_Green.png": "green", "AddBtn.png": "green",
    "red-tips.png": "coral", "Details_160.png": "peach",
    "Medal2.png": "gray", "Medal3.png": "peach",
}
THEMES = {"1", "2", "3", "4", "5", "6", "7", "8", "900"}

def hue_recolor_file(rel, shift, sat=0.9, val=1.05):
    im = Image.open(os.path.join(BACKUP, rel.replace("/", os.sep))).convert("RGBA")
    return hue_shift(im, shift, sat, val)

FOLDER_PALETTES = {
    "1": ((255, 214, 228), (255, 170, 200)), "2": ((190, 232, 255), (120, 195, 240)),
    "3": ((212, 240, 200), (150, 210, 140)), "4": ((214, 226, 255), (160, 185, 245)),
    "5": ((255, 232, 200), (250, 195, 130)), "6": ((226, 247, 210), (185, 230, 150)),
    "7": ((255, 224, 214), (250, 180, 160)), "8": ((226, 218, 250), (180, 168, 240)),
    "900": ((255, 226, 200), (250, 185, 140)),
}

def procedural_stamp(rel, number, w, h):
    key = os.path.basename(os.path.dirname(rel))
    c1, c2 = FOLDER_PALETTES.get(key, ((240, 240, 230), (210, 220, 200)))
    seed = abs(hash(rel)) % (2**31)
    r = random.Random(seed)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # stamp card with perforated feel: rounded rect + inner rounded rect
    m = int(min(w, h) * 0.04)
    d.rounded_rectangle([m, m, w - m, h - m], radius=int(min(w, h) * 0.10), fill=c2 + (255,))
    d.rounded_rectangle([m * 3, m * 3, w - m * 3, h - m * 3], radius=int(min(w, h) * 0.08), fill=c1 + (255,))
    # soft clay blob character
    cx, cy = w // 2, int(h * 0.56)
    br = int(min(w, h) * (0.26 + r.random() * 0.06))
    blob_col = tuple(max(0, min(255, v - 30)) for v in c2)
    d.ellipse([cx - br, cy - br, cx + br, cy + br], fill=blob_col + (255,))
    d.ellipse([cx - br * 0.7, cy - br * 0.75, cx + br * 0.1, cy - br * 0.05],
              fill=tuple(min(255, v + 25) for v in c1) + (255,))
    # eyes + smile
    er = max(2, br // 8)
    d.ellipse([cx - br * 0.35 - er, cy - er, cx - br * 0.35 + er, cy + er], fill=(70, 60, 70, 255))
    d.ellipse([cx + br * 0.35 - er, cy - er, cx + br * 0.35 + er, cy + er], fill=(70, 60, 70, 255))
    d.arc([cx - br * 0.3, cy + br * 0.15, cx + br * 0.3, cy + br * 0.55], 20, 160, fill=(70, 60, 70, 255), width=max(2, br // 10))
    # little stars
    for _ in range(3):
        sx = r.randint(int(w * 0.15), int(w * 0.85)); sy = r.randint(int(h * 0.12), int(h * 0.3))
        draw_clay_star(d, sx, sy, int(min(w, h) * 0.04))
    if number:
        rr = int(h * 0.17); cx2 = int(w * 0.13); cy2 = int(h * 0.15)
        d.ellipse([cx2 - rr, cy2 - rr, cx2 + rr, cy2 + rr], fill=(255, 252, 244, 255),
                  outline=(240, 130, 110, 255), width=max(2, rr // 5))
        f = font(rr * 1.15)
        tb = d.textbbox((0, 0), number, font=f)
        d.text((cx2 - (tb[2] - tb[0]) / 2 - tb[0], cy2 - (tb[3] - tb[1]) / 2 - tb[1]),
               number, font=f, fill=(235, 95, 80, 255))
    return np.asarray(img).astype(np.float32)

def procedural_bg(w, h, seed_text, style="scene"):
    r = random.Random(abs(hash(seed_text)) % (2**31))
    top = np.array([214, 240, 228], dtype=np.float32)
    bottom = np.array([255, 246, 230], dtype=np.float32)
    g = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]  # (h,1,1)
    arr = top[None, None, :] * (1 - g) + bottom[None, None, :] * g  # (h,1,3) -> broadcast
    arr = np.repeat(np.repeat(arr, w, axis=1), 1, axis=0)  # ensure (h,w,3)
    if arr.shape[1] != w:
        arr = np.broadcast_to(arr, (h, w, 3)).copy()
    img = Image.fromarray(arr.astype(np.uint8), "RGB").convert("RGBA")
    d = ImageDraw.Draw(img)
    for _ in range(6):
        cx, cy = r.randint(0, w), r.randint(0, int(h * 0.5))
        cr = r.randint(int(min(w, h) * 0.08), int(min(w, h) * 0.18))
        c = (255, 255, 255, 235)
        d.ellipse([cx - cr, cy - cr // 2, cx + cr, cy + cr // 2], fill=c)
        d.ellipse([cx - cr * 0.5, cy - cr * 0.8, cx + cr * 0.5, cy + cr * 0.4], fill=c)
    for _ in range(14):
        cx, cy = r.randint(0, w), r.randint(int(h * 0.55), h - 1)
        cr = r.randint(int(min(w, h) * 0.02), int(min(w, h) * 0.05))
        d.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=(255, 255, 255, 140))
    return np.asarray(img).astype(np.float32)

# ---------- main ----------
manifest = json.load(open(os.path.join(WB, "manifest.json"), encoding="utf-8"))
info = json.load(open(os.path.join(WB, "img_info.json"), encoding="utf-8"))
from collections import Counter
stats = Counter()

for m in manifest:
    rel = m["path"]; strat = m["strategy"]
    base = os.path.basename(rel)
    with Image.open(os.path.join(BACKUP, rel.replace("/", os.sep))) as _o:
        w, h = _o.size
    try:
        if base in COMBO:
            spr = make_text_sprite(COMBO[base][0], w, h, COMBO[base][1], (255, 255, 255), rot=-6)
            out = np.asarray(spr).astype(np.float32)
            save_same_mode(out, rel)
            stats["combo"] += 1
            continue
        if strat == "bg":
            art = load_gen("bg__" + base)
            if art is None:
                out = procedural_bg(w, h, rel)
            else:
                art = cover_resize(crop_wm(art), w, h)
                arr = np.asarray(art.convert("RGB")).astype(np.float32)
                out = np.dstack([arr, np.full((h, w), 255.0)])
        elif strat == "icon":
            if base in ICON_AI and load_gen("icon__" + base):
                out = apply_ai(load_gen("icon__" + base), rel)
                if base == "Medal2.png":
                    out[..., :3] = np.clip(out[..., :3] * np.array([0.85, 0.9, 1.0]), 0, 255)  # silver tint
                if base == "Medal3.png":
                    out[..., :3] = np.clip(out[..., :3] * np.array([1.05, 0.9, 0.75]), 0, 255)  # bronze tint
            elif base in COINS and load_gen(COINS[base]):
                art = load_gen(COINS[base])
                orig, alpha = get_alpha(rel)
                varr = vary(art, rel)
                var_img = Image.fromarray(varr.astype(np.uint8), "RGBA")
                rgb = bevel(np.asarray(cover_resize(var_img, w, h).convert("RGB")).astype(np.float32),
                            alpha.astype(np.float32), 1.4)
                out = np.dstack([rgb, alpha.astype(np.float32)])
            elif base in ICON_TILE:
                out = apply_fill(rel, ICON_TILE[base])
            else:
                out = apply_fill(rel, "cream")
        elif strat == "ware":
            art = load_gen("ware__" + base)
            if art is None:
                # procedural clay chip fallback
                orig, alpha = get_alpha(rel)
                tile = tile_image(["green", "lemon", "lavender", "peach", "sky"][abs(hash(rel)) % 5], w, h)
                rgb = bevel(np.asarray(tile.convert("RGB")).astype(np.float32), alpha.astype(np.float32), 1.3)
                out = np.dstack([rgb, alpha.astype(np.float32)])
            else:
                out = apply_ai(art, rel)
        elif strat == "stamp":
            folder = os.path.basename(os.path.dirname(rel))
            theme_art = load_gen("stamptheme__%s.png" % folder)
            if theme_art is None:
                out = procedural_stamp(rel, os.path.splitext(base)[0] if base.isdigit() else None, w, h)
            else:
                varr = vary(theme_art, rel, hue_amt=0.07, zoom_max=0.12)
                img = Image.fromarray(varr.astype(np.uint8), "RGBA")
                img = cover_resize(img, w, h)
                stem = os.path.splitext(base)[0]
                if stem.isdigit():
                    d = ImageDraw.Draw(img)
                    r = int(h * 0.17); cx = int(w * 0.13); cy = int(h * 0.15)
                    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 252, 244, 255),
                              outline=(240, 130, 110, 255), width=max(2, r // 5))
                    f = font(r * 1.15)
                    tb = d.textbbox((0, 0), stem, font=f)
                    d.text((cx - (tb[2] - tb[0]) / 2 - tb[0], cy - (tb[3] - tb[1]) / 2 - tb[1]),
                           stem, font=f, fill=(235, 95, 80, 255))
                out = np.asarray(img.convert("RGBA")).astype(np.float32)
        elif strat == "fill":
            out = apply_fill(rel, m.get("tile", "cream"))
        elif strat == "combo":
            spr = make_text_sprite(COMBO[base][0], w, h, COMBO[base][1], (255, 255, 255), rot=-6)
            out = np.asarray(spr).astype(np.float32)
        elif strat == "adbadge":
            orig, alpha = get_alpha(rel)
            tile = tile_image("coral", w, h)
            rgb = bevel(np.asarray(tile.convert("RGB")).astype(np.float32), alpha.astype(np.float32), 1.0)
            spr = make_text_sprite("广告", w * 0.62, h * 0.52, (255, 255, 255), (185, 70, 60), rot=0)
            img = Image.fromarray(np.dstack([rgb, alpha.astype(np.float32)]).astype(np.uint8), "RGBA")
            img.alpha_composite(spr, ((w - spr.width) // 2, (h - spr.height) // 2))
            out = np.asarray(img).astype(np.float32)
        elif strat == "received":
            orig, alpha = get_alpha(rel)
            tile = tile_image("lavender", w, h)
            rgb = bevel(np.asarray(tile.convert("RGB")).astype(np.float32), alpha.astype(np.float32), 1.0)
            spr = make_text_sprite("已领取", w * 0.62, h * 0.52, (255, 255, 255), (95, 80, 140), rot=0)
            img = Image.fromarray(np.dstack([rgb, alpha.astype(np.float32)]).astype(np.uint8), "RGBA")
            img.alpha_composite(spr, ((w - spr.width) // 2, (h - spr.height) // 2))
            out = np.asarray(img).astype(np.float32)
        elif strat == "logo":
            out = banner_logo(w, h)
        elif strat == "packtitle":
            # 单贴图方案：竖版无字薄荷面板 378x512（显示区 189x256 的 2 倍，绕过尺寸校验）
            W2, H2 = 378, 512
            base = (126, 200, 158)
            rng = random.Random(2026)
            pimg = Image.new("RGB", (W2, H2), base)
            pd = ImageDraw.Draw(pimg)
            for _ in range(24):
                dx = rng.randint(-40, W2); dy = rng.randint(-40, H2)
                rr = rng.randint(18, 70)
                k = rng.uniform(-0.06, 0.06)
                c = tuple(max(0, min(255, int(v * (1 + k)))) for v in base)
                pd.ellipse([dx, dy, dx + rr, dy + rr], fill=c)
            pimg = pimg.filter(ImageFilter.GaussianBlur(12))
            parr = np.asarray(pimg).astype(np.float32)
            pnoise = np.random.default_rng(7).normal(0, 2.0, parr.shape[:2])[..., None]
            parr = np.clip(parr * np.linspace(1.04, 0.96, H2)[:, None, None] + pnoise, 0, 255)
            pout = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
            ppanel = Image.fromarray(parr.astype(np.uint8), "RGB")
            pmask = Image.new("L", (W2, H2), 0)
            ImageDraw.Draw(pmask).rounded_rectangle([4, 4, W2 - 4, H2 - 4], radius=int(H2 * 0.09), fill=255)
            pout.paste(ppanel, (0, 0), pmask)
            pdd = ImageDraw.Draw(pout)
            pdd.rounded_rectangle([4, 4, W2 - 4, H2 - 4], radius=int(H2 * 0.09), outline=(74, 140, 100, 255),
                                  width=max(4, int(H2 * 0.02)))
            pout.save(os.path.join(ROOT, rel.replace("/", os.sep)), "PNG")
            stats[strat] += 1
            continue
        elif strat == "recolor3d":
            shift = 0.36 + (abs(hash(rel)) % 14) / 100.0
            im = Image.open(os.path.join(BACKUP, rel.replace("/", os.sep))).convert("RGBA")
            if rel.startswith("Resources"):
                # 包装类贴图：先轻度模糊再强去饱和，彻底掩盖原有文字/品牌图案
                im = im.filter(ImageFilter.GaussianBlur(18))
                out = hue_shift(im, shift, sat=0.4, val=1.12)
            else:
                out = hue_shift(im, shift, sat=0.8, val=1.05)
        elif strat == "recolor_hue":
            out = hue_recolor_file(rel, 0.55, 0.85, 1.1)
        else:
            stats["skipped"] += 1; continue
        save_same_mode(out, rel)
        stats[strat] += 1
    except Exception as e:
        import traceback
        stats["ERROR_" + strat] += 1
        print("ERR", rel, repr(e), flush=True)

print(dict(stats))
print("compose done")
