# -*- coding: utf-8 -*-
"""云圃轻种新芽：把货架 47 个商品从花朵网格换成盆栽幼苗网格。

最小改动原则：
- 原地替换 47 个 Flower_<id>.asset 的顶点字节（保留 guid / meta 不变）
- 原地替换 6 张 flower_<i>_<name>.png 的像素（保留 guid / meta 不变）
- prefab / 材质 / .meta / 代码逻辑一律不动
- 6 色映射与撞色校验完全沿用 flower_apply.color_map()，玩法零影响
"""
import os
import re
import sys
import glob
import json
import importlib.util
import numpy as np
from PIL import Image

ROOT = r"D:/unitystudy/project/huoguixiaochu"
os.chdir(ROOT)
WB = os.path.join(ROOT, ".workbuddy")


def load(name, alias):
    spec = importlib.util.spec_from_file_location(alias, os.path.join(WB, name))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


pot = load("pot3d.py", "pot3d")
fa = load("flower_apply.py", "flower_apply")

TEMPLATE_MESH = "Assets/Mesh/Cream_jatl5h.asset"
OUT_MESH_GLOB = "Assets/Mesh/Flower_{id}.asset"
OUT_TEX_DIR = "Assets/Textures/Flower"
TARGET_H = 1.85


def build_base():
    """生成 6 套父空间标准盆栽几何：底 y=0.01，水平居中，高 = TARGET_H。"""
    base = []
    for i in range(len(pot.KINDS)):
        v, nrm, tan, uv, tri = pot.build_pot(i)
        # 生成坐标 (X,-Z,Y) → 父空间标准 Y-up
        X = v[:, 0].copy(); Y = v[:, 2].copy(); Z = -v[:, 1].copy()
        V = np.stack([X, Y, Z], axis=1)
        N = np.stack([nrm[:, 0], nrm[:, 2], -nrm[:, 1]], axis=1)
        T = np.stack([tan[:, 0], tan[:, 2], -tan[:, 1]], axis=1)
        lo = V.min(axis=0); hi = V.max(axis=0)
        cx = (lo[0] + hi[0]) / 2; cz = (lo[2] + hi[2]) / 2
        V[:, 0] -= cx; V[:, 2] -= cz
        s = TARGET_H / (hi[1] - lo[1])
        V *= s
        V[:, 1] -= V[:, 1].min()
        V[:, 1] += 0.01
        T = np.hstack([T, np.full((len(T), 1), tan[:, 3].mean() if tan.shape[1] > 3 else 1.0)])
        base.append((V, N, T, uv, tri))
    return base


def main():
    apply = "--apply" in sys.argv
    col, groups = fa.color_map()
    print("颜色分配完成，使用 %d 种颜色" % (max(col.values()) + 1))
    base = build_base()
    tpl = open(TEMPLATE_MESH, encoding="utf-8").read()

    plan = []
    for wid in sorted(col):
        pref = "Assets/Resources/Wares/%d/%d.prefab" % (wid, wid)
        if not os.path.exists(pref):
            print("跳过（无 prefab）", wid)
            continue
        text, blocks, go2tf, tf, renders = fa.parse_prefab(pref)
        M = renders[0]["M"] if renders else np.eye(4)
        V, N, T, uv, tri = base[col[wid]]
        # 世界 → 该节点局部（与花朵相同烘焙）
        Minv = np.linalg.inv(M)
        Vw = (np.hstack([V, np.ones((len(V), 1))]) @ Minv.T)[:, :3]
        NM = np.linalg.inv(M[:3, :3]).T
        Nw = N @ NM.T
        ln = np.linalg.norm(Nw, axis=1); ln[ln < 1e-9] = 1
        Nw = Nw / ln[:, None]
        Tw = T[:, :3] @ NM.T
        Tw = Tw - Nw * np.sum(Tw * Nw, axis=1)[:, None]
        lt = np.linalg.norm(Tw, axis=1); lt[lt < 1e-9] = 1
        Tw = Tw / lt[:, None]
        Tw = np.hstack([Tw, np.ones((len(Tw), 1))])
        plan.append(dict(wid=wid, color=col[wid], V=Vw, N=Nw, T=Tw, uv=uv, tri=tri, M=M))

    print("待处理商品 %d 个" % len(plan))
    if not apply:
        os.makedirs(os.path.join(WB, "preview_pot", "wares"), exist_ok=True)
        for p in plan[:8]:
            Vr = (np.hstack([p["V"], np.ones((len(p["V"]), 1))]) @ p["M"].T)[:, :3]
            Vgen = np.stack([Vr[:, 0], -Vr[:, 2], Vr[:, 1]], axis=1)
            Np = p["N"] @ p["M"][:3, :3].T
            Ngen = np.stack([Np[:, 0], -Np[:, 2], Np[:, 1]], axis=1)
            img = pot.render_preview(pot.make_texture(p["color"]), Vgen, Ngen, p["uv"], p["tri"])
            img.save(os.path.join(WB, "preview_pot", "wares", "w%d.png" % p["wid"]))
        print("预览已输出（未写入工程）")
        return

    # ---------- 原地写入网格字节（guid / meta 不动） ----------
    for p in plan:
        name = "Pot_%d" % p["wid"]
        yaml = pot.mesh_yaml(name, p["V"], p["N"], p["T"], p["uv"], p["tri"], tpl)
        path = OUT_MESH_GLOB.format(id=p["wid"])
        # 只改 m_Name 与顶点数据；文件名与 meta 保持不变，故所有引用无效化风险为零
        open(path, "w", encoding="utf-8", newline="\n").write(yaml)

    # ---------- 原地写入贴图字节（guid / meta 不动） ----------
    for i, k in enumerate(pot.KINDS):
        png = os.path.join(OUT_TEX_DIR, "flower_%d_%s.png" % (i, k["name"]))
        pot.make_texture(i, 256).save(png)
        print("贴图更新", png)

    print("完成：%d 个商品已换成盆栽幼苗网格" % len(plan))


if __name__ == "__main__":
    main()
