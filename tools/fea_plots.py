"""Post-processing of the CalculiX results: deformed shapes, span lines, stress maps."""
import os, json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import fea_wing as F
import wing_params as P

FIG = os.path.join(F.HERE, "..", "figures")
m = np.load(os.path.join(F.RUN, "mesh.npz"))
nodes, elems, x, y, z = m["nodes"], m["elems"], m["x"], m["y"], m["z"]
nx, ny, nz = len(x), len(y), z.shape[1]
nid = lambda i, j, k: 1 + i + nx * (k + nz * j)
eid = lambda i, j, k: 1 + i + (nx - 1) * (k + (nz - 1) * j)
R = json.load(open(os.path.join(F.RUN, "fea_results.json")))


def load(case):
    U, S, _ = F.read_dat(os.path.join(F.RUN, case + ".dat"))
    u = np.array([U[i + 1] for i in range(len(nodes))])
    return u, S


def elem_mean(S):
    out = {}
    for k, a in S.items():
        ids = a[:, 0].astype(int)
        vmv = F.vm(a[:, 1:])
        uniq, inv = np.unique(ids, return_inverse=True)
        out[k] = dict(zip(uniq, np.bincount(inv, vmv) / np.bincount(inv)))
        out[k + "_syy"] = dict(zip(uniq, np.bincount(inv, a[:, 2]) / np.bincount(inv)))
    return out


def surface_quads(u, scale):
    """Upper and lower skin quads of the deformed wing."""
    P3 = nodes + scale * u
    quads, vals = [], []
    for k in (0, nz - 1):
        for j in range(ny - 1):
            for i in range(nx - 1):
                ids = [nid(i, j, k), nid(i + 1, j, k), nid(i + 1, j + 1, k), nid(i, j + 1, k)]
                quads.append(P3[np.array(ids) - 1]); vals.append(u[np.array(ids) - 1, 2].mean())
    return np.array(quads), np.array(vals)


def fig_deformed():
    cases = [("ACT_UP", "3 upper actuators on", 3), ("ACT_TWIST", "Twist, chordwise pairs (obvious layout)", 3),
             ("ACT_TWIST45", "Twist, +-45 deg diagonal actuators", 3), ("AERO_ULT", f"Ultimate air load {R['AERO_ULT']['lift_N']:.2f} N", 1)]
    fig = plt.figure(figsize=(13, 9))
    for n, (c, title, sc) in enumerate(cases, 1):
        if c not in R:
            continue
        u, _ = load(c)
        q, v = surface_quads(u, sc)
        ax = fig.add_subplot(2, 2, n, projection="3d")
        lim = np.abs(v).max()
        cm = plt.cm.RdBu_r((v / lim + 1) / 2)
        ax.add_collection3d(Poly3DCollection(q, facecolors=cm, edgecolors="none"))
        ax.plot([0, F.C], [0, 0], [0, 0], "k", lw=2)
        ax.set_xlim(0, 120); ax.set_ylim(0, 300); ax.set_zlim(-60, 60); ax.set_box_aspect((120, 300, 120))
        ax.view_init(18, -60); ax.set_xlabel("x [mm]"); ax.set_ylabel("y [mm]"); ax.set_zlabel("z [mm]")
        r = R[c]
        ax.set_title(f"{title}\ntip {r['tip_mm']:+.2f} mm, twist {r['tip_twist_deg']:+.2f} deg"
                     f"  (shape x{sc})", fontsize=9)
        sm = plt.cm.ScalarMappable(cmap="RdBu_r", norm=plt.Normalize(-lim, lim))
        fig.colorbar(sm, ax=ax, shrink=0.55, pad=0.08, label="uz [mm]")
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "03_fea_deformed.png"), dpi=150)


def fig_span():
    import beam_trade as BT
    fig, ax = plt.subplots(1, 2, figsize=(12, 4))
    labels = {"ACT_UP": "Bend up (3 upper actuators)", "ACT_TWIST": "Twist: chordwise pairs",
              "ACT_TWIST30": "Twist: +-30 deg diagonal", "ACT_TWIST45": "Twist: +-45 deg diagonal",
              "AERO_ULT": "Ultimate air load"}
    for c, lab in labels.items():
        if c not in R:
            continue
        ax[0].plot(R[c]["span_y"], R[c]["span_w"], label=lab)
        ax[1].plot(R[c]["span_y"], R[c]["span_twist"], label=lab)
    # beam theory overlay for actuation
    EI = BT.section(P.STIFF_T)[0] * 1e6
    _, M, k = BT.actuation_tip(P.STIFF_T)
    yy = np.linspace(0, 300, 200); y0, y1 = P.ACTR_Y0 * 1e3, P.ACTR_Y1 * 1e3
    kap = M * 1e3 / EI
    th = np.where(yy < y0, 0, np.where(yy < y1, kap * (yy - y0), kap * (y1 - y0)))
    w = np.cumsum(th) * (yy[1] - yy[0])
    ax[0].plot(yy, w, "k:", label="Beam theory, bend up")
    ax[0].set_xlabel("Span y [mm]"); ax[0].set_ylabel("Deflection w [mm]"); ax[0].grid(alpha=.3); ax[0].legend(fontsize=7)
    ax[1].set_xlabel("Span y [mm]"); ax[1].set_ylabel("Twist [deg] (+ nose up)"); ax[1].grid(alpha=.3); ax[1].legend(fontsize=7)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "04_fea_span.png"), dpi=160)


def fig_stress():
    fig, ax = plt.subplots(2, 1, figsize=(10, 7))
    for a, (c, title) in zip(ax, [("AERO_ULT", "CFRP stiffener, upper ply: spanwise stress, ultimate air load"),
                                  ("ACT_UP", "CFRP stiffener, upper ply: spanwise stress, 3 upper actuators on")]):
        _, S = load(c)
        em = elem_mean(S)["CFRP_syy"]
        G = np.full((ny - 1, nx - 1), np.nan)
        for j in range(ny - 1):
            for i in range(nx - 1):
                G[j, i] = em.get(eid(i, j, 5), np.nan)
        lim = np.nanmax(np.abs(G))
        pc = a.pcolormesh(y, x, G.T, cmap="RdBu_r", vmin=-lim, vmax=lim, shading="flat")
        fig.colorbar(pc, ax=a, label="sigma_yy [MPa]")
        a.set_xlabel("Span y [mm]"); a.set_ylabel("Chord x [mm]"); a.set_title(title, fontsize=9)
        a.set_ylim(P.STIFF_X0 * 1e3 - 3, P.STIFF_X1 * 1e3 + 3); a.invert_yaxis()
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "05_fea_stress.png"), dpi=160)


def bond_shear():
    """Peak foam shear next to the strips (adhesive / bond-line demand)."""
    out = {}
    for c in ("ACT_UP", "ACT_TWIST45"):
        if c not in R:
            continue
        _, S = load(c)
        a = S["FOAM"]
        ids = a[:, 0].astype(int)
        tau = np.sqrt(a[:, 4] ** 2 + a[:, 5] ** 2 + a[:, 6] ** 2)
        out[c] = float(tau.max())
    return out


if __name__ == "__main__":
    fig_deformed(); fig_span(); fig_stress()
    print("peak foam shear [MPa]:", bond_shear())
