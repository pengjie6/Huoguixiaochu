# -*- coding: utf-8 -*-
"""云圃轻种新芽：把排行榜旧暖阳系玩家名换成云圃/嫩芽/园艺主题。
只改 AIRank.asset 的 userName 字符串，不改代码逻辑、不动其他字段。
同时把 3 个 cs 里的展示文案「花香满溢」换成「新芽满圃」（仅字面量，不动逻辑，保持 LF）。
"""
import re

ROOT = r"D:/unitystudy/project/huoguixiaochu/Assets"
RANK = ROOT + "/Resources/Rank/AIRank.asset"

POOL = [
    "云圃小芽", "嫩芽团子", "青苗园丁", "晨雾花匠", "陶盆小筑", "新芽朵朵",
    "云端花圃", "露水苗苗", "薄荷小圃", "木架园丁", "青蔬宝宝", "花盆小鹿",
    "芽芽旅人", "蕨叶精灵", "小满园主", "云朵花童", "种植小蜂", "嫩叶啾啾",
    "晨光新苗", "陶土小匠", "青藤蔓蔓", "花架松鼠", "苗圃暖暖", "轻种小柚",
]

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

# 展示文案：花香满溢 -> 新芽满圃（二进制写，保持 LF，不动任何逻辑）
for rel in [
    "Scripts/Managers/FreeAdsTimer.cs",
    "Scripts/Managers/LivesManager.cs",
    "Scripts/ViewComponents/HomeView.cs",
]:
    p = ROOT + "/" + rel
    b = open(p, "rb").read()
    old = "花香满溢".encode("utf-8")
    new = "新芽满圃".encode("utf-8")
    c = b.count(old)
    open(p, "wb").write(b.replace(old, new))
    print("replaced", rel, c)
