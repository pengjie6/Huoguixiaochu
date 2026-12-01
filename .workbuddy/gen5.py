# -*- coding: utf-8 -*-
"""Priority single-image generator, chunked (9 min per run)."""
import os, time, urllib.request, urllib.parse, random

GEN = r"D:/unitystudy/project/huoguixiaochu/.workbuddy/gen"
STYLE = "kawaii squishy clay toy, soft matte clay, rounded chubby, mint green cream lavender pastel colors, plain white background, centered, fills frame, no text, no watermark"

def exists(name):
    p = os.path.join(GEN, name)
    return os.path.exists(p) and os.path.getsize(p) > 3000

JOBS = [  # priority order
    ("bg__HomeBg2.png", "kawaii clay toy shop interior, pastel mint green walls, cream wooden shelves with clay fruits and squishy toys, cozy daylight, " + STYLE, 576, 768),
    ("bg__LoadingBG.png", "vertical kawaii clay toy street, pastel lavender sky, mint clay houses with cream roofs, fluffy clouds, " + STYLE, 512, 768),
    ("coin3.png", "large pile of shiny clay gold coins, " + STYLE, 512, 512),
    ("coin2.png", "small pile of shiny clay gold coins, " + STYLE, 512, 512),
    ("coin1.png", "single shiny clay gold coin, " + STYLE, 512, 512),
    ("coin4.png", "sack of shiny clay gold coins, " + STYLE, 512, 512),
    ("icon__Icon_Heart.png", "clay heart, " + STYLE, 512, 512),
    ("icon__Icon_Star.png", "clay star, " + STYLE, 512, 512),
    ("icon__Icon_Chest.png", "clay treasure chest with gold, " + STYLE, 512, 512),
    ("icon__Icon_Gift.png", "clay gift box with ribbon, " + STYLE, 512, 512),
    ("stamptheme__1.png", "collectible stamp artwork, clay candy land with lollipops and cupcakes, cute clay character center, decorative clay frame border, " + STYLE, 512, 400),
    ("stamptheme__2.png", "collectible stamp artwork, clay ocean world with fish and coral, cute clay character center, decorative clay frame border, " + STYLE, 512, 400),
    ("stamptheme__3.png", "collectible stamp artwork, clay forest with cute woodland animals, cute clay character center, decorative clay frame border, " + STYLE, 512, 400),
    ("stamptheme__4.png", "collectible stamp artwork, clay sky with clouds and hot air balloons, cute clay character center, decorative clay frame border, " + STYLE, 512, 400),
    ("stamptheme__5.png", "collectible stamp artwork, clay dessert bakery with cakes and donuts, cute clay character center, decorative clay frame border, " + STYLE, 512, 400),
    ("stamptheme__6.png", "collectible stamp artwork, clay flower garden with butterflies, cute clay character center, decorative clay frame border, " + STYLE, 512, 400),
    ("stamptheme__7.png", "collectible stamp artwork, clay toy shop with teddy bears, cute clay character center, decorative clay frame border, " + STYLE, 512, 400),
    ("stamptheme__8.png", "collectible stamp artwork, clay outer space with rockets and planets, cute clay character center, decorative clay frame border, " + STYLE, 512, 400),
    ("stamptheme__900.png", "collectible stamp artwork, clay festival with lanterns and fireworks, cute clay character center, decorative clay frame border, " + STYLE, 512, 400),
    ("bg__Background_06.png", "soft pastel mint green clay background with cream polka dots, " + STYLE, 768, 384),
    ("bg__Background_09_Purple1.png", "soft pastel lavender clay background with mint stars, " + STYLE, 768, 384),
    ("bg__LevelLoadingBg1.png", "pastel clay sky, mint cream gradient, fluffy clouds, tiny stars, " + STYLE, 768, 432),
    ("bg__StampLoadingBg_160.png", "soft cream clay background with mint dots, " + STYLE, 512, 512),
    ("bg__levelBarBg.png", "cream clay bar panel with mint border, " + STYLE, 512, 256),
    ("bg__NameBox.png", "cream clay name plate rounded, " + STYLE, 512, 256),
    ("bg__ShopBattlePassBounsBank.png", "dark teal clay rounded panel with cream dots, " + STYLE, 512, 384),
    ("bg__WiningStreakBanner.png", "clay victory ribbon banner mint lavender confetti, " + STYLE, 512, 320),
    ("bg__CillectitionTitleBg.png", "clay collection title ribbon mint cream, " + STYLE, 512, 288),
    ("bg__LoadingLeft.png", "vertical pastel clay toy street left side, lavender sky, mint house wall, " + STYLE, 384, 640),
    ("bg__LoadingRight.png", "vertical pastel clay toy street right side, lavender sky, cream house wall, " + STYLE, 384, 640),
    ("icon__Icon_Compass.png", "clay compass, " + STYLE, 512, 512),
    ("icon__Icon_Map.png", "clay folded treasure map, " + STYLE, 512, 512),
    ("icon__Icon_ImageIcon_Lock01_l.png", "clay padlock, " + STYLE, 512, 512),
    ("icon__Icon_PictoIcon_Timer.png", "clay stopwatch, " + STYLE, 512, 512),
    ("icon__prop10.png", "clay light bulb, " + STYLE, 512, 512),
    ("icon__prop11.png", "clay snowflake, " + STYLE, 512, 512),
    ("icon__prop13.png", "clay recycle arrows green yellow, " + STYLE, 512, 512),
    ("icon__Medal1.png", "clay gold medal with ribbon, " + STYLE, 512, 512),
    ("icon__ShopGiftImg2.png", "clay gift box with big bow, " + STYLE, 512, 512),
    ("icon__GM3D_Quesgift_ani copy.png", "clay mystery gift box, " + STYLE, 512, 512),
    ("icon__BattlePassGifeIcon.png", "clay gift box with star, " + STYLE, 512, 512),
    ("icon__Hook_160.png", "clay candy cane hook, " + STYLE, 512, 512),
    ("icon__recovery-icon.png", "clay heart with medical plus, " + STYLE, 512, 512),
    ("icon__prop2.png", "clay heart, " + STYLE, 512, 512),
    ("icon__LifeIocn.png", "clay heart, " + STYLE, 512, 512),
    ("icon__LifeLongIcon.png", "clay heart with sparkles, " + STYLE, 512, 512),
    ("icon__Slider10_Icon.png", "clay star, " + STYLE, 512, 512),
    ("ware__chair.png", "clay chair, " + STYLE, 512, 512),
    ("ware__backpack.png", "clay backpack, " + STYLE, 512, 512),
    ("ware__bag.png", "clay handbag, " + STYLE, 512, 512),
    ("ware__book.png", "clay book, " + STYLE, 512, 512),
    ("ware__clock.png", "clay alarm clock, " + STYLE, 512, 512),
    ("ware__note.png", "clay sticky note with pencil, " + STYLE, 512, 512),
    ("ware__frog.png", "clay frog toy, " + STYLE, 512, 512),
    ("ware__fox.png", "clay fox toy, " + STYLE, 512, 512),
    ("ware__dog.png", "clay puppy toy, " + STYLE, 512, 512),
    ("ware__ball.png", "clay ball toy, " + STYLE, 512, 512),
    ("ware__football.png", "clay soccer ball, " + STYLE, 512, 512),
    ("ware__volleyball.png", "clay volleyball, " + STYLE, 512, 512),
    ("ware__can.png", "clay soda can, " + STYLE, 512, 512),
    ("ware__grape.png", "clay grapes, " + STYLE, 512, 512),
    ("ware__apple.png", "clay apple, " + STYLE, 512, 512),
    ("ware__lemon.png", "clay lemon, " + STYLE, 512, 512),
    ("ware__pencil.png", "clay pencil, " + STYLE, 512, 512),
    ("ware__basket.png", "clay basket, " + STYLE, 512, 512),
    ("ware__icecream.png", "clay ice cream cone, " + STYLE, 512, 512),
    ("ware__fork.png", "clay fork, " + STYLE, 512, 512),
    ("ware__hen.png", "clay hen toy, " + STYLE, 512, 512),
    ("ware__robot.png", "clay robot toy, " + STYLE, 512, 512),
]

pending = [(n, p, w, h) for n, p, w, h in JOBS if not exists(n)]
print("pending:", len(pending), flush=True)

DEADLINE = time.time() + 500

def fetch(url, out):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=80) as resp:
            data = resp.read()
        if len(data) > 3000 and data[:2] in (b"\x89P", b"\xff\xd8"):
            with open(out, "wb") as f:
                f.write(data)
            return True
    except Exception:
        pass
    return False

ok = 0
for name, prompt, w, h in pending:
    if time.time() >= DEADLINE:
        break
    url = ("https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt)
           + "?width=%d&height=%d&seed=%d&model=turbo&nologo=true" % (w, h, abs(hash(name)) % 9999))
    if fetch(url, os.path.join(GEN, name)):
        ok += 1
        print("ok", name, flush=True)
    else:
        print("fail", name, flush=True)
    time.sleep(42 + random.random() * 12)

print("CHUNK DONE ok=%d remaining=%d" % (ok, len(pending) - ok), flush=True)
