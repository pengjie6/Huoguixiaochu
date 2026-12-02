# -*- coding: utf-8 -*-
"""把尺寸不是 4 的倍数的贴图补齐 —— DXT/ETC 按 4x4 分块压缩，尺寸不合就只能存未压缩。

做法：右侧、顶部各补 0~3 像素（复制边缘像素，视觉上完全看不出），
      不缩放、不裁切、不改 .meta，精灵内 rect 与九宫格数值依然有效。

用法：
  python .workbuddy/pad_textures.py           # 只统计
  python .workbuddy/pad_textures.py --apply   # 落地（原图备份到 .workbuddy/backup_pad/）
"""
import os, re, sys, shutil, json, datetime
from PIL import Image

ROOT = r"D:/unitystudy/project/huoguixiaochu"
ASSETS = os.path.join(ROOT, "Assets")
BACKUP = os.path.join(ROOT, ".workbuddy/backup_pad")


def sprite_mode(meta_path):
    try:
        s = open(meta_path, encoding="utf-8", errors="ignore").read()
        m = re.search(r"^  spriteMode: (\d+)$", s, re.M)
        return int(m.group(1)) if m else 0
    except Exception:
        return 0


def targets():
    for dp, dn, fn in os.walk(ASSETS):
        for f in fn:
            if not f.lower().endswith(".png"):
                continue
            p = os.path.join(dp, f)
            meta = p + ".meta"
            if not os.path.exists(meta):
                continue
            try:
                w, h = Image.open(p).size
            except Exception:
                continue
            if w % 4 == 0 and h % 4 == 0:
                continue
            yield p, meta, w, h


def main(apply=False):
    items = list(targets())
    # 只往右/上补边，内容和 (0,0) 原点不动，所以多图切分的 sprite rect 依旧有效
    multi = [t for t in items if sprite_mode(t[1]) == 2]
    single = items
    print("尺寸不合 4 倍数的 png：%d 个（其中多图切分 %d 个，补边不影响 rect）" % (len(items), len(multi)))
    print("将处理 %d 个" % len(single))
    for p, m, w, h in single[:8]:
        print("   %dx%d -> %dx%d  %s" % (w, h, (w + 3) // 4 * 4, (h + 3) // 4 * 4, os.path.relpath(p, ROOT)))

    if not apply:
        print("（未写入，加 --apply 生效）")
        return

    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    bdir = os.path.join(BACKUP, stamp)
    done = []
    for p, m, w, h in single:
        dst = os.path.join(bdir, os.path.relpath(p, ROOT))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(p, dst)
        im = Image.open(p)
        mode = im.mode
        if mode not in ("RGB", "RGBA"):
            im = im.convert("RGBA")
            mode = "RGBA"
        nw, nh = (w + 3) // 4 * 4, (h + 3) // 4 * 4
        # 边缘像素延伸：右侧复制最后一列，顶部复制最后一行
        canvas = Image.new(mode, (nw, nh))
        canvas.paste(im, (0, 0))
        if nw > w:
            col = im.crop((w - 1, 0, w, h)).resize((nw - w, h), Image.NEAREST)
            canvas.paste(col, (w, 0))
        if nh > h:
            row = canvas.crop((0, h - 1, nw, h)).resize((nw, nh - h), Image.NEAREST)
            canvas.paste(row, (0, h))
        canvas.save(p, "PNG", optimize=True)
        done.append({"path": os.path.relpath(p, ROOT), "from": [w, h], "to": [nw, nh]})

    os.makedirs(bdir, exist_ok=True)
    with open(os.path.join(bdir, "_changed.json"), "w", encoding="utf-8") as f:
        json.dump({"items": done, "skipped_multi": [os.path.relpath(t[0], ROOT) for t in multi]},
                  f, ensure_ascii=False, indent=1)
    print("已处理 %d 个，备份在 %s" % (len(done), os.path.relpath(bdir, ROOT)))


if __name__ == "__main__":
    main(apply="--apply" in sys.argv)
