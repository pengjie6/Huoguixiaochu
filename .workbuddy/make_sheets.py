import os, json
from PIL import Image, ImageDraw, ImageFont

ROOT = r"D:/unitystudy/project/huoguixiaochu/Assets"
used = json.load(open(r"D:/unitystudy/project/huoguixiaochu/.workbuddy/used_images_full.json"))
tex = [p for p in used if p.startswith("Textures")]

THUMB = 180
COLS = 8
PER_SHEET = 48

try:
    font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 13)
except Exception:
    font = ImageFont.load_default()

info = {}
os.makedirs(r"D:/unitystudy/project/huoguixiaochu/.workbuddy/sheets", exist_ok=True)

sheet_idx = 0
for start in range(0, len(tex), PER_SHEET):
    batch = tex[start:start+PER_SHEET]
    rows = (len(batch) + COLS - 1) // COLS
    sheet = Image.new("RGB", (COLS*THUMB, rows*(THUMB+18)), (240,240,240))
    d = ImageDraw.Draw(sheet)
    for i, rel in enumerate(batch):
        p = os.path.join(ROOT, rel)
        r, c = divmod(i, COLS)
        x0, y0 = c*THUMB, r*(THUMB+18)
        try:
            im = Image.open(p).convert("RGBA")
            info[rel] = {"size": im.size, "has_alpha": im.mode == "RGBA" and (im.getextrema()[3][0] < 250)}
            im.thumbnail((THUMB-4, THUMB-4))
            # checker bg to show alpha
            bg = Image.new("RGBA", (THUMB, THUMB), (255,255,255,255))
            bg.paste(im, (2, 2), im)
            sheet.paste(bg.convert("RGB"), (x0, y0))
        except Exception as e:
            d.text((x0+4, y0+4), "ERR", fill=(255,0,0), font=font)
        d.text((x0+2, y0+THUMB+2), os.path.basename(rel)[:26], fill=(0,0,0), font=font)
    out = r"D:/unitystudy/project/huoguixiaochu/.workbuddy/sheets/textures_%d.png" % sheet_idx
    sheet.save(out)
    print("saved", out, len(batch))
    sheet_idx += 1

json.dump(info, open(r"D:/unitystudy/project/huoguixiaochu/.workbuddy/img_info.json","w"), ensure_ascii=False, indent=1)
print("info saved", len(info))
