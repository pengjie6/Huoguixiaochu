# -*- coding: utf-8 -*-
"""AdSDK 覆盖层 UI 暖阳化：侧边栏 / 背景栏 / 激励按钮 / 旧游戏名横幅。
不动 Assets/Plugins/ByteGame SDK 本体；只重绘 Assets/AdSDK(1)/Resources 下的 UI 图片。
沿用「新 RGB + 旧 alpha」管线，尺寸与轮廓完全保留。
"""
import os
import math
import random
from PIL import Image, ImageDraw, ImageFilter

import compose_warm as W

ADS = r"D:/unitystudy/project/huoguixiaochu/Assets/AdSDK(1)/Resources"
REL = "AdSDK(1)/Resources"


def orig(name):
    return W.get_orig(REL + "/" + name)


def save(name, arr):
    W.save_same_mode(arr, REL + "/" + name)
    print("saved", name)


def masked(name, color, seed, draw_fn=None, strength=1.15):
    im, alpha = orig(name)
    w, h = im.size
    out = W.fill_alpha(color, alpha, w, h, W.seed_of(name + str(seed)), strength)
    img = Image.fromarray(out.astype("uint8"), "RGBA")
    if draw_fn:
        draw_fn(img, w, h)
    arr = W.np.asarray(img, dtype=W.np.float32)
    arr[..., 3] = alpha.astype(W.np.float32)
    return arr


def draw_hamburger(img, w, h, color=W.DEEP):
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(3):
        y = h * (0.32 + i * 0.18)
        d.line([w * 0.27, y, w * 0.73, y], fill=color + (255,), width=max(2, int(min(w, h) * 0.085)))


def draw_pill_deco(img, w, h, seed):
    d = ImageDraw.Draw(img, "RGBA")
    rng = random.Random(seed)
    for _ in range(4):
        x = rng.uniform(w * 0.08, w * 0.92)
        y = rng.uniform(h * 0.15, h * 0.85)
        W.draw_flower(d, x, y, min(w, h) * 0.10, W.CREAM, seed)
    d.rounded_rectangle([3, 3, w - 4, h - 4], radius=int(h * 0.42), outline=W.AMBER + (190,), width=max(2, int(h * 0.04)))


def make_sidebar_toggle():
    name = "侧边栏 (2).png"

    def deco(img, w, h):
        d = ImageDraw.Draw(img, "RGBA")
        d.ellipse([1, 1, w - 2, h - 2], fill=W.CREAM + (255,), outline=W.HONEY + (255,), width=max(2, w // 12))
        draw_hamburger(img, w, h)
        W.draw_flower(d, w * 0.76, h * 0.16, min(w, h) * 0.16, W.BUTTER, 3)

    return name, masked(name, W.CREAM, 1, deco)


def make_sidebar_panel():
    name = "侧边栏底板.png"

    def deco(img, w, h):
        d = ImageDraw.Draw(img, "RGBA")
        img.alpha_composite(W.hex_bg(w, h, W.seed_of(name)))
        tab_w, tab_h = int(w * 0.56), int(h * 0.17)
        tx, ty = (w - tab_w) // 2, int(-tab_h * 0.08)
        tm = Image.new("L", (tab_w, tab_h), 0)
        ImageDraw.Draw(tm).rounded_rectangle([2, 2, tab_w - 2, int(tab_h * 1.5)], radius=tab_h // 2, fill=255)
        img.paste(W.warm_tile(W.HONEY, tab_w, tab_h, W.seed_of(name + "tab")), (tx, ty), tm)
        d = ImageDraw.Draw(img, "RGBA")
        d.rounded_rectangle([tx + 2, ty + 2, tx + tab_w - 2, int(ty + tab_h * 1.5) - 2], radius=tab_h // 2,
                            outline=W.DEEP + (255,), width=max(2, tab_h // 8))
        d.text((tx + tab_w / 2, ty + tab_h * 0.62), "暖 阳 小 屋", font=W.font(tab_h * 0.52), fill=W.CREAM + (255,),
               anchor="mm", stroke_width=max(1, tab_h // 14), stroke_fill=W.DEEP + (255,))
        W.draw_mascot(img, w * 0.18, h * 0.78, min(w, h) * 0.13, 7)
        W.draw_honey_cottage(d, w * 0.82, h * 0.80, min(w, h) * 0.15, 9)
        for fx, fy in [(0.10, 0.30), (0.90, 0.32), (0.12, 0.60), (0.88, 0.60)]:
            W.draw_flower(d, w * fx, h * fy, min(w, h) * 0.055, W.BUTTER, 11)

    return name, masked(name, W.CREAM, 2, deco, strength=0.85)


def make_reward_button():
    name = "修改侧边栏按钮图标 (1).png"

    def deco(img, w, h):
        d = ImageDraw.Draw(img, "RGBA")
        alpha = W.np.asarray(orig(name)[1])
        cov = (alpha > 32).sum(axis=1) / float(w)
        body = int(W.np.argmax(cov > 0.60)) or int(h * 0.18)
        body_h = h - body
        W.draw_sun(d, w, h, w * 0.5, body + body_h * 0.20, min(w, h) * 0.09)
        t1 = W.text_sprite("看广告", w * 0.62, body_h * 0.22, W.DEEP, W.CREAM, rot=0, pad=0.98)
        t2 = W.text_sprite("领蜜礼", w * 0.66, body_h * 0.24, W.CREAM, W.DEEP, rot=0, pad=0.98)
        img.alpha_composite(t1, (int((w - t1.width) / 2), int(body + body_h * 0.22)))
        img.alpha_composite(t2, (int((w - t2.width) / 2), int(body + body_h * 0.49)))
        W.draw_mascot(img, w * 0.50, body + body_h * 0.86, min(w, h) * 0.075, 13)

    return name, masked(name, W.HONEY, 3, deco, strength=0.9)


def make_sidebar_round():
    name = "修改侧边栏按钮图标.png"

    def deco(img, w, h):
        d = ImageDraw.Draw(img, "RGBA")
        d.ellipse([w * 0.05, h * 0.05, w * 0.95, h * 0.95], fill=W.CREAM + (255,), outline=W.HONEY + (255,), width=max(3, int(w * 0.035)))
        d.ellipse([w * 0.12, h * 0.12, w * 0.88, h * 0.88], outline=W.AMBER + (160,), width=max(2, int(w * 0.012)))
        draw_hamburger(img, w, h, W.AMBER)
        for k, (fx, fy) in enumerate([(0.18, 0.20), (0.82, 0.22), (0.20, 0.80), (0.80, 0.78)]):
            W.draw_flower(d, w * fx, h * fy, min(w, h) * 0.08, W.BUTTER, k)

    return name, masked(name, W.CREAM, 4, deco)


def simple_pill(name, color, seed, text=None):
    def deco(img, w, h):
        draw_pill_deco(img, w, h, seed)
        if text:
            spr = W.text_sprite(text, w * 0.70, h * 0.52, W.CREAM, W.DEEP, rot=0, pad=0.97)
            img.alpha_composite(spr, (int((w - spr.width) / 2), int((h - spr.height) / 2)))

    return name, masked(name, color, seed, deco, strength=0.85)


def promo_banner(name, main, sub, seed):
    def deco(img, w, h):
        d = ImageDraw.Draw(img, "RGBA")
        img.alpha_composite(W.hex_bg(w, h, seed))
        W.draw_sun(d, w, h, w * 0.88, h * 0.22, min(w, h) * 0.14)
        W.draw_honey_cottage(d, w * 0.14, h * 0.50, min(w, h) * 0.38, seed)
        t1 = W.text_sprite(main, w * 0.66, h * 0.46, W.DEEP, W.CREAM, rot=0, pad=0.98)
        t2 = W.text_sprite(sub, w * 0.52, h * 0.26, W.CREAM, W.DEEP, rot=0, pad=0.98)
        img.alpha_composite(t1, (int(w * 0.31), int(h * 0.10)))
        img.alpha_composite(t2, (int(w * 0.35), int(h * 0.60)))
        W.draw_flower(d, w * 0.94, h * 0.80, min(w, h) * 0.12, W.CREAM, seed)

    return name, masked(name, W.PAPER, seed, deco, strength=0.8)


def icon_like(name, color, seed, symbol=None):
    def deco(img, w, h):
        d = ImageDraw.Draw(img, "RGBA")
        if symbol:
            d.text((w / 2, h / 2), symbol, font=W.font(min(w, h) * 0.55), fill=W.CREAM + (255,), anchor="mm",
                   stroke_width=max(2, int(min(w, h) * 0.05)), stroke_fill=W.DEEP + (255,))
        else:
            W.draw_flower(d, w / 2, h / 2, min(w, h) * 0.22, W.CREAM, seed)

    return name, masked(name, color, seed, deco)


def main():
    jobs = [
        make_sidebar_toggle(),
        make_sidebar_panel(),
        make_reward_button(),
        make_sidebar_round(),
        simple_pill("领取按钮.png", W.HONEY, 21, "领取蜜礼"),
        simple_pill("按钮.png", W.SAGE, 23, "暖阳前行"),
        promo_banner("花间cbl.png", "拾朵暖阳归家", "奶油橘黄 · 晨光花田", 31),
        promo_banner("ima1.png", "暖阳好礼", "每日晨光领蜜罐", 33),
        promo_banner("ima2.png", "拾朵回家", "花田小屋等你来", 35),
        icon_like("+.png", W.HONEY, 41, "+"),
        icon_like("×.png", W.AMBER, 43, "×"),
        icon_like("close (2).png", W.AMBER, 45, "×"),
        icon_like("vd (2).png", W.SUN, 47, None),
        icon_like("ui_coin.png", W.HONEY, 49, "蜜"),
        simple_pill("ui_button_blue.png", W.HONEY, 51, "看广告"),
        simple_pill("ui_button_brown.png", W.AMBER, 53, "领奖励"),
        icon_like("ui_upgrades_frame.png", W.PAPER, 55, None),
        simple_pill("Tip_NoAd.png", W.CREAM, 57, "暂无广告"),
    ]
    for name, arr in jobs:
        save(name, arr)
    print("adsdk warm done")


if __name__ == "__main__":
    main()
