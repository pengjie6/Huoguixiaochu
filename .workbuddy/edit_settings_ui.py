# -*- coding: utf-8 -*-
"""设置面板瘦身：删除红框 UI（评分/联系我们/恢复购买/退出/看广告领金币/版本/使用条款/隐私政策），
并把三个开关按钮行(Top)挪到面板垂直居中。纯 YAML 字节手术，不动 .meta/.cs/.mat。

用法: python edit_settings_ui.py [--apply]   (默认 dry-run 只打印)
"""
import re, sys

SCENE = 'Assets/Scenes/Level.unity'
APPLY = '--apply' in sys.argv

# 待删子树根 GO：Content 五个 + Bottom 三个 + Content 容器本身 + Rating 外层空壳容器
DELETE_ROOT_GOS = [
    '1466022955979561',  # Rating(内层容器)
    '1900058833544343',  # BtnContactUs
    '1945081878790370',  # Restore
    '1912318774771955',  # Quit
    '497843105849222459',# WatchAdsCoinBtn
    '1169375659598565',  # TextVersion
    '1362512043794193',  # Privacy Policy
    '1520298697169080',  # Terms Of Use
    '1369171260459328',  # Content 容器
]
# Rating 外层 GO 由内层容器的孩子带出
EXTRA_GOS = ['1169825111501956']

# 需要从 m_Children 里清理的 (父transform, 待删子transform)
PARENT_CLEAN = {
    '224712689797320611': ['224340684319022600'],  # Background <- Content
    '224527566974556004': ['224253374073168418', '224259534168548897', '224005037428834944'],  # Bottom <- TextVersion/Privacy/Terms
}
# Top 行挪到面板垂直居中: Background 高784, 顶对齐锚点, 目标中心=392 下
TOP_TR = '224133123924506947'
TOP_AP_OLD = '{x: 0, y: -197}'
TOP_AP_NEW = '{x: 0, y: -389}'

t = open(SCENE, encoding='utf-8').read()
pat = re.compile(r'--- !u!(\d+) &(\d+)')
matches = list(pat.finditer(t))
objs = {}
for i, m in enumerate(matches):
    cls, fid = m.group(1), m.group(2)
    start = m.end(); end = matches[i+1].start() if i+1 < len(matches) else len(t)
    objs[fid] = (cls, t[start:end])

def g1(rx, s):
    m = rx.search(s)
    return m.group(1) if m else None

go_name, comp_of, tr_of_go, go_of_tr, children_of_tr = {}, {}, {}, {}, {}
for fid,(cls,body) in objs.items():
    if cls == '1':
        go_name[fid] = g1(re.compile(r'm_Name: (.*)'), body) or '?'
        comp_of[fid] = re.findall(r'- component: \{fileID: (\d+)\}', body)
    elif cls in ('4','224'):
        g = g1(re.compile(r'm_GameObject: \{fileID: (\d+)\}'), body)
        f = g1(re.compile(r'm_Father: \{fileID: (\d+)\}'), body)
        ch = re.search(r'm_Children:((?:\s+- \{fileID: \d+\})*)', body)
        if g: tr_of_go[g] = fid; go_of_tr[fid] = g
        if g: children_of_tr[fid] = re.findall(r'- \{fileID: (\d+)\}', ch.group(1)) if ch else []

# 递归收集待删集合(GO+组件+transform)
def collect(gid, acc):
    acc.add(gid)
    acc.update(comp_of.get(gid, []))
    tr = tr_of_go.get(gid)
    if tr:
        acc.add(tr)
        for c in children_of_tr.get(tr, []):
            cg = go_of_tr.get(c)
            if cg: collect(cg, acc)

del_ids = set()
for gid in DELETE_ROOT_GOS + EXTRA_GOS:
    collect(gid, del_ids)
print('待删文档数:', len(del_ids))

# 1) 删除整段文档（含 --- !u! 头）
t2 = t
removed = 0
for fid in del_ids:
    m = re.search(r'--- !u!\d+ &' + fid + r'\n', t2)
    if not m:
        print('  !! 未找到文档', fid); continue
    # 文档边界: 从该头到下一个 '--- !u!' 或 EOF
    nxt = re.search(r'\n--- !u!\d+ &', t2[m.end():])
    if nxt:
        end = m.end() + nxt.start() + 1  # 保留换行
    else:
        end = len(t2)
    t2 = t2[:m.start()] + t2[end:]
    removed += 1
print('已删文档:', removed)

# 2) 清理父节点 m_Children 行
for ptr, kids in PARENT_CLEAN.items():
    for kid in kids:
        line = '- {fileID: %s}\n' % kid
        # 只在该父 transform 文档范围内删 —— 直接全局删该行一次（fileID 唯一）
        if line in t2:
            t2 = t2.replace(line, '', 1)
            print('cleaned child', kid, 'from parent', ptr)
        else:
            print('  !! child line not found', kid)

# 3) Top 行挪位
if TOP_AP_OLD in t2:
    t2 = t2.replace(TOP_AP_OLD, TOP_AP_NEW, 1)
    print('Top anchoredPosition:', TOP_AP_OLD, '->', TOP_AP_NEW)
else:
    print('  !! Top AP not found')

# 4) 校验: 全文不再引用任何被删 id
leftover = []
for fid in del_ids:
    if re.search(r'(?:&|fileID: )' + fid + r'(?![0-9])', t2):
        leftover.append(fid)
print('残留引用:', len(leftover), leftover[:10])

if APPLY:
    open(SCENE, 'w', encoding='utf-8', newline='').write(t2)
    print('APPLIED ->', SCENE)
else:
    print('DRY-RUN only (加 --apply 生效)')
