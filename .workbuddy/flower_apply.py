# -*- coding: utf-8 -*-
"""
货架商品 → 不同颜色的花（3D）
思路：把每个商品 prefab 的节点变换「烘焙」进花网格，prefab 只改 m_Mesh 引用，
      Transform / BoxCollider / 层级结构一个字节都不动。
     .mat 只改贴图引用（6 张共享花贴图），保证同关卡 6 个商品颜色互不相同。
"""
import os, re, sys, math, struct, random, glob
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

import importlib.util
spec = importlib.util.spec_from_file_location('f3d', '.workbuddy/flower3d.py')
f3d = importlib.util.module_from_spec(spec)
spec.loader.exec_module(f3d)

TEMPLATE_MESH = 'Assets/Mesh/Cream_jatl5h.asset'
TEMPLATE_TEX_META = 'Assets/Resources/Wares/10045/p2_shop_model_cream1_color1.png.meta'
OUT_MESH_GLOB = 'Assets/Mesh/Flower_{id}.asset'
OUT_TEX_DIR = 'Assets/Textures/Flower'
TARGET_H = 1.85          # 花的世界高度（原商品 1.32~2.98，中位 2.32）


# ---------------------------------------------------------------- 工具
def quat_to_mat(q):
    x, y, z, w = q
    n = math.sqrt(x * x + y * y + z * z + w * w) or 1.0
    x, y, z, w = x / n, y / n, z / n, w / n
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 0],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 0],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y), 0],
        [0, 0, 0, 1]], dtype=np.float64)


def trs(pos, rot, scale):
    M = quat_to_mat(rot)
    S = np.diag([scale[0], scale[1], scale[2], 1.0])
    M = M @ S
    M[0, 3], M[1, 3], M[2, 3] = pos
    return M


def parse_prefab(path):
    t = open(path, encoding='utf-8').read()
    blocks = {}
    for m in re.finditer(r'--- !u!(\d+) &(\d+)\n(\w+):\n(.*?)(?=\n--- |\Z)', t, re.S):
        blocks[m.group(2)] = (m.group(1), m.group(3), m.group(4))
    tf = {}
    go2tf = {}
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
    renders = []
    for fid, (tid, cls, body) in blocks.items():
        if cls != 'MeshRenderer':
            continue
        g = re.search(r'm_GameObject: \{fileID: (\d+)\}', body)
        if not g:
            continue
        tfid = go2tf.get(g.group(1))
        if not tfid:
            continue
        # 累计矩阵：根 → 该节点
        chain = []
        cur = tfid
        while cur and cur in tf:
            chain.append(tf[cur])
            cur = tf[cur]['father']
        M = np.eye(4)
        for node in reversed(chain):
            M = M @ trs(node['pos'], node['rot'], node['sc'])
        renders.append(dict(tfid=tfid, M=M))
    return t, blocks, go2tf, tf, renders


def mesh_guids(text):
    return re.findall(r'm_Mesh: \{fileID: (\d+), guid: ([a-f0-9]+), type: (\d+)\}', text)


def stable_guid(key, used):
    """由固定字符串派生 guid：重跑结果不变，且不与已有资源冲突"""
    import hashlib
    salt = 0
    while True:
        h = hashlib.md5(('%s|%d' % (key, salt)).encode('utf-8')).hexdigest()
        if h not in used:
            used.add(h)
            return h
        salt += 1


def rand_guids(n, used):
    return [stable_guid('tmp_%d' % i, used) for i in range(n)]


def collect_guids():
    used = set()
    for f in glob.glob('Assets/**/*.meta', recursive=True):
        try:
            head = open(f, encoding='utf-8', errors='ignore').read(200)
        except Exception:
            continue
        m = re.search(r'guid: ([a-f0-9]{32})', head)
        if m:
            used.add(m.group(1))
    return used


# ---------------------------------------------------------------- 贴图
def write_textures(used):
    os.makedirs(OUT_TEX_DIR, exist_ok=True)
    guids = [stable_guid('FlowerTex_%d_%s' % (i, k['name']), used) for i, k in enumerate(f3d.KINDS)]
    meta_tpl = open(TEMPLATE_TEX_META, encoding='utf-8').read()
    out = []
    for i, k in enumerate(f3d.KINDS):
        name = 'flower_%d_%s' % (i, k['name'])
        png = os.path.join(OUT_TEX_DIR, name + '.png')
        f3d.make_texture(i, 256).save(png)
        meta = re.sub(r'guid: [a-f0-9]{32}', 'guid: ' + guids[i], meta_tpl, count=1)
        # 小物件需要 mipmap，避免远处闪烁
        meta = re.sub(r'(?m)^    enableMipMap: \d+$', '    enableMipMap: 1', meta)
        meta = re.sub(r'(?m)^    mipMapMode: \d+$', '    mipMapMode: 0', meta)
        open(png + '.meta', 'w', encoding='utf-8').write(meta)
        out.append((name, guids[i]))
        print('贴图', png)
    # 目录 meta
    dm = os.path.join(OUT_TEX_DIR + '.meta')
    if not os.path.exists(dm):
        open(dm, 'w', encoding='utf-8').write(
            'fileFormatVersion: 2\nguid: %s\nfolderAsset: yes\nDefaultImporter:\n  externalObjects: {}\n  userData:\n  assetBundleName:\n  assetBundleVariant:\n'
            % rand_guids(1, used)[0])
    return out


# ---------------------------------------------------------------- 主流程
def color_map():
    """按 ProductSet 做图着色，返回 id -> 颜色索引"""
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
        used = {col[n] for n in adj[v] if n in col}
        c = 0
        while c in used:
            c += 1
        col[v] = c
    assert max(col.values()) < len(f3d.KINDS)
    assert all(len({col[i] for i in g}) == len(g) for g in groups), '存在撞色'
    return col, groups


def main():
    apply = '--apply' in sys.argv
    col, groups = color_map()
    print('颜色分配完成，使用 %d 种颜色' % (max(col.values()) + 1))

    used = collect_guids()
    mesh_guids_new = [stable_guid('FlowerMesh_%d' % wid, used) for wid in sorted(col)]

    tpl = open(TEMPLATE_MESH, encoding='utf-8').read()
    texs = None
    if apply:
        texs = write_textures(used)

    # 预生成 6 套「父空间」花几何（Y-up，底 y=0，居中，目标高度 TARGET_H）
    base = []
    for i in range(len(f3d.KINDS)):
        v, nrm, tan, uv, tri = f3d.build_flower(i)
        # build_flower 返回的是「已预旋转」坐标 (x,-Z,Y)，转回父空间标准 Y-up
        X = v[:, 0].copy(); Y = v[:, 2].copy(); Z = -v[:, 1].copy()
        V = np.stack([X, Y, Z], axis=1)
        N = np.stack([nrm[:, 0], nrm[:, 2], -nrm[:, 1]], axis=1)
        T = np.stack([tan[:, 0], tan[:, 2], -tan[:, 1]], axis=1)
        # 归一化到：底 y=0，水平居中，高 = TARGET_H
        lo = V.min(axis=0); hi = V.max(axis=0)
        cx = (lo[0] + hi[0]) / 2; cz = (lo[2] + hi[2]) / 2
        V[:, 0] -= cx; V[:, 2] -= cz
        s = TARGET_H / (hi[1] - lo[1])
        V *= s
        V[:, 1] -= V[:, 1].min()
        V[:, 1] += 0.01
        T = np.hstack([T, np.full((len(T), 1), tan[:, 3].mean() if tan.shape[1] > 3 else 1.0)])
        base.append((V, N, T, uv, tri))

    os.makedirs('.workbuddy/preview_flower/wares', exist_ok=True)
    plan = []
    for idx, wid in enumerate(sorted(col)):
        c = col[wid]
        pref = 'Assets/Resources/Wares/%d/%d.prefab' % (wid, wid)
        if not os.path.exists(pref):
            print('跳过（无 prefab）', wid)
            continue
        text, blocks, go2tf, tf, renders = parse_prefab(pref)
        M = renders[0]['M'] if renders else np.eye(4)
        V, N, T, uv, tri = base[c]
        # 世界 → 该节点局部
        Minv = np.linalg.inv(M)
        Vw = np.hstack([V, np.ones((len(V), 1))]) @ Minv.T
        Vw = Vw[:, :3]
        # 法线用逆转置
        NM = np.linalg.inv(M[:3, :3]).T
        Nw = (N @ NM.T)
        ln = np.linalg.norm(Nw, axis=1)
        ln[ln < 1e-9] = 1
        Nw = Nw / ln[:, None]
        # 切线近似（重新正交化）
        Tw = (T[:, :3] @ NM.T)
        Tw = Tw - Nw * np.sum(Tw * Nw, axis=1)[:, None]
        lt = np.linalg.norm(Tw, axis=1)
        lt[lt < 1e-9] = 1
        Tw = Tw / lt[:, None]
        Tw = np.hstack([Tw, np.ones((len(Tw), 1))])
        plan.append(dict(wid=wid, color=c, pref=pref, text=text, renders=renders,
                         V=Vw, N=Nw, T=Tw, uv=uv, tri=tri, M=M))

    print('待处理商品 %d 个' % len(plan))
    if not apply:
        # 只输出预览：把烘焙后的网格按原变换还原，验证是否正立
        for p in plan[:8]:
            Vr = np.hstack([p['V'], np.ones((len(p['V']), 1))]) @ p['M'].T
            Vp = Vr[:, :3]
            Vgen = np.stack([Vp[:, 0], -Vp[:, 2], Vp[:, 1]], axis=1)
            # 法线同样转成生成坐标
            Np = p['N'] @ p['M'][:3, :3].T
            Ngen = np.stack([Np[:, 0], -Np[:, 2], Np[:, 1]], axis=1)
            img = f3d.render_preview(f3d.make_texture(p['color']), Vgen, Ngen, p['uv'], p['tri'])
            img.save('.workbuddy/preview_flower/wares/w%d.png' % p['wid'])
        print('预览已输出（未写入工程）')
        return

    # ---------- 写入 ----------
    for k, p in enumerate(plan):
        g = mesh_guids_new[k]
        name = 'Flower_%d' % p['wid']
        yaml = f3d.mesh_yaml(name, p['V'], p['N'], p['T'], p['uv'], p['tri'], tpl)
        path = OUT_MESH_GLOB.format(id=p['wid'])
        open(path, 'w', encoding='utf-8', newline='\n').write(yaml)
        open(path + '.meta', 'w', encoding='utf-8', newline='\n').write(
            f3d.MESH_META.format(guid=g))
        # prefab：所有 m_Mesh 指向新网格
        newtext = re.sub(r'(m_Mesh: \{fileID: )\d+(, guid: )[a-f0-9]+(, type: )\d+',
                         r'\g<1>4300000\g<2>' + g + r'\g<3>2', p['text'])
        assert newtext != p['text'], p['wid']
        open(p['pref'], 'w', encoding='utf-8', newline='\n').write(newtext)
        # 材质：贴图换成对应颜色
        texguid = texs[p['color']][1]
        for mat in glob.glob('Assets/Resources/Wares/%d/*.mat' % p['wid']):
            ms = open(mat, encoding='utf-8').read()
            ms = re.sub(r'(- _(?:MainTex|BaseMap):\n\s*m_Texture: \{fileID: )\d+(, guid: )[a-f0-9]+(, type: )\d+\}',
                        r'\g<1>2800000\g<2>' + texguid + r'\g<3>3}', ms)
            # 清掉包装盒的法线/金属贴图，避免花表面出现奇怪凹凸
            ms = re.sub(r'(- _(?:BumpMap|MetallicGlossMap|OcclusionMap|EmissionMap):\n\s*m_Texture: )\{fileID: \d+, guid: [a-f0-9]+, type: \d+\}',
                        r'\g<1>{fileID: 0}', ms)
            open(mat, 'w', encoding='utf-8', newline='\n').write(ms)
    print('完成：%d 个商品已替换为花模型' % len(plan))
    print('网格文件：\n  ' + '\n  '.join(OUT_MESH_GLOB.format(id=p['wid']) for p in plan[:5]) + ' ...')
    print('贴图：' + OUT_TEX_DIR)


if __name__ == '__main__':
    main()
