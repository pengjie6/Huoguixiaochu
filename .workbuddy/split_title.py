# -*- coding: utf-8 -*-
"""Split PackTitle into L/R half sprites matching the two loading-screen Image rects,
create .meta files, and repoint the two Image components in Level.unity."""
import os, re, uuid
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

WB = r"D:/unitystudy/project/huoguixiaochu/.workbuddy"
ROOT = r"D:/unitystudy/project/huoguixiaochu/Assets"

def font(sz):
    return ImageFont.truetype(r"C:/Windows/Fonts/msyhbd.ttc", int(sz))

def tile_image(tile_name, w, h):
    cols = {"green": (118, 196, 148), "coral": (243, 118, 106), "lemon": (248, 196, 92),
            "sky": (112, 186, 206), "lavender": (172, 150, 220), "peach": (246, 158, 102),
            "gray": (188, 188, 190), "cream": (247, 241, 226)}
    base = cols.get(tile_name, (240, 235, 220))
    tw = th = 256
    rng = __import__("random").Random(hash(tile_name) % (2**31))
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
    grad = np.linspace(1.04, 0.96, th)[:, None, None]
    arr = np.clip(arr * grad, 0, 255)
    t = Image.fromarray(arr.astype(np.uint8), "RGB").convert("RGBA")
    canvas = Image.new("RGBA", (w, h))
    for y in range(0, h, th):
        for x in range(0, w, tw):
            canvas.paste(t, (x, y))
    return canvas

def star_poly(cx, cy, r, points=5):
    pts = []
    for i in range(points * 2):
        ang = -math.pi / 2 + i * math.pi / points
        rad = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    return pts

import math
def draw_clay_star(d, cx, cy, r):
    d.polygon(star_poly(cx, cy, r), fill=(250, 205, 100, 255), outline=(150, 105, 35, 255))
    d.polygon(star_poly(cx - r * 0.1, cy - r * 0.12, r * 0.5), fill=(255, 236, 185, 255))

def text_sprite(text, w, h, fill_rgb, stroke_rgb, rot=0):
    w, h = int(w), int(h)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    lo, hi = 8, max(h * 2, 16); best = 8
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
    tw_, th_ = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = (w - tw_) // 2 - bbox[0]; y = (h - th_) // 2 - bbox[1]
    d.text((x + sw // 2, y + sw // 2), text, font=f, fill=(45, 40, 60, 130), stroke_width=sw, stroke_fill=(45, 40, 60, 130))
    d.text((x, y), text, font=f, fill=tuple(fill_rgb) + (255,), stroke_width=sw, stroke_fill=tuple(stroke_rgb) + (255,))
    if rot:
        img = img.rotate(rot, resample=Image.BICUBIC, expand=False)
    return img

def draw_banner_base(W, H, side):
    """side='L': rounded left corners, straight right; 'R': mirrored."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pad = int(W * 0.05)
    # lavender top band
    t1h = int(H * 0.22); t1w = W - pad * 2
    tile1 = tile_image("lavender", t1w, t1h)
    m1 = Image.new("L", (t1w, t1h), 0)
    ImageDraw.Draw(m1).rounded_rectangle([3, 3, t1w - 3, t1h - 3], radius=t1h // 4, fill=255)
    img.paste(tile1, (pad, pad), m1)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([pad + 3, pad + 3, pad + t1w - 3, pad + t1h - 3], radius=t1h // 4,
                        outline=(95, 80, 140, 255), width=max(3, int(t1h * 0.05)))
    # mint main panel
    y2 = pad + int(t1h * 0.92)
    t2h = H - y2 - pad; t2w = W - pad * 2
    tile2 = tile_image("green", t2w, t2h)
    m2 = Image.new("L", (t2w, t2h), 0)
    ImageDraw.Draw(m2).rounded_rectangle([3, 3, t2w - 3, t2h - 3], radius=int(t2h * 0.14), fill=255)
    img.paste(tile2, (pad, y2), m2)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([pad + 3, y2 + 3, pad + t2w - 3, y2 + t2h - 3], radius=int(t2h * 0.14),
                        outline=(60, 110, 90, 255), width=max(3, int(t2h * 0.02)))
    return img, pad, t1h, t1w, y2, t2h, t2w

# ---- Left half: 378x512 (rect 189x256 x2) ----
WL, HL = 378, 512
imgL, pad, t1h, t1w, y2, t2h, t2w = draw_banner_base(WL, HL, "L")
d = ImageDraw.Draw(imgL)
f1 = font(t1h * 0.5)
tb = d.textbbox((0, 0), "乐捏乐园", font=f1, stroke_width=int(t1h * 0.05))
d.text((pad + (t1w - (tb[2] - tb[0])) / 2 - tb[0], pad + (t1h - (tb[3] - tb[1])) / 2 - tb[1]), "乐捏乐园",
       font=f1, fill=(255, 255, 255, 255), stroke_width=int(t1h * 0.05), stroke_fill=(95, 80, 140, 255))
txt = text_sprite("乐捏消除", t2w * 0.86, t2h * 0.38, (255, 255, 255), (60, 105, 88), rot=0)
imgL.alpha_composite(txt, (pad + int(t2w * 0.07), y2 + int(t2h * 0.12)))
draw_clay_star(d, pad + int(t2w * 0.85), y2 + int(t2h * 0.75), int(t2h * 0.06))
imgL.save(os.path.join(ROOT, "Textures", "PackTitle_L.png"), "PNG")
print("PackTitle_L.png saved")

# ---- Right half: 366x512 (rect 183x256 x2) ----
WR, HR = 366, 512
imgR, pad, t1h, t1w, y2, t2h, t2w = draw_banner_base(WR, HR, "R")
d = ImageDraw.Draw(imgR)
txt = text_sprite("奇遇", t2w * 0.62, t2h * 0.3, (255, 255, 255), (60, 105, 88), rot=-3)
imgR.alpha_composite(txt, (pad + int(t2w * 0.19), y2 + int(t2h * 0.10)))
draw_clay_star(d, pad + int(t2w * 0.22), y2 + int(t2h * 0.62), int(t2h * 0.07))
txt2 = text_sprite("消除", t2w * 0.55, t2h * 0.2, (255, 255, 255), (60, 105, 88), rot=0)
imgR.alpha_composite(txt2, (pad + int(t2w * 0.22), y2 + int(t2h * 0.70)))
imgR.save(os.path.join(ROOT, "Textures", "PackTitle_R.png"), "PNG")
print("PackTitle_R.png saved")

# ---- Create .meta files ----
def make_meta(src_meta_path, dst_meta_path):
    src = open(src_meta_path, encoding="utf-8").read()
    new_guid = uuid.uuid4().hex
    src = re.sub(r'guid: [0-9a-f]{32}', 'guid: ' + new_guid, src, count=1)
    open(dst_meta_path, "w", encoding="utf-8", newline="\n").write(src)
    return new_guid

gL = make_meta(os.path.join(ROOT, "Textures", "PackTitle.png.meta"),
               os.path.join(ROOT, "Textures", "PackTitle_L.png.meta"))
gR = make_meta(os.path.join(ROOT, "Textures", "PackTitle.png.meta"),
               os.path.join(ROOT, "Textures", "PackTitle_R.png.meta"))
print("guids:", gL, gR)

# ---- Repoint the two Image components in Level.unity ----
scene_path = os.path.join(ROOT, "Scenes", "Level.unity")
scene = open(scene_path, encoding="utf-8").read()
old_guid = re.search(r'guid: ([0-9a-f]{32})', open(os.path.join(ROOT, "Textures", "PackTitle.png.meta"), encoding="utf-8").read()).group(1)

# left image block: fileID 313482337 ; right: 601108275
for blk_id, g in (("313482337", gL), ("601108275", gR)):
    m = re.search(r'--- !u!114 &'+blk_id+r'(.*?)(?=--- !u!|\Z)', scene, re.S)
    blk = m.group(0)
    nb = blk.replace('guid: ' + old_guid, 'guid: ' + g)
    scene = scene.replace(blk, nb)
    print("patched block", blk_id)

open(scene_path, "w", encoding="utf-8", newline="").write(scene)
print("scene patched")
