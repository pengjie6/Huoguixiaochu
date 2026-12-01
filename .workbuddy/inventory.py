import os, re, json

ROOT = r"D:/unitystudy/project/huoguixiaochu/Assets"
GUID_RE = re.compile(r'guid:\s*([0-9a-f]{32})')

# guid -> path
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

referenced = set()
scan_files = 0
for dirpath, dirs, files in os.walk(ROOT):
    for f in files:
        if f.endswith(('.unity', '.prefab', '.asset')):
            scan_files += 1
            try:
                with open(os.path.join(dirpath, f), 'r', encoding='utf-8', errors='ignore') as fh:
                    referenced.update(GUID_RE.findall(fh.read()))
            except Exception:
                pass

used = {}
for g, p in img_guids.items():
    if g in referenced:
        rel = os.path.relpath(p, ROOT)
        used[rel] = g

from collections import defaultdict
byfolder = defaultdict(list)
for rel in used:
    top = rel.split(os.sep)[0]
    byfolder[top].append(rel)

print("scan files:", scan_files)
print("total referenced images:", len(used))
for k in sorted(byfolder):
    print("  %s: %d" % (k, len(byfolder[k])))

out = r"D:/unitystudy/project/huoguixiaochu/.workbuddy/used_images.json"
os.makedirs(os.path.dirname(out), exist_ok=True)
with open(out, "w", encoding="utf-8") as f:
    json.dump(sorted(used.keys()), f, ensure_ascii=False, indent=1)
print("saved to", out)
