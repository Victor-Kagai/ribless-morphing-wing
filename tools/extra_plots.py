"""
Supplementary figures for the detailed reports:
 11 FEA mesh            12 FEA mode shapes          13 2-D CFD mesh
 14 2-D Cp, all alpha   15 CFD convergence          16 3-D surface mesh
 17 spanwise loading    18 TE mesh-sensitivity      19 morphing authority
"""
import os, json, glob, csv
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import wing_params as P

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
FIG = os.path.join(ROOT, "figures"); CFD = os.path.join(ROOT, "cfd"); FEAD = os.path.join(ROOT, "fea")
C, B = P.CHORD, P.SPAN
AE = json.load(open(os.path.join(ROOT, "aero", "aero_results.json")))
FR = json.load(open(os.path.join(FEAD, "fea_results.json")))
m = np.load(os.path.join(FEAD, "mesh.npz"))
nodes, elems, X, Y, Z = m["nodes"], m["elems"], m["x"], m["y"], m["z"]
nx, ny, nz = len(X), len(Y), Z.shape[1]
nid = lambda i, j, k: 1 + i + nx * (k + nz * j)


def save(fig, name):
    fig.tight_layout(); fig.savefig(os.path.join(FIG, name), dpi=160); plt.close(fig)


# ---------------------------------------------------------------- 11 FEA mesh
def fea_mesh():
    fig, ax = plt.subplots(2, 1, figsize=(11, 6.5), gridspec_kw=dict(height_ratios=[1, 1.6]))
    # section at mid-span, coloured by material
    j = ny // 2
    cols = {"CFRP": "#333333", "FOAM": "#e8e2c8", "ACTR": "#e4572e"}
    import fea_wing as F
    _, _, eset, _, _ = F.build_mesh()
    mat = {}
    for k in ("CFRP", "FOAM", "ACTR"):
        for e in eset[k]:
            mat[e] = k
    eid = lambda i, jj, k: 1 + i + (nx - 1) * (k + (nz - 1) * jj)
    for k in range(nz - 1):
        for i in range(nx - 1):
            q = np.array([[X[i], Z[i, k]], [X[i + 1], Z[i + 1, k]], [X[i + 1], Z[i + 1, k + 1]], [X[i], Z[i, k + 1]]])
            ax[0].fill(q[:, 0], q[:, 1], facecolor=cols[mat[eid(i, j, k)]], edgecolor="k", lw=0.25)
    ax[0].set_aspect("equal"); ax[0].set_xlabel("x [mm]"); ax[0].set_ylabel("z [mm]")
    ax[0].set_title(f"FEA section mesh at y = {Y[j]:.0f} mm: 10 layers through thickness "
                    "(black CFRP, red actuators, cream foam)", fontsize=9)
    # plan view of the upper ply / strips
    for jj in range(ny - 1):
        for i in range(nx - 1):
            k = 8
            c = cols[mat[eid(i, jj, k)]]
            ax[1].fill([Y[jj], Y[jj + 1], Y[jj + 1], Y[jj]], [X[i], X[i], X[i + 1], X[i + 1]], facecolor=c, edgecolor="k", lw=0.2)
    ax[1].set_xlabel("y [mm]"); ax[1].set_ylabel("x [mm]"); ax[1].invert_yaxis(); ax[1].set_aspect("equal")
    ax[1].set_title(f"Plan view of the upper actuator layer: {nx-1} x {ny-1} elements per layer, "
                    f"{len(elems):,} C3D8I elements in total", fontsize=9)
    save(fig, "11_fea_mesh.png")


# ---------------------------------------------------------------- 12 mode shapes
def read_frd_modes(path):
    modes, cur, freq = [], None, None
    for line in open(path):
        if line.startswith("  100CL"):
            freq = float(line[12:25])
        elif line.startswith(" -4  DISP"):
            cur = {}
        elif cur is not None and line.startswith(" -1"):
            cur[int(line[3:13])] = [float(line[13 + 12 * q: 25 + 12 * q]) for q in range(3)]
        elif cur is not None and line.startswith(" -3"):
            modes.append((freq, cur)); cur = None
    return modes


def mode_shapes():
    modes = read_frd_modes(os.path.join(FEAD, "MODES.frd"))
    fig = plt.figure(figsize=(14, 7.5))
    for n, (f, U) in enumerate(modes[:6], 1):
        u = np.array([U[i + 1] for i in range(len(nodes))])
        sc = 25 / np.abs(u).max()
        Pp = nodes + sc * u
        quads, vals = [], []
        k = nz - 1
        for j in range(ny - 1):
            for i in range(nx - 1):
                ids = np.array([nid(i, j, k), nid(i + 1, j, k), nid(i + 1, j + 1, k), nid(i, j + 1, k)]) - 1
                quads.append(Pp[ids]); vals.append(u[ids, 2].mean() * sc)
        vals = np.array(vals); lim = np.abs(vals).max()
        ax = fig.add_subplot(2, 3, n, projection="3d")
        ax.add_collection3d(Poly3DCollection(np.array(quads), facecolors=plt.cm.RdBu_r((vals / lim + 1) / 2), edgecolors="none"))
        ax.set_xlim(0, 120); ax.set_ylim(0, 300); ax.set_zlim(-40, 40); ax.set_box_aspect((120, 300, 80))
        ax.view_init(20, -60); ax.set_xticks([]); ax.set_yticks([]); ax.set_zticks([])
        ax.set_title(f"Mode {n}: {f:.1f} Hz", fontsize=10)
    fig.suptitle("Natural mode shapes (upper skin, normalised), CalculiX *FREQUENCY", fontsize=11)
    save(fig, "12_fea_mode_shapes.png")
    return [f for f, _ in modes]


# ---------------------------------------------------------------- 13 2-D mesh
def read_su2_2d(path):
    lines = open(path).read().split("\n")
    i = 0; elems = []; pts = []
    while i < len(lines):
        L = lines[i]
        if L.startswith("NELEM="):
            n = int(L.split("=")[1]); elems = [list(map(int, lines[i + 1 + q].split()[1:-1])) for q in range(n)]; i += n
        elif L.startswith("NPOIN="):
            n = int(L.split("=")[1].split()[0]); pts = np.array([list(map(float, lines[i + 1 + q].split()[:2])) for q in range(n)]); i += n
        i += 1
    return pts, elems


def mesh2d_fig():
    pts, el = read_su2_2d(os.path.join(CFD, "af2d.su2"))
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.6))
    views = [((-2.5, 3.5), (-2.5, 2.5), "Whole domain (circle radius 25 c)"),
             ((-0.03, 0.12), (-0.06, 0.06), "Leading edge: quad boundary layer"),
             ((0.94, 1.03), (-0.035, 0.035), "Trailing edge: fan of quads")]
    from matplotlib.collections import PolyCollection
    polys = [pts[e] / C for e in el]
    for a, (xl, yl, t) in zip(ax, views):
        a.add_collection(PolyCollection(polys, facecolors="none", edgecolors="k", linewidths=0.15))
        a.set_xlim(*xl); a.set_ylim(*yl); a.set_aspect("equal"); a.set_title(t, fontsize=9); a.set_xlabel("x / c")
    fig.suptitle(f"2-D CFD mesh: {len(el):,} cells ({sum(len(e)==4 for e in el):,} quads), first cell 20 um", fontsize=10)
    save(fig, "13_cfd2d_mesh.png")


# ---------------------------------------------------------------- 14 2-D Cp
def cp2d():
    fig, ax = plt.subplots(figsize=(8, 5))
    for a in [0, 2, 4, 6, 8, 10]:
        d = np.genfromtxt(os.path.join(CFD, f"2d_a{a}", "surface.csv"), delimiter=",", names=True)
        ax.plot(d["x"] / C, 2 * d["Pressure"], ".", ms=2, label=f"alpha {a} deg")
    ax.invert_yaxis(); ax.set_xlabel("x / c"); ax.set_ylabel("Cp"); ax.grid(alpha=.3); ax.legend(markerscale=5, fontsize=8)
    ax.set_title("2-D SU2 RANS (SST-LM) surface pressure, Re 81k; the kink on the upper surface is the laminar separation bubble", fontsize=8)
    save(fig, "14_cfd2d_cp.png")


# ---------------------------------------------------------------- 15 convergence
def convergence():
    fig, ax = plt.subplots(2, 2, figsize=(13, 7))
    def hist(path):
        rows = list(csv.reader(open(path)))
        hdr = [h.strip().strip('"') for h in rows[0]]
        a = np.array([[float(v) for v in r] for r in rows[1:]])
        return hdr, a
    for a in [0, 2, 4, 6, 8, 10]:
        h, d = hist(os.path.join(CFD, f"2d_a{a}", "history.csv"))
        ax[0, 0].plot(d[:, h.index("Inner_Iter")], d[:, h.index("rms[P]")], lw=0.8, label=f"{a} deg")
        ax[0, 1].plot(d[:, h.index("Inner_Iter")], d[:, h.index("CL")], lw=0.8, label=f"{a} deg")
    for case in sorted(glob.glob(os.path.join(CFD, "3d_*"))):
        h, d = hist(os.path.join(case, "history.csv"))
        lab = os.path.basename(case)[3:]
        ax[1, 0].plot(d[:, h.index("Inner_Iter")], d[:, h.index("rms[P]")], lw=0.8, label=lab)
        ax[1, 1].plot(d[:, h.index("Inner_Iter")], d[:, h.index("CL")], lw=0.8, label=lab)
    ax[0, 0].set_title("2-D RANS: pressure residual", fontsize=9); ax[0, 1].set_title("2-D RANS: lift coefficient", fontsize=9)
    ax[1, 0].set_title("3-D Euler: pressure residual (stop at -11)", fontsize=9); ax[1, 1].set_title("3-D Euler: lift coefficient", fontsize=9)
    for a in ax.flat:
        a.grid(alpha=.3); a.set_xlabel("iteration"); a.legend(fontsize=6)
    ax[0, 1].set_ylim(-0.1, 1.0); ax[1, 1].set_ylim(-0.1, 0.7)
    save(fig, "15_cfd_convergence.png")


# ---------------------------------------------------------------- 16 3-D surface mesh
def surface_mesh():
    path = os.path.join(CFD, "3d_rigid_a4", "wing3d.su2")
    pts = None; tris = []
    with open(path) as f:
        lines = iter(f)
        marker = None
        for L in lines:
            if L.startswith("NPOIN="):
                n = int(L.split("=")[1].split()[0]); pts = np.array([list(map(float, next(lines).split()[:3])) for _ in range(n)])
            elif L.startswith("MARKER_TAG="):
                marker = L.split("=")[1].strip()
            elif L.startswith("MARKER_ELEMS=") and marker == "wing":
                n = int(L.split("=")[1]); tris = [list(map(int, next(lines).split()[1:4])) for _ in range(n)]
    T = pts[np.array(tris)] * 1e3
    up = T[:, :, 2].mean(axis=1) > 0
    from matplotlib.collections import PolyCollection
    fig, ax = plt.subplots(1, 2, figsize=(14, 5), gridspec_kw=dict(width_ratios=[2.2, 1]))
    for a, (xl, yl, title) in zip(ax, [((0, 300), (0, 120), "Upper surface, plan view"),
                                        ((240, 300), (-2, 30), "Zoom: leading edge at the tip (1.2 mm cells)")]):
        a.add_collection(PolyCollection(T[up][:, :, [1, 0]], facecolors=(0.85, 0.9, 0.97), edgecolors="k", linewidths=0.12))
        a.set_xlim(*xl); a.set_ylim(*yl); a.invert_yaxis(); a.set_aspect("equal")
        a.set_xlabel("y [mm]"); a.set_ylabel("x [mm]"); a.set_title(title, fontsize=9)
    fig.suptitle(f"3-D CFD wing surface mesh: {len(tris):,} triangles, refined at LE and TE (1.9 M tetrahedra in the volume)", fontsize=10)
    save(fig, "16_cfd3d_surface_mesh.png")


# ---------------------------------------------------------------- 17/18 spanwise loading
def sectional_cn(case_dir, stations):
    d = np.genfromtxt(os.path.join(case_dir, "surface.csv"), delimiter=",", names=True)
    x, y, z, cp = d["x"], d["y"], d["z"], 2 * d["Pressure"]
    out = []
    for yy in stations:
        mm = np.abs(y - yy) < 0.004
        xs, zs, cps = x[mm], z[mm], cp[mm]
        o = np.argsort(xs)
        zc = np.interp(xs, xs[o], np.convolve(zs[o], np.ones(15) / 15, "same"))
        up = zs > zc
        integ = lambda xa, ca: np.trapezoid(ca[np.argsort(xa)], np.sort(xa))
        out.append((integ(xs[~up], cps[~up]) - integ(xs[up], cps[up])) / C)
    return np.array(out)


def spanwise():
    st = np.linspace(0.02, 0.29, 14)
    import aerosandbox as asb
    import aero_wing as A
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.3))
    for case, lab, col in [("rigid", "rigid", "C0"), ("ACT_TWIST45", "+-45 deg twist", "C1"), ("ACT_UP", "bent up", "C2")]:
        cn = sectional_cn(os.path.join(CFD, f"3d_{case}_a4"), st)
        ax[0].plot(st * 1e3, cn, "o", color=col, label=f"SU2 Euler, {lab}")
        sh = None if case == "rigid" else (case, 1)
        pl = A.wing(sh or (None, 1), sh or (None, 1))
        an, _ = A.vlm(pl, 4.0)
        F = np.array(an.forces_geometry); yc = np.array(an.vortex_centers)[:, 1]
        q = 0.5 * P.RHO * P.V_TEST**2
        bins = np.linspace(0, B, 13); cc = []
        for a0, a1 in zip(bins[:-1], bins[1:]):
            sel = (yc >= a0) & (yc < a1)
            cc.append(F[sel, 2].sum() / (q * C * (a1 - a0)))
        ax[0].plot(0.5 * (bins[1:] + bins[:-1]) * 1e3, cc, "-", color=col, label=f"VLM, {lab}")
    ax[0].set_xlabel("y [mm]"); ax[0].set_ylabel("section lift coefficient c_l(y)"); ax[0].grid(alpha=.3)
    ax[0].legend(fontsize=7); ax[0].set_title("Spanwise loading at alpha 4 deg", fontsize=9)
    # TE refinement evidence
    for case, lab, mk in [("rigid", "rigid", "o"), ("ACT_UP", "bent up", "^")]:
        old = sectional_cn(os.path.join(CFD, "old_coarse_te", f"3d_{case}_a4"), st)
        new = sectional_cn(os.path.join(CFD, f"3d_{case}_a4"), st)
        ax[1].plot(st * 1e3, old, mk + "--", mfc="none", label=f"coarse TE (0.9 M cells), {lab}")
        ax[1].plot(st * 1e3, new, mk + "-", label=f"refined TE (1.9 M cells), {lab}")
    ax[1].set_xlabel("y [mm]"); ax[1].set_ylabel("section lift coefficient"); ax[1].grid(alpha=.3); ax[1].legend(fontsize=7)
    ax[1].set_title("Mesh sensitivity: with a coarse TE the identical root sections disagree", fontsize=9)
    save(fig, "17_spanwise_loading_and_mesh_sensitivity.png")


# ---------------------------------------------------------------- 19 morphing bar chart
def morph_bars():
    rows = AE["morph"]
    lab = ["Bend up", "Chordwise pairs", "+-30 deg diagonal", "+-45 deg diagonal"]
    fig, ax = plt.subplots(1, 3, figsize=(13, 3.6))
    ax[0].bar(lab, [r["tip_mm"] for r in rows], color="C0"); ax[0].set_ylabel("tip deflection [mm]")
    ax[1].bar(lab, [r["tip_twist"] for r in rows], color="C1"); ax[1].set_ylabel("tip twist [deg]")
    ax[2].bar(lab, [abs(r["roll_rate_dps"]) for r in rows], color="C2"); ax[2].set_ylabel("steady roll rate [deg/s] @10 m/s")
    for a in ax:
        a.tick_params(axis="x", rotation=20, labelsize=8); a.grid(alpha=.3, axis="y")
    fig.suptitle("Morphing authority of each actuator layout (FEA shape -> VLM)", fontsize=10)
    save(fig, "19_morphing_authority.png")


if __name__ == "__main__":
    for f in (fea_mesh, mode_shapes, mesh2d_fig, cp2d, convergence, surface_mesh, spanwise, morph_bars):
        print(f.__name__, f() or "ok", flush=True)
