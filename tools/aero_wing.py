"""
Aerodynamics of the ribless morphing wing.

1. Section polars: NeuralFoil (NACA 0012, Re at V_TEST and V_MAX)
2. 3-D wing: AeroSandbox vortex-lattice method (VLM), full span 2 x 0.30 m
3. Morphing authority: FEA shapes -> VLM (bending, chordwise-pair twist,
   +-45 deg diagonal twist), symmetric and one-side (roll control)
4. Static aeroelasticity: lift -> FEA twist (linear, from AERO_ULT) -> VLM,
   iterated over airspeed -> lift effectiveness and divergence speed
"""
import os, json, warnings
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import aerosandbox as asb
import wing_params as P

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "..", "figures")
OUT = os.path.join(HERE, "..", "aero")
C, B = P.CHORD, P.SPAN
X_EA = 0.45 * C
AF = asb.Airfoil("naca0012")
FEA = json.load(open(os.path.join(HERE, "..", "fea", "fea_results.json")))
NS = 13


def fea_shape(case, scale=1.0):
    if case is None:
        return (lambda y: 0.0), (lambda y: 0.0)
    r = FEA[case]
    y = np.array(r["span_y"]) / 1e3
    w = np.array(r["span_w"]) / 1e3 * scale; t = np.array(r["span_twist"]) * scale
    return (lambda yy: float(np.interp(abs(yy), y, w))), (lambda yy: float(np.interp(abs(yy), y, t)))


def wing(right=(None, 1.0), left=(None, 1.0), extra_twist=None):
    """Full-span wing; each side gets its own FEA shape (case, scale)."""
    wr, tr = fea_shape(*right); wl, tl = fea_shape(*left)
    xs = []
    for y in np.concatenate([-np.linspace(B, 0, NS)[:-1], np.linspace(0, B, NS)]):
        wf, tf = (wr, tr) if y >= 0 else (wl, tl)
        th = tf(y) + (extra_twist(abs(y)) if extra_twist else 0.0)
        a = np.radians(th)
        x_le = X_EA - X_EA * np.cos(a); z_le = X_EA * np.sin(a) + wf(y)
        xs.append(asb.WingXSec(xyz_le=[x_le, y, z_le], chord=C, twist=th, airfoil=AF))
    return asb.Airplane(wings=[asb.Wing(xsecs=xs, symmetric=False)], s_ref=2 * P.AREA, c_ref=C, b_ref=2 * B)


def vlm(plane, alpha, V=P.V_TEST):
    a = asb.VortexLatticeMethod(plane, asb.OperatingPoint(velocity=V, alpha=alpha),
                                spanwise_resolution=6, chordwise_resolution=8,
                                spanwise_spacing_function=np.linspace)
    r = a.run()
    return a, {k: float(np.asarray(r[k]).ravel()[0]) for k in ("CL", "CD", "Cl", "Cm")}


def strip_lift(analysis):
    """Spanwise lift per unit span on the right half [N/m] from VLM panel forces."""
    F = np.array(analysis.forces_geometry)[:, 2] if np.ndim(analysis.forces_geometry) == 2 else None
    yc = np.array(analysis.vortex_centers[:, 1])
    return yc, np.array(analysis.forces_geometry)[:, 2]


def main():
    os.makedirs(OUT, exist_ok=True)
    res = {}
    # ---------------- 1. section polars
    al = np.linspace(-4, 16, 41)
    pol = {}
    for V in (P.V_TEST, P.V_MAX):
        Re = P.RHO * V * C / P.MU
        r = AF.get_aero_from_neuralfoil(alpha_deg=al, Re=Re, model_size="xlarge")
        pol[V] = {k: np.asarray(r[k]) for k in ("CL", "CD", "CM", "analysis_confidence")}
        i = np.argmax(pol[V]["CL"])
        print(f"NeuralFoil V={V} Re={Re:,.0f}: CLmax {pol[V]['CL'][i]:.3f} at {al[i]:.1f} deg, "
              f"CDmin {pol[V]['CD'].min():.4f}, (L/D)max {np.max(pol[V]['CL']/pol[V]['CD']):.1f}")
    res["polar"] = {str(V): {"alpha": al.tolist(), **{k: v.tolist() for k, v in d.items()}} for V, d in pol.items()}

    # ---------------- 2. rigid wing VLM sweep
    base = wing()
    alphas = np.arange(-2, 11, 1.0)   # linear VLM: kept below 2-D stall
    cl3, cdi = [], []
    for a in alphas:
        _, r = vlm(base, a); cl3.append(r["CL"]); cdi.append(r["CD"])
    cl3, cdi = np.array(cl3), np.array(cdi)
    CLa = np.polyfit(np.radians(alphas[:7]), cl3[:7], 1)[0]
    AR = (2 * B) ** 2 / (2 * P.AREA)
    e = np.mean(cl3[4:] ** 2 / (np.pi * AR * cdi[4:]))
    print(f"VLM rigid: CL_alpha {CLa:.3f} /rad (AR {AR:.1f}), span efficiency e = {e:.3f}")
    res["vlm_rigid"] = dict(alpha=alphas.tolist(), CL=cl3.tolist(), CDi=cdi.tolist(), CLa=CLa, e=e, AR=AR)
    # combine with 2-D profile drag (strip approx) for wing polar
    # profile drag taken from the 2-D polar at the same section lift (pre-stall branch)
    ist = np.argmax(pol[P.V_TEST]["CL"]); i0 = np.argmin(abs(al))
    cd0 = np.interp(np.abs(cl3), pol[P.V_TEST]["CL"][i0:ist + 1], pol[P.V_TEST]["CD"][i0:ist + 1])
    res["vlm_rigid"]["CD_total"] = (cdi + cd0).tolist()
    # max load the wing can lift aerodynamically (stall-limited) vs speed
    clmax3d = 0.9 * max(pol[P.V_TEST]["CL"])          # 3-D CLmax ~ 0.9 x 2-D for straight wing
    res["clmax3d"] = clmax3d

    # ---------------- 3. morphing authority at alpha = 4 deg
    a0 = 4.0
    _, r0 = vlm(base, a0)
    rows = []
    for case, label in [("ACT_UP", "Bend up (3 upper strips)"),
                        ("ACT_TWIST", "Twist: chordwise pairs (obvious layout)"),
                        ("ACT_TWIST30", "Twist: +-30 deg diagonal strips"),
                        ("ACT_TWIST45", "Twist: +-45 deg diagonal strips")]:
        if case not in FEA:
            continue
        _, rs = vlm(wing((case, 1), (case, 1)), a0)         # both sides
        _, ra = vlm(wing((case, 1), (case, -1)), a0)        # antisymmetric -> roll
        tip_tw = FEA[case]["tip_twist_deg"]
        CLp = -CLa / 6                                        # rectangular-wing roll damping
        pb2V = -ra["Cl"] / CLp
        p = pb2V * 2 * P.V_TEST / (2 * B)
        rows.append(dict(case=case, label=label, tip_mm=FEA[case]["tip_mm"], tip_twist=tip_tw,
                         dCL_sym=rs["CL"] - r0["CL"], Cl_roll=ra["Cl"], pb2V=pb2V, roll_rate_dps=np.degrees(p)))
        print(f"{label:42s} tip {FEA[case]['tip_mm']:6.2f} mm, twist {tip_tw:5.2f} deg, dCL {rs['CL']-r0['CL']:+.4f}, "
              f"Cl_roll {ra['Cl']:+.5f}, roll rate {np.degrees(p):5.1f} deg/s")
    res["morph"] = rows

    # ---------------- 4. static aeroelasticity (twist feedback)
    ult = FEA["AERO_ULT"]["lift_N"]
    y_f = np.array(FEA["AERO_ULT"]["span_y"]) / 1e3
    tw_ult = np.array(FEA["AERO_ULT"]["span_twist"])     # deg at ult lift (semi-span)
    w_ult = np.array(FEA["AERO_ULT"]["span_w"]) / 1e3
    speeds = np.array([4, 6, 8, 10, 12, 15, 20, 25, 30, 40, 50, 60])
    eff, twt, tipw = [], [], []
    for V in speeds:
        _, rr = vlm(base, a0, V)
        Lrig = rr["CL"] * 0.5 * P.RHO * V**2 * 2 * P.AREA / 2      # semi-span lift
        L = Lrig
        for it in range(40):
            s = L / ult
            pl = wing(extra_twist=lambda yy: float(np.interp(yy, y_f, tw_ult * s)))
            _, rf = vlm(pl, a0, V)
            Ln = rf["CL"] * 0.5 * P.RHO * V**2 * P.AREA
            if abs(Ln - L) < 1e-4 * abs(L) or Ln > 50 * Lrig:
                L = Ln; break
            L = Ln
        eff.append(L / Lrig); twt.append(tw_ult[-1] * L / ult); tipw.append(w_ult[-1] * L / ult * 1e3)
    eff = np.array(eff)
    # divergence: L/Lrig = 1/(1 - q/qD)  ->  fit qD
    q = 0.5 * P.RHO * speeds**2
    m = eff > 1.0001
    qD = np.median(q[m] / (1 - 1 / eff[m])) if m.any() else np.inf
    VD = np.sqrt(2 * qD / P.RHO)
    print(f"Static aeroelastic: lift effectiveness at {P.V_MAX} m/s = {np.interp(P.V_MAX, speeds, eff):.4f}; "
          f"divergence q_D = {qD:.0f} Pa -> V_D = {VD:.1f} m/s")
    res["aeroelastic"] = dict(V=speeds.tolist(), eff=eff.tolist(), tip_twist=twt, tip_w_mm=tipw, qD=qD, VD=VD)

    # how much it can carry: stall-limited vs structural capacity vs speed
    Vs = np.linspace(4, 30, 60)
    L_aero = clmax3d * 0.5 * P.RHO * Vs**2 * P.AREA
    cap = ult * (P.MAT["cfrp"][3] / 1e6) / FEA["AERO_ULT"]["cfrp_vm_max"] / P.SF_ULT  # limit-load capacity [N]
    res["capacity"] = dict(struct_limit_N=cap, V=Vs.tolist(), L_stall=L_aero.tolist())
    print(f"Structural limit-load capacity (CFRP stress, FS 1.5): {cap:.1f} N per semi-span "
          f"-> reached by stall-limited lift at V = {np.sqrt(cap/(clmax3d*0.5*P.RHO*P.AREA)):.1f} m/s")
    json.dump(res, open(os.path.join(OUT, "aero_results.json"), "w"), indent=1, default=float)

    # ---------------- figures
    fig, ax = plt.subplots(1, 3, figsize=(13, 3.8))
    for V, d in pol.items():
        ax[0].plot(al, d["CL"], label=f"2-D NeuralFoil, Re {P.RHO*V*C/P.MU/1e3:.0f}k")
        ax[1].plot(d["CD"], d["CL"], label=f"Re {P.RHO*V*C/P.MU/1e3:.0f}k")
    ax[0].plot(alphas, cl3, "k--", label="3-D wing, VLM (AR 5)")
    ax[0].set_xlabel("alpha [deg]"); ax[0].set_ylabel("CL"); ax[0].legend(fontsize=7); ax[0].grid(alpha=.3)
    ax[1].plot(np.array(res["vlm_rigid"]["CD_total"]), cl3, "k--", label="3-D wing (VLM CDi + 2-D CD0)")
    ax[1].set_xlabel("CD"); ax[1].set_ylabel("CL"); ax[1].legend(fontsize=7); ax[1].grid(alpha=.3)
    ax[2].plot(al, pol[P.V_TEST]["CL"] / pol[P.V_TEST]["CD"], label="2-D section")
    ax[2].plot(alphas, cl3 / np.array(res["vlm_rigid"]["CD_total"]), "k--", label="3-D wing")
    ax[2].set_xlabel("alpha [deg]"); ax[2].set_ylabel("L/D"); ax[2].legend(fontsize=7); ax[2].grid(alpha=.3)
    fig.suptitle(f"NACA 0012 wing aerodynamics at V = {P.V_TEST:g} m/s", fontsize=10)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "06_aero_polars.png"), dpi=160)

    fig, ax = plt.subplots(1, 2, figsize=(11, 3.8))
    ax[0].plot(speeds, eff, "o-"); ax[0].axvline(P.V_MAX, color="k", ls=":", lw=1)
    ax[0].set_xlabel("Airspeed [m/s]"); ax[0].set_ylabel("Lift effectiveness  L_flex / L_rigid")
    ax[0].set_title(f"Static aeroelasticity at alpha = {a0:g} deg (V_D = {VD:.0f} m/s)", fontsize=10); ax[0].grid(alpha=.3)
    ax[1].plot(Vs, L_aero, label="Max aerodynamic lift (stall, CLmax 3-D)")
    ax[1].axhline(cap, color="r", ls="--", label="Structural limit capacity (CFRP, FS 1.5)")
    ax[1].axhline(P.limit_lift(), color="g", ls=":", label=f"Design limit load ({P.limit_lift():.1f} N)")
    ax[1].set_xlabel("Airspeed [m/s]"); ax[1].set_ylabel("Semi-span lift [N]"); ax[1].set_yscale("log")
    ax[1].legend(fontsize=7); ax[1].grid(alpha=.3); ax[1].set_title("How much can it carry?", fontsize=10)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "07_aeroelastic_capacity.png"), dpi=160)


if __name__ == "__main__":
    main()
