# -*- coding: utf-8 -*-
"""校验：商品是否都换成了对应颜色的花"""
import re, glob, os, struct, collections, sys

os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KN = ['rose', 'peach', 'lemon', 'sky', 'lilac', 'mint']

texg = {}
for f in glob.glob('Assets/Textures/Flower/*.png.meta'):
    g = re.search(r'guid: ([a-f0-9]{32})', open(f, encoding='utf-8').read()).group(1)
    texg[g] = os.path.basename(f).replace('.png.meta', '')

s = open('Assets/Resources/ProductSet/ProductSet.asset', encoding='utf-8').read()
groups = []
for m in re.finditer(r'productList: ([0-9a-f]+)', s):
    h = m.group(1)
    groups.append([struct.unpack('<i', bytes.fromhex(h[i:i + 8]))[0] for i in range(0, len(h), 8)])
ids = sorted({i for g in groups for i in g})
adj = {i: set() for i in ids}
for g in groups:
    for a in g:
        for b in g:
            if a != b:
                adj[a].add(b)
col = {}
for v in sorted(ids, key=lambda x: -len(adj[x])):
    u = {col[n] for n in adj[v] if n in col}
    c = 0
    while c in u:
        c += 1
    col[v] = c

RE_TEX = re.compile(r'_MainTex:\s*m_Texture: \{fileID: \d+, guid: ([a-f0-9]{32})')

seen = collections.Counter()
problems = []
for wid in ids:
    expect = 'flower_%d_%s' % (col[wid], KN[col[wid]])
    got = set()
    for mat in glob.glob('Assets/Resources/Wares/%d/*.mat' % wid):
        t = open(mat, encoding='utf-8').read()
        m = RE_TEX.search(t)
        if not m:
            problems.append((wid, 'no tex ref', os.path.basename(mat)))
            continue
        got.add(texg.get(m.group(1), 'unknown:' + m.group(1)[:6]))
    if got != {expect}:
        problems.append((wid, sorted(got), expect))
    else:
        seen[expect] += 1

print('颜色落位:', dict(seen))
print('问题:', len(problems))
for p in problems[:8]:
    print('  ', p)

ok = True
for gi, g in enumerate(groups):
    cs = [col[i] for i in g]
    if len(set(cs)) != len(cs):
        print('同组撞色', gi, cs)
        ok = False
print('同组无撞色:', ok)

# 网格与贴图文件完整性
print('Flower mesh 数:', len(glob.glob('Assets/Mesh/Flower_*.asset')),
      '| meta:', len(glob.glob('Assets/Mesh/Flower_*.asset.meta')))
print('贴图数:', len(glob.glob('Assets/Textures/Flower/*.png')),
      '| meta:', len(glob.glob('Assets/Textures/Flower/*.png.meta')))
