# -*- coding: utf-8 -*-
"""彩块逐光消碎：文本与名字随新 UI 更新。

1) 排行榜 AIRank.asset 的 userName → 彩块 / 棱光 / 晶 主题（仅字符串，Unicode 转义编码）
2) 展示文案字面量替换（仅字符串，不动任何逻辑，二进制写保持 LF）：
   新芽满圃→逐光消碎、花境→晶境、花露→晶露、花篮→晶篮、
   花语转盘→棱光转盘、花艺榜→晶辉榜、花币→晶币、花礼小铺→棱光小铺
不推送 git；备份已由 backup_caikuai.py 完成（含这些文件会补备份）。
"""
import re

ROOT = r"D:/unitystudy/project/huoguixiaochu/Assets"
RANK = ROOT + "/Resources/Rank/AIRank.asset"

POOL = [
    "逐光小晶", "棱光团子", "碎光旅人", "紫晶精灵", "冰蓝小块", "澄光使者",
    "彩块达人", "光棱小仙", "消碎宝宝", "晶辉旅人", "棱镜小筑", "流光小晶",
    "琉璃小兽", "极光方块", "晶币富翁", "碎星小鹿", "光芒收藏家", "棱晶啾啾",
    "逐光小柚", "冰晶球球", "彩块大师", "光点旅人", "晶境之主", "消碎小蜂",
]

# ---- 1) 排行榜用户名 ----
txt = open(RANK, encoding="utf-8").read()
counter = {"i": 0}


def repl(m):
    i = counter["i"]
    counter["i"] += 1
    name = POOL[i % len(POOL)]
    if i >= len(POOL):
        name = name + ("%03d" % (i // len(POOL)))
    return 'userName: "' + "".join("\\u%04x" % ord(c) for c in name) + '"'


txt2, n = re.subn(r'userName: "?[^"\n]*"?', repl, txt)
open(RANK, "w", encoding="utf-8", newline="").write(txt2)
print("replaced userNames:", n)

# ---- 2) 展示文案字面量（长词在前，避免子串误替）----
REPL = [
    ("新芽满圃", "逐光消碎"),
    ("花语转盘", "棱光转盘"),
    ("花礼小铺", "棱光小铺"),
    ("花艺榜", "晶辉榜"),
    ("花境", "晶境"),
    ("花露", "晶露"),
    ("花篮", "晶篮"),
    ("花币", "晶币"),
]
TARGETS = [
    "Scripts/Managers/FreeAdsTimer.cs",
    "Scripts/Managers/LivesManager.cs",
    "Scripts/Managers/FeatureGate.cs",
    "Scripts/ViewComponents/HomeView.cs",
    "Scripts/ViewComponents/CellStamp.cs",
    "Scripts/ViewComponents/GameView.cs",
    "Scripts/ViewComponents/MileStoneView.cs",
    "Scripts/ViewComponents/HomeLayer.cs",
    "Scripts/ViewComponents/RankLayer.cs",
    "Scripts/ViewComponents/SettingView.cs",
]
for rel in TARGETS:
    p = ROOT + "/" + rel
    b = open(p, "rb").read()
    nb = b
    cnt = {}
    for old, new in REPL:
        c = nb.count(old.encode("utf-8"))
        if c:
            cnt[old] = c
            nb = nb.replace(old.encode("utf-8"), new.encode("utf-8"))
    if nb != b:
        open(p, "wb").write(nb)
        print("replaced", rel, cnt)
