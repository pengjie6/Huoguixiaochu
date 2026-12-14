# -*- coding: utf-8 -*-
"""彩块逐光消碎：把货架 47 个商品从盆栽网格换成琉璃彩块网格。

最小改动原则（与 pot_apply.py 完全一致，只换几何来源）：
- 原地替换 47 个 Flower_<id>.asset 的顶点字节（文件名 / guid / meta 不变）
- 原地替换 6 张 flower_<i>_<name>.png 的像素（文件名 / guid / meta 不变）
- prefab / 材质 / .meta / .unity / 代码逻辑一律不动
- 6 色映射沿用 flower_apply.color_map()，玩法零影响
"""
import os
import sys
import importlib.util
import numpy as np

ROOT = r"D:/unitystudy/project/huoguixiaochu"
os.chdir(ROOT)
WB = os.path.join(ROOT, ".workbuddy")


def load(name, alias):
    spec = importlib.util.spec_from_file_location(alias, os.path.join(WB, name))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


crystal = load("crystal3d.py", "crystal3d")
fa = load("flower_apply.py", "flower_apply")

TEMPLATE_MESH = "Assets/Mesh/Cream_jatl5h.asset"
OUT_MESH_GLOB = "Assets/Mesh/Flower_{id}.asset"
OUT_TEX_DIR = "Assets/Textures/Flower"
TARGET_H = 1.85


def build_base():
    """生成 6 套父空间标准琉璃彩块：底尖 y=0.01，水平居中，高 = TARGET_H。"""
    base = []
    for i in range(len(crystal.KINDS)):
        v, nrm, tan, uv, tri = crystal.build_gem(i)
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
        out = os.path.join(WB, "preview_gem", "wares")
        os.makedirs(out, exist_ok=True)
        for p in plan[:8]:
            Vr = (np.hstack([p["V"], np.ones((len(p["V"]), 1))]) @ p["M"].T)[:, :3]
            Vgen = np.stack([Vr[:, 0], -Vr[:, 2], Vr[:, 1]], axis=1)
            Np = p["N"] @ p["M"][:3, :3].T
            Ngen = np.stack([Np[:, 0], -Np[:, 2], Np[:, 1]], axis=1)
            img = crystal.render_preview(crystal.make_texture(p["color"]), Vgen, Ngen, p["uv"], p["tri"])
            img.save(os.path.join(out, "w%d.png" % p["wid"]))
        print("预览已输出（未写入工程）")
        return

    # ---------- 原地写入网格字节（guid / meta 不动） ----------
    for p in plan:
        name = "Gem_%d" % p["wid"]
        yaml = crystal.mesh_yaml(name, p["V"], p["N"], p["T"], p["uv"], p["tri"], tpl)
        path = OUT_MESH_GLOB.format(id=p["wid"])
        open(path, "w", encoding="utf-8", newline="\n").write(yaml)

    # ---------- 原地写入贴图字节（guid / meta 不动） ----------
    for i, k in enumerate(crystal.KINDS):
        png = os.path.join(OUT_TEX_DIR, "flower_%d_%s.png" % (i, k["name"]))
        crystal.make_texture(i, 256).save(png)
        print("贴图更新", png)

    print("完成：%d 个商品已换成琉璃彩块网格" % len(plan))


if __name__ == "__main__":
    main()
