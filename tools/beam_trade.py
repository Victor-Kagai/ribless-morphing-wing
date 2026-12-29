"""
Hand-calculation trade study (Euler-Bernoulli composite beam) used to size the
CFRP stiffener before the 3-D FEA. Also serves as the FEA cross-check.
"""
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import wing_params as P

L = P.SPAN


def section(t_s):
    """Return EI [N m^2] of the composite section and the pieces."""
    Es = P.MAT["cfrp"][0]
    ws = P.STIFF_X1 - P.STIFF_X0
    EI_s = Es * ws * t_s**3 / 12
    # foam: airfoil second moment minus the plate slot, by strip integration
    x = np.linspace(0, P.CHORD, 2001)
    h = P.naca4_sym(x / P.CHORD) * P.CHORD
    I_foam = np.trapezoid(2 * h**3 / 3, x)
    EI_f = P.MAT["foam"][0] * I_foam
    # actuator strips (6 of them) as parallel-axis layers
    EI_h = sum(2 * P.ACTR_E * P.ACTR_AREA * P.actuator_arm(xc) ** 2 for xc in P.ACTR_PAIRS_XC)
    return EI_s + EI_f + EI_h, EI_s, EI_f, EI_h


def actuation_tip(t_s, n_upper=3, eps=P.ACTR_FREE_STRAIN):
    """Tip deflection when n_upper strips (upper side) are fully on."""
    EI = section(t_s)[0]
    M = sum(P.ACTR_E * P.ACTR_AREA * eps * P.actuator_arm(xc) for xc in P.ACTR_PAIRS_XC[:n_upper])
    k = M / EI
    y0, y1 = P.ACTR_Y0, P.ACTR_Y1
    return k * ((L - y0) ** 2 - (L - y1) ** 2) / 2, M, k


def aero_tip(t_s, lift):
    """Uniform spanwise lift: tip deflection, root moment, stiffener stress."""
    EI = section(t_s)[0]
    w = lift / L
    d = w * L**4 / (8 * EI)
    M = w * L**2 / 2
    sigma = P.MAT["cfrp"][0] * (M / EI) * t_s / 2
    return d, M, sigma


if __name__ == "__main__":
    Lim = P.limit_lift()
    Ult = P.SF_ULT * Lim
    ts = np.linspace(0.4e-3, 1.6e-3, 61)
    act = np.array([actuation_tip(t)[0] for t in ts])
    aer = np.array([aero_tip(t, Lim)[0] for t in ts])
    sig = np.array([aero_tip(t, Ult)[2] for t in ts])

    print(f"limit lift {Lim:.2f} N  ultimate {Ult:.2f} N")
    print(" t[mm]  EI[Nm2]  act_tip[mm]  aero_tip_lim[mm]  sigma_ult[MPa]  ratio")
    for t in [0.5e-3, 0.6e-3, 0.8e-3, 1.0e-3, 1.2e-3, 1.5e-3]:
        EI = section(t)[0]
        a = actuation_tip(t)[0]; d, M, s = aero_tip(t, Ult)
        print(f" {t*1e3:4.1f}  {EI:7.3f}  {a*1e3:9.1f}  {aero_tip(t, Lim)[0]*1e3:12.1f}"
              f"  {s/1e6:12.1f}  {a/aero_tip(t, Lim)[0]:6.2f}")
    t0 = P.STIFF_T
    EI, EIs, EIf, EIh = section(t0)
    print(f"\nbaseline t={t0*1e3} mm: EI={EI:.3f} (plate {EIs:.3f}, foam {EIf:.4f}, actuators {EIh:.4f})")
    a, M, k = actuation_tip(t0)
    print(f"  3 upper actuators: M={M*1e3:.1f} N mm, curvature {k:.3f} 1/m, tip {a*1e3:.1f} mm")
    d, Mr, s = aero_tip(t0, Ult)
    print(f"  ultimate lift: tip {d*1e3:.1f} mm, root M {Mr:.3f} N m, stress {s/1e6:.0f} MPa "
          f"(allow {P.MAT['cfrp'][3]/1e6:.0f}), RF = {P.MAT['cfrp'][3]/s:.2f}")
    # lift the stiffener could carry before reaching allowable stress
    Lcap = Ult * P.MAT["cfrp"][3] / s
    print(f"  stress-limited lift capacity {Lcap:.1f} N = {Lcap/9.81*1000:.0f} g on the semi-span")

    fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
    ax[0].plot(ts * 1e3, act * 1e3, label="Actuation (3 strips on)")
    ax[0].plot(ts * 1e3, aer * 1e3, label=f"Air load, limit ({Lim:.1f} N)")
    ax[0].axvline(t0 * 1e3, color="k", ls=":", lw=1)
    ax[0].set_xlabel("Stiffener thickness [mm]"); ax[0].set_ylabel("Tip deflection [mm]")
    ax[0].set_yscale("log"); ax[0].legend(); ax[0].grid(alpha=.3)
    ax[0].set_title("Actuation authority vs air-load deflection")
    ax[1].plot(ts * 1e3, sig / 1e6)
    ax[1].axhline(P.MAT["cfrp"][3] / 1e6, color="r", ls="--", label="CFRP allowable")
    ax[1].axvline(t0 * 1e3, color="k", ls=":", lw=1)
    ax[1].set_xlabel("Stiffener thickness [mm]"); ax[1].set_ylabel("Root stress at ultimate [MPa]")
    ax[1].set_yscale("log"); ax[1].legend(); ax[1].grid(alpha=.3)
    ax[1].set_title("Stiffener root stress (beam theory)")
    fig.tight_layout(); fig.savefig("../figures/01_beam_trade.png", dpi=160)
