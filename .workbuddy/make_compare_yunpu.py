# -*- coding: utf-8 -*-
"""生成换皮前后对比总览：左=换皮前(暖阳橘黄备份)，右=换皮后(云圃轻种新芽)。"""
import os
import glob
from PIL import Image, ImageDraw, ImageFont

WB = r"D:/unitystudy/project/huoguixiaochu/.workbuddy"
BAK = os.path.join(WB, "backup_yunpu_20261211", "Assets")
ROOT = r"D:/unitystudy/project/huoguixiaochu/Assets"
FONT = r"C:/Windows/Fonts/msyhbd.ttc"

items = [
    ("logo", "Textures/logo.png"),
    ("PackTitle", "Textures/PackTitle.png"),
    ("首页背景", "Textures/HomeBg2.png"),
    ("加载背景", "Textures/LoadingBG.png"),
    ("combo", "Textures/Icon/comboword/Amazing.png"),
    ("商品", "Resources/Wares/10001/chair.png"),
    ("侧边栏", "AdSDK(1)/Resources/侧边栏底板.png"),
    ("激励按钮", "AdSDK(1)/Resources/修改侧边栏按钮图标 (1).png"),
]
# stamp
sg = glob.glob(os.path.join(BAK, "Resources", "albums", "*", "*.png"))
if sg:
    rel = os.path.relpath(sg[0], BAK).replace("\\", "/")
    items.append(("邮票/关卡", rel))

cellw, cellh = 300, 250
cols = 2
rows = len(items)
W = cellw * 2 + 40
H = cellh * rows + 60
sheet = Image.new("RGB", (W, H), (238, 244, 236))
d = ImageDraw.Draw(sheet)
f = ImageFont.truetype(FONT, 17)
ft = ImageFont.truetype(FONT, 22)
d.text((14, 10), "云圃轻种新芽 — 换皮前后对比（左：换皮前暖阳橘黄  |  右：换皮后云圃青绿）", fill=(30, 70, 45), font=ft)

for i, (name, rel) in enumerate(items):
    y = 50 + i * cellh
    d.text((14, y + 2), name, fill=(30, 70, 45), font=f)
    for col, (label, base) in enumerate([("前", BAK), ("后", ROOT)]):
        p = os.path.join(base, rel.replace("/", os.sep))
        x = 14 + col * (cellw + 6)
        if os.path.exists(p):
            im = Image.open(p).convert("RGBA")
            bgc = Image.new("RGBA", im.size, (228, 234, 226, 255))
            bgc.alpha_composite(im)
            im = bgc.convert("RGB")
            im.thumbnail((cellw - 10, cellh - 30))
            sheet.paste(im, (x + 4, y + 28))
        d.text((x + cellw - 24, y + 4), label, fill=(90, 110, 95), font=f)

out = os.path.join(WB, "云圃轻种新芽_换皮对比.png")
sheet.save(out)
print("saved", out, sheet.size)
