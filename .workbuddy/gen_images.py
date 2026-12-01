# -*- coding: utf-8 -*-
import os, json, time, hashlib, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed

WB = r"D:/unitystudy/project/huoguixiaochu/.workbuddy"
GEN = os.path.join(WB, "gen")
os.makedirs(GEN, exist_ok=True)

manifest = json.load(open(os.path.join(WB, "manifest.json"), encoding="utf-8"))
info = json.load(open(os.path.join(WB, "img_info.json"), encoding="utf-8"))

STYLE_TAIL = "no text, no watermark, no letters"

THEMES = {
    "1": "clay candy land world",
    "2": "clay ocean world with fish and waves",
    "3": "clay forest with cute woodland animals",
    "4": "clay sky with clouds and balloons",
    "5": "clay dessert bakery with cakes and donuts",
    "6": "clay flower garden with butterflies",
    "7": "clay toy shop with teddy bears",
    "8": "clay outer space with rockets and planets",
    "900": "clay festival with lanterns and fireworks",
}
MINI_OBJECTS = ["cupcake", "star", "rabbit", "cloud", "mushroom", "duck", "strawberry", "penguin"]

# ---- build request list ----
reqs = []
def add(name, prompt, w, h, seed):
    outp = os.path.join(GEN, name + ".png")
    if os.path.exists(outp) and os.path.getsize(outp) > 3000:
        return  # resume support
    reqs.append({"name": name, "prompt": prompt, "w": w, "h": h, "seed": seed, "out": outp})

# clay fill tiles
for tile in ["green", "coral", "lemon", "sky", "lavender", "peach", "gray", "cream"]:
    colors = {"green": "mint green", "coral": "coral red", "lemon": "warm lemon yellow",
              "sky": "soft teal blue", "lavender": "lavender purple", "peach": "peach orange",
              "gray": "neutral gray", "cream": "cream white"}
    add("tile_%s" % tile,
        "seamless soft matte clay texture, %s color, subtle hand-smudged squishy clay surface, uniform flat lighting, %s" % (colors[tile], STYLE_TAIL),
        256, 256, 7)

for m in manifest:
    p = m["path"]
    key = p.replace("/", "__").replace(".Png", ".png")
    base = os.path.splitext(os.path.basename(p))[0]
    size = info.get(p.replace("/", os.sep), {}).get("size", [512, 512])
    w, h = size

    if m["strategy"] == "bg":
        W = 768 if w >= h else int(768 * w / h)
        H = int(W * h / w)
        add("bg__" + base, m["prompt"], W, H, 11)
    elif m["strategy"] == "icon":
        add("icon__" + base, m["prompt"], 512, 512, abs(hash(base)) % 9999)
    elif m["strategy"] == "ware":
        add("ware__" + base, m["prompt"], 512, 512, abs(hash(base)) % 9999)
    elif m["strategy"] == "stamp":
        folder = os.path.basename(os.path.dirname(p))
        theme = THEMES.get(folder, "clay toy world")
        obj = MINI_OBJECTS[int(base) % len(MINI_OBJECTS)] if base.isdigit() else "cute scene"
        prompt = ("collectible stamp artwork, %s, featuring a cute clay %s in the center, "
                  "decorative clay frame border, %s" % (theme, obj, STYLE_TAIL))
        W = 512 if w >= h else int(512 * w / h)
        H = int(W * h / w)
        add("stamp__%s__%s" % (folder, base), prompt, W, H, abs(hash(p)) % 9999)

print("total to generate:", len(reqs))
json.dump(reqs, open(os.path.join(WB, "gen_reqs.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

def fetch(r):
    url = ("https://image.pollinations.ai/prompt/" + urllib.parse.quote(r["prompt"])
           + "?width=%d&height=%d&seed=%d&nologo=true&model=flux" % (r["w"], r["h"], r["seed"]))
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=150) as resp:
                data = resp.read()
            if len(data) > 3000:
                with open(r["out"], "wb") as f:
                    f.write(data)
                return r["name"], True
        except Exception as e:
            time.sleep(3 + attempt * 5)
    return r["name"], False

ok, fail = 0, 0
failed_names = []
with ThreadPoolExecutor(max_workers=3) as ex:
    futs = [ex.submit(fetch, r) for r in reqs]
    for i, fut in enumerate(as_completed(futs)):
        name, success = fut.result()
        if success:
            ok += 1
        else:
            fail += 1
            failed_names.append(name)
        if (i + 1) % 10 == 0:
            print("progress %d/%d ok=%d fail=%d" % (i + 1, len(reqs), ok, fail), flush=True)

print("DONE ok=%d fail=%d" % (ok, fail))
if failed_names:
    print("FAILED:", failed_names)
