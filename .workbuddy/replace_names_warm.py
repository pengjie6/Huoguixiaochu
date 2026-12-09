# -*- coding: utf-8 -*-
"""把排行榜里的旧捏捏系玩家名替换为暖阳花田 / 蜜罐小屋主题名。
只改 AIRank.asset 的 userName 字符串；不改代码逻辑、不动其他字段。
"""
import re

RANK = r"D:/unitystudy/project/huoguixiaochu/Assets/Resources/Rank/AIRank.asset"

POOL = [
    "暖阳团子", "蜜罐小熊", "晨光兔兔", "花田小蜂", "奶油小屋", "拾花姑娘",
    "向阳花宝", "金穗麦麦", "归家小鹿", "蜂蜜布丁", "暖阳小柚", "奶油云朵",
    "蜜罐糖糖", "朝阳团团", "花田小葵", "暖阳啵啵", "拾朵小狸", "晨露萌萌",
    "蜂蜜松松", "归家暖暖", "金光小栗", "奶油莓莓", "向阳啾啾", "暖阳旅人",
]

txt = open(RANK, encoding="utf-8").read()

counter = {"i": 0}


def repl(m):
    i = counter["i"]
    counter["i"] += 1
    name = POOL[i % len(POOL)]
    if i >= len(POOL):
        name = name + ("%03d" % (i // len(POOL)))
    return 'userName: "%s"' % "".join("\\u%04x" % ord(c) for c in name)


txt2, n = re.subn(r'userName: "?[^"\n]*"?', repl, txt)
open(RANK, "w", encoding="utf-8", newline="").write(txt2)
print("replaced userNames:", n)
