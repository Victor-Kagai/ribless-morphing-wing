"""
Single source of truth for the ribless morphing wing study.

Academic concept study. Every material value and actuator figure below is a
labelled ASSUMPTION taken from typical published ranges, not test data.
Units: SI (m, N, Pa, kg) unless a name says otherwise.
"""
import numpy as np

# ---------------------------------------------------------------- planform
SPAN = 0.300          # semi-span, clamped root to tip [m]
CHORD = 0.120         # constant chord [m] (rectangular, lab wind-tunnel scale)
AIRFOIL = "naca0012"  # symmetric section, t/c = 12 %
TC = 0.12
AREA = SPAN * CHORD   # semi-wing reference area [m^2]

# ---------------------------------------------------------------- flight / test envelope
RHO = 1.225           # sea-level air density [kg/m^3]
MU = 1.81e-5          # dynamic viscosity [Pa s]
V_TEST = 10.0         # nominal wind-tunnel speed [m/s]
V_MAX = 12.0          # max test speed, defines limit load [m/s]
CL_LIMIT = 1.0        # limit lift coefficient (close to stall at Re ~1e5)
SF_ULT = 1.5          # ultimate factor of safety (limit -> ultimate)

# ---------------------------------------------------------------- ribless structure
# No ribs and no spar box. A thin CFRP plate on the chord mid-plane carries
# bending (the "central stiffener"); a soft foam core + elastomer skin give the
# airfoil shape; actuator strips above and below the plate bend/twist it.
STIFF_X0 = 0.10 * CHORD     # stiffener leading edge, from wing LE [m]
STIFF_X1 = 0.80 * CHORD     # stiffener trailing edge [m]
STIFF_T = 1.0e-3            # stiffener thickness [m]  (baseline; traded in beam_trade.py)

MAT = {
    # name: (E [Pa], nu, density [kg/m^3], allowable stress [Pa], note)
    "cfrp":  (60e9, 0.10, 1550, 600e6, "woven carbon/epoxy plate, quasi-isotropic in-plane"),
    "foam":  (0.6e6, 0.30, 60, 0.15e6, "flexible PU / silicone foam core (shape only)"),
    "actuator": (None, 0.45, 1100, None, "equivalent actuator layer, see ACTR_* below"),
}

# ---------------------------------------------------------------- electrohydraulic actuators
# Electrohydraulic actuator strips run spanwise. Three chordwise PAIRS, each pair = one strip
# above the stiffener and one below. Turning on the upper strip bends the wing
# up; lower bends it down; opposite commands on front and rear pairs twist it.
ACTR_PAIRS_XC = [0.20, 0.40, 0.60]     # strip centre, fraction of chord
ACTR_WIDTH = 0.020                      # chordwise width of one strip [m]
ACTR_THK = 1.5e-3                       # modelled layer thickness [m]
ACTR_Y0, ACTR_Y1 = 0.015, 0.285        # spanwise extent [m]
ACTR_GAP = 0.3e-3                       # foam between strip and outer skin [m]

# Linear actuator law F = F_b (1 - eps/eps_f), as in Kellaris et al. (2018)
ACTR_FREE_STRAIN = 0.10                 # free contraction at full voltage [-]  ASSUMPTION
ACTR_BLOCKED_FORCE = 6.0                # blocked force of one strip [N]        ASSUMPTION
ACTR_VOLTAGE_KV = 8.0                   # drive voltage for the above           ASSUMPTION
# Equivalent elastic layer that reproduces that law in FEA:
#   blocked force = E_h * A_h * eps_f  ->  E_h = F_b / (A_h * eps_f)
ACTR_AREA = ACTR_WIDTH * ACTR_THK
ACTR_E = ACTR_BLOCKED_FORCE / (ACTR_AREA * ACTR_FREE_STRAIN)
MAT["actuator"] = (ACTR_E, 0.45, 1100, None, "equivalent layer, thermal-analogy contraction")

# Contraction scales roughly with V^2 for electrostatic zipping (until pull-in);
# we use eps(V) = eps_f * (V/V_full)^2 as a first-order law.
def actuator_strain(kv):
    return ACTR_FREE_STRAIN * min(kv / ACTR_VOLTAGE_KV, 1.0) ** 2


def naca4_sym(xc, tc=TC):
    """Half-thickness / chord of a NACA 00xx section (closed trailing edge)."""
    xc = np.asarray(xc, float)
    return 5 * tc * (0.2969 * np.sqrt(xc) - 0.1260 * xc - 0.3516 * xc**2
                     + 0.2843 * xc**3 - 0.1036 * xc**4)


def actuator_arm(xc):
    """Distance from stiffener mid-plane to the actuator strip centroid [m]."""
    return naca4_sym(xc) * CHORD - ACTR_GAP - ACTR_THK / 2


def limit_lift():
    q = 0.5 * RHO * V_MAX**2
    return CL_LIMIT * q * AREA


if __name__ == "__main__":
    print(f"Area {AREA*1e4:.0f} cm^2, Re(V_test) = {RHO*V_TEST*CHORD/MU:,.0f}")
    print(f"Limit lift on semi-span {limit_lift():.2f} N, ultimate {SF_ULT*limit_lift():.2f} N")
    print(f"Actuator equivalent modulus {ACTR_E/1e6:.1f} MPa")
    for x in ACTR_PAIRS_XC:
        print(f"  pair at x/c={x:.2f}: arm {actuator_arm(x)*1e3:.2f} mm")
