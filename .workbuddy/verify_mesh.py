# -*- coding: utf-8 -*-
"""校验生成的 Flower_*.asset 是否能被 Unity 正确读取"""
import re, struct, glob, os, sys

os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TPL = 'Assets/Mesh/Cream_jatl5h.asset'


def keys(text):
    return [l.split(':')[0] for l in text.splitlines()
            if l.strip() and not l.startswith('_typelessdata') and not l.startswith('  m_IndexBuffer')]


tpl_lines = keys(open(TPL, encoding='utf-8').read())
problems = []
files = sorted(glob.glob('Assets/Mesh/Flower_*.asset'))
for f in files:
    s = open(f, encoding='utf-8').read()
    if keys(s) != tpl_lines:
        problems.append((f, 'structure differs'))
        continue
    vc = int(re.search(r'm_VertexCount: (\d+)', s).group(1))
    ds = int(re.search(r'm_DataSize: (\d+)', s).group(1))
    hexd = re.search(r'_typelessdata: ([0-9a-f]+)', s).group(1)
    ic = int(re.search(r'indexCount: (\d+)', s).group(1))
    ib = re.search(r'm_IndexBuffer: ([0-9a-f]+)', s).group(1)
    if ds != vc * 48:
        problems.append((f, 'DataSize', ds, vc * 48))
    if len(hexd) != ds * 2:
        problems.append((f, 'vertex hex len', len(hexd), ds * 2))
    if len(ib) != ic * 4:
        problems.append((f, 'index hex len', len(ib), ic * 4))
    idx = [struct.unpack('<H', bytes.fromhex(ib[i:i + 4]))[0] for i in range(0, len(ib), 4)]
    if len(idx) % 3:
        problems.append((f, 'index not multiple of 3'))
    if max(idx) >= vc:
        problems.append((f, 'index out of range', max(idx), vc))
    data = bytes.fromhex(hexd)
    xs, ys, zs = [], [], []
    badn = 0
    for i in range(vc):
        o = i * 48
        x, y, z = struct.unpack('<3f', data[o:o + 12])
        xs.append(x); ys.append(y); zs.append(z)
        nx, ny, nz = struct.unpack('<3f', data[o + 12:o + 24])
        if abs((nx * nx + ny * ny + nz * nz) ** 0.5 - 1) > 0.02:
            badn += 1
    if badn:
        problems.append((f, 'bad normals', badn))
    c = [(min(v) + max(v)) / 2 for v in (xs, ys, zs)]
    e = [(max(v) - min(v)) / 2 for v in (xs, ys, zs)]
    ac = [float(x) for x in re.search(r'm_Center: \{x: ([\-\d.eE]+), y: ([\-\d.eE]+), z: ([\-\d.eE]+)\}', s).groups()]
    ae = [float(x) for x in re.search(r'm_Extent: \{x: ([\-\d.eE]+), y: ([\-\d.eE]+), z: ([\-\d.eE]+)\}', s).groups()]
    for j in range(3):
        if abs(c[j] - ac[j]) > 1e-3:
            problems.append((f, 'AABB center', j, round(c[j], 4), round(ac[j], 4)))
        if abs(e[j] - ae[j]) > 1e-3:
            problems.append((f, 'AABB extent', j, round(e[j], 4), round(ae[j], 4)))
    if ic % 3:
        problems.append((f, 'indexCount not multiple of 3'))

print('mesh files:', len(files))
print('problems:', len(problems))
for p in problems[:10]:
    print('  ', p)
