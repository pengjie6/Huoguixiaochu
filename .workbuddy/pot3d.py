# -*- coding: utf-8 -*-
"""云圃轻种新芽：把货架 3D 商品从「花朵」改成「盆栽幼苗」的几何生成模块。

复用 flower3d.py 的 Builder / mesh_yaml / MESH_META / render_preview（Unity YAML 序列化与预览管线不变）。
保留 6 种颜色的映射（消除判定按商品 ID，颜色只是玩家辨识用途），
形态改为：陶盆 + 泥土 + 茎 + 3 片嫩叶 + 顶部彩色芽苞。
全部程序化，0 积分、无水印。
"""
import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter  # noqa: F401

import importlib.util
_spec = importlib.util.spec_from_file_location("f3d", os.path.join(os.path.dirname(__file__), "flower3d.py"))
f3d = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(f3d)

Builder = f3d.Builder
mesh_yaml = f3d.mesh_yaml
MESH_META = f3d.MESH_META
render_preview = f3d.render_preview

# 6 种芽苞颜色（沿用原花朵的 6 色，保证 ID→颜色映射与撞色校验完全不变）
KINDS = [
    dict(name="rose",  rgb=(240, 92, 118), deep=(186, 44, 74)),
    dict(name="peach", rgb=(252, 152, 74), deep=(206, 96, 34)),
    dict(name="lemon", rgb=(252, 214, 74), deep=(206, 152, 30)),
    dict(name="sky",   rgb=(84, 186, 240), deep=(36, 128, 190)),
    dict(name="lilac", rgb=(172, 128, 232), deep=(112, 70, 178)),
    dict(name="mint",  rgb=(72, 208, 176), deep=(30, 148, 118)),
]

POT = (183, 122, 104)      # 陶盆陶土色
POT_DEEP = (138, 84, 70)
POT_RIM = (198, 140, 120)
SOIL = (146, 116, 88)
LEAF = (110, 176, 96)      # 嫩芽青绿
LEAF_DEEP = (58, 120, 70)

# UV 分区（PIL 图像 y 向下：0=顶）。贴图顶部=小果色，中上=嫩叶，中下=陶土，底部=泥土。
# UV v 的 0 对应图像底部，1 对应图像顶部（render_preview 中 ti=(1-v)*(h-1)）
UV_BUD = lambda u, v: (0.05 + 0.90 * u, 0.72 + 0.26 * v)   # v .72~.98 → 图像 top 2%~28% 小果色
UV_LEAF = (0.50, 0.52)                                      # → 图像 y≈48% 嫩叶区
UV_POT = lambda u, v: (0.05 + 0.90 * u, 0.16 + 0.18 * v)    # → 图像 y≈66%~84% 陶土区
UV_SOIL = (0.50, 0.045)                                     # → 图像 y≈95% 泥土区


# ---------------------------------------------------------------- 贴图
def make_texture(idx, size=256):
    """芽苞渐变(顶) + 嫩叶(中) + 陶土(下) + 泥土(底)。"""
    k = KINDS[idx]
    r, g, b = k["rgb"]
    dr, dg, db = k["deep"]
    img = Image.new("RGB", (size, size))
    px = img.load()

    def grad(y0, y1, c0, c1, vein=0.0):
        for y in range(y0, y1):
            t = (y - y0) / max(1, y1 - y0 - 1)
            vm = 1.0 - vein * max(0.0, math.cos(t * math.pi * 6.0))
            for x in range(size):
                u = x / max(1, size - 1)
                mix = min(1.0, 0.20 + 0.85 * (u ** 0.8))
                rr = c0[0] + (c1[0] - c0[0]) * mix
                gg = c0[1] + (c1[1] - c0[1]) * mix
                bb = c0[2] + (c1[2] - c0[2]) * mix
                px[x, y] = (int(rr * vm), int(gg * vm), int(bb * vm))

    # 顶部小果色（主辨识色：6 色果实）
    grad(0, int(size * 0.36), (dr, dg, db), (r, g, b), vein=0.04)
    # 中上嫩叶（叶片主视觉）
    grad(int(size * 0.36), int(size * 0.64), LEAF_DEEP, LEAF, vein=0.06)
    # 中下陶土
    grad(int(size * 0.64), int(size * 0.88), POT_DEEP, POT_RIM, vein=0.0)
    # 底部泥土（调亮，避免俯视一大块黑）
    grad(int(size * 0.88), size, (110, 86, 64), SOIL, vein=0.0)

    img = img.filter(ImageFilter.GaussianBlur(0.7))
    return img


# ---------------------------------------------------------------- 几何组件
def add_taper(b, y0, y1, r0, r1, uv_fn, seg=14, rings=4, cap_top=False):
    """圆台（可上宽下窄）：陶盆盆身 / 盆沿。"""
    verts = np.zeros((rings, seg + 1, 3))
    uvs = np.zeros((rings, seg + 1, 2))
    for i in range(rings):
        t = i / (rings - 1)
        y = y0 + (y1 - y0) * t
        rr = r0 + (r1 - r0) * t
        for j in range(seg + 1):
            a = j / seg * math.tau
            verts[i, j] = (math.cos(a) * rr, y, math.sin(a) * rr)
            uvs[i, j] = uv_fn(j / seg, 1 - t)
    b.add_quad_grid(verts, uvs)
    if cap_top:
        # 顶盖圆盘：默认只盖住盆口的一部分，露出浅陶土盆沿（俯视更美观）
        cap_r = r1 * 0.60
        cv = np.zeros((2, seg + 1, 3))
        cu = np.zeros((2, seg + 1, 2))
        for j in range(seg + 1):
            a = j / seg * math.tau
            cv[0, j] = (0, y1, 0)
            cv[1, j] = (math.cos(a) * cap_r, y1, math.sin(a) * cap_r)
            cu[0, j] = UV_SOIL
            cu[1, j] = UV_SOIL
        b.add_quad_grid(cv, cu)


def add_stem(b, y0, y1, r, seg=8, rings=5):
    verts = np.zeros((rings, seg + 1, 3))
    uvs = np.zeros((rings, seg + 1, 2))
    for i in range(rings):
        t = i / (rings - 1)
        y = y0 + (y1 - y0) * t
        rr = r * (1.0 - 0.30 * t)
        for j in range(seg + 1):
            a = j / seg * math.tau
            verts[i, j] = (math.cos(a) * rr, y, math.sin(a) * rr)
            uvs[i, j] = UV_LEAF
    b.add_quad_grid(verts, uvs)


def add_leaf(b, y, angle, length, width, curl=0.16, rows=6, cols=6):
    verts = np.zeros((rows, cols, 3))
    uvs = np.zeros((rows, cols, 2))
    ca, sa = math.cos(angle), math.sin(angle)
    for i in range(rows):
        u = i / (rows - 1)
        rad = 0.03 + length * u
        w = width * (math.sin(math.pi * min(1.0, u ** 0.62))) ** 0.72
        w = max(w, 0.002)
        for j in range(cols):
            v = j / (cols - 1) * 2 - 1
            lx = v * w
            yy = y + curl * math.sin(u * math.pi * 0.8) - 0.05 * u * u
            px = rad * ca - lx * sa
            pz = rad * sa + lx * ca
            verts[i, j] = (px, yy, pz)
            uvs[i, j] = UV_LEAF
    b.add_quad_grid(verts, uvs, flip=True)


def add_bud(b, cy, r, seg=14, rings=6):
    """顶部彩色芽苞：立着的椭球，用芽苞色 UV。"""
    verts = np.zeros((rings, seg + 1, 3))
    uvs = np.zeros((rings, seg + 1, 2))
    for i in range(rings):
        t = i / (rings - 1)              # 0 底 → 1 顶
        ang = t * math.pi
        rr = math.sin(ang) * r
        yy = cy - math.cos(ang) * r * 1.35
        for j in range(seg + 1):
            a = j / seg * math.tau
            verts[i, j] = (math.cos(a) * rr, yy, math.sin(a) * rr)
            uvs[i, j] = UV_BUD(j / seg, t)
    b.add_quad_grid(verts, uvs)


def add_rosette(b, cy, r_out, n_petals, phase, lift=0.0):
    """水平摊开的彩色莲座叶盘：俯视是一整圈醒目的彩色叶片（辨识度关键）。"""
    for p in range(n_petals):
        ang = p / n_petals * math.tau + phase
        ca, sa = math.cos(ang), math.sin(ang)
        rows, cols = 7, 7
        verts = np.zeros((rows, cols, 3))
        uvs = np.zeros((rows, cols, 2))
        for i in range(rows):
            u = i / (rows - 1)                      # 0 中心 → 1 外缘
            rad = 0.03 + (r_out - 0.03) * u
            w = r_out * 0.42 * (math.sin(math.pi * min(1.0, u ** 0.72)) ** 0.6)
            w = max(w, 0.003)
            yy = cy + lift - 0.06 * u * u + 0.10 * math.sin(u * math.pi)  # 微微上翘再下垂
            for j in range(cols):
                vv = j / (cols - 1) * 2 - 1
                lx = vv * w
                cup = 0.05 * (1 - vv * vv) * math.sin(u * math.pi)
                verts[i, j] = (rad * ca - lx * sa, yy + cup, rad * sa + lx * ca)
                uvs[i, j] = UV_BUD(u, (vv + 1) / 2)
        b.add_quad_grid(verts, uvs)


def add_bud_leaf(b, y, angle, idx):
    """芽苞旁的小苞片（嫩绿），让芽苞像幼苗而非圆球。"""
    add_leaf(b, y, angle, 0.20, 0.085, curl=0.10, rows=4, cols=4)


def add_leaf_ball(b, cx, cy, cz, r, seg=12, rings=6, uv_fn=None):
    """球状叶簇/果实：可指定 UV 区域。"""
    verts = np.zeros((rings, seg + 1, 3))
    uvs = np.zeros((rings, seg + 1, 2))
    for i in range(rings):
        t = i / (rings - 1)
        ang = t * math.pi
        rr = math.sin(ang) * r
        yy = cy - math.cos(ang) * r * 1.10
        for j in range(seg + 1):
            a = j / seg * math.tau
            wob = 1.0 + 0.05 * math.sin(a * 6 + i * 0.8)
            verts[i, j] = (cx + math.cos(a) * rr * wob, yy, cz + math.sin(a) * rr * wob)
            uvs[i, j] = (uv_fn(j / seg, t) if uv_fn else UV_LEAF)
    b.add_quad_grid(verts, uvs)


def build_pot(idx):
    """生成一株盆栽（父空间 Y-up，底 y≈0.02）。

    剪影目标：宽口陶盆 + 绿色叶片植株主体 + 顶部一簇彩色小果（6 色辨识）。
    绿色为主一眼是植物，彩色小果保证消除游戏可辨识颜色。
    """
    b = Builder()
    # 宽口陶盆：盆身外扩 + 厚外翻盆沿 + 泥土盖
    add_taper(b, 0.02, 0.42, 0.24, 0.46, UV_POT, seg=16, rings=4)
    add_taper(b, 0.42, 0.50, 0.46, 0.52, UV_POT, seg=16, rings=2, cap_top=True)
    # 主茎
    add_stem(b, 0.50, 0.80, 0.042, seg=8, rings=5)
    # 绿色叶片：底部 4 片大叶向外舒展 + 中部叶球（主体绿量）
    for k in range(4):
        add_leaf(b, 0.62 + k * 0.045, math.radians(35 + k * 88 + idx * 7), 0.40 - k * 0.03, 0.15)
    add_leaf_ball(b, 0.0, 0.90, 0.0, 0.30, seg=12, rings=6)          # 绿叶球主体
    # 顶部彩色小果簇：3 颗小果（辨识色），立在叶球上方
    for k in range(3):
        ang = k / 3 * math.tau + idx * 0.3
        bx = math.cos(ang) * 0.15
        bz = math.sin(ang) * 0.15
        add_leaf_ball(b, bx, 1.08 + (0.03 if k == 0 else 0), bz, 0.115, seg=10, rings=5,
                      uv_fn=lambda u, v: UV_BUD(u, v))
    v, nrm, tan, uv, tri = b.finish()

    # prefab 自身带 X 轴 -90° 旋转，生成坐标 (X,-Z,Y)（与花朵一致）
    v2 = np.stack([v[:, 0], -v[:, 2], v[:, 1]], axis=1)
    n2 = np.stack([nrm[:, 0], -nrm[:, 2], nrm[:, 1]], axis=1)
    t2 = np.zeros_like(tan)
    t2[:, 0] = tan[:, 0]
    t2[:, 1] = -tan[:, 2]
    t2[:, 2] = tan[:, 1]
    t2[:, 3] = tan[:, 3]
    return v2, n2, t2, uv, tri


if __name__ == "__main__":
    import sys
    out = os.path.join(os.path.dirname(__file__), "preview_pot")
    os.makedirs(out, exist_ok=True)
    tiles = []
    for i, k in enumerate(KINDS):
        v, nrm, tan, uv, tri = build_pot(i)
        tex = make_texture(i)
        tex.save(os.path.join(out, "tex_%s.png" % k["name"]))
        shot = render_preview(tex, v, nrm, uv, tri)
        shot.save(os.path.join(out, "pot_%d_%s.png" % (i, k["name"])))
        tiles.append((k["name"], shot))
        print("%-6s verts=%4d tris=%4d h=%.2f" % (k["name"], len(v), len(tri) // 3, v[:, 2].max() - v[:, 2].min()))
    cell = 300
    sheet = Image.new("RGB", (cell * 6, cell + 26), (240, 246, 236))
    d = ImageDraw.Draw(sheet)
    for i, (nm, shot) in enumerate(tiles):
        sheet.paste(shot, (i * cell, 0))
        d.text((i * cell + 8, cell + 6), "%d %s" % (i, nm), fill=(30, 70, 45))
    sheet.save(os.path.join(out, "sheet_pots.png"))
    print("预览:", os.path.join(out, "sheet_pots.png"))
