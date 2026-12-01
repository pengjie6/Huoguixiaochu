# -*- coding: utf-8 -*-
"""PackTitle L/R v3: textless solid clay panels (user request)."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = r"D:/unitystudy/project/huoguixiaochu/Assets/Textures"

def clay_base(base, w, h, seed):
    rng = __import__("random").Random(seed)
    img = Image.new("RGB", (w, h), base)
    d = ImageDraw.Draw(img)
    for _ in range(24):
        dx = rng.randint(-40, w); dy = rng.randint(-40, h)
        rr = rng.randint(18, 70)
        k = rng.uniform(-0.06, 0.06)
        c = tuple(max(0, min(255, int(v * (1 + k)))) for v in base)
        d.ellipse([dx, dy, dx + rr, dy + rr], fill=c)
    img = img.filter(ImageFilter.GaussianBlur(12))
    arr = np.asarray(img).astype(np.float32)
    noise = np.random.default_rng(seed).normal(0, 2.0, arr.shape[:2])[..., None]
    arr = np.clip(arr + noise, 0, 255)
    grad = np.linspace(1.04, 0.96, h)[:, None, None]
    arr = np.clip(arr * grad, 0, 255)
    return arr

def make_panel(W, H, side, base, border, seed):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    arr = clay_base(base, W, H, seed)
    img.paste(Image.fromarray(arr.astype(np.uint8), "RGB"), (0, 0))
    mask = Image.new("L", (W, H), 0)
    corners = {"L": (True, False, False, True), "R": (False, True, True, False)}[side]
    ImageDraw.Draw(mask).rounded_rectangle([4, 4, W - 4, H - 4], radius=int(H * 0.09), fill=255, corners=corners)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    d = ImageDraw.Draw(out)
    d.rounded_rectangle([4, 4, W - 4, H - 4], radius=int(H * 0.09), outline=border + (255,),
                        width=max(4, int(H * 0.02)), corners=corners)
    return out

MINT = (126, 200, 158)
MINT_DARK = (74, 140, 100)
# L: 378x512 (rect 189x256 x2)
make_panel(378, 512, "L", MINT, MINT_DARK, 101).save(os.path.join(ROOT, "PackTitle_L.png"), "PNG")
# R: 366x512 (rect 183x256 x2)
make_panel(366, 512, "R", MINT, MINT_DARK, 102).save(os.path.join(ROOT, "PackTitle_R.png"), "PNG")
print("saved textless panels")
