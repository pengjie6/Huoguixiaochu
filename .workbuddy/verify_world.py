# -*- coding: utf-8 -*-
"""校验烘焙后的网格在各自 prefab 变换下是否贴地、等高、居中"""
import re, struct, glob, os, math
import numpy as np

os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def quat_to_mat(q):
    x, y, z, w = q
    n = math.sqrt(x * x + y * y + z * z + w * w) or 1.0
    x, y, z, w = x / n, y / n, z / n, w / n
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 0],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 0],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y), 0],
        [0, 0, 0, 1]], dtype=np.float64)


def trs(pos, rot, sc):
    M = quat_to_mat(rot) @ np.diag([sc[0], sc[1], sc[2], 1.0])
    M[0, 3], M[1, 3], M[2, 3] = pos
    return M


def node_matrices(path):
    t = open(path, encoding='utf-8').read()
    blocks = {}
    for m in re.finditer(r'--- !u!(\d+) &(\d+)\n(\w+):\n(.*?)(?=\n--- |\Z)', t, re.S):
        blocks[m.group(2)] = (m.group(1), m.group(3), m.group(4))
    tf, go2tf = {}, {}
    for fid, (tid, cls, body) in blocks.items():
        if cls != 'Transform':
            continue
        g = re.search(r'm_GameObject: \{fileID: (\d+)\}', body)
        if not g:
            continue
        go2tf[g.group(1)] = fid
        rot = re.search(r'm_LocalRotation: \{x: ([\-\d.eE]+), y: ([\-\d.eE]+), z: ([\-\d.eE]+), w: ([\-\d.eE]+)\}', body)
        pos = re.search(r'm_LocalPosition: \{x: ([\-\d.eE]+), y: ([\-\d.eE]+), z: ([\-\d.eE]+)\}', body)
        sc = re.search(r'm_LocalScale: \{x: ([\-\d.eE]+), y: ([\-\d.eE]+), z: ([\-\d.eE]+)\}', body)
        fa = re.search(r'm_Father: \{fileID: (\d+)\}', body)
        tf[fid] = dict(rot=tuple(float(x) for x in rot.groups()) if rot else (0, 0, 0, 1),
                       pos=tuple(float(x) for x in pos.groups()) if pos else (0, 0, 0),
                       sc=tuple(float(x) for x in sc.groups()) if sc else (1, 1, 1),
                       father=fa.group(1) if fa else None)
    out = []
    for fid, (tid, cls, body) in blocks.items():
        if cls != 'MeshRenderer':
            continue
        g = re.search(r'm_GameObject: \{fileID: (\d+)\}', body)
        tfid = go2tf.get(g.group(1)) if g else None
        if not tfid:
            continue
        chain, cur = [], tfid
        while cur and cur in tf:
            chain.append(tf[cur])
            cur = tf[cur]['father']
        M = np.eye(4)
        for nd in reversed(chain):
            M = M @ trs(nd['pos'], nd['rot'], nd['sc'])
        out.append(M)
    return out


rows = []
for pref in sorted(glob.glob('Assets/Resources/Wares/*/*.prefab')):
    wid = os.path.basename(pref)[:-7]
    mesh = 'Assets/Mesh/Flower_%s.asset' % wid
    if not os.path.exists(mesh):
        continue
    s = open(mesh, encoding='utf-8').read()
    vc = int(re.search(r'm_VertexCount: (\d+)', s).group(1))
    data = bytes.fromhex(re.search(r'_typelessdata: ([0-9a-f]+)', s).group(1))
    V = np.array([list(struct.unpack('<3f', data[i * 48:i * 48 + 12])) for i in range(vc)])
    Ms = node_matrices(pref)
    M = Ms[0]
    W = (np.hstack([V, np.ones((len(V), 1))]) @ M.T)[:, :3]
    rows.append((wid, round(W[:, 1].min(), 3), round(W[:, 1].max(), 3),
                 round(W[:, 0].min(), 2), round(W[:, 0].max(), 2),
                 round(W[:, 2].min(), 2), round(W[:, 2].max(), 2)))

bad = [r for r in rows if abs(r[1] - 0.01) > 0.05 or abs((r[2] - r[1]) - 1.85) > 0.05]
print('商品数:', len(rows))
print('世界高度范围:', min(r[2] - r[1] for r in rows), '~', max(r[2] - r[1] for r in rows))
print('底部 y 范围:', min(r[1] for r in rows), '~', max(r[1] for r in rows))
print('异常(未贴地或高度不符):', len(bad))
for b in bad[:8]:
    print('  ', b)
print('样例:', rows[:4])
