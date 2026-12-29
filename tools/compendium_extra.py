"""
Extra material for the compendium: one page per mode shape, per-run convergence plots, wall y+ along the airfoil,
2-D mesh statistics, VLM spanwise loading at every angle, and spanwise stress lines for every FEA case.
Writes figures/atlas/{M_,CV_,Y_,MESH_}*.png and figures/atlas/extra_info.json.
"""
import os, json, glob, csv
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import wing_params as P
import fea_wing as F
import cfd_plots as CP
import extra_plots as EP

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "figures", "atlas"); CFD = os.path.join(ROOT, "cfd")
m = np.load(os.path.join(F.RUN, "mesh.npz"))
nodes, X, Y, Z = m["nodes"], m["x"], m["y"], m["z"]
nx, ny, nz = len(X), len(Y), Z.shape[1]
nid = lambda i, j, k: i + nx * (k + nz * j)
eid = lambda i, j, k: 1 + i + (nx - 1) * (k + (nz - 1) * j)
info = {}


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=130, bbox_inches="tight"); plt.close(fig)


def modes():
    md = EP.read_frd_modes(os.path.join(F.RUN, "MODES.frd"))
    top = np.array([[nid(i, j, nz - 1) for i in range(nx)] for j in range(ny)])
    out = []
    for n, (f, U) in enumerate(md, 1):
        u = np.array([U[i + 1] for i in range(len(nodes))]); sc = 30 / np.abs(u).max()
        fig = plt.figure(figsize=(14, 8.5)); gs = fig.add_gridspec(2, 3)
        ax = fig.add_subplot(gs[0, :2], projection="3d")
        Pp = nodes + sc * u; quads, vals = [], []
        for j in range(ny - 1):
            for i in range(nx - 1):
                ids = [nid(i, j, nz - 1), nid(i + 1, j, nz - 1), nid(i + 1, j + 1, nz - 1), nid(i, j + 1, nz - 1)]
                quads.append(Pp[ids]); vals.append(u[ids, 2].mean())
        vals = np.array(vals); lim = np.abs(vals).max()
        ax.add_collection3d(Poly3DCollection(np.array(quads), facecolors=plt.cm.RdBu_r((vals / lim + 1) / 2), edgecolors="none"))
        ax.set_xlim(0, 120); ax.set_ylim(0, 300); ax.set_zlim(-45, 45); ax.set_box_aspect((120, 300, 90)); ax.view_init(22, -58)
        ax.set_title("Isometric (upper skin, normalised)", fontsize=9)
        ax = fig.add_subplot(gs[0, 2])
        W = u[top, 2] / np.abs(u[:, 2]).max()
        cs = ax.contourf(X, Y, W, 21, cmap="RdBu_r"); ax.contour(X, Y, W, [0], colors="k", linewidths=1)
        ax.set_aspect("equal"); ax.set_xlabel("x [mm]"); ax.set_ylabel("y [mm]"); ax.set_title("w/w_max, nodal lines in black", fontsize=9)
        fig.colorbar(cs, ax=ax, shrink=0.8)
        ax = fig.add_subplot(gs[1, 0])
        wmid = u[[nid(nx // 2, j, nz // 2) for j in range(ny)], 2]
        ax.plot(Y, wmid / np.abs(u[:, 2]).max()); ax.grid(alpha=.3); ax.set_xlabel("y [mm]"); ax.set_title("w at mid-chord along span", fontsize=9)
        ax = fig.add_subplot(gs[1, 1])
        x0, x1 = np.argmin(abs(X - 12)), np.argmin(abs(X - 96))
        tw = [np.degrees(np.arctan2(u[nid(x1, j, nz // 2), 2] - u[nid(x0, j, nz // 2), 2], X[x1] - X[x0])) for j in range(ny)]
        tw = np.array(tw) / max(np.abs(tw).max(), 1e-12)
        ax.plot(Y, tw, "C3"); ax.grid(alpha=.3); ax.set_xlabel("y [mm]"); ax.set_title("section rotation along span (normalised)", fontsize=9)
        ax = fig.add_subplot(gs[1, 2])
        for j, c in zip([ny // 3, 2 * ny // 3, ny - 1], ["C0", "C1", "C2"]):
            ax.plot(X, u[[nid(i, j, nz - 1) for i in range(nx)], 2] / np.abs(u[:, 2]).max(), c, label=f"y = {Y[j]:.0f}")
        ax.legend(fontsize=7); ax.grid(alpha=.3); ax.set_xlabel("x [mm]"); ax.set_title("chordwise shape at three stations", fontsize=9)
        bend = np.abs(wmid).max() / np.abs(u[:, 2]).max()
        rot = np.abs(np.array([u[nid(x1, j, nz // 2), 2] - u[nid(x0, j, nz // 2), 2] for j in range(ny)])).max() / np.abs(u[:, 2]).max()
        kind = "spanwise bending" if bend > 0.8 and rot < 0.5 else ("torsion-dominated" if rot > bend else "mixed bending / plate mode")
        fig.suptitle(f"Mode {n}: {f:.2f} Hz ({kind})", fontsize=12)
        save(fig, f"M_mode{n}.png")
        out.append(dict(n=n, f=f, kind=kind, mid_bend=float(bend), rot=float(rot)))
    info["modes"] = out


def hist(path):
    rows = list(csv.reader(open(path)))
    hdr = [h.strip().strip('"') for h in rows[0]]
    return hdr, np.array([[float(v) for v in r] for r in rows[1:]])


def convergence():
    runs = sorted(glob.glob(os.path.join(CFD, "2d_*")) + glob.glob(os.path.join(CFD, "3d_*")))
    for r in runs:
        h, d = hist(os.path.join(r, "history.csv"))
        it = d[:, h.index("Inner_Iter")]
        fig, ax = plt.subplots(1, 3, figsize=(14, 3.6))
        for k in h:
            if k.startswith("rms["):
                ax[0].plot(it, d[:, h.index(k)], lw=0.8, label=k)
        ax[0].legend(fontsize=6); ax[0].set_title("residuals (log10)", fontsize=9)
        ax[1].plot(it, d[:, h.index("CL")]); ax[1].set_title("CL", fontsize=9)
        if "CD" in h:
            ax[2].plot(it, d[:, h.index("CD")], "C1"); ax[2].set_title("CD (3-D Euler: numerical, not used)" if "3d_" in r else "CD", fontsize=9)
        n = len(it); lo = int(n * 0.5)
        for a in ax[1:]:
            a.grid(alpha=.3); a.set_xlabel("iteration")
        ax[0].grid(alpha=.3); ax[0].set_xlabel("iteration")
        fig.suptitle(f"Convergence history: {os.path.basename(r)}", fontsize=10)
        save(fig, f"CV_{os.path.basename(r)}.png")


def yplus_and_mesh():
    yp = {}
    fig, ax = plt.subplots(1, 2, figsize=(14, 4))
    for a in [0, 2, 4, 6, 8, 10]:
        v = CP.read_vtu(os.path.join(CFD, f"2d_a{a}", "vol_solution.vtu"), {"Points", "Y_Plus"})
        w = v["Y_Plus"] > 0
        x, y = v["Points"][w, 0] / P.CHORD, v["Points"][w, 1] / P.CHORD
        y_ = v["Y_Plus"][w]; up = y >= 0; o = np.argsort(x[up])
        ax[0].plot(x[up][o], y_[up][o], lw=0.8, label=f"{a}°")
        yp[a] = dict(mean=float(y_.mean()), max=float(y_.max()), p95=float(np.percentile(y_, 95)), n=int(w.sum()))
    ax[0].set_xlabel("x/c"); ax[0].set_ylabel("y+ (upper surface)"); ax[0].grid(alpha=.3); ax[0].legend(fontsize=7)
    ax[0].set_title("Wall y+ of the first cell along the upper surface", fontsize=9)
    pts, el = EP.read_su2_2d(os.path.join(CFD, "af2d.su2"))
    ar, area = [], []
    for e in el:
        q = pts[e]; L = np.linalg.norm(np.roll(q, -1, 0) - q, axis=1)
        ar.append(L.max() / max(L.min(), 1e-15))
        area.append(0.5 * abs(np.dot(q[:, 0], np.roll(q[:, 1], -1)) - np.dot(q[:, 1], np.roll(q[:, 0], -1))))
    ar, area = np.array(ar), np.array(area)
    ax[1].hist(np.log10(ar), 60, color="C2"); ax[1].set_xlabel("log10(edge aspect ratio)"); ax[1].set_ylabel("cells")
    ax[1].set_title(f"2-D mesh: cell edge aspect ratio (max {ar.max():.0f}, median {np.median(ar):.2f})", fontsize=9)
    save(fig, "MESH_2d_quality.png")
    info["yplus"] = yp
    info["mesh2d"] = dict(cells=len(el), quads=int(sum(len(e) == 4 for e in el)), tris=int(sum(len(e) == 3 for e in el)),
                          points=len(pts), ar_max=float(ar.max()), ar_median=float(np.median(ar)),
                          area_min_m2=float(area.min()), area_max_m2=float(area.max()))


def vlm_span():
    import aero_wing as A
    pl = A.wing((None, 1), (None, 1)); q = 0.5 * P.RHO * P.V_TEST ** 2
    bins = np.linspace(0, P.SPAN, 13); yc_ = 0.5 * (bins[1:] + bins[:-1]); res = {}
    for a in range(-2, 11):
        an, _ = A.vlm(pl, float(a))
        Fz = np.array(an.forces_geometry)[:, 2]; yc = np.array(an.vortex_centers)[:, 1]
        res[a] = [float(Fz[(yc >= a0) & (yc < a1)].sum() / (q * P.CHORD * (a1 - a0))) for a0, a1 in zip(bins[:-1], bins[1:])]
    info["vlm_span"] = dict(y_mm=(yc_ * 1e3).tolist(), cl=res)


def stress_lines():
    xs = [np.argmin(abs(X - v)) for v in (20, 54, 90)]
    out = {}
    for case in ["VAL_TIP", "ACT_UP", "ACT_TWIST", "ACT_TWIST30", "ACT_TWIST45", "ACT_TWIST45_UP", "AERO_ULT"]:
        U, S, _ = F.read_dat(os.path.join(F.RUN, case + ".dat"))
        em, syy = {}, {}
        for k, a in S.items():
            ids = a[:, 0].astype(int); uq, inv = np.unique(ids, return_inverse=True)
            em.update(dict(zip(uq, np.bincount(inv, F.vm(a[:, 1:])) / np.bincount(inv))))
            if k == "CFRP":
                syy.update(dict(zip(uq, np.bincount(inv, a[:, 2]) / np.bincount(inv))))
        rows = []
        for j in range(0, ny - 1, 2):
            r = [float(0.5 * (Y[j] + Y[j + 1]))]
            r += [float(syy.get(eid(i, j, 5), np.nan)) for i in xs]
            r.append(float(max(em.get(eid(i, j, k), 0) for i in range(nx - 1) for k in (2, 3, 6, 7))))
            r.append(float(max(em.get(eid(i, j, k), 0) for i in range(nx - 1) for k in (1, 8))))
            rows.append(r)
        out[case] = rows
        print(case, flush=True)
    info["stress_lines"] = dict(x_mm=[float(X[i]) for i in xs], rows=out)


if __name__ == "__main__":
    for f in (modes, convergence, yplus_and_mesh, vlm_span, stress_lines):
        f(); print(f.__name__, "ok", flush=True)
    json.dump(info, open(os.path.join(OUT, "extra_info.json"), "w"), indent=1)
