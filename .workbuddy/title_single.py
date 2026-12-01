# -*- coding: utf-8 -*-
"""Final fix: single-texture PackTitle (textless portrait panel), revert scene refs, remove L/R."""
import os, re
import numpy as np
from PIL import Image, ImageDraw

ROOT = r"D:/unitystudy/project/huoguixiaochu/Assets"
TEX = os.path.join(ROOT, "Textures")

# 1) redraw PackTitle.png: textless mint clay portrait panel 378x512
W, H = 378, 512
base = (126, 200, 158)
rng = __import__("random").Random(2026)
img = Image.new("RGB", (W, H), base)
d = ImageDraw.Draw(img)
for _ in range(24):
    dx = rng.randint(-40, W); dy = rng.randint(-40, H)
    rr = rng.randint(18, 70)
    k = rng.uniform(-0.06, 0.06)
    c = tuple(max(0, min(255, int(v * (1 + k)))) for v in base)
    d.ellipse([dx, dy, dx + rr, dy + rr], fill=c)
img = img.filter(__import__("PIL.ImageFilter", fromlist=["GaussianBlur"]).GaussianBlur(12))
arr = np.asarray(img).astype(np.float32)
noise = np.random.default_rng(7).normal(0, 2.0, arr.shape[:2])[..., None]
arr = np.clip(arr * np.linspace(1.04, 0.96, H)[:, None, None] + noise, 0, 255)
out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
panel = Image.fromarray(arr.astype(np.uint8), "RGB")
mask = Image.new("L", (W, H), 0)
ImageDraw.Draw(mask).rounded_rectangle([4, 4, W - 4, H - 4], radius=int(H * 0.09), fill=255)
out.paste(panel, (0, 0), mask)
dd = ImageDraw.Draw(out)
dd.rounded_rectangle([4, 4, W - 4, H - 4], radius=int(H * 0.09), outline=(74, 140, 100, 255),
                     width=max(4, int(H * 0.02)))
out.save(os.path.join(TEX, "PackTitle.png"), "PNG")
print("PackTitle.png redrawn (textless portrait)")

# 2) revert scene refs to PackTitle.png guid
meta = open(os.path.join(TEX, "PackTitle.png.meta"), encoding="utf-8").read()
g_old = re.search(r"guid: ([0-9a-f]{32})", meta).group(1)
gL = "ae3c49f3d1cd4247b55fc9e36211aaf2"
gR = "25551e6100e340b8813f353f8155b56a"
scene_path = os.path.join(ROOT, "Scenes", "Level.unity")
scene = open(scene_path, encoding="utf-8").read()
n1 = scene.count("guid: " + gL); n2 = scene.count("guid: " + gR)
scene = scene.replace("guid: " + gL, "guid: " + g_old).replace("guid: " + gR, "guid: " + g_old)
open(scene_path, "w", encoding="utf-8", newline="").write(scene)
print("scene reverted: L refs %d, R refs %d -> now all use PackTitle guid" % (n1, n2))

# 3) remove L/R files
for f in ["PackTitle_L.png", "PackTitle_L.png.meta", "PackTitle_R.png", "PackTitle_R.png.meta"]:
    p = os.path.join(TEX, f)
    if os.path.exists(p):
        os.remove(p)
        print("removed", f)
