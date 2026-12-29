"""
Figure atlas for the compendium (figures/atlas/):
  geometry drawings, per-part CAD renders, one FEA sheet per load case,
  one 2-D CFD field sheet per angle, one 3-D pressure sheet per CFD case.
"""
import os, json, glob, struct
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.tri as mtri
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import wing_params as P
import fea_wing as F
import cfd_plots as CP

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
OUT = os.path.join(ROOT, "figures", "atlas"); os.makedirs(OUT, exist_ok=True)
CFD = os.path.join(ROOT, "cfd")
C, B = P.CHORD * 1e3, P.SPAN * 1e3     # mm
m = np.load(os.path.join(F.RUN, "mesh.npz"))
nodes, X, Y, Z = m["nodes"], m["x"], m["y"], m["z"]
nx, ny, nz = len(X), len(Y), Z.shape[1]
nid = lambda i, j, k: i + nx * (k + nz * j)                 # 0-based
eid = lambda i, j, k: 1 + i + (nx - 1) * (k + (nz - 1) * j)
FR = json.load(open(os.path.join(F.RUN, "fea_results.json")))


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=140, bbox_inches="tight"); plt.close(fig)


# ------------------------------------------------------------------ geometry
def dim(ax, p0, p1, txt, off=(0, 0), fs=7):
    ax.annotate("", p0, p1, arrowprops=dict(arrowstyle="<->", lw=0.6))
    ax.text((p0[0] + p1[0]) / 2 + off[0], (p0[1] + p1[1]) / 2 + off[1], txt, ha="center", va="center", fontsize=fs,
            bbox=dict(fc="w", ec="none", pad=0.5))


def geometry():
    xs = np.linspace(0, 1, 400); h = P.naca4_sym(xs) * C
    # G1 plan view
    fig, ax = plt.subplots(figsize=(11, 5.2))
    ax.add_patch(plt.Rectangle((0, 0), B, C, fc="#f4efd9", ec="k"))
    ax.add_patch(plt.Rectangle((0, P.STIFF_X0 * 1e3), B - 5, (P.STIFF_X1 - P.STIFF_X0) * 1e3, fc="none", ec="k", ls="--", lw=1))
    for xc in P.ACTR_PAIRS_XC:
        ax.add_patch(plt.Rectangle((P.ACTR_Y0 * 1e3, xc * C - 10), (P.ACTR_Y1 - P.ACTR_Y0) * 1e3, 20, fc="#e4572e", alpha=.6, ec="k"))
        ax.text(150, xc * C, f"Actuator pair, x/c = {xc:.1f}", ha="center", va="center", fontsize=7)
    ax.plot([-5, B + 5], [0.25 * C] * 2, "b-.", lw=0.6); ax.text(B - 3, 0.25 * C - 2, "c/4", color="b", fontsize=7, ha="right")
    ax.plot([-5, B + 5], [0.45 * C] * 2, "g-.", lw=0.6); ax.text(B - 3, 0.45 * C - 2, "stiffener centroid 0.45c", color="g", fontsize=7, ha="right")
    ax.add_patch(plt.Rectangle((-25, -10), 25, C + 20, fc="#bbbbbb", ec="k", hatch="///"))
    ax.text(-12.5, C / 2, "root clamp", rotation=90, ha="center", va="center", fontsize=7)
    dim(ax, (0, -18), (B, -18), f"semi-span b = {B:.0f}")
    dim(ax, (B + 42, 0), (B + 42, C), f"c = {C:.0f}", off=(0, 0))
    dim(ax, (P.ACTR_Y0 * 1e3, C + 8), (P.ACTR_Y1 * 1e3, C + 8), f"strip length {(P.ACTR_Y1-P.ACTR_Y0)*1e3:.0f}")
    dim(ax, (0, C + 8), (P.ACTR_Y0 * 1e3, C + 8), "15", off=(0, 4))
    dim(ax, (B + 15, P.STIFF_X0 * 1e3), (B + 15, P.STIFF_X1 * 1e3), f"stiffener {P.STIFF_X0*1e3:.0f}–{P.STIFF_X1*1e3:.0f}", off=(0, 0))
    ax.set_xlim(-35, B + 55); ax.set_ylim(C + 20, -28); ax.set_aspect("equal")
    ax.set_xlabel("y (span) [mm]"); ax.set_ylabel("x (chord) [mm]")
    ax.set_title("Drawing G-1: plan view, dimensions in mm (stiffener dashed, strips red; upper and lower strips coincide in plan)", fontsize=9)
    save(fig, "G1_plan_view.png")
    # G2 section
    fig, ax = plt.subplots(figsize=(11, 3.6))
    ax.fill(np.r_[xs, xs[::-1]] * C, np.r_[h, -h[::-1]], fc="#f4efd9", ec="k")
    ax.add_patch(plt.Rectangle((P.STIFF_X0 * 1e3, -0.5), (P.STIFF_X1 - P.STIFF_X0) * 1e3, 1.0, fc="k"))
    for xc in P.ACTR_PAIRS_XC:
        xx = np.linspace(xc * C - 10, xc * C + 10, 50); hh = P.naca4_sym(xx / C) * C
        for sg in (1, -1):
            o, i = sg * (hh - P.ACTR_GAP * 1e3), sg * (hh - P.ACTR_GAP * 1e3 - P.ACTR_THK * 1e3)
            ax.fill(np.r_[xx, xx[::-1]], np.r_[o, i[::-1]], fc="#e4572e", ec="k", lw=0.5)
        arm = P.actuator_arm(xc) * 1e3
        ax.annotate("", (xc * C, 0), (xc * C, arm), arrowprops=dict(arrowstyle="<->", lw=0.5, color="b"))
        ax.text(xc * C + 1.5, arm / 2, f"h={arm:.2f}", fontsize=6.5, color="b")
    dim(ax, (0, -10), (C, -10), f"chord {C:.0f} mm")
    ax.text(118, 5, "t_max = 14.4 mm at 0.30c", fontsize=7, ha="right")
    ax.set_aspect("equal"); ax.set_xlim(-5, 125); ax.set_ylim(-13, 9); ax.set_xlabel("x [mm]"); ax.set_ylabel("z [mm]")
    ax.set_title(f"Drawing G-2: section A-A (any y between 15 and 285 mm). Stiffener {P.STIFF_T*1e3:.1f} mm; strips "
                 f"{P.ACTR_THK*1e3:.1f} mm thick, {P.ACTR_GAP*1e3:.1f} mm below the skin; h = lever arm to the mid-plane", fontsize=8.5)
    save(fig, "G2_section.png")
    # G3 parts
    stls = sorted(glob.glob(os.path.join(ROOT, "cad", "*.stl")))
    fig = plt.figure(figsize=(15, 14))
    for n, f in enumerate(stls, 1):
        tri = read_stl(f) * 1e3
        ax = fig.add_subplot(3, 3, n, projection="3d")
        col = (0.9, 0.85, 0.7) if "foam" in f else (0.2, 0.2, 0.2) if "stiff" in f else (0.6, 0.6, 0.65) if "clamp" in f else (0.9, 0.35, 0.2)
        ax.add_collection3d(Poly3DCollection(tri, facecolors=col, edgecolors="none", alpha=0.9))
        lo, hi = tri.reshape(-1, 3).min(0), tri.reshape(-1, 3).max(0)
        ax.set_xlim(lo[0], hi[0] + 1e-3); ax.set_ylim(lo[1], hi[1] + 1e-3); ax.set_zlim(lo[2] - 2, hi[2] + 2)
        ax.set_box_aspect(np.maximum(hi - lo, [1, 1, 6]), zoom=1.35); ax.view_init(28, -50)
        ax.set_title(f"{os.path.basename(f)[:-4]}\n{len(tri):,} facets, {lo[0]:.0f}–{hi[0]:.0f} × {lo[1]:.0f}–{hi[1]:.0f} × {lo[2]:.1f}–{hi[2]:.1f} mm", fontsize=7)
        ax.tick_params(labelsize=5)
    fig.suptitle("Drawing G-3: every CAD part (from the STL export of cad/ribless_wing.step), bounding boxes in mm", fontsize=10)
    save(fig, "G3_parts.png")
    # G4 airfoil + mesh trims
    fig, ax = plt.subplots(figsize=(11, 3))
    ax.plot(xs * C, h, "k", xs * C, -h, "k")
    ax.plot(X, Z[:, -1], "r.", ms=2, label="FEA surface nodes (LE at 0.5 mm, TE trim at 0.98c)")
    ax.plot(X, Z[:, 0], "r.", ms=2)
    ax.set_aspect("equal"); ax.legend(fontsize=7); ax.set_xlabel("x [mm]"); ax.set_ylabel("z [mm]")
    ax.set_title("Drawing G-4: NACA 0012 outer mould line and the FEA mesh boundary", fontsize=9)
    save(fig, "G4_airfoil_fea_boundary.png")


def read_stl(path):
    data = open(path, "rb").read()
    if data[:5] == b"solid" and b"facet" in data[:400]:
        v = np.array([list(map(float, l.split()[1:])) for l in data.decode().splitlines() if l.strip().startswith("vertex")])
        return v.reshape(-1, 3, 3)
    n = struct.unpack("<I", data[80:84])[0]
    return np.frombuffer(data[84:84 + 50 * n], dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))["v"].reshape(-1, 3, 3).astype(float)


# ------------------------------------------------------------------ FEA sheets
CASES = {"VAL_TIP": "1 N tip load on the stiffener (verification)", "ACT_UP": "3 upper actuators at full voltage",
         "ACT_DOWN": "3 lower actuators at full voltage", "ACT_TWIST": "chordwise-pair twist (front up, rear down)",
         "ACT_TWIST30": "±30° diagonal actuators, all 6", "ACT_TWIST45": "±45° diagonal actuators, all 6",
         "ACT_TWIST45_UP": "+45° upper diagonal actuators only", "AERO_ULT": "ultimate air load 4.76 N"}


def fea_sheet(case):
    U, S, _ = F.read_dat(os.path.join(F.RUN, case + ".dat"))
    u = np.array([U[i + 1] for i in range(len(nodes))])
    em = {}
    for k, a in S.items():
        ids = a[:, 0].astype(int); uq, inv = np.unique(ids, return_inverse=True)
        em.update(dict(zip(uq, np.bincount(inv, F.vm(a[:, 1:])) / np.bincount(inv))))
    fig = plt.figure(figsize=(14, 10.5)); gs = fig.add_gridspec(3, 2, height_ratios=[1, 1, 1.05])
    # w on upper skin
    ax = fig.add_subplot(gs[0, 0])
    top = np.array([[nid(i, j, nz - 1) for i in range(nx)] for j in range(ny)])
    W = u[top, 2]
    cs = ax.contourf(Y, X, W.T, 30, cmap="viridis"); fig.colorbar(cs, ax=ax, label="w [mm]")
    ax.set_title("Vertical displacement w of the upper skin", fontsize=9); ax.invert_yaxis(); ax.set_xlabel("y [mm]"); ax.set_ylabel("x [mm]")
    # CFRP upper ply vM
    ax = fig.add_subplot(gs[0, 1])
    k = 5; V = np.full((ny - 1, nx - 1), np.nan)
    for j in range(ny - 1):
        for i in range(nx - 1):
            V[j, i] = em.get(eid(i, j, k), np.nan)
    pc = ax.pcolormesh(Y, X, V.T, cmap="inferno", shading="flat"); fig.colorbar(pc, ax=ax, label="σ_vM [MPa]")
    ax.set_title("von Mises stress, upper CFRP element layer (white = foam, no stiffener)", fontsize=9)
    ax.invert_yaxis(); ax.set_xlabel("y [mm]"); ax.set_ylabel("x [mm]")
    # section of foam stress at the most loaded station
    cfrp_ids = set(S["CFRP"][:, 0].astype(int)) if "CFRP" in S else set()
    jj = int(np.nanargmax([max(em.get(eid(i, j, kk), 0) for i in range(nx - 1) for kk in (2, 3, 6, 7)) for j in range(ny - 1)]))
    ax = fig.add_subplot(gs[1, :])
    vals, polys = [], []
    for kk in range(nz - 1):
        for i in range(nx - 1):
            polys.append([[X[i], Z[i, kk]], [X[i + 1], Z[i + 1, kk]], [X[i + 1], Z[i + 1, kk + 1]], [X[i], Z[i, kk + 1]]])
            vals.append(np.nan if eid(i, jj, kk) in cfrp_ids else em.get(eid(i, jj, kk), np.nan))
    from matplotlib.collections import PolyCollection
    vals = np.array(vals); lim = np.nanpercentile(vals, 99)
    pcol = PolyCollection(polys, array=np.clip(vals, 0, lim), cmap="magma", edgecolors="none")
    pcol.cmap.set_bad("#9a9a9a")
    ax.add_collection(pcol); fig.colorbar(pcol, ax=ax, label="σ_vM foam / actuator [MPa]")
    ax.set_xlim(0, 120); ax.set_ylim(-8, 8); ax.set_aspect("equal")
    ax.set_title(f"Section at y = {0.5*(Y[jj]+Y[jj+1]):.1f} mm (station with the highest foam stress): von Mises in foam and actuators (CFRP plate in grey)", fontsize=9)
    # deformed sections
    ax = fig.add_subplot(gs[2, 0])
    mag = 3.0 if "ACT" in case else 1.0
    for j, c in zip(np.linspace(0, ny - 1, 6).astype(int), plt.cm.viridis(np.linspace(0, 1, 6))):
        ring = [nid(i, j, nz - 1) for i in range(nx)] + [nid(i, j, 0) for i in range(nx - 1, -1, -1)]
        p = nodes[ring] + mag * u[ring]
        ax.plot(p[:, 0], p[:, 2], color=c, lw=1, label=f"y = {Y[j]:.0f}")
    ax.set_aspect("equal"); ax.legend(fontsize=6, ncol=2); ax.set_xlabel("x [mm]"); ax.set_ylabel("z [mm]")
    ax.set_title(f"Deformed sections (×{mag:g})", fontsize=9)
    ax = fig.add_subplot(gs[2, 1])
    r = FR.get(case, {})
    if "span_y" in r:
        ax.plot(r["span_y"], r["span_w"], "C0"); ax.set_ylabel("w at stiffener [mm]", color="C0")
        a2 = ax.twinx(); a2.plot(r["span_y"], r["span_twist"], "C3"); a2.set_ylabel("twist [°]", color="C3")
    else:
        ax.plot(Y, u[[nid(nx // 2, j, nz // 2) for j in range(ny)], 2]); ax.set_ylabel("w [mm]")
    ax.set_xlabel("y [mm]"); ax.grid(alpha=.3); ax.set_title("Spanwise deflection and twist", fontsize=9)
    fig.suptitle(f"FEA sheet {case}: {CASES[case]}", fontsize=11)
    save(fig, f"F_{case}.png")
    return dict(max_u=float(np.abs(u).max()), section_y=float(0.5 * (Y[jj] + Y[jj + 1])))


# ------------------------------------------------------------------ 2-D CFD sheets
def cfd2d_sheet(a):
    v = CP.read_vtu(os.path.join(CFD, f"2d_a{a}", "vol_solution.vtu"), {"Points", "connectivity", "offsets", "Velocity", "Pressure", "Eddy_Viscosity", "Y_Plus"})
    pts = v["Points"]; off = v["offsets"]; con = v["connectivity"]; tris = []; s0 = 0
    for o in off:
        cell = con[s0:o]; s0 = o; tris.append(cell[[0, 1, 2]])
        if len(cell) == 4:
            tris.append(cell[[0, 2, 3]])
    T = mtri.Triangulation(pts[:, 0] / P.CHORD, pts[:, 1] / P.CHORD, np.array(tris))
    Uv = np.linalg.norm(v["Velocity"][:, :2], axis=1); cp = 2 * v["Pressure"]
    xs = np.linspace(0, 1, 200); hs = P.naca4_sym(xs)
    fig, ax = plt.subplots(2, 2, figsize=(14, 8.5))
    spec = [(ax[0, 0], Uv, np.linspace(0, 1.6, 33), "viridis", "|V|/V∞", (-0.3, 1.6), (-0.45, 0.45)),
            (ax[0, 1], cp, np.linspace(-2.2, 1, 33), "RdBu_r", "Cp", (-0.3, 1.6), (-0.45, 0.45)),
            (ax[1, 0], Uv, np.linspace(0, 1.6, 33), "viridis", "|V|/V∞ (trailing-edge zoom)", (0.6, 1.25), (-0.15, 0.15))]
    for a_, f_, lv, cm, lab, xl, yl in spec:
        tc = a_.tricontourf(T, f_, levels=lv, cmap=cm, extend="both"); fig.colorbar(tc, ax=a_, label=lab, shrink=0.85)
        for sg in (1, -1):
            a_.fill(xs, sg * hs, color="w")
        a_.set_xlim(*xl); a_.set_ylim(*yl); a_.set_aspect("equal"); a_.set_title(lab, fontsize=9)
    if "Eddy_Viscosity" in v:
        nu = v["Eddy_Viscosity"] / P.MU
        tc = ax[1, 1].tricontourf(T, nu, levels=30, cmap="cividis"); fig.colorbar(tc, ax=ax[1, 1], label="μ_t / μ", shrink=0.85)
        for sg in (1, -1):
            ax[1, 1].fill(xs, sg * hs, color="w")
        ax[1, 1].set_xlim(-0.3, 2.5); ax[1, 1].set_ylim(-0.5, 0.5); ax[1, 1].set_aspect("equal")
        ax[1, 1].set_title("Eddy-viscosity ratio (turbulent wake)", fontsize=9)
    fig.suptitle(f"2-D SU2 RANS SST-LM field sheet, α = {a}° (free stream at α, mesh in body axes), Re 81k", fontsize=11)
    save(fig, f"C2_a{a}.png")


# ------------------------------------------------------------------ 3-D CFD sheets
def cfd3d_sheet(run):
    d = np.genfromtxt(os.path.join(CFD, run, "surface.csv"), delimiter=",", names=True)
    x, y, z, cp = d["x"] * 1e3, d["y"] * 1e3, d["z"] * 1e3, 2 * d["Pressure"]
    xc = np.clip(x / C, 0, 1); zc_mean = np.zeros_like(z)
    up = z > np.interp(y, *[np.unique(y)] * 2) * 0  # placeholder replaced below
    # upper/lower by the local camber line: average z of the section
    yb = np.round(y / 3) * 3
    for v_ in np.unique(yb):
        mm = yb == v_; o = np.argsort(x[mm]); xx, zz = x[mm][o], z[mm][o]
        zc_mean[np.where(mm)[0][o]] = np.convolve(zz, np.ones(15) / 15, "same")
    up = z > zc_mean
    fig = plt.figure(figsize=(14, 9.5)); gs = fig.add_gridspec(2, 3)
    for n, (sel, t) in enumerate([(up, "upper surface"), (~up, "lower surface")]):
        ax = fig.add_subplot(gs[0, n * 1 + (0 if n == 0 else 0):n + 1]) if False else fig.add_subplot(gs[0, n])
        tc = ax.tricontourf(y[sel], x[sel], cp[sel], levels=np.linspace(-1.6, 1, 27), cmap="RdBu_r", extend="both")
        ax.invert_yaxis(); ax.set_aspect("equal"); ax.set_title(f"Cp, {t}", fontsize=9); ax.set_xlabel("y [mm]"); ax.set_ylabel("x [mm]")
    fig.colorbar(tc, ax=ax, shrink=0.8, label="Cp")
    ax = fig.add_subplot(gs[0, 2])
    dcp = []
    st = np.linspace(15, 290, 12)
    for yy in st:
        mm = np.abs(y - yy) < 4
        xs_, cps, ups = x[mm], cp[mm], up[mm]
        i1, i2 = np.argsort(xs_[ups]), np.argsort(xs_[~ups])
        dcp.append((np.trapezoid(cps[~ups][i2], xs_[~ups][i2]) - np.trapezoid(cps[ups][i1], xs_[ups][i1])) / C)
    ax.plot(st, dcp, "o-"); ax.grid(alpha=.3); ax.set_xlabel("y [mm]"); ax.set_ylabel("c_n(y)"); ax.set_title("Section normal-force coefficient", fontsize=9)
    ax = fig.add_subplot(gs[1, :])
    for yy, c in zip([30, 90, 150, 210, 260, 290], plt.cm.viridis(np.linspace(0, 1, 6))):
        mm = np.abs(y - yy) < 2.5
        ax.plot(x[mm] / C, cp[mm], ".", ms=2.5, color=c, label=f"y = {yy} mm ({yy/B:.2f} b)")
    ax.invert_yaxis(); ax.grid(alpha=.3); ax.legend(fontsize=7, markerscale=4); ax.set_xlabel("x / c"); ax.set_ylabel("Cp")
    ax.set_title("Chordwise Cp at six spanwise stations", fontsize=9)
    fig.suptitle(f"3-D SU2 Euler pressure sheet: {run}", fontsize=11)
    save(fig, f"C3_{run}.png")
    return dict(st=st.tolist(), cn=[float(v_) for v_ in dcp])


if __name__ == "__main__":
    import sys
    if "geom" in sys.argv:
        geometry(); [fea_sheet(c) for c in CASES]; raise SystemExit
    geometry(); print("geometry ok", flush=True)
    info = {"fea": {}, "c3": {}}
    for c in CASES:
        info["fea"][c] = fea_sheet(c); print(c, flush=True)
    for a in [0, 2, 4, 6, 8, 10]:
        cfd2d_sheet(a); print("2d", a, flush=True)
    for r in sorted(os.path.basename(p) for p in glob.glob(os.path.join(CFD, "3d_*"))):
        info["c3"][r] = cfd3d_sheet(r); print(r, flush=True)
    json.dump(info, open(os.path.join(OUT, "atlas_info.json"), "w"), indent=1)
