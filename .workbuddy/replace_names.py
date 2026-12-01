# -*- coding: utf-8 -*-
import re, random

RANK = r"D:/unitystudy/project/huoguixiaochu/Assets/Resources/Rank/AIRank.asset"

POOL = ["捏捏团子", "软软小狐", "奶泡兔兔", "麻薯星球", "果冻鸭鸭", "云朵绵绵", "芋泥啵啵",
        "棉花糖糖", "汤圆滚滚", "布丁摇摇", "雪糕甜甜", "糯米糍糍", "奶油泡芙", "捏捏大侠",
        "软萌捏捏", "果冻星星", "奶芙小熊", "豆沙团团", "椰果啵啵", "捏捏奇遇家"]

txt = open(RANK, encoding="utf-8").read()

counter = {"i": 0}
def repl(m):
    i = counter["i"]; counter["i"] += 1
    name = POOL[i % len(POOL)]
    if i >= len(POOL):
        name = name + ("%03d" % (i // len(POOL)))
    return 'userName: "%s"' % "".join("\\u%04x" % ord(c) for c in name)

txt2, n = re.subn(r'userName: "?[^"\n]*"?', repl, txt)
open(RANK, "w", encoding="utf-8", newline="") .write(txt2)
print("replaced userNames:", n)
