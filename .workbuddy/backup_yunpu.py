# -*- coding: utf-8 -*-
"""云圃轻种新芽换皮前完整备份。
只备份本次将被改写的字节文件，按 Assets 相对结构落到 backup_yunpu_20261211/。
不修改任何源文件；生成清单 backup_yunpu_manifest.json 供合成器与校验复用。
"""
import os
import json
import shutil

WB = r"D:/unitystudy/project/huoguixiaochu/.workbuddy"
ROOT = r"D:/unitystudy/project/huoguixiaochu/Assets"
DEST = os.path.join(WB, "backup_yunpu_20261211")

manifest = json.load(open(os.path.join(WB, "manifest.json"), encoding="utf-8"))

rel_paths = []
for m in manifest:
    rel_paths.append(m["path"])

# AdSDK 覆盖层：侧边栏按钮 / 背景栏 / 激励按钮 / 旧名横幅（排除 ima1/ima2 教学图）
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

json.dump(copied, open(os.path.join(WB, "backup_yunpu_manifest.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
json.dump(missing, open(os.path.join(WB, "backup_yunpu_missing.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("backed up:", len(copied), "missing:", len(missing))
for m in missing[:70]:
    print("  MISS", m)
