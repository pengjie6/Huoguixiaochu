# -*- coding: utf-8 -*-
"""Reduced AI generation plan (rate-limit friendly, ~72 images, sequential)."""
import os, json, time, urllib.request, urllib.parse, random

WB = r"D:/unitystudy/project/huoguixiaochu/.workbuddy"
GEN = os.path.join(WB, "gen")
os.makedirs(GEN, exist_ok=True)

STYLE = "kawaii squishy clay toy style, soft matte clay, rounded chubby, mint green cream lavender pastel, 3d clay render, no text, no watermark"

THEMES = {
    "1": "clay candy land with lollipops and cupcakes",
    "2": "clay ocean world with fish and coral",
    "3": "clay forest with cute woodland animals",
    "4": "clay sky with clouds and hot air balloons",
    "5": "clay dessert bakery with cakes and donuts",
    "6": "clay flower garden with butterflies",
    "7": "clay toy shop with teddy bears",
    "8": "clay outer space with rockets and planets",
    "900": "clay festival with lanterns and fireworks",
}

BGS = {
    "HomeBg2.png": "kawaii clay toy shop interior, pastel mint green walls, cream wooden shelves with cute clay fruits and squishy toys, fluffy cream rug, cozy daylight",
    "LoadingBG.png": "vertical kawaii clay toy street, pastel lavender sky, mint green clay houses with cream roofs, fluffy clouds, candy trees",
    "LoadingLeft.png": "vertical kawaii clay toy street left side, pastel lavender sky, mint clay house wall",
    "LoadingRight.png": "vertical kawaii clay toy street right side, pastel lavender sky, cream clay house wall",
    "Background_06.png": "soft clay pastel mint green background with subtle cream polka dots, fluffy",
    "Background_09_Purple1.png": "soft clay pastel lavender purple background with subtle mint stars, fluffy",
    "LevelLoadingBg1.png": "kawaii clay pastel sky, mint and cream gradient, fluffy clay clouds, tiny stars",
    "StampLoadingBg_160.png": "soft clay cream background with mint dots",
    "levelBarBg.png": "soft clay cream bar panel with mint border, rounded",
    "NameBox.png": "soft clay cream name plate, rounded",
    "ShopBattlePassBounsBank.png": "dark teal clay rounded panel with cream dots",
    "WiningStreakBanner.png": "kawaii clay victory ribbon banner, mint and lavender with confetti",
    "CillectitionTitleBg.png": "kawaii clay collection title ribbon banner, mint and cream",
}

ICONS = {
    "Icon_Heart.png": "kawaii squishy clay heart, single icon centered, fills frame",
    "LifeIocn.png": "kawaii squishy clay heart, single icon centered, fills frame",
    "LifeLongIcon.png": "kawaii clay heart with sparkles, fills frame",
    "prop2.png": "kawaii squishy clay heart, fills frame",
    "Icon_Star.png": "kawaii squishy clay star, fills frame",
    "Star.png": "kawaii squishy clay star, fills frame",
    "Slider10_Icon.png": "kawaii squishy clay star, fills frame",
    "Icon_Chest.png": "kawaii clay treasure chest with gold coins, fills frame",
    "Icon_Gift.png": "kawaii clay gift box with ribbon bow, fills frame",
    "ShopGiftImg2.png": "kawaii clay big gift box with bow and stars, fills frame",
    "GM3D_Quesgift_ani copy.png": "kawaii clay mystery gift box, fills frame",
    "BattlePassGifeIcon.png": "kawaii clay gift box with star, fills frame",
    "Icon_Compass.png": "kawaii clay compass icon, fills frame",
    "Icon_Map.png": "kawaii clay folded treasure map icon, fills frame",
    "Icon_ImageIcon_Lock01_l.png": "kawaii clay padlock icon, fills frame",
    "Icon_PictoIcon_Timer.png": "kawaii clay stopwatch icon, fills frame",
    "prop10.png": "kawaii clay light bulb icon, fills frame",
    "prop11.png": "kawaii clay snowflake icon, fills frame",
    "prop13.png": "clay refresh arrows green and yellow icon, fills frame",
    "Hook_160.png": "kawaii clay candy cane hook icon, fills frame",
    "recovery-icon.png": "kawaii clay heart with medical plus, fills frame",
    "Medal1.png": "clay gold medal with ribbon, fills frame",
}

WARES = {
    "chair.png": "kawaii squishy clay chair",
    "backpack.png": "kawaii squishy clay backpack",
    "bag.png": "kawaii squishy clay handbag",
    "book.png": "kawaii squishy clay book",
    "clock.png": "kawaii squishy clay alarm clock",
    "note.png": "kawaii squishy clay sticky note with pencil",
    "frog.png": "kawaii squishy clay frog toy",
    "fox.png": "kawaii squishy clay fox toy",
    "dog.png": "kawaii squishy clay puppy toy",
    "ball.png": "kawaii squishy clay ball toy with star pattern",
    "football.png": "kawaii squishy clay football soccer ball",
    "volleyball.png": "kawaii squishy clay volleyball ball",
    "can.png": "kawaii squishy clay soda can",
    "grape.png": "kawaii squishy clay bunch of grapes",
    "apple.png": "kawaii squishy clay apple",
    "lemon.png": "kawaii squishy clay lemon",
    "pencil.png": "kawaii squishy clay pencil",
    "basket.png": "kawaii squishy clay shopping basket",
    "icecream.png": "kawaii squishy clay ice cream cone",
    "fork.png": "kawaii squishy clay fork",
    "hen.png": "kawaii squishy clay hen toy",
    "robot.png": "kawaii squishy clay robot toy",
}

COINS = {
    "coin1.png": "single kawaii clay gold coin, fills frame",
    "coin2.png": "small pile of kawaii clay gold coins, fills frame",
    "coin3.png": "large pile of kawaii clay gold coins, fills frame",
    "coin4.png": "sack of kawaii clay gold coins, fills frame",
}

reqs = []
def add(name, prompt, w, h, seed):
    out = os.path.join(GEN, name)
    if os.path.exists(out) and os.path.getsize(out) > 3000:
        return
    reqs.append({"name": name, "prompt": prompt, "w": w, "h": h, "seed": seed, "out": out})

import re
info = json.load(open(os.path.join(WB, "img_info.json"), encoding="utf-8"))
targets = json.load(open(os.path.join(WB, "targets.json"), encoding="utf-8"))

for tile in ["green", "coral", "lemon", "sky", "lavender", "peach", "gray", "cream"]:
    cols = {"green": "mint green", "coral": "coral red", "lemon": "warm lemon yellow",
            "sky": "soft teal blue", "lavender": "lavender purple", "peach": "peach orange",
            "gray": "neutral warm gray", "cream": "cream white"}
    add("tile_%s.png" % tile,
        "seamless soft matte clay texture, %s color, subtle hand-smudged squishy surface, uniform lighting, %s" % (cols[tile], STYLE),
        256, 256, 7)

for name, prompt in BGS.items():
    size = info.get("Textures/" + name, {}).get("size", (512, 512))
    w, h = size
    W = 768 if w >= h else int(768 * w / h)
    H = int(W * h / w)
    add("bg__" + name, prompt + ", " + STYLE, W, H, 11)

for name, prompt in ICONS.items():
    add("icon__" + name, prompt + ", " + STYLE, 512, 512, abs(hash(name)) % 9999)

for name, prompt in WARES.items():
    add("ware__" + name, prompt + ", single object centered, fills frame, " + STYLE, 512, 512, abs(hash(name)) % 9999)

for folder, theme in THEMES.items():
    add("stamptheme__%s.png" % folder,
        "collectible stamp artwork, %s, cute clay character center, decorative clay frame border, %s" % (theme, STYLE),
        512, 400, abs(hash(folder)) % 9999)

for i, prompt in COINS.items():
    add(i, prompt + ", " + STYLE, 512, 512, abs(hash(i)) % 9999)

print("to generate:", len(reqs), flush=True)

def fetch(r):
    url = ("https://image.pollinations.ai/prompt/" + urllib.parse.quote(r["prompt"])
           + "?width=%d&height=%d&seed=%d&model=turbo&nologo=true" % (r["w"], r["h"], r["seed"]))
    for attempt in range(6):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = resp.read()
            if len(data) > 3000 and data[:2] in (b"\x89P", b"\xff\xd8"):
                with open(r["out"], "wb") as f:
                    f.write(data)
                return True
        except Exception:
            pass
        time.sleep(35 + attempt * 15 + random.random() * 10)
    return False

ok = 0; fail = 0
for i, r in enumerate(reqs):
    if fetch(r):
        ok += 1
        print("[%d/%d] ok %s" % (i + 1, len(reqs), r["name"]), flush=True)
    else:
        fail += 1
        print("[%d/%d] FAIL %s" % (i + 1, len(reqs), r["name"]), flush=True)
    time.sleep(50 + random.random() * 15)

print("DONE ok=%d fail=%d" % (ok, fail), flush=True)
