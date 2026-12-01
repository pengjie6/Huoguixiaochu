import os, json, shutil

ROOT = r"D:/unitystudy/project/huoguixiaochu/Assets"
BACKUP = r"D:/unitystudy/project/huoguixiaochu/.workbuddy/backup_ui"

used = json.load(open(r"D:/unitystudy/project/huoguixiaochu/.workbuddy/used_images_full.json"))

# add dynamically-loaded images not in guid scan
extra_dirs = [
    r"D:/unitystudy/project/huoguixiaochu/Assets/Resources/albums",
    r"D:/unitystudy/project/huoguixiaochu/Assets/Resources/Wares",
]
targets = list(used)
for d in extra_dirs:
    for dirpath, dirs, files in os.walk(d):
        for f in files:
            if f.lower().endswith(('.png', '.jpg')):
                rel = os.path.relpath(os.path.join(dirpath, f), ROOT)
                if rel not in targets:
                    targets.append(rel)

n = 0
for rel in targets:
    src = os.path.join(ROOT, rel)
    dst = os.path.join(BACKUP, rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)
    n += 1
print("backed up:", n)
with open(r"D:/unitystudy/project/huoguixiaochu/.workbuddy/targets.json", "w", encoding="utf-8") as f:
    json.dump(sorted(targets), f, ensure_ascii=False, indent=1)
