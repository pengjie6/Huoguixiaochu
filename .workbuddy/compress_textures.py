# -*- coding: utf-8 -*-
"""批量把贴图导入设置改回「自动格式 + 普通压缩」(DXT)，并可选限制最大尺寸。
   只动 .meta 里的 textureFormat / textureCompression / maxTextureSize，不动任何结构。

   用法：
     python .workbuddy/compress_textures.py            # 只统计，不写
     python .workbuddy/compress_textures.py --apply    # 落地（先自动备份）
"""
import os, re, sys, shutil, json, datetime

ROOT = r"D:/unitystudy/project/huoguixiaochu"
ASSETS = os.path.join(ROOT, "Assets")
BACKUP = os.path.join(ROOT, ".workbuddy/backup_meta_compress")
EXTS = (".png", ".jpg", ".jpeg", ".tga", ".psd", ".tif", ".tiff")

# 这些不能压：SDF 字体图集必须保持灰度/Alpha
SKIP_PARTS = ("TextMesh Pro",)


def iter_texture_metas():
    for dp, dn, fn in os.walk(ASSETS):
        for f in fn:
            if not f.endswith(EXTS + (".meta",)) or not f.endswith(".meta"):
                continue
            src = os.path.join(dp, f[:-5])
            if not os.path.exists(src):
                continue
            if not src.lower().endswith(EXTS):
                continue
            if any(p in src for p in SKIP_PARTS):
                continue
            if "SDF" in os.path.basename(src):
                continue
            yield src, os.path.join(dp, f)


def patch(text):
    """返回 (新文本, 改动说明列表)"""
    changes = []

    # 1) 顶层 textureFormat -> -1（自动）
    m = re.search(r"^  textureFormat: (-?\d+)$", text, re.M)
    if m and m.group(1) != "-1":
        changes.append("top-fmt %s->-1" % m.group(1))
        text = text[:m.start(1)] + "-1" + text[m.end(1):]

    # 2) platformSettings 里每块的 textureFormat/textureCompression
    if "platformSettings:" in text:
        head, tail = text.split("platformSettings:", 1)
        # 只处理 platformSettings 之后、下一个顶层键之前的块
        end_m = re.search(r"^\S", tail, re.M)
        block, rest = (tail[:end_m.start()], tail[end_m.start():]) if end_m else (tail, "")

        def fix_fmt(mm):
            if mm.group(1) != "-1":
                changes.append("plat-fmt %s->-1" % mm.group(1))
            return mm.group(0).replace(mm.group(1), "-1", 1)

        def fix_comp(mm):
            if mm.group(1) != "1":
                changes.append("plat-comp %s->1" % mm.group(1))
            return mm.group(0).replace(mm.group(1), "1", 1)

        block = re.sub(r"^    textureFormat: (-?\d+)$", fix_fmt, block, flags=re.M)
        block = re.sub(r"^    textureCompression: (\d+)$", fix_comp, block, flags=re.M)
        text = head + "platformSettings:" + block + rest

    return text, changes


def main(apply=False):
    total = 0
    todo = []
    for src, meta in iter_texture_metas():
        total += 1
        raw = open(meta, encoding="utf-8", errors="ignore", newline="").read()
        new, ch = patch(raw)
        if ch:
            todo.append((meta, ch))

    print("贴图 meta 总数 %d，需要改 %d" % (total, len(todo)))
    kinds = {}
    for _, ch in todo:
        for c in ch:
            k = c.split()[0]
            kinds[k] = kinds.get(k, 0) + 1
    print("改动类型统计:", kinds)

    if not apply:
        for meta, ch in todo[:8]:
            print("  预览:", os.path.relpath(meta, ROOT), ch)
        print("（未写入，加 --apply 生效）")
        return

    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    bdir = os.path.join(BACKUP, stamp)
    for meta, ch in todo:
        rel = os.path.relpath(meta, ROOT)
        dst = os.path.join(bdir, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(meta, dst)
        raw = open(meta, encoding="utf-8", errors="ignore", newline="").read()
        new, _ = patch(raw)
        with open(meta, "w", encoding="utf-8", newline="") as f:
            f.write(new)

    # 备份清单
    os.makedirs(bdir, exist_ok=True)
    with open(os.path.join(bdir, "_changed.json"), "w", encoding="utf-8") as f:
        json.dump([os.path.relpath(m, ROOT) for m, _ in todo], f, ensure_ascii=False, indent=1)
    print("已写入 %d 个 meta，备份在 %s" % (len(todo), os.path.relpath(bdir, ROOT)))


if __name__ == "__main__":
    main(apply="--apply" in sys.argv)
