"""Post-processing of the SU2 runs: polars vs NeuralFoil/VLM, Cp, y+, tip vortex."""
import os, re, json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.tri as mtri
import wing_params as P

HERE = os.path.dirname(os.path.abspath(__file__))
CFD = os.path.join(HERE, "..", "cfd")
FIG = os.path.join(HERE, "..", "figures")
AERO = json.load(open(os.path.join(HERE, "..", "aero", "aero_results.json")))
C, B = P.CHORD, P.SPAN


def read_vtu(path, names):
    """Minimal reader for SU2's appended-raw VTU (UInt64 headers)."""
    raw = open(path, "rb").read()
    head, data = raw.split(b'<AppendedData encoding="raw">', 1)
    data = data[data.index(b"_") + 1:]
    arrays = {}
    for m in re.finditer(rb'<DataArray type="(\w+)" Name="(\w*)" NumberOfComponents= "(\d)" offset="(\d+)"', head):
        typ, name, nc, off = m.group(1).decode(), m.group(2).decode() or "Points", int(m.group(3)), int(m.group(4))
        if name not in names:
            continue
        n = int(np.frombuffer(data[off:off + 8], np.uint64)[0])
        dt = {"Float32": np.float32, "Int32": np.int32, "UInt8": np.uint8, "Float64": np.float64}[typ]
        a = np.frombuffer(data[off + 8: off + 8 + n], dt)
        arrays[name] = a.reshape(-1, nc) if nc > 1 else a
    return arrays


def fig_2d():
    p = os.path.join(CFD, "cfd2d.json")
    if not os.path.exists(p):
        return
    r = json.load(open(p))
    a = np.array(sorted(map(float, r))); key = lambda v: str(int(v))
    cl = np.array([r[key(v)]["CL"] for v in a]); cd = np.array([r[key(v)]["CD"] for v in a])
    pol = AERO["polar"][str(P.V_TEST)]
    fig, ax = plt.subplots(1, 3, figsize=(14, 4))
    ax[0].plot(pol["alpha"], pol["CL"], label="NeuralFoil"); ax[0].plot(a, cl, "ko", label="SU2 RANS SST-LM")
    ax[0].set_xlabel("alpha [deg]"); ax[0].set_ylabel("cl"); ax[0].grid(alpha=.3); ax[0].legend(fontsize=8)
    ax[0].set_xlim(-1, 12)
    ax[1].plot(pol["CD"], pol["CL"], label="NeuralFoil"); ax[1].plot(cd, cl, "ko", label="SU2 RANS SST-LM")
    ax[1].set_xlabel("cd"); ax[1].set_ylabel("cl"); ax[1].set_xlim(0, 0.06); ax[1].grid(alpha=.3); ax[1].legend(fontsize=8)
    # velocity field at the highest converged alpha
    amax = int(a.max()) if a.max() <= 8 else 8
    v = read_vtu(os.path.join(CFD, f"2d_a{amax}", "vol_solution.vtu"), {"Points", "connectivity", "offsets", "Velocity", "Y_Plus"})
    pts = v["Points"]; off = v["offsets"]; con = v["connectivity"]
    tris = []
    start = 0
    for o in off:
        cell = con[start:o]; start = o
        tris.append(cell[[0, 1, 2]])
        if len(cell) == 4:
            tris.append(cell[[0, 2, 3]])
    T = mtri.Triangulation(pts[:, 0] / C, pts[:, 1] / C, np.array(tris))
    U = np.linalg.norm(v["Velocity"][:, :2], axis=1)   # SU2 INC output is already V / V_inf
    tc = ax[2].tricontourf(T, U, levels=np.linspace(0, 1.5, 31), cmap="viridis", extend="max")
    xs = np.linspace(0, 1, 200); hs = P.naca4_sym(xs)
    xr = xs - 0.25; ar = 0.0   # mesh is in body axes; the free stream comes in at alpha
    for sg in (1, -1):
        ax[2].fill(0.25 + xr * np.cos(ar) - sg * hs * np.sin(ar), xr * np.sin(ar) + sg * hs * np.cos(ar), color="w")
    ax[2].set_xlim(-0.3, 1.6); ax[2].set_ylim(-0.45, 0.45); ax[2].set_aspect("equal")
    fig.colorbar(tc, ax=ax[2], label="|V| / V_inf", shrink=0.8)
    ax[2].set_title(f"SU2 speed |V|/V_inf, alpha = {amax} deg", fontsize=9)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "08_cfd2d.png"), dpi=160)
    # y+ on the wall
    s = np.genfromtxt(os.path.join(CFD, "2d_a4", "surface.csv"), delimiter=",", names=True)
    return dict(alpha=a.tolist(), cl=cl.tolist(), cd=cd.tolist())


def surface_cp(case):
    d = np.genfromtxt(os.path.join(CFD, case, "surface.csv"), delimiter=",", names=True)
    return d["x"], d["y"], d["z"], 2 * d["Pressure"]       # SU2 INC non-dimensional p = p/(rho V^2)


def fig_3d():
    p = os.path.join(CFD, "cfd3d.json")
    if not os.path.exists(p):
        return
    r = json.load(open(p))
    vlm = AERO["vlm_rigid"]
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.2))
    rig = sorted([(float(k.split("_a")[1]), v["CL"]) for k, v in r.items() if k.startswith("rigid") and "_h" not in k])
    ax[0].plot(vlm["alpha"], vlm["CL"], "k--", label="VLM (AeroSandbox)")
    ax[0].plot(*zip(*rig), "o", ms=8, label="SU2 3-D Euler, rigid")
    for k, mk, lab in [("ACT_TWIST45_a4", "s", "SU2, +-45 deg twist on"), ("ACT_UP_a4", "^", "SU2, bent up")]:
        if k in r:
            ax[0].plot(4, r[k]["CL"], mk, ms=8, label=lab)
    ax[0].set_xlabel("alpha [deg]"); ax[0].set_ylabel("CL (semi-span, S = 0.036 m^2)"); ax[0].grid(alpha=.3); ax[0].legend(fontsize=7)
    # chordwise Cp at 3 stations, rigid vs twisted
    for case, ls in [("3d_rigid_a4", "-"), ("3d_ACT_TWIST45_a4", "--")]:
        if not os.path.exists(os.path.join(CFD, case, "surface.csv")):
            continue
        x, y, z, cp = surface_cp(case)
        for yy, col in [(0.05, "C0"), (0.15, "C1"), (0.27, "C2")]:
            m = np.abs(y - yy) < 0.004
            ax[1].plot(x[m] / C, cp[m], ".", ms=2, color=col,
                       label=f"y = {yy*1e3:.0f} mm" + (" rigid" if ls == "-" else " twisted") if True else None,
                       alpha=1 if ls == "-" else 0.45, marker="." if ls == "-" else "x")
    ax[1].invert_yaxis(); ax[1].set_xlabel("x / c"); ax[1].set_ylabel("Cp"); ax[1].grid(alpha=.3)
    ax[1].legend(fontsize=6, markerscale=4, ncol=2); ax[1].set_title("Chordwise Cp, alpha 4 deg (dots rigid, x = +-45 twist)", fontsize=9)
    # upper-surface Cp map of the rigid wing
    x, y, z, cp = surface_cp("3d_rigid_a4")
    xs = np.clip(x / C, 0, 1)
    up = z > 0
    tc = ax[2].tricontourf(y[up] * 1e3, x[up] * 1e3, cp[up], levels=30, cmap="RdBu")
    fig.colorbar(tc, ax=ax[2], label="Cp (upper surface)")
    ax[2].set_xlabel("y [mm]"); ax[2].set_ylabel("x [mm]"); ax[2].invert_yaxis(); ax[2].set_aspect("equal")
    ax[2].set_title("Upper-surface Cp, rigid wing, alpha 4 deg", fontsize=9)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "09_cfd3d.png"), dpi=160)

    # tip vortex: cross-flow in a plane 1 chord behind the trailing edge
    v = read_vtu(os.path.join(CFD, "3d_rigid_a8" if os.path.exists(os.path.join(CFD, "3d_rigid_a8", "vol_solution.vtu"))
                              else "3d_rigid_a4", "vol_solution.vtu"), {"Points", "Velocity"})
    pts, vel = v["Points"], v["Velocity"]
    x0 = 1.5 * C
    m = (np.abs(pts[:, 0] - x0) < 0.008) & (pts[:, 1] > 0.5 * B) & (pts[:, 1] < 1.5 * B) & (np.abs(pts[:, 2]) < 0.3 * B)
    fig, ax = plt.subplots(figsize=(8, 4))
    cross = np.hypot(vel[m, 1], vel[m, 2])   # already V / V_inf
    T = mtri.Triangulation(pts[m, 1] * 1e3, pts[m, 2] * 1e3)
    tc = ax.tricontourf(T, cross, levels=30, cmap="magma")
    sel = np.random.default_rng(0).choice(np.where(m)[0], size=min(400, m.sum()), replace=False)
    ax.quiver(pts[sel, 1] * 1e3, pts[sel, 2] * 1e3, vel[sel, 1], vel[sel, 2], color="w", scale=4, width=0.003)
    ax.axvline(B * 1e3, color="c", ls=":", lw=1)
    fig.colorbar(tc, ax=ax, label="cross-flow |v,w| / V_inf")
    ax.set_xlabel("y [mm] (symmetry plane at 0, tip at 300)"); ax.set_ylabel("z [mm]"); ax.set_aspect("equal")
    ax.set_title(f"Tip vortex, plane x = {x0*1e3:.0f} mm (half a chord behind the TE), SU2 Euler", fontsize=9)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "10_cfd_tip_vortex.png"), dpi=160)
    return r


if __name__ == "__main__":
    print(fig_2d()); print(fig_3d())
