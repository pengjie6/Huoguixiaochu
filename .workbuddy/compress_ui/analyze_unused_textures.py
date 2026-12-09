# -*- coding: utf-8 -*-
"""
analyze_unused_textures.py
扫描 Unity 工程，找出未被任何场景/预制体/ScriptableObject/材质/代码引用的图片资源。
输出：未引用贴图清单（含大小），以及被 Resources.Load 按路径引用但按 GUID 无引用的资源。
用法: python analyze_unused_textures.py [assets_root]
"""
import os, re, sys, json

ASSETS = sys.argv[1] if len(sys.argv) > 1 else r"D:/unitystudy/project/huoguixiaochu/Assets"

IMG_EXTS = {".png", ".jpg", ".jpeg", ".tga", ".psd", ".bmp"}
# 会包含 GUID 引用的文本资产
REF_EXTS = {".unity", ".prefab", ".asset", ".mat", ".anim", ".controller",
            ".overrideController", ".mask", ".playable", ".vfx", ".flare",
            ".fontsettings", ".guiskin", ".renderTexture", ".cubemap",
            ".terrainlayer", ".preset", ".spriteatlas", ".json"}

GUID_RE = re.compile(r"guid:\s*([0-9a-f]{32})")
META_GUID_RE = re.compile(r"^guid:\s*([0-9a-f]{32})", re.M)

def walk(root, exts):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in ("Library", "Temp", "obj")]
        for fn in filenames:
            ext = os.path.splitext(fn)[1].lower()
            if ext in exts:
                yield os.path.join(dirpath, fn)

def main():
    # 1. 收集所有贴图 guid -> (path, size)
    textures = {}  # guid: [relpath, filesize, is_meta]
    for img in walk(ASSETS, IMG_EXTS):
        meta = img + ".meta"
        size = os.path.getsize(img)
        guid = None
        if os.path.exists(meta):
            with open(meta, "r", encoding="utf-8", errors="ignore") as f:
                m = META_GUID_RE.search(f.read(200))
            if m:
                guid = m.group(1)
        if not guid:
            guid = "NOGUID_" + os.path.basename(img)
        textures[guid] = [img, size, False]

    # SpriteAtlas 里的贴图由图集引用，也收集图集 guid
    atlases = {}
    for at in walk(ASSETS, {".spriteatlas"}):
        meta = at + ".meta"
        if os.path.exists(meta):
            with open(meta, "r", encoding="utf-8", errors="ignore") as f:
                m = META_GUID_RE.search(f.read(200))
            if m:
                atlases[m.group(1)] = at

    # 2. 扫描所有引用
    referenced = set()
    ref_files = walk(ASSETS, REF_EXTS)
    for rf in ref_files:
        try:
            with open(rf, "r", encoding="utf-8", errors="ignore") as f:
                data = f.read()
        except Exception:
            continue
        for g in GUID_RE.findall(data):
            referenced.add(g)

    # 代码文件里 Resources.Load / Sprite 相关路径引用
    cs_refs = set()
    path_re = re.compile(r"\"([\w/\-. ]+?)\"")
    for cs in walk(ASSETS, {".cs"}):
        try:
            with open(cs, "r", encoding="utf-8", errors="ignore") as f:
                data = f.read()
        except Exception:
            continue
        for s in path_re.findall(data):
            cs_refs.add(s.lower())

    # 3. 分类
    unused = []
    guid_unused = []
    for guid, (path, size, _) in textures.items():
        rel = os.path.relpath(path, ASSETS).replace("\\", "/")
        if guid in referenced:
            continue
        # 检查是否被代码按文件名/路径引用 (Resources.Load)
        stem = os.path.splitext(os.path.basename(path))[0].lower()
        noext = rel.lower()[:-4] if rel.lower().endswith((".png",".jpg")) else rel.lower()
        cand = {stem, noext, "assets/" + noext}
        if cand & cs_refs:
            continue  # 代码按路径加载，视为被引用
        unused.append((rel, size, guid))

    unused.sort(key=lambda x: -x[1])
    total = sum(s for _, s, _ in unused)
    print("=== 未被引用的贴图（且代码中无路径引用）===")
    for rel, size, guid in unused:
        print(f"{size/1024:9.1f} KB  {rel}")
    print(f"\n共 {len(unused)} 个，合计 {total/1048576:.2f} MB")

    # 输出 json 供后续脚本使用
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "unused_textures.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump([{"path": r, "size": s, "guid": g} for r, s, g in unused],
                  f, ensure_ascii=False, indent=1)
    print("清单已写入:", out)

if __name__ == "__main__":
    main()
