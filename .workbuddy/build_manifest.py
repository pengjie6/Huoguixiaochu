# -*- coding: utf-8 -*-
import os, json

ROOT = r"D:/unitystudy/project/huoguixiaochu/Assets"
targets = json.load(open(r"D:/unitystudy/project/huoguixiaochu/.workbuddy/targets.json"))
info = json.load(open(r"D:/unitystudy/project/huoguixiaochu/.workbuddy/img_info.json"))

STYLE = ("kawaii squishy clay toy style, soft matte clay texture, rounded chubby shape, "
         "mint green cream lavender pastel colors, cute, 3d clay render, no text, no watermark")

# ---- explicit maps ----
BG_PROMPTS = {
    "Textures/HomeBg2.png": "kawaii clay toy shop interior, pastel mint green walls, cream wooden shelves full of cute clay fruits and squishy toys, fluffy cream rug, cozy warm daylight, 3d clay render",
    "Textures/LoadingBG.png": "vertical kawaii clay toy street, pastel lavender sky, mint green clay houses with cream roofs, fluffy clouds, candy trees, 3d clay render",
    "Textures/LoadingLeft.png": "vertical kawaii clay toy street left side, pastel lavender sky, mint clay house wall, 3d clay render",
    "Textures/LoadingRight.png": "vertical kawaii clay toy street right side, pastel lavender sky, cream clay house wall, 3d clay render",
    "Textures/Background_06.png": "soft clay pastel mint green background with subtle cream polka dots, fluffy, 3d clay render",
    "Textures/Background_09_Purple1.png": "soft clay pastel lavender purple background with subtle mint stars, fluffy, 3d clay render",
    "Textures/LevelLoadingBg1.png": "kawaii clay pastel sky background, mint and cream gradient, fluffy clay clouds, tiny stars, 3d clay render",
    "Textures/StampLoadingBg_160.png": "soft clay cream background with mint dots, 3d clay render",
    "Textures/levelBarBg.png": "soft clay cream bar background with mint border, 3d clay render",
    "Textures/NameBox.png": "soft clay cream name plate background, rounded, 3d clay render",
    "Textures/ShopBattlePassBounsBank.png": "dark teal clay rounded panel with cream dots, 3d clay render",
    "Textures/WiningStreakBanner.png": "kawaii clay victory banner ribbon, mint and lavender, confetti, 3d clay render",
    "Textures/CillectitionTitleBg.png": "kawaii clay collection title banner, mint and cream ribbon, 3d clay render",
    "Textures/frozen.png": "icy mint blue clay frost overlay, soft, translucent feel, 3d clay render",
    "Textures/HomeBg.png": "kawaii clay toy shop interior wide, pastel mint green, cream shelves, 3d clay render",
}

ICON_PROMPTS = {
    # hearts / stars / coins
    "Textures/Icon_Heart.png": "kawaii squishy clay heart",
    "Textures/LifeIocn.png": "kawaii squishy clay heart",
    "Textures/LifeLongIcon.png": "kawaii clay heart with infinity shine",
    "Textures/prop2.png": "kawaii squishy clay heart",
    "Textures/Icon_Star.png": "kawaii squishy clay star",
    "Textures/Star.png": "kawaii squishy clay star",
    "Textures/Slider10_Icon.png": "kawaii squishy clay star",
    "Textures/vfx_tex_star_01.png": "small clay star",
    "Textures/GoldIcon.png": "kawaii clay gold coin, shiny",
    "Textures/Icon_Gold.png": "kawaii clay gold coin",
    "Textures/Icon_Golds.png": "stack of kawaii clay gold coins",
    "Textures/Icon_ShopIcon_Gold0.png": "small pile of clay gold coins",
    "Textures/Icon_ShopIcon_Gold1.png": "pile of clay gold coins",
    "Textures/Icon_ShopIcon_Gold2.png": "big pile of clay gold coins",
    "Textures/Icon_ShopIcon_Gold3.png": "bag of clay gold coins",
    "Textures/Icon_ShopIcon_Gold4.png": "chest of clay gold coins",
    "Textures/Gold1.png": "small pile of clay gold coins",
    "Textures/Gold2.png": "pile of clay gold coins",
    "Textures/Gold3.png": "bigger pile of clay gold coins",
    "Textures/Gold4.png": "large pile of clay gold coins",
    "Textures/Gold5.png": "very large pile of clay gold coins",
    "Textures/Gold6.png": "huge pile of clay gold coins with sparkles",
    "Textures/ShopGold3.png": "bag of clay gold coins",
    "Textures/ShopGold4.png": "chest of clay gold coins",
    "Textures/ShopGold5.png": "big sack of clay gold coins",
    "Textures/prop0.png": "kawaii clay gold coin",
    "Textures/AdsGold.png": "kawaii clay gold coin with green plus",
    "Textures/AdsGoldBox.png": "clay gold coin in gift box",
    "Textures/GoldBox.png": "clay gold coin in gift box",
    # chests / gifts
    "Textures/Icon_Chest.png": "kawaii clay treasure chest with gold",
    "Textures/Icon_Gift.png": "kawaii clay gift box with ribbon",
    "Textures/ShopGiftImg2.png": "kawaii clay big gift box with bow",
    "Textures/GM3D_Quesgift_ani copy.png": "kawaii clay mystery gift box with question mark",
    "Textures/BattlePassGifeIcon.png": "kawaii clay gift box with star",
    "Textures/ShopPropsBox.png": "kawaii clay toy box with props",
    "Textures/Point6.png": "pile of clay candy and stars reward pile",
    "Textures/ShopBattlePassBounsBank.png": "clay treasure bank pile with coins",
    # misc icons
    "Textures/Icon_Compass.png": "kawaii clay compass",
    "Textures/Icon_Map.png": "kawaii clay treasure map",
    "Textures/Icon_ImageIcon_Lock01_l.png": "kawaii clay padlock",
    "Textures/Icon_PictoIcon_Timer.png": "kawaii clay stopwatch",
    "Textures/Icon_PictoIcon_Close01.png": "kawaii clay round close button with X",
    "Textures/prop10.png": "kawaii clay light bulb",
    "Textures/prop11.png": "kawaii clay snowflake",
    "Textures/prop13.png": "clay refresh arrows green and yellow",
    "Textures/Hook_160.png": "kawaii clay candy cane hook",
    "Textures/Details_160.png": "kawaii clay info button",
    "Textures/recovery-icon.png": "kawaii clay heart with plus",
    "Textures/RecoveryIconBox.png": "clay heart with plus in box",
    "Textures/Icon_PictoIcon_Close01.png": "kawaii clay round close button with X",
    "Textures/Medal1.png": "clay gold medal with number 1",
    "Textures/Medal2.png": "clay silver medal with number 2",
    "Textures/Medal3.png": "clay bronze medal with number 3",
    # picto icons
    "Textures/Pictoicon_Control_Pause.Png": "kawaii clay pause icon two bars",
    "Textures/Pictoicon_Home_1.Png": "kawaii clay house icon",
    "Textures/Pictoicon_Map_1.Png": "kawaii clay folded map icon",
    "Textures/Pictoicon_Paper_0.Png": "kawaii clay paper checklist icon",
    "Textures/Pictoicon_Ranking.Png": "kawaii clay trophy icon",
    "Textures/Pictoicon_Setting.Png": "kawaii clay gear icon",
    "Textures/Pictoicon_Shop_0.Png": "kawaii clay shopping basket icon",
    "Textures/Pictoicon_Tap.Png": "kawaii clay pointing hand icon",
    "Textures/TabHomeIcon.png": "kawaii clay house icon on rounded tile",
    # toggles
    "Textures/Toggle_Check_Green.png": "kawaii clay green check mark",
    "Textures/StatusBarBtn_Add_Green.png": "kawaii clay green plus button",
    "Textures/AddBtn.png": "kawaii clay green plus button",
    "Textures/red-tips.png": "small red clay exclamation dot",
    "Textures/Point6.png": "pile of clay candy and stars reward pile",
    # sound / music / vibration
    "Textures/MusicIcon.png": "kawaii clay music note",
    "Textures/MusicIconClose.png": "kawaii clay music note with slash",
    "Textures/SoundIcon.png": "kawaii clay speaker",
    "Textures/SoundIconClose.png": "kawaii clay speaker with slash",
    "Textures/Vibration.png": "kawaii clay phone vibrating",
    "Textures/VibrationClose.png": "kawaii clay phone with slash",
}

# buttons / frames / bars / boxes -> clay fill (tile by color)
TILE_MAP = {
    # green = confirm
    "green": ["Btn_MainButton_Green.Png", "GreenBtn.png", "GreenBtn2.png", "GreenProgressBar.png",
              "Slider.png", "CubeOfTreasureBarMain.png", "TabBox.png", "TabBoxChoose.png",
              "Label_TitleRibbon_Green.png", "Toggle_Check_Green.png"],
    # red/coral = cancel / ad
    "coral": ["Btn_MainButton_Red.Png", "RedButton.png", "Label_TitleFlag01_Red.png",
              "Label_TitleFlag01_Orange.png", "CubeOfTreasureBarBg.png", "lineL.png",
              "Pictoicon_Ranking.Png"],
    # yellow/lemon
    "lemon": ["Btn_MainButton_Yellow.Png", "Frame_StageFrame_n_Yellow.png", "Frame_ItemFrame01_Color_Yellow.png",
              "Frame_ItemFrame06_Yellow.png", "Frame_ListFrame12_Yellow.png", "Slider11_Fill_Yellow.png",
              "Label_TitleRibbon_Yellow.png", "PackUI.png", "TabLine.png"],
    # blue/mint
    "sky": ["Btn_MainButton_Sky.Png", "BlueBox.png", "BlueCenter.png", "BluePoint.png",
            "Frame_CardFrame03_Bg_Blue.png", "Frame_ListFrame07_s.png", "Slider09_Frame.png"],
    # lavender/purple
    "lavender": ["Frame_CardFrame03_Bg_Purple.png", "Frame_ItemFrame03_Purple.png", "BlueWheel.png",
                 "Btn_MainButton_Gray.Png"],
    # orange/peach
    "peach": ["Frame_CardFrame03_Bg_Orange.png", "Details_160.png"],
    # gray / neutral
    "cream": ["Frame_BasicFrame_Square10.png", "Frame_CardFrame03_Bg_Dim.png", "Frame_CardFrame04_Bg_n.png",
              "Frame_ItemFrame05_n.png", "Frame_ListFrame13_d.png", "Popup_Frame03.png",
              "HardGameIcon.png", "HardLevelBox.png", "LeaderboardNameBox.png", "LeaderboardTitleBox.png",
              "LeaderboardTitleBoxChoose.png", "LevelBox.png", "CubeOfTreasureBarBg.png",
              "VerticalBar.png", "TabBox.png", "NameBox.png", "StampLockBox_160.png",
              "StampLockBox1_160.png", "StampStarBox_160.png", "StampRewardsLing_160.png",
              "Slider09_Frame.png", "Frame_ListFrame07_s.png"],
}
TILE_FOR = {}
for tile, names in TILE_MAP.items():
    for n in names:
        TILE_FOR["Textures/" + n] = tile

# wheel-like and special fill shapes still work with tile fill
FILL_EXTRA = [
    "Textures/BlueWheel.png", "Textures/Play_Roulette_wheel.png", "Textures/LevelWheel.png",
    "Textures/BlueBox.png", "Textures/BlueCenter.png", "Textures/BluePoint.png",
    "Textures/ComboBox+1_5_2.png", "Textures/ComboLoading+1_5_2.png",
    "Textures/LevelLoading1.png", "Textures/LevelLoading2.png", "Textures/LevelLoading3.png",
    "Textures/HardGameIcon.png", "Textures/HardLevelBox.png", "Textures/GameADSIcon.png",
    "Textures/AdsGoldBox.png", "Textures/AdsGold.png", "Textures/GoldBox.png",
    "Textures/BlueReceived.png", "Textures/StampLoading_160.png", "Textures/StampStar_160.png",
    "Textures/VictoryTitle.png", "Textures/Details_160.png", "Textures/Hook_160.png",
]

# hue-shift recolor (effects / particles keep alpha, palette -> mint/lavender)
RECOLOR_HUE = [
    "Textures/Default-Particle.png", "Textures/Default-Particle_0.png", "Textures/Default-Particle_1.png",
    "Textures/Default-Particle_2.png", "Textures/Default-Particle_3.png",
    "Textures/light.png", "Textures/lineL.png", "Textures/Point6.png",
    "Textures/vfx_tex_lihua_01.png",
]

WARE_PROMPTS = {
    "chair.png": "kawaii squishy clay chair",
    "backpack.png": "kawaii squishy clay backpack",
    "bag.png": "kawaii squishy clay handbag",
    "book.png": "kawaii squishy clay book",
    "clock.png": "kawaii squishy clay alarm clock",
    "note.png": "kawaii squishy clay sticky note",
    "frog.png": "kawaii squishy clay frog toy",
    "fox.png": "kawaii squishy clay fox toy",
    "dog.png": "kawaii squishy clay puppy toy",
    "ball.png": "kawaii squishy clay ball toy",
    "football.png": "kawaii squishy clay football",
    "volleyball.png": "kawaii squishy clay volleyball",
    "can.png": "kawaii squishy clay soda can",
    "grape.png": "kawaii squishy clay grapes",
    "apple.png": "kawaii squishy clay apple",
    "lemon.png": "kawaii squishy clay lemon",
    "pencil.png": "kawaii squishy clay pencil",
    "basket.png": "kawaii squishy clay basket",
    "icecream.png": "kawaii squishy clay ice cream cone",
    "fork.png": "kawaii squishy clay fork",
    "hen.png": "kawaii squishy clay hen toy",
    "robot.png": "kawaii squishy clay robot toy",
    "gm3d_prop_envelope_color.png": None,  # recolor
}

COMBO_WORDS = {
    "Textures/Amazing.png": ("太棒了!", (168, 96, 230)),
    "Textures/Cool.png": ("超酷!", (240, 98, 90)),
    "Textures/Great.png": ("捏得好!", (96, 200, 110)),
    "Textures/Pretty.png": ("萌翻了!", (86, 170, 235)),
    "Textures/Wow.png": ("哇塞!", (245, 180, 60)),
}

manifest = []
for rel in targets:
    e = {
        "path": rel.replace(os.sep, "/"),
        "strategy": None,
        "prompt": None,
        "tile": None,
        "number": None,
        "text": None,
    }
    p = rel.replace(os.sep, "/")
    base = os.path.basename(p)
    low = base.lower()
    has_alpha = info.get(rel.replace("/", os.sep), {}).get("has_alpha", True)

    if p.startswith("models/"):
        e["strategy"] = "recolor3d"
    elif p.startswith("Resources/Wares/"):
        if low.startswith(("p2_", "p5_", "p7_", "gm3d")) or "_color" in low:
            e["strategy"] = "recolor3d"
        else:
            e["strategy"] = "ware"
            e["prompt"] = WARE_PROMPTS.get(base, "kawaii squishy clay toy object")
    elif p.startswith("Resources/albums/"):
        e["strategy"] = "stamp"
        stem = os.path.splitext(base)[0]
        e["number"] = stem if stem.isdigit() else None
    elif p == "Textures/logo.png":
        e["strategy"] = "logo"
    elif p == "Textures/PackTitle.png":
        e["strategy"] = "packtitle"
    elif p in COMBO_WORDS:
        e["strategy"] = "combo"
        e["text"] = COMBO_WORDS[p][0]
        e["tile"] = COMBO_WORDS[p][1]
    elif base in ("GameADSIcon.png", "prop20.png"):
        e["strategy"] = "adbadge"
    elif base == "BlueReceived.png":
        e["strategy"] = "received"
    elif p in BG_PROMPTS:
        e["strategy"] = "bg"
        e["prompt"] = BG_PROMPTS[p]
    elif p in RECOLOR_HUE:
        e["strategy"] = "recolor_hue"
    elif p in ICON_PROMPTS:
        e["strategy"] = "icon"
        e["prompt"] = ICON_PROMPTS[p]
    elif p == "Textures/red-tips.png":
        e["strategy"] = "icon"
        e["prompt"] = ICON_PROMPTS[p]
    elif p in TILE_FOR:
        e["strategy"] = "fill"
        e["tile"] = TILE_FOR[p]
    elif p in FILL_EXTRA:
        e["strategy"] = "fill"
        e["tile"] = TILE_FOR.get(p, "cream")
    else:
        # heuristics
        if not has_alpha:
            e["strategy"] = "bg"
            e["prompt"] = "soft kawaii clay pastel background, mint cream lavender, 3d clay render"
        elif max(info.get(rel.replace("/", os.sep), {"size": [0, 0]})["size"]) >= 250:
            e["strategy"] = "fill"
            e["tile"] = "cream"
        else:
            e["strategy"] = "icon"
            e["prompt"] = "kawaii squishy clay toy icon"

    if e["strategy"] in ("bg", "icon", "ware", "stamp") and e["prompt"]:
        e["prompt"] = e["prompt"] + ", " + STYLE

    manifest.append(e)

from collections import Counter
print(Counter(m["strategy"] for m in manifest))
json.dump(manifest, open(r"D:/unitystudy/project/huoguixiaochu/.workbuddy/manifest.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("manifest saved:", len(manifest))
