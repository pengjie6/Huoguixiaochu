import os, re, json

ROOT = r"D:/unitystudy/project/huoguixiaochu/Assets"
GUID_RE = re.compile(r'guid:\s*([0-9a-f]{32})')

guid2path = {}
for dirpath, dirs, files in os.walk(ROOT):
    for f in files:
        if f.endswith('.meta'):
            p = os.path.join(dirpath, f)[:-5]
            try:
                with open(p + '.meta', 'r', encoding='utf-8', errors='ignore') as fh:
                    m = GUID_RE.search(fh.read(500))
                if m:
                    guid2path[m.group(1)] = p
            except Exception:
                pass

exts = ('.png', '.jpg', '.jpeg')
img_guids = {g: p for g, p in guid2path.items() if p.lower().endswith(exts)}

# scan .mat too
referenced = set()
for dirpath, dirs, files in os.walk(ROOT):
    for f in files:
        if f.endswith(('.unity', '.prefab', '.asset', '.mat')):
            try:
                with open(os.path.join(dirpath, f), 'r', encoding='utf-8', errors='ignore') as fh:
                    referenced.update(GUID_RE.findall(fh.read()))
            except Exception:
                pass

from collections import defaultdict
byfolder = defaultdict(list)
for g, p in img_guids.items():
    if g in referenced:
        rel = os.path.relpath(p, ROOT)
        top = rel.split(os.sep)[0]
        byfolder[top].append(rel)

for k in sorted(byfolder):
    print("%s: %d" % (k, len(byfolder[k])))
print()
# show models/Material/Supermarket_Pack images referenced
for k in ('models', 'Material', 'Supermarket_Pack', '3D Props'):
    for rel in sorted(byfolder.get(k, []))[:60]:
        print(" ", rel)

# save combined list
used = sorted(os.path.relpath(p, ROOT) for g, p in img_guids.items() if g in referenced
              and not os.path.relpath(p, ROOT).startswith(('AdSDK(1)', 'Feel', 'TextMesh Pro')))
with open(r"D:/unitystudy/project/huoguixiaochu/.workbuddy/used_images_full.json", "w", encoding="utf-8") as f:
    json.dump(used, f, ensure_ascii=False, indent=1)
print("\ntotal game images (excl 3rd party):", len(used))

# sizes of used images
try:
    from PIL import Image
    print("PIL available")
except ImportError:
    print("PIL NOT available")
