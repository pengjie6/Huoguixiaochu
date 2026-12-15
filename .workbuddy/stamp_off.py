# -*- coding: utf-8 -*-
"""集邮功能关闭：隐藏 ScrollView 卡片列表，加「敬请期待」居中大字"""
import re

PATH = r"D:/unitystudy/project/huoguixiaochu/Assets/Scenes/Level.unity"
src = open(PATH, encoding="utf-8").read()

def doc_span(text, anchor):
    i = text.index(anchor)
    j = text.index("\n--- !u!", i + 1)
    return i, j

# 1) 关掉 ScrollView（GO 354315582）—— 集邮卡片列表整体隐藏
i, j = doc_span(src, "--- !u!1 &354315582\n")
seg = src[i:j]
assert "m_IsActive: 1" in seg
seg = seg.replace("m_IsActive: 1", "m_IsActive: 0", 1)
src = src[:i] + seg + src[j:]

# 2) Root (tf 183050071) 的 m_Children 里登记新文字
i, j = doc_span(src, "--- !u!224 &183050071\n")
seg = src[i:j]
assert "  - {fileID: 354315583}\n" in seg
seg = seg.replace("  - {fileID: 354315583}\n",
                  "  - {fileID: 354315583}\n  - {fileID: 723699902}\n", 1)
src = src[:i] + seg + src[j:]

NEW = """
--- !u!1 &723699901
GameObject:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {fileID: 0}
  m_PrefabInstance: {fileID: 0}
  m_PrefabAsset: {fileID: 0}
  serializedVersion: 6
  m_Component:
  - component: {fileID: 723699902}
  - component: {fileID: 723699903}
  - component: {fileID: 723699904}
  - component: {fileID: 723699905}
  m_Layer: 5
  m_Name: ComingSoonText
  m_TagString: Untagged
  m_Icon: {fileID: 0}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: 0
  m_IsActive: 1
--- !u!224 &723699902
RectTransform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {fileID: 0}
  m_PrefabInstance: {fileID: 0}
  m_PrefabAsset: {fileID: 0}
  m_GameObject: {fileID: 723699901}
  m_LocalRotation: {x: 0, y: 0, z: 0, w: 1}
  m_LocalPosition: {x: 0, y: 0, z: 0}
  m_LocalScale: {x: 1, y: 1, z: 1}
  m_ConstrainProportionsScale: 0
  m_Children: []
  m_Father: {fileID: 183050071}
  m_LocalEulerAnglesHint: {x: 0, y: 0, z: 0}
  m_AnchorMin: {x: 0.5, y: 0}
  m_AnchorMax: {x: 0.5, y: 1}
  m_AnchoredPosition: {x: 0, y: -27.5}
  m_SizeDelta: {x: 720, y: -120}
  m_Pivot: {x: 0.5, y: 0.5}
--- !u!114 &723699903
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {fileID: 0}
  m_PrefabInstance: {fileID: 0}
  m_PrefabAsset: {fileID: 0}
  m_GameObject: {fileID: 723699901}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {fileID: 11500000, guid: 5f7201a12d95ffc409449d95f23cf332, type: 3}
  m_Name: 
  m_EditorClassIdentifier: 
  m_Material: {fileID: 0}
  m_Color: {r: 0.49411765, g: 0.28235295, b: 0.13333334, a: 1}
  m_RaycastTarget: 0
  m_RaycastPadding: {x: 0, y: 0, z: 0, w: 0}
  m_Maskable: 1
  m_OnCullStateChanged:
    m_PersistentCalls:
      m_Calls: []
  m_FontData:
    m_Font: {fileID: 12800000, guid: f98a24931175edf40a45b207f7d7cba1, type: 3}
    m_FontSize: 72
    m_FontStyle: 1
    m_BestFit: 0
    m_MinSize: 2
    m_MaxSize: 80
    m_Alignment: 4
    m_AlignByGeometry: 0
    m_RichText: 1
    m_HorizontalOverflow: 0
    m_VerticalOverflow: 0
    m_LineSpacing: 1
  m_Text: "\\u656C\\u8BF7\\u671F\\u5F85"
--- !u!222 &723699904
CanvasRenderer:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {fileID: 0}
  m_PrefabInstance: {fileID: 0}
  m_PrefabAsset: {fileID: 0}
  m_GameObject: {fileID: 723699901}
  m_CullTransparentMesh: 1
--- !u!114 &723699905
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {fileID: 0}
  m_PrefabInstance: {fileID: 0}
  m_PrefabAsset: {fileID: 0}
  m_GameObject: {fileID: 723699901}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {fileID: 11500000, guid: e19747de3f5aca642ab2be37e372fb86, type: 3}
  m_Name: 
  m_EditorClassIdentifier: 
  m_EffectColor: {r: 0.87058824, g: 0.4862745, b: 0.17254902, a: 1}
  m_EffectDistance: {x: 2.5, y: -2.5}
  m_UseGraphicAlpha: 1
"""
src = src.rstrip("\n") + "\n" + NEW.lstrip("\n")

open(PATH, "w", encoding="utf-8", newline="\n").write(src)
print("OK: ScrollView off, ComingSoonText added")
