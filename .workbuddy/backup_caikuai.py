# -*- coding: utf-8 -*-
"""彩块逐光消碎换皮前完整备份。

沿用 backup_yunpu.py 模式：只备份本次将被改写的字节文件，按 Assets 相对结构落到
backup_caikuai_20261214/；不修改任何源文件；生成清单供合成器与校验复用。
覆盖：manifest 269 张 UI 图 + AdSDK 覆盖层(排除 ima1/ima2) + 3D 商品网格/贴图
      + 文本资产(AIRank / 展示文案 cs)。
"""
import os
import json
import shutil

WB = r"D:/unitystudy/project/huoguixiaochu/.workbuddy"
ROOT = r"D:/unitystudy/project/huoguixiaochu/Assets"
DEST = os.path.join(WB, "backup_caikuai_20261214")

manifest = json.load(open(os.path.join(WB, "manifest.json"), encoding="utf-8"))
rel_paths = [m["path"] for m in manifest]

# AdSDK 覆盖层：侧边栏按钮 / 背景栏 / 激励按钮 / 旧名横幅（严格排除 ima1/ima2 教学图）
adsdk = [
    "AdSDK(1)/Resources/侧边栏 (2).png",
    "AdSDK(1)/Resources/侧边栏底板.png",
    "AdSDK(1)/Resources/修改侧边栏按钮图标 (1).png",
    "AdSDK(1)/Resources/修改侧边栏按钮图标.png",
    "AdSDK(1)/Resources/领取按钮.png",
    "AdSDK(1)/Resources/按钮.png",
    "AdSDK(1)/Resources/花间cbl.png",
    "AdSDK(1)/Resources/+.png",
    "AdSDK(1)/Resources/×.png",
    "AdSDK(1)/Resources/close (2).png",
    "AdSDK(1)/Resources/vd (2).png",
    "AdSDK(1)/Resources/ui_coin.png",
    "AdSDK(1)/Resources/ui_button_blue.png",
    "AdSDK(1)/Resources/ui_button_brown.png",
    "AdSDK(1)/Resources/ui_upgrades_frame.png",
    "AdSDK(1)/Resources/Tip_NoAd.png",
]
rel_paths.extend(adsdk)

# 3D 商品网格（47 个）+ 6 张 Flower 贴图（原地替换字节，文件名/meta 不变）
import glob
for p in glob.glob(os.path.join(ROOT, "Mesh", "Flower_*.asset")):
    rel_paths.append("Mesh/" + os.path.basename(p))
for p in glob.glob(os.path.join(ROOT, "Textures", "Flower", "flower_*.png")):
    rel_paths.append("Textures/Flower/" + os.path.basename(p))

# 文本资产 / 展示文案脚本
rel_paths.extend([
    "Resources/Rank/AIRank.asset",
    "Scripts/Managers/FreeAdsTimer.cs",
    "Scripts/Managers/LivesManager.cs",
    "Scripts/ViewComponents/HomeView.cs",
])

seen, copied, missing = set(), [], []
for rel in rel_paths:
    rel = rel.replace("\\", "/")
    if rel in seen:
        continue
    seen.add(rel)
    src = os.path.join(ROOT, rel.replace("/", os.sep))
    if not os.path.exists(src):
        missing.append(rel)
        continue
    dst = os.path.join(DEST, "Assets", rel.replace("/", os.sep))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)
    copied.append(rel)

json.dump(copied, open(os.path.join(WB, "backup_caikuai_manifest.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
json.dump(missing, open(os.path.join(WB, "backup_caikuai_missing.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("backed up:", len(copied), "missing:", len(missing))
for m in missing[:70]:
    print("  MISS", m)
