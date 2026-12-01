# -*- coding: utf-8 -*-
"""Sheet-mode generator: 1 request -> 2x3 grid -> slice into 6 icons. + singles."""
import os, json, time, urllib.request, urllib.parse, random
from PIL import Image

WB = r"D:/unitystudy/project/huoguixiaochu/.workbuddy"
GEN = os.path.join(WB, "gen")
os.makedirs(GEN, exist_ok=True)

STYLE = "kawaii squishy clay toy style, soft matte clay, rounded chubby, mint green cream lavender pastel colors, plain white background, no text, no watermark"

def exists(name):
    p = os.path.join(GEN, name)
    return os.path.exists(p) and os.path.getsize(p) > 3000

SHEETS = {
    "sheet_ware1.png": [("ware__chair.png", "clay chair"), ("ware__backpack.png", "clay backpack"),
                        ("ware__bag.png", "clay handbag"), ("ware__book.png", "clay book"),
                        ("ware__clock.png", "clay alarm clock"), ("ware__note.png", "clay sticky note")],
    "sheet_ware2.png": [("ware__frog.png", "clay frog"), ("ware__fox.png", "clay fox"),
                        ("ware__dog.png", "clay puppy"), ("ware__ball.png", "clay ball"),
                        ("ware__football.png", "clay soccer ball"), ("ware__volleyball.png", "clay volleyball")],
    "sheet_ware3.png": [("ware__can.png", "clay soda can"), ("ware__grape.png", "clay grapes"),
                        ("ware__apple.png", "clay apple"), ("ware__lemon.png", "clay lemon"),
                        ("ware__pencil.png", "clay pencil"), ("ware__basket.png", "clay basket")],
    "sheet_ware4.png": [("ware__icecream.png", "clay ice cream cone"), ("ware__fork.png", "clay fork"),
                        ("ware__hen.png", "clay hen"), ("ware__robot.png", "clay robot")],
    "sheet_coins.png": [("coin1.png", "single gold coin"), ("coin2.png", "small pile of gold coins"),
                        ("coin3.png", "large pile of gold coins"), ("coin4.png", "gold coins sack")],
    "sheet_icon1.png": [("icon__Icon_Heart.png", "clay heart"), ("icon__Icon_Star.png", "clay star"),
                        ("icon__Icon_Chest.png", "clay treasure chest"), ("icon__Icon_Gift.png", "clay gift box"),
                        ("icon__Icon_Compass.png", "clay compass"), ("icon__Icon_Map.png", "clay treasure map")],
    "sheet_icon2.png": [("icon__Icon_ImageIcon_Lock01_l.png", "clay padlock"), ("icon__Icon_PictoIcon_Timer.png", "clay stopwatch"),
                        ("icon__prop10.png", "clay light bulb"), ("icon__prop11.png", "clay snowflake"),
                        ("icon__prop13.png", "clay recycle arrows"), ("icon__Medal1.png", "clay gold medal")],
    "sheet_icon3.png": [("icon__ShopGiftImg2.png", "clay gift box with bow"), ("icon__GM3D_Quesgift_ani copy.png", "clay mystery gift"),
                        ("icon__BattlePassGifeIcon.png", "clay gift with star"), ("icon__Hook_160.png", "clay candy cane hook"),
                        ("icon__recovery-icon.png", "clay heart with plus"), ("icon__prop2.png", "clay heart")],
}

SINGLES = {
    "bg__HomeBg2.png": ("kawaii clay toy shop interior, pastel mint green walls, cream wooden shelves with cute clay fruits and squishy toys, cozy daylight", 576, 768),
    "bg__LoadingBG.png": ("vertical kawaii clay toy street, pastel lavender sky, mint green clay houses with cream roofs, fluffy clouds", 512, 768),
    "bg__LoadingLeft.png": ("vertical pastel clay toy street left side, lavender sky, mint house wall", 384, 640),
    "bg__LoadingRight.png": ("vertical pastel clay toy street right side, lavender sky, cream house wall", 384, 640),
    "bg__Background_06.png": ("soft pastel mint green clay background with cream polka dots", 768, 384),
    "bg__Background_09_Purple1.png": ("soft pastel lavender clay background with mint stars", 768, 384),
    "bg__LevelLoadingBg1.png": ("pastel clay sky, mint cream gradient, fluffy clouds, tiny stars", 768, 432),
    "bg__StampLoadingBg_160.png": ("soft cream clay background with mint dots", 512, 512),
    "bg__levelBarBg.png": ("cream clay bar panel with mint border", 512, 256),
    "bg__NameBox.png": ("cream clay name plate rounded", 512, 256),
    "bg__ShopBattlePassBounsBank.png": ("dark teal clay rounded panel with cream dots", 512, 384),
    "bg__WiningStreakBanner.png": ("clay victory ribbon banner mint lavender confetti", 512, 320),
    "bg__CillectitionTitleBg.png": ("clay collection title ribbon mint cream", 512, 288),
    "stamptheme__1.png": ("collectible stamp artwork, clay candy land with lollipops and cupcakes, cute clay character center, decorative clay frame border", 512, 400),
    "stamptheme__2.png": ("collectible stamp artwork, clay ocean world with fish and coral, cute clay character center, decorative clay frame border", 512, 400),
    "stamptheme__3.png": ("collectible stamp artwork, clay forest with cute woodland animals, cute clay character center, decorative clay frame border", 512, 400),
    "stamptheme__4.png": ("collectible stamp artwork, clay sky with clouds and hot air balloons, cute clay character center, decorative clay frame border", 512, 400),
    "stamptheme__5.png": ("collectible stamp artwork, clay dessert bakery with cakes and donuts, cute clay character center, decorative clay frame border", 512, 400),
    "stamptheme__6.png": ("collectible stamp artwork, clay flower garden with butterflies, cute clay character center, decorative clay frame border", 512, 400),
    "stamptheme__7.png": ("collectible stamp artwork, clay toy shop with teddy bears, cute clay character center, decorative clay frame border", 512, 400),
    "stamptheme__8.png": ("collectible stamp artwork, clay outer space with rockets and planets, cute clay character center, decorative clay frame border", 512, 400),
    "stamptheme__900.png": ("collectible stamp artwork, clay festival with lanterns and fireworks, cute clay character center, decorative clay frame border", 512, 400),
}

jobs = []
for sheet, cells in SHEETS.items():
    if not exists(sheet):
        items = ", ".join("%d) %s" % (i + 1, p) for i, (_, p) in enumerate(cells))
        jobs.append({"type": "sheet", "name": sheet, "cells": cells,
                     "prompt": "sticker sheet, neat 2 column by 3 row grid, evenly spaced, exactly six separate items: %s, each item centered in its own cell, %s" % (items, STYLE),
                     "w": 768, "h": 768})
for name, (prompt, w, h) in SINGLES.items():
    if not exists(name):
        jobs.append({"type": "single", "name": name, "prompt": prompt + ", " + STYLE, "w": w, "h": h})

print("sheet jobs:", sum(1 for j in jobs if j["type"] == "sheet"),
      "single jobs:", sum(1 for j in jobs if j["type"] == "single"), flush=True)

DEADLINE = time.time() + 540

def fetch(url, out):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=90) as resp:
            data = resp.read()
        if len(data) > 3000 and data[:2] in (b"\x89P", b"\xff\xd8"):
            with open(out, "wb") as f:
                f.write(data)
            return True
    except Exception:
        pass
    return False

def slice_sheet(job):
    im = Image.open(os.path.join(GEN, job["name"])).convert("RGBA")
    W, H = im.size
    cw, ch = W / 3.0, H / 2.0  # 2 rows x 3 cols if wider than tall
    if W >= H:
        cw, ch = W / 3.0, H / 2.0
    else:
        cw, ch = W / 2.0, H / 3.0
    cells = job["cells"]
    n = len(cells)
    for i, (outname, _) in enumerate(cells):
        r, c = divmod(i, 3) if W >= H else divmod(i, 2)
        x0 = int(c * cw) + int(cw * 0.04); y0 = int(r * ch) + int(ch * 0.04)
        x1 = int((c + 1) * cw) - int(cw * 0.04); y1 = int((r + 1) * ch) - int(ch * 0.04)
        cell = im.crop((x0, y0, x1, y1))
        cell.save(os.path.join(GEN, outname))
    return n

ok = 0
for j in jobs:
    if time.time() >= DEADLINE:
        break
    url = ("https://image.pollinations.ai/prompt/" + urllib.parse.quote(j["prompt"])
           + "?width=%d&height=%d&seed=%d&model=turbo&nologo=true" % (j["w"], j["h"], abs(hash(j["name"])) % 9999))
    out = os.path.join(GEN, j["name"])
    if fetch(url, out):
        got = 1
        if j["type"] == "sheet":
            try:
                got = slice_sheet(j)
            except Exception as e:
                print("slice err", j["name"], e, flush=True)
        ok += got
        print("ok", j["name"], "->", got, "images", flush=True)
    else:
        print("fail", j["name"], flush=True)
    time.sleep(48 + random.random() * 14)

print("CHUNK DONE, cumulative images ok=%d" % ok, flush=True)
