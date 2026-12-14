# -*- coding: utf-8 -*-
"""彩块逐光消碎：把货架 3D 商品从「盆栽幼苗」改成「内透光琉璃彩块」。

复用 flower3d.py 的 Builder / mesh_yaml / MESH_META / render_preview（Unity YAML 序列化
与预览管线不变）。保留 6 色映射（消除判定按商品 ID，颜色只作玩家辨识）。
几何形态：切割宝石 —— 顶部八棱台面 + 斜刻面腰身 + 尖底，通体内透光质感。
贴图：径向内发光 + 棱面高光 + 深靛刻线，6 色各自辨识。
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

# 6 色琉璃辨识色（沿用原 6 色 ID→色映射顺序，色相保留以便消除辨识）
KINDS = [
    dict(name="rose", rgb=(236, 118, 166), deep=(176, 56, 112)),
    dict(name="peach", rgb=(246, 188, 108), deep=(190, 122, 44)),
    dict(name="lemon", rgb=(248, 226, 122), deep=(196, 158, 46)),
    dict(name="sky", rgb=(112, 200, 242), deep=(52, 132, 196)),
    dict(name="lilac", rgb=(172, 130, 234), deep=(108, 70, 180)),
    dict(name="mint", rgb=(112, 230, 214), deep=(46, 158, 148)),
]

DEEP = (38, 40, 92)
WHITE = (255, 255, 255)
FROST = (234, 241, 250)

# UV 分区（PIL 图像 y 向下：0=顶）。贴图上 1/3 = 台面亮色，中段 = 刻面主色，下段 = 深靛底。
UV_TOP = lambda u, v: (0.04 + 0.92 * u, 0.06 + 0.24 * v)     # → 图像 y≈6%~30% 台面
UV_FACET = lambda u, v: (0.04 + 0.92 * u, 0.34 + 0.42 * v)   # → 图像 y≈34%~76% 刻面
UV_BOTTOM = lambda u, v: (0.04 + 0.92 * u, 0.80 + 0.16 * v)  # → 图像 y≈80%~96% 底尖


def _mix(c1, c2, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


# ---------------------------------------------------------------- 贴图
def make_texture(idx, size=256):
    """径向内发光（中心亮→边缘深）+ 斜向棱面高光带 + 深靛刻线。"""
    k = KINDS[idx]
    r, g, b = k["rgb"]
    dr, dg, db = k["deep"]
    px = np.zeros((size, size, 3), dtype=np.float32)
    yy, xx = np.mgrid[0:size, 0:size]
    nx = xx / (size - 1)
    ny = yy / (size - 1)
    # 内透光：中心偏上亮，向外衰减到深色
    dx = (nx - 0.5) * 1.7
    dy = (ny - 0.32) * 1.5
    rad = np.sqrt(dx * dx + dy * dy)
    t = np.clip(1.0 - rad * 0.72, 0, 1) ** 0.8
    base = np.array([r, g, b], dtype=np.float32)
    deep = np.array([dr, dg, db], dtype=np.float32)
    px = deep[None, None, :] + (base - deep)[None, None, :] * t[..., None]
    # 斜向刻面高光带（模拟切面折光）
    for kk in range(5):
        off = kk * 0.21 - 0.15
        d = np.abs((ny - (0.20 + off + 0.55 * nx)) )
        band = np.clip(1.0 - d / 0.045, 0, 1) * (0.18 - kk * 0.02)
        px = px + (np.array(WHITE, dtype=np.float32) - px) * band[..., None]
    # 底部收腰变暗（底尖）
    bottom = np.clip((ny - 0.80) / 0.20, 0, 1)[..., None]
    px = px * (1 - 0.45 * bottom) + np.array(DEEP, dtype=np.float32) * (0.45 * bottom)
    # 细碎内光点
    rng = np.random.default_rng(idx + 7)
    for _ in range(14):
        cx = rng.integers(size * 0.15, size * 0.85)
        cy = rng.integers(size * 0.08, size * 0.70)
        rr = rng.integers(1, 3)
        px[max(0, cy - rr):cy + rr, max(0, cx - rr):cx + rr] = WHITE
    img = Image.fromarray(np.clip(px, 0, 255).astype(np.uint8), "RGB").filter(ImageFilter.GaussianBlur(0.5))
    return img


# ---------------------------------------------------------------- 几何
def _ring(b, y, rad, sides, uv_fn, phase=0.0, cap=None):
    """一圈棱柱顶点（用于宝石各层），返回 row 顶点数组以连接相邻层。"""
    rows, cols = 2, sides + 1
    verts = np.zeros((rows, cols, 3))
    uvs = np.zeros((rows, cols, 2))
    # 两层同 y，仅用于 add_quad_grid 的纵向连接；实际高度差由调用方给定
    return verts, uvs


def add_layer_grid(b, y0, rad0, y1, rad1, sides, uv_fn, phase=0.0, flip=False):
    """连接上下两个正 n 边形环，形成刻面侧壁。"""
    verts = np.zeros((2, sides + 1, 3))
    uvs = np.zeros((2, sides + 1, 2))
    for i, (y, rad) in enumerate(((y0, rad0), (y1, rad1))):
        for j in range(sides + 1):
            a = phase + j / sides * math.tau
            verts[i, j] = (math.cos(a) * rad, y, math.sin(a) * rad)
            uvs[i, j] = uv_fn(j / sides, i)
    b.add_quad_grid(verts, uvs, flip=flip)


def add_top_table(b, y, rad, sides, uv_fn, phase=0.0):
    """顶部台面：中心到外环的三角扇（用 quad_grid 模拟，中心重复顶点）。"""
    verts = np.zeros((2, sides + 1, 3))
    uvs = np.zeros((2, sides + 1, 2))
    for j in range(sides + 1):
        a = phase + j / sides * math.tau
        verts[0, j] = (0, y + 0.01, 0)
        verts[1, j] = (math.cos(a) * rad, y, math.sin(a) * rad)
        uvs[0, j] = (0.5, 0.12)
        uvs[1, j] = uv_fn(j / sides, 1.0)
    b.add_quad_grid(verts, uvs)


def add_bottom_point(b, y_ring, rad, y_tip, sides, uv_fn, phase=0.0):
    """底部尖：环到单点。"""
    verts = np.zeros((2, sides + 1, 3))
    uvs = np.zeros((2, sides + 1, 2))
    for j in range(sides + 1):
        a = phase + j / sides * math.tau
        verts[0, j] = (math.cos(a) * rad, y_ring, math.sin(a) * rad)
        verts[1, j] = (0, y_tip, 0)
        uvs[0, j] = uv_fn(j / sides, 0.0)
        uvs[1, j] = (0.5, 0.92)
    b.add_quad_grid(verts, uvs)


def build_gem(idx):
    """生成一枚切割琉璃彩块（父空间 Y-up，底尖 y≈0.02，顶台 y≈1.8）。

    剪影：八棱台面（顶） → 上腰斜刻面 → 最宽腰线 → 下腰收束 → 底尖。
    八棱切面保证俯视/斜视都是醒目棱面宝石，而非圆球。
    """
    b = Builder()
    sides = 8
    phase = math.pi / 8 + idx * 0.06
    # 顶台 → 上肩（斜刻面，向外扩）
    add_top_table(b, 1.80, 0.30, sides, UV_TOP, phase)
    add_layer_grid(b, 1.80, 0.30, 1.42, 0.62, sides, UV_FACET, phase)
    # 上肩 → 腰线（最宽）
    add_layer_grid(b, 1.42, 0.62, 0.92, 0.66, sides, UV_FACET, phase)
    # 腰线 → 下腰收束
    add_layer_grid(b, 0.92, 0.66, 0.46, 0.44, sides, UV_FACET, phase)
    # 下腰 → 底尖
    add_bottom_point(b, 0.46, 0.44, 0.02, sides, UV_BOTTOM, phase)
    v, nrm, tan, uv, tri = b.finish()

    # prefab 自身带 X 轴 -90° 旋转，生成坐标 (X,-Z,Y)（与花朵/盆栽一致）
    v2 = np.stack([v[:, 0], -v[:, 2], v[:, 1]], axis=1)
    n2 = np.stack([nrm[:, 0], -nrm[:, 2], nrm[:, 1]], axis=1)
    t2 = np.zeros_like(tan)
    t2[:, 0] = tan[:, 0]
    t2[:, 1] = -tan[:, 2]
    t2[:, 2] = tan[:, 1]
    t2[:, 3] = tan[:, 3]
    return v2, n2, t2, uv, tri


# 兼容 pot_apply 的调用名
build_pot = build_gem


if __name__ == "__main__":
    out = os.path.join(os.path.dirname(__file__), "preview_gem")
    os.makedirs(out, exist_ok=True)
    tiles = []
    for i, k in enumerate(KINDS):
        v, nrm, tan, uv, tri = build_gem(i)
        tex = make_texture(i)
        tex.save(os.path.join(out, "tex_%s.png" % k["name"]))
        shot = render_preview(tex, v, nrm, uv, tri)
        shot.save(os.path.join(out, "gem_%d_%s.png" % (i, k["name"])))
        tiles.append((k["name"], shot))
        print("%-6s verts=%4d tris=%4d h=%.2f" % (k["name"], len(v), len(tri) // 3, v[:, 2].max() - v[:, 2].min()))
    cell = 300
    sheet = Image.new("RGB", (cell * 6, cell + 26), (234, 241, 250))
    d = ImageDraw.Draw(sheet)
    for i, (nm, shot) in enumerate(tiles):
        sheet.paste(shot, (i * cell, 0))
        d.text((i * cell + 8, cell + 6), "%d %s" % (i, nm), fill=(38, 40, 92))
    sheet.save(os.path.join(out, "sheet_gems.png"))
    print("预览:", os.path.join(out, "sheet_gems.png"))
