# -*- coding: utf-8 -*-
"""顶部栏数字修复：白色文字改深棕 + 加金琥珀 Outline（HomeView TopLayer）"""
import re

PATH = r"D:/unitystudy/project/huoguixiaochu/Assets/Scenes/Level.unity"
src = open(PATH, encoding="utf-8").read()

# 目标: (GO fileID, Text组件 fileID, 新 Outline fileID)
TARGETS = [
    (1135724833, 1135724835, 1135724899),   # MoneyBox / GoldNumber  (金币)
    (1382594545, 1382594547, 1382594599),   # StarBox / GoldNumber   (花朵/星星)
    (295500193,  295500195,  295500199),    # EnergyBox / Text       (体力数字)
    (1103515295, 1103515297, 1103515299),   # EnergyBox / EnergyNumber
]

DEEP = "r: 0.49411765, g: 0.28235295, b: 0.13333334, a: 1"    # #7E4822 深棕
AMBER = "r: 0.87058824, g: 0.4862745, b: 0.17254902, a: 1"    # #DE7C2C 金琥珀

def doc_span(text, anchor):
    i = text.index(anchor)
    j = text.index("\n--- !u!", i + 1)
    return i, j

# 0) fileID 冲突检查
for _, _, oid in TARGETS:
    assert ("&%d\n" % oid) not in src, "fileID collision: %d" % oid

# 1) 文字颜色 白 -> 深棕
for go, tc, oid in TARGETS:
    anchor = "--- !u!114 &%d\n" % tc
    i, j = doc_span(src, anchor)
    seg = src[i:j]
    assert "m_Color: {r: 1, g: 1, b: 1, a: 1}" in seg, "white color not found in %d" % tc
    seg = seg.replace("m_Color: {r: 1, g: 1, b: 1, a: 1}", "m_Color: {%s}" % DEEP, 1)
    src = src[:i] + seg + src[j:]

# 2) 在 GO 组件列表里登记 Outline
COMP_PAT = re.compile(r"(  m_Component:\n(?:  - component: \{fileID: -?\d+\}\n)+)")
for go, tc, oid in TARGETS:
    anchor = "--- !u!1 &%d\n" % go
    i, j = doc_span(src, anchor)
    seg = src[i:j]
    m = COMP_PAT.search(seg)
    assert m, "component list not found in GO %d" % go
    seg = seg[:m.end(1)] + "  - component: {fileID: %d}\n" % oid + seg[m.end(1):]
    src = src[:i] + seg + src[j:]

# 3) 追加 Outline 组件文档（guid e19747de3f5aca642ab2be37e372fb86 = UnityEngine.UI.Outline）
blocks = []
for go, tc, oid in TARGETS:
    blocks.append(
        "--- !u!114 &%d\n" % oid +
        "MonoBehaviour:\n"
        "  m_ObjectHideFlags: 0\n"
        "  m_CorrespondingSourceObject: {fileID: 0}\n"
        "  m_PrefabInstance: {fileID: 0}\n"
        "  m_PrefabAsset: {fileID: 0}\n"
        "  m_GameObject: {fileID: %d}\n" % go +
        "  m_Enabled: 1\n"
        "  m_EditorHideFlags: 0\n"
        "  m_Script: {fileID: 11500000, guid: e19747de3f5aca642ab2be37e372fb86, type: 3}\n"
        "  m_Name: \n"
        "  m_EditorClassIdentifier: \n"
        "  m_EffectColor: {%s}\n" % AMBER +
        "  m_EffectDistance: {x: 1.5, y: -1.5}\n"
        "  m_UseGraphicAlpha: 1\n"
    )
src = src.rstrip("\n") + "\n" + "".join(blocks)

open(PATH, "w", encoding="utf-8", newline="\n").write(src)
print("OK: 4 texts -> deep brown + amber outline")
