# -*- coding: utf-8 -*-
"""
把货架商品替换成「不同颜色的花」的 3D 模型（程序化生成，0 积分）
- 生成 6 个低多边形花模型（花瓣数不同）+ 6 张花贴图
- 每个商品按 ProductSet 分组着色，保证同一关卡内 6 个商品颜色各不相同
- 只改 prefab 的 m_Mesh guid、只改商品自己 .mat 的贴图，结构零改动
用法:
  python .workbuddy/flower3d.py --preview      # 只看预览图
  python .workbuddy/flower3d.py                # 生成资源（不应用）
  python .workbuddy/flower3d.py --apply        # 生成 + 应用到 prefab
"""
import os, re, sys, math, struct, random, io
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

TEMPLATE_MESH = 'Assets/Mesh/Cream_jatl5h.asset'
TEMPLATE_TEX_META = 'Assets/Resources/Wares/10045/p2_shop_model_cream1_color1.png.meta'
OUT_MESH_DIR = 'Assets/Mesh'
OUT_TEX_DIR = 'Assets/Textures/Flower'
PREVIEW_DIR = '.workbuddy/preview_flower'

# 6 种花：颜色 + 花瓣数（颜色必须与奶油货架、淡粉墙面拉开）
KINDS = [
    dict(name='rose',    rgb=(240, 92, 118), petals=5, deep=(186, 44, 74)),
    dict(name='peach',   rgb=(252, 152, 74), petals=6, deep=(206, 96, 34)),
    dict(name='lemon',   rgb=(252, 214, 74), petals=5, deep=(206, 152, 30)),
    dict(name='sky',     rgb=(84, 186, 240), petals=7, deep=(36, 128, 190)),
    dict(name='lilac',   rgb=(172, 128, 232), petals=6, deep=(112, 70, 178)),
    dict(name='mint',    rgb=(72, 208, 176), petals=7, deep=(30, 148, 118)),
]
LEAF_RGB = (110, 168, 67)
LEAF_DEEP = (66, 118, 38)


# ---------------------------------------------------------------- 贴图
def make_texture(idx, size=256):
    """花瓣渐变(上半，沿 X 从根部深到外缘亮) + 花心(左下) + 茎叶(右下)"""
    k = KINDS[idx]
    r, g, b = k['rgb']
    dr, dg, db = k['deep']
    img = Image.new('RGB', (size, size), (r, g, b))
    px = img.load()
    petal_h = int(size * 0.46)          # 图像上部 = UV v 0.54~1.0
    for y in range(petal_h):
        # 竖向花瓣筋（沿横向 v）
        vein = 1.0 - 0.055 * max(0.0, math.cos(y / max(1, petal_h) * math.pi * 5.0))
        for x in range(size):
            t = x / max(1, size - 1)     # 0 = 根部(深) → 1 = 外缘(亮)
            mix = 0.26 + 0.90 * (t ** 0.72)
            mix = min(1.0, mix)
            rr = dr + (r - dr) * mix
            gg = dg + (g - dg) * mix
            bb = db + (b - db) * mix
            # 外缘极亮，形成花瓣高光
            if t > 0.72:
                hi = (t - 0.72) / 0.28 * 0.22
                rr += (255 - rr) * hi; gg += (255 - gg) * hi; bb += (255 - bb) * hi
            px[x, y] = (int(rr * vein), int(gg * vein), int(bb * vein))
    d = ImageDraw.Draw(img)
    # 花心：左下
    cx0, cy0 = 4, int(size * 0.55)
    cw = int(size * 0.32)
    for y in range(cy0, size):
        for x in range(cx0, cx0 + cw):
            t = (y - cy0) / max(1, size - cy0)
            px[x, y] = (int(dr * (0.75 + 0.25 * t)), int(dg * (0.75 + 0.25 * t)), int(db * (0.75 + 0.25 * t)))
    rr = int(cw * 0.13)
    for i in range(9):
        ang = i / 9 * math.tau + 0.4
        ccx = cx0 + cw // 2 + int(math.cos(ang) * cw * 0.26)
        ccy = cy0 + (size - cy0) // 2 + int(math.sin(ang) * cw * 0.26)
        d.ellipse([ccx - rr, ccy - rr, ccx + rr, ccy + rr], fill=(255, 226, 120))
    # 茎叶：右下
    lx0 = int(size * 0.40)
    for y in range(cy0, size):
        for x in range(lx0, size):
            t = (y - cy0) / max(1, size - cy0)
            mix = 0.30 + 0.62 * (1 - t)
            px[x, y] = (int(LEAF_DEEP[0] + (LEAF_RGB[0] - LEAF_DEEP[0]) * mix),
                        int(LEAF_DEEP[1] + (LEAF_RGB[1] - LEAF_DEEP[1]) * mix),
                        int(LEAF_DEEP[2] + (LEAF_RGB[2] - LEAF_DEEP[2]) * mix))
    img = img.filter(ImageFilter.GaussianBlur(0.8))
    return img


# UV 分区常量
UV_PETAL = lambda u, v: (0.04 + 0.90 * u, 0.58 + 0.40 * v)   # u 径向 0..1, v 横向 0..1
UV_CENTER = (0.14, 0.10)
UV_STEM = (0.62, 0.12)
UV_LEAF = (0.86, 0.16)


# ---------------------------------------------------------------- 几何
class Builder:
    def __init__(self):
        self.v, self.n, self.t, self.uv, self.tri = [], [], [], [], []

    def add_quad_grid(self, pts, uvs, flip=False):
        """pts: (rows, cols, 3) 顶点；uvs: (rows, cols, 2)"""
        rows, cols, _ = pts.shape
        base = len(self.v)
        for i in range(rows):
            for j in range(cols):
                self.v.append(pts[i, j])
                self.uv.append(uvs[i, j])
                self.n.append(np.zeros(3))
        for i in range(rows - 1):
            for j in range(cols - 1):
                a = base + i * cols + j
                b = a + 1
                c = a + cols
                dd = c + 1
                if flip:
                    self.tri += [a, c, b, b, c, dd]
                else:
                    self.tri += [a, b, c, b, dd, c]

    def finish(self):
        v = np.asarray(self.v, dtype=np.float64)
        tri = np.asarray(self.tri, dtype=np.int32)
        # 剔除退化三角形（面积为 0 会产生黑点）
        keep = []
        for i in range(0, len(tri), 3):
            a, b, c = tri[i], tri[i + 1], tri[i + 2]
            if np.linalg.norm(np.cross(v[b] - v[a], v[c] - v[a])) > 1e-10:
                keep += [a, b, c]
        tri = np.asarray(keep, dtype=np.int32)
        nrm = np.zeros_like(v)
        for i in range(0, len(tri), 3):
            a, b, c = tri[i], tri[i + 1], tri[i + 2]
            fn = np.cross(v[b] - v[a], v[c] - v[a])
            ln = np.linalg.norm(fn)
            if ln > 1e-12:
                fn /= ln
            nrm[a] += fn; nrm[b] += fn; nrm[c] += fn
        ln = np.linalg.norm(nrm, axis=1)
        zero = ln < 1e-9
        ln[zero] = 1.0
        nrm = nrm / ln[:, None]
        # 兜底：仍为 0 的顶点朝上
        bad = np.linalg.norm(nrm, axis=1) < 1e-6
        nrm[bad] = np.array([0.0, 1.0, 0.0])
        # 切线：取任意与法线垂直的方向
        tan = np.zeros((len(v), 4), dtype=np.float64)
        for i in range(len(v)):
            up = np.array([0.0, 1.0, 0.0])
            if abs(np.dot(nrm[i], up)) > 0.95:
                up = np.array([1.0, 0.0, 0.0])
            tt = np.cross(up, nrm[i])
            l = np.linalg.norm(tt)
            tt = tt / l if l > 1e-9 else np.array([1.0, 0.0, 0.0])
            tan[i, :3] = tt
            tan[i, 3] = 1.0
        return v, nrm, tan, np.asarray(self.uv, dtype=np.float64), tri


def add_stem(b, y0, y1, r, seg=10, rings=6):
    verts = np.zeros((rings, seg + 1, 3))
    uvs = np.zeros((rings, seg + 1, 2))
    for i in range(rings):
        t = i / (rings - 1)
        y = y0 + (y1 - y0) * t
        rr = r * (1.0 - 0.25 * t)
        for j in range(seg + 1):
            a = j / seg * math.tau
            verts[i, j] = (math.cos(a) * rr, y, math.sin(a) * rr)
            uvs[i, j] = UV_STEM
    b.add_quad_grid(verts, uvs)


def add_center(b, cy, r, seg=14, rings=5):
    verts = np.zeros((rings, seg + 1, 3))
    uvs = np.zeros((rings, seg + 1, 2))
    for i in range(rings):
        t = i / (rings - 1)
        ang = t * math.pi * 0.5          # 0=顶端, pi/2=赤道
        rr = math.sin(ang) * r
        yy = cy + math.cos(ang) * r * 0.85
        for j in range(seg + 1):
            a = j / seg * math.tau
            verts[i, j] = (math.cos(a) * rr, yy, math.sin(a) * rr)
            uvs[i, j] = UV_CENTER
    b.add_quad_grid(verts, uvs, flip=True)


def add_petal(b, angle, r0, r1, y0, y1, halfw, cup, rows=7, cols=7, twist=0.0):
    verts = np.zeros((rows, cols, 3))
    uvs = np.zeros((rows, cols, 2))
    ca, sa = math.cos(angle), math.sin(angle)
    for i in range(rows):
        u = i / (rows - 1)                     # 0 根部 → 1 外端
        rad = r0 + (r1 - r0) * u
        yy = y0 + (y1 - y0) * (u ** 1.25)
        w = halfw * (0.42 + 0.62 * (math.sin(math.pi * min(1.0, u ** 0.62)) ** 0.55))
        w = max(w, 0.0015)
        for j in range(cols):
            v = j / (cols - 1) * 2 - 1          # -1..1
            lx = v * w
            ly = cup * (1 - v * v) * (0.35 + 0.65 * u) + 0.10 * cup * math.sin(u * math.pi) * (1 - v * v)
            # 花瓣在局部平面：沿径向外扩，绕 Y 轴旋转 angle
            px = rad * ca - lx * sa + twist * u * sa
            pz = rad * sa + lx * ca - twist * u * ca
            verts[i, j] = (px, yy + ly, pz)
            uvs[i, j] = UV_PETAL(u, (v + 1) / 2)
    b.add_quad_grid(verts, uvs)


def add_leaf(b, y, angle, length, width, curl=0.14, rows=5, cols=5):
    verts = np.zeros((rows, cols, 3))
    uvs = np.zeros((rows, cols, 2))
    ca, sa = math.cos(angle), math.sin(angle)
    for i in range(rows):
        u = i / (rows - 1)
        rad = 0.06 + length * u
        w = width * (math.sin(math.pi * min(1.0, u ** 0.6))) ** 0.7
        for j in range(cols):
            v = j / (cols - 1) * 2 - 1
            lx = v * w
            yy = y + curl * math.sin(u * math.pi * 0.75) * 0.85 - 0.045 * u * u
            px = rad * ca - lx * sa
            pz = rad * sa + lx * ca
            verts[i, j] = (px, yy, pz)
            uvs[i, j] = UV_LEAF
    b.add_quad_grid(verts, uvs, flip=True)


def build_flower(idx):
    k = KINDS[idx]
    n = k['petals']
    b = Builder()
    # 尺⼨：总高约 1.46，花冠直径约 1.02（原商品高 1.64、宽 1.54）
    add_stem(b, 0.02, 0.94, 0.034, seg=10, rings=6)
    add_center(b, 1.00, 0.150, seg=16, rings=6)
    ring_r = 0.10
    petal_len = 0.54
    for p in range(n):
        ang = p / n * math.tau + idx * 0.35
        add_petal(b, ang, ring_r, ring_r + petal_len,
                  y0=1.02, y1=1.02 + petal_len * 0.40,
                  halfw=0.245, cup=0.085,
                  rows=7, cols=7, twist=0.02)
    # 中层小花瓣（错开半个角），让花更饱满
    if n >= 5:
        for p in range(n):
            ang = (p + 0.5) / n * math.tau + idx * 0.35
            add_petal(b, ang, 0.05, 0.30, y0=1.07, y1=1.07 + 0.10,
                      halfw=0.150, cup=0.055, rows=5, cols=5)
    # 两片叶
    add_leaf(b, 0.38, math.radians(35 + idx * 12), 0.40, 0.155)
    add_leaf(b, 0.60, math.radians(215 - idx * 10), 0.34, 0.135)
    v, nrm, tan, uv, tri = b.finish()

    # prefab 自身带 X 轴 -90° 旋转，这里预变换 R(x,y,z) = (x, z, -y) 的逆
    # 目标父空间坐标 (X,Y,Z) → 生成坐标 (X, -Z, Y)
    v2 = np.stack([v[:, 0], -v[:, 2], v[:, 1]], axis=1)
    n2 = np.stack([nrm[:, 0], -nrm[:, 2], nrm[:, 1]], axis=1)
    t2 = np.zeros_like(tan)
    t2[:, 0] = tan[:, 0]
    t2[:, 1] = -tan[:, 2]
    t2[:, 2] = tan[:, 1]
    t2[:, 3] = tan[:, 3]
    return v2, n2, t2, uv, tri


# ---------------------------------------------------------------- 序列化
def mesh_yaml(name, v, nrm, tan, uv, tri, template):
    cnt = len(v)
    # 交错：pos f3 | normal f3 | tangent f4 | uv f2
    buf = bytearray()
    for i in range(cnt):
        buf += struct.pack('<3f', *v[i])
        buf += struct.pack('<3f', *nrm[i])
        buf += struct.pack('<4f', *tan[i])
        buf += struct.pack('<2f', *uv[i])
    hexdata = buf.hex()
    idx = b''.join(struct.pack('<H', i) for i in tri)
    idxhex = idx.hex()

    c = (v.max(axis=0) + v.min(axis=0)) / 2.0
    e = (v.max(axis=0) - v.min(axis=0)) / 2.0

    s = template
    s = re.sub(r'(?m)^  m_Name: .*$', '  m_Name: ' + name, s, count=1)
    s = re.sub(r'indexCount: \d+', 'indexCount: %d' % len(tri), s)
    s = re.sub(r'vertexCount: \d+', 'vertexCount: %d' % cnt, s)
    s = re.sub(r'(?m)^    firstByte: \d+$', '    firstByte: 0', s)
    s = re.sub(r'(?m)^  m_IndexBuffer: .*$', '  m_IndexBuffer: ' + idxhex, s)
    s = re.sub(r'(?m)^    m_VertexCount: \d+$', '    m_VertexCount: %d' % cnt, s)
    s = re.sub(r'(?m)^    m_DataSize: \d+$', '    m_DataSize: %d' % len(buf), s)
    s = re.sub(r'(?m)^    _typelessdata: .*$', '    _typelessdata: ' + hexdata, s)
    s = re.sub(r'(?m)^      m_Center: \{.*\}$',
               '      m_Center: {x: %.7g, y: %.7g, z: %.7g}' % (c[0], c[1], c[2]), s)
    s = re.sub(r'(?m)^      m_Extent: \{.*\}$',
               '      m_Extent: {x: %.7g, y: %.7g, z: %.7g}' % (e[0], e[1], e[2]), s)
    return s


MESH_META = """fileFormatVersion: 2
guid: {guid}
timeCreated: 1703774262
licenseType: Free
NativeFormatImporter:
  externalObjects: {{}}
  mainObjectFileID: 4300000
  userData:
  assetBundleName:
  assetBundleVariant:
"""


def rand_guid(seed):
    rng = random.Random(seed)
    return ''.join(rng.choice('0123456789abcdef') for _ in range(32))


def render_preview(tex, v, nrm, uv, tri, size=300, bg=(238, 232, 222), yaw_deg=32, pitch_deg=22):
    """软件光栅：斜俯视正交投影 + z-buffer + UV 采样 + 兰伯特光照"""
    buf = np.zeros((size, size, 3), dtype=np.float32)
    buf[:, :] = np.array(bg, dtype=np.float32)
    zbuf = np.full((size, size), -1e18, dtype=np.float32)
    yaw, pitch = math.radians(yaw_deg), math.radians(pitch_deg)
    cy, sy = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    # v 是生成坐标 (x, -Z, Y)，高度在 z；先转回父空间 (X,Y,Z)=(x, z, -y)
    X = v[:, 0]; Y = v[:, 2]; Z = -v[:, 1]
    nX = nrm[:, 0]; nY = nrm[:, 2]; nZ = -nrm[:, 1]
    x1 = X * cy + Z * sy
    z1 = -X * sy + Z * cy
    y2 = Y * cp - z1 * sp
    z2 = Y * sp + z1 * cp
    span = 1.72
    scale = size * 0.94 / span
    sx = size * 0.5 + x1 * scale
    sy_ = size * 0.5 - (y2 - 0.76) * scale
    depth = z2
    # 法线也转到相机空间
    nx1 = nX * cy + nZ * sy
    nz1 = -nX * sy + nZ * cy
    ny2 = nY * cp - nz1 * sp
    nz2 = nY * sp + nz1 * cp
    light = np.array([0.30, 0.42, -0.86]); light /= np.linalg.norm(light)
    tarr = np.asarray(tex.convert('RGB').resize((128, 128)), dtype=np.float32)
    th, tw = tarr.shape[:2]

    for t in range(0, len(tri), 3):
        a, b_, c_ = tri[t], tri[t + 1], tri[t + 2]
        p = np.array([[sx[a], sy_[a]], [sx[b_], sy_[b_]], [sx[c_], sy_[c_]]])
        d = np.array([depth[a], depth[b_], depth[c_]])
        area = (p[1, 0] - p[0, 0]) * (p[2, 1] - p[0, 1]) - (p[2, 0] - p[0, 0]) * (p[1, 1] - p[0, 1])
        if abs(area) < 1e-9:
            continue
        minx = max(0, int(math.floor(p[:, 0].min()))); maxx = min(size - 1, int(math.ceil(p[:, 0].max())))
        miny = max(0, int(math.floor(p[:, 1].min()))); maxy = min(size - 1, int(math.ceil(p[:, 1].max())))
        if maxx < minx or maxy < miny:
            continue
        ys, xs = np.mgrid[miny:maxy + 1, minx:maxx + 1]
        xs = xs.astype(np.float32) + 0.5
        ys = ys.astype(np.float32) + 0.5
        w0 = ((p[1, 0] - xs) * (p[2, 1] - ys) - (p[2, 0] - xs) * (p[1, 1] - ys)) / area
        w1 = ((p[2, 0] - xs) * (p[0, 1] - ys) - (p[0, 0] - xs) * (p[2, 1] - ys)) / area
        w2 = 1 - w0 - w1
        mask = (w0 >= -0.003) & (w1 >= -0.003) & (w2 >= -0.003)
        if not mask.any():
            continue
        zz = w0 * d[0] + w1 * d[1] + w2 * d[2]
        sub_z = zbuf[miny:maxy + 1, minx:maxx + 1]
        mask &= zz > sub_z
        if not mask.any():
            continue
        sub_z[mask] = zz[mask]
        zbuf[miny:maxy + 1, minx:maxx + 1] = sub_z
        uu = w0 * uv[a, 0] + w1 * uv[b_, 0] + w2 * uv[c_, 0]
        vv = w0 * uv[a, 1] + w1 * uv[b_, 1] + w2 * uv[c_, 1]
        uu = np.clip(uu, 0, 0.9999); vv = np.clip(vv, 0, 0.9999)
        # 图像 y 轴翻转
        ti = np.clip((1 - vv) * (th - 1), 0, th - 1).astype(np.int32)
        tj = np.clip(uu * (tw - 1), 0, tw - 1).astype(np.int32)
        col = tarr[ti, tj]
        nzz = (nz2[a] + nz2[b_] + nz2[c_]) / 3.0
        nyy = (ny2[a] + ny2[b_] + ny2[c_]) / 3.0
        nxx = (nx1[a] + nx1[b_] + nx1[c_]) / 3.0
        ln = math.sqrt(nxx * nxx + nyy * nyy + nzz * nzz) or 1.0
        lam = max(0.0, (nxx * light[0] + nyy * light[1] + nzz * light[2]) / ln)
        shade = 0.74 + 0.42 * lam
        sub = buf[miny:maxy + 1, minx:maxx + 1]
        sub[mask] = np.clip(col[mask] * shade, 0, 255)
        buf[miny:maxy + 1, minx:maxx + 1] = sub
    return Image.fromarray(buf.astype(np.uint8), 'RGB')


# ---------------------------------------------------------------- 主流程
def main():
    apply = '--apply' in sys.argv
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    template = open(TEMPLATE_MESH, encoding='utf-8').read()

    meshes = []
    tiles = []
    for i, k in enumerate(KINDS):
        v, nrm, tan, uv, tri = build_flower(i)
        meshes.append((v, nrm, tan, uv, tri))
        print('%-6s verts=%4d tris=%4d  height=%.2f  dia=%.2f' % (
            k['name'], len(v), len(tri) // 3,
            v[:, 2].max() - v[:, 2].min(),
            2 * max(abs(v[:, 0]).max(), abs(v[:, 1]).max())))
        tex = make_texture(i)
        tex.save(os.path.join(PREVIEW_DIR, 'tex_%s.png' % k['name']))
        shot = render_preview(tex, v, nrm, uv, tri)
        shot.save(os.path.join(PREVIEW_DIR, 'flower_%d_%s.png' % (i, k['name'])))
        tiles.append((k['name'], shot, tex))

    if tiles:
        cell = 300
        sheet = Image.new('RGB', (cell * 6, cell + 26), (252, 250, 246))
        d = ImageDraw.Draw(sheet)
        for i, (nm, shot, _tx) in enumerate(tiles):
            sheet.paste(shot, (i * cell, 0))
            d.text((i * cell + 8, cell + 6), '%d %s' % (i, nm), fill=(40, 40, 40))
        sheet.save(os.path.join(PREVIEW_DIR, 'sheet_flowers.png'))
        print('预览:', os.path.join(PREVIEW_DIR, 'sheet_flowers.png'))

    if not apply:
        print('（未应用）')
        return
    print('应用逻辑未接入')


if __name__ == '__main__':
    main()
