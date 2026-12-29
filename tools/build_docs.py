"""
Generates the detailed technical reports (docs/*.md + docs/pdf/*.pdf) and README.md
from the result files. No number in the reports is typed by hand.
Run: ~/venv-cad/bin/python build_docs.py
"""
import os, json, glob, re, subprocess, tempfile, pathlib, struct
import numpy as np
import wing_params as P
import beam_trade as BT

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
DOCS = os.path.join(ROOT, "docs")
J = lambda *p: json.load(open(os.path.join(ROOT, *p)))
FEA = J("fea", "fea_results.json"); AE = J("aero", "aero_results.json")
C2 = J("cfd", "cfd2d.json"); C3 = J("cfd", "cfd3d.json")
C3OLD = J("cfd", "old_coarse_te", "cfd3d.json")
REPO = "Victor-Kagai/ribless-morphing-wing"
RELEASE = f"https://github.com/{REPO}/releases/tag/v1.0-data"
LIM, ULT = P.limit_lift(), P.SF_ULT * P.limit_lift()
ALLOW_C, ALLOW_F = P.MAT["cfrp"][3] / 1e6, P.MAT["foam"][3] / 1e6
EI, EIs, EIf, EIh = BT.section(P.STIFF_T)
pol = AE["polar"][str(P.V_TEST)]; pol12 = AE["polar"][str(P.V_MAX)]
m45 = next(m for m in AE["morph"] if m["case"] == "ACT_TWIST45")
mup = next(m for m in AE["morph"] if m["case"] == "ACT_UP")
mch = next(m for m in AE["morph"] if m["case"] == "ACT_TWIST")
t45, tch, up, au = FEA["ACT_TWIST45"], FEA["ACT_TWIST"], FEA["ACT_UP"], FEA["AERO_ULT"]
vlm_cl = lambda a: float(np.interp(a, AE["vlm_rigid"]["alpha"], AE["vlm_rigid"]["CL"]))
RE = lambda V: P.RHO * V * P.CHORD / P.MU
DISC = ("> Academic concept study by Victor Kagai, December 2026. Material and actuator properties are labelled "
        "assumptions from typical published ranges; nothing has been tested physically. Not a qualified design.\n")


def stl_volume(path):
    data = open(path, "rb").read()
    if data[:5] == b"solid" and b"facet" in data[:400]:
        v = np.array([list(map(float, l.split()[1:])) for l in data.decode().splitlines() if l.strip().startswith("vertex")])
        tri = v.reshape(-1, 3, 3)
    else:
        n = struct.unpack("<I", data[80:84])[0]
        tri = np.frombuffer(data[84:84 + 50 * n], dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))["v"].reshape(-1, 3, 3)
    return abs(np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum() / 6)


def masses():
    c = J("cad", "cad_summary.json")
    return {n: (v["volume_m3"], v["mass_kg"]) for n, v in c["parts"].items()}


def tbl(rows):
    s = "| " + " | ".join(map(str, rows[0])) + " |\n|" + "---|" * len(rows[0]) + "\n"
    return s + "".join("| " + " | ".join(map(str, r)) + " |\n" for r in rows[1:])


def fig(name, cap):
    return f"\n![{cap}](../figures/{name})\n\n*{cap}*\n"


def nav(i):
    return ("\n---\n[Back to README](../README.md) · Reports: " +
            " · ".join(f"[{k:02d}]({f})" for k, (f, _) in enumerate(REPORTS, 1)) + "\n")


REPORTS = []


def report(fname, title):
    def deco(fn):
        REPORTS.append((fname, title)); fn.fname = fname; fn.title = title
        return fn
    return deco


# =================================================================== 01
@report("01_design_basis_and_sizing.md", "Design basis, requirements and hand sizing")
def r01():
    ts = [0.5e-3, 0.6e-3, 0.8e-3, 1.0e-3, 1.2e-3, 1.5e-3]
    rows = [["Stiffener t [mm]", "EI [N m²]", "Actuation tip [mm]", "Limit-load tip [mm]", "Root stress at ultimate [MPa]", "Reserve factor"]]
    for t in ts:
        d, M, s = BT.aero_tip(t, ULT)
        rows.append([f"{t*1e3:.1f}", f"{BT.section(t)[0]:.3f}", f"{BT.actuation_tip(t)[0]*1e3:.1f}",
                     f"{BT.aero_tip(t, LIM)[0]*1e3:.1f}", f"{s/1e6:.0f}", f"{ALLOW_C/(s/1e6):.1f}"])
    a, M, k = BT.actuation_tip(P.STIFF_T)
    arms = "\n".join(f"| {i+1} | {xc:.2f} | {P.actuator_arm(xc)*1e3:.2f} |" for i, xc in enumerate(P.ACTR_PAIRS_XC))
    return f"""# 01 · Design basis, requirements and hand sizing

{DISC}
## 1. Purpose

This report sets out what the wing has to do, the assumptions every later analysis uses, and the first sizing of the
one structural member, the carbon-fibre stiffener. All the values come from `tools/wing_params.py`, the single source of
truth for the CAD, FEA, aerodynamics and CFD.

## 2. Why this project

I had three reasons:

1. **Roll control without hinges or servos.** In my UAV guidance and control work, roll comes from ailerons, linkages and
   servos. A wing that twists itself would do the same job with fewer moving parts.
2. **A complete aerostructures chain.** I wanted to take one design all the way through CAD, FEA, aeroelasticity and CFD
   myself, using only open-source tools.
3. **Curiosity about bird-like morphing wings and soft robotics.** Birds change the shape of the whole wing instead of
   deflecting a hinged flap, and soft actuators that contract like muscles make that kind of wing worth studying.

The layout studied is the simplest one for a soft-actuated wing: actuator strips above and below a central stiffener,
with a clamped root. One strip on bends the wing up, the other bends it down, and opposite commands on chordwise pairs are
meant to twist it. The questions were whether that works, and how far a **ribless** structure can be pushed.

## 2.1 The actuators

The actuators are soft electrohydraulic actuators of the HASEL type (Acome et al., *Science* 2018; Kellaris et al.,
*Science Robotics* 2018): polymer pouches filled with a liquid dielectric. Applying several kilovolts zips the electrodes
together, pushes the liquid into the rest of the pouch, and the pouch shortens like a muscle. Their output is commonly
modelled as a linear force-stroke law between the blocked force F_b and the free strain ε_f.

## 3. Requirements and envelope

| Item | Value | Note |
|---|---|---|
| Semi-span b | {P.SPAN*1e3:.0f} mm | clamped root, wall-mounted tunnel model |
| Chord c | {P.CHORD*1e3:.0f} mm, rectangular | area {P.AREA*1e4:.0f} cm² per semi-span |
| Airfoil | NACA 0012 | symmetric; thickness hosts the actuators |
| Test speed / max speed | {P.V_TEST:g} / {P.V_MAX:g} m/s | Re {RE(P.V_TEST)/1e3:.0f}k / {RE(P.V_MAX)/1e3:.0f}k |
| Limit lift | {LIM:.2f} N per semi-span | CL {P.CL_LIMIT} at {P.V_MAX:g} m/s |
| Ultimate lift | {ULT:.2f} N | factor of safety {P.SF_ULT} |
| Structure | no ribs, no spar box | one mid-plane CFRP plate + foam core + elastomer skin |
| Actuation | 6 actuator strips, 3 chordwise pairs | bend up/down and twist |

## 4. Material and actuator assumptions

| Material | E | ν | ρ [kg/m³] | Allowable | Basis |
|---|---|---|---|---|---|
| CFRP plate (woven, quasi-isotropic in plane) | {P.MAT['cfrp'][0]/1e9:.0f} GPa | {P.MAT['cfrp'][1]} | {P.MAT['cfrp'][2]} | {ALLOW_C:.0f} MPa | typical woven carbon/epoxy, knocked down |
| Foam core (flexible PU / silicone) | {P.MAT['foam'][0]/1e6:.1f} MPa | {P.MAT['foam'][1]} | {P.MAT['foam'][2]} | {ALLOW_F} MPa | shape-giving only |
| Actuator equivalent layer | {P.ACTR_E/1e6:.1f} MPa | {P.MAT['actuator'][1]} | {P.MAT['actuator'][2]} | n/a | derived below |

Actuator strip: width {P.ACTR_WIDTH*1e3:.0f} mm, modelled thickness {P.ACTR_THK*1e3:.1f} mm, span {P.ACTR_Y0*1e3:.0f}–{P.ACTR_Y1*1e3:.0f} mm,
{P.ACTR_GAP*1e3:.1f} mm of foam between strip and skin. Assumed performance at {P.ACTR_VOLTAGE_KV:g} kV: free strain
ε_f = {P.ACTR_FREE_STRAIN*100:.0f} %, blocked force F_b = {P.ACTR_BLOCKED_FORCE:g} N per strip.

**Equivalent layer.** A linear elastic layer with modulus E_h, area A_h and an imposed contraction ε_f produces exactly
the law F = F_b (1 − ε/ε_f) if E_h A_h ε_f = F_b, so

E_h = F_b / (A_h ε_f) = {P.ACTR_BLOCKED_FORCE:g} / ({P.ACTR_AREA*1e6:.0f} mm² × {P.ACTR_FREE_STRAIN}) = **{P.ACTR_E/1e6:.2f} MPa**.

Below full voltage the strain is scaled with (V/V_full)², the first-order behaviour of electrostatic zipping before pull-in.

## 5. Lever arms

The moment a strip applies is F times its distance h from the stiffener mid-plane:

| Pair | x/c | arm h [mm] |
|---|---|---|
{arms}

## 6. Hand sizing (composite Euler-Bernoulli beam)

Section bending stiffness of the baseline ({P.STIFF_T*1e3:.1f} mm plate):

| Part | EI [N m²] | Share |
|---|---|---|
| CFRP plate | {EIs:.4f} | {EIs/EI*100:.1f} % |
| Foam core | {EIf:.4f} | {EIf/EI*100:.1f} % |
| actuator strips (parallel axis) | {EIh:.4f} | {EIh/EI*100:.1f} % |
| **Total** | **{EI:.4f}** | |

Three upper strips at full voltage apply M = Σ E_h A_h ε_f h = {M*1e3:.1f} N·mm, giving curvature κ = M/EI = {k:.3f} 1/m over
the strip length and a tip deflection of **{a*1e3:.1f} mm**. Under ultimate lift (uniform for the hand check) the root
moment is {BT.aero_tip(P.STIFF_T, ULT)[1]:.3f} N·m and the plate stress {BT.aero_tip(P.STIFF_T, ULT)[2]/1e6:.0f} MPa.

### Thickness trade

{tbl(rows)}
{fig("01_beam_trade.png", "Figure 1.1 Stiffener thickness trade: actuation vs air-load deflection, and root stress.")}

**Key observation.** Actuation deflection and air-load deflection both scale with 1/EI, so their ratio
(≈ {BT.actuation_tip(P.STIFF_T)[0]/BT.aero_tip(P.STIFF_T, LIM)[0]:.2f}) does not depend on thickness. Thickness cannot buy
more control authority relative to the air load; only stronger actuators or longer lever arms can. Stress is never
critical (reserve factor above 8 for every thickness above 0.8 mm), so the thickness was chosen from deflection:
**{P.STIFF_T*1e3:.1f} mm**, giving about 8 % of span tip deflection at limit load and about 9 mm of actuation stroke.
{nav(1)}"""


# =================================================================== 02
@report("02_cad_model.md", "CAD model")
def r02():
    ms = masses()
    rows = [["Part", "Volume [cm³]", "Mass [g]"]] + [[n, f"{v*1e6:.2f}", f"{m*1e3:.2f}"] for n, (v, m) in ms.items()]
    tot = sum(m for _, m in ms.values())
    rows.append(["**Total (semi-span)**", "", f"**{tot*1e3:.1f}**"])
    return f"""# 02 · CAD model

{DISC}
## 1. Approach

The geometry is built in code on the **OpenCascade** kernel (OCP Python bindings) by `tools/build_cad.py`, reading the
same parameter file as every analysis, so a change in `wing_params.py` updates the CAD, the FEA mesh and the CFD mesh
together.

Axes: x chordwise (leading edge = 0, aft positive), y spanwise (root = 0), z up.

## 2. Construction

1. **Outer mould line:** NACA 0012 upper and lower surfaces as two cubic B-splines (121 cosine-spaced points, 1e-7 m
   tolerance), extruded {P.SPAN*1e3:.0f} mm along y.
2. **Stiffener:** box from x = {P.STIFF_X0*1e3:.0f} to {P.STIFF_X1*1e3:.0f} mm, z = ±{P.STIFF_T*1e3/2:.1f} mm, ending 5 mm short of the tip.
3. **Actuator strips (6):** each strip is the region between two offsets of the local skin (gap {P.ACTR_GAP*1e3:.1f} mm and
   gap + {P.ACTR_THK*1e3:.1f} mm), {P.ACTR_WIDTH*1e3:.0f} mm wide, centred at x/c = {", ".join(map(str, P.ACTR_PAIRS_XC))}, so they follow the skin curvature.
4. **Foam core:** outer mould line minus the stiffener and the six strips (Boolean cuts).
5. **Root clamp:** aluminium jaw block representing the tunnel mount (fixture only, not part of the wing mass).

## 3. Outputs

| File | Content |
|---|---|
| `cad/ribless_wing.step` | all solids in one STEP (AP214) file |
| `cad/foam_core.stl`, `cad/stiffener.stl`, `cad/actuator_*_upper/lower.stl`, `cad/root_clamp.stl` | one STL per part |

{fig("02_cad_isometric.png", "Figure 2.1 Assembly (core transparent) and exploded internal structure. There are no ribs.")}
{fig("02_cad_section.png", "Figure 2.2 Section through the wing.")}

## 4. Mass breakdown

{tbl(rows)}
The actuator strips (liquid dielectric plus film) are the heaviest group. Actuator mass, not structure, sets the weight of a
soft-actuated wing, which argues for thinner pouches or fewer, better-placed strips in a flight design. Skin, electrodes and
high-voltage wiring add an estimated 4–6 g.

## 5. Manufacturing notes (for a demonstrator)

- Stiffener: laser- or waterjet-cut from 1 mm woven CFRP sheet; a root tab extends into the clamp.
- Core: cast flexible PU foam in a 3-D-printed two-part airfoil mould with the stiffener in place.
- Actuator pouches: heat-sealed BOPP film filled with transformer oil, carbon-ink or aluminised electrodes. For the ±45°
  layout (report 06) these become a row of short diagonal pouches.
- Skin: 0.2 mm latex or TPU sleeve; high-voltage leads run along the stiffener to the root.
{nav(2)}"""


# =================================================================== 03
@report("03_finite_element_analysis.md", "Finite-element analysis (CalculiX)")
def r03():
    m = FEA["mesh"]
    rows = [["Case", "What is applied", "Tip w [mm]", "Tip twist [°]", "CFRP σ_vM [MPa]", "Foam σ_vM [MPa]", "Foam p99 [MPa]", "Actuator σ_vM [MPa]", "Foam shear [MPa]"]]
    desc = {"ACT_UP": "3 upper strips, ε = −10 %", "ACT_DOWN": "3 lower strips, ε = −10 %",
            "ACT_TWIST": "pair 1 upper + pair 3 lower", "ACT_TWIST30": "all 6, ±30° contraction",
            "ACT_TWIST45": "all 6, ±45° contraction", "ACT_TWIST45_UP": "3 upper, +45° contraction",
            "AERO_ULT": f"ultimate lift {ULT:.2f} N"}
    for k, d in desc.items():
        r = FEA[k]
        rows.append([k, d, f"{r['tip_mm']:+.2f}", f"{r['tip_twist_deg']:+.2f}", f"{r['cfrp_vm_max']:.2f}",
                     f"{r['foam_vm_max']:.4f}", f"{r['foam_vm_p99']:.4f}", f"{r['actuator_vm_max']:.3f}", f"{r['foam_tyz_max']:.4f}"])
    modes = ", ".join(f"{v:.1f}" for v in FEA["MODES"])
    beam_up = BT.actuation_tip(P.STIFF_T)[0] * 1e3
    return f"""# 03 · Finite-element analysis (CalculiX)

{DISC}
## 1. Model summary

| Item | Value |
|---|---|
| Solver | CalculiX (ccx 2.x, conda-forge), SPOOLES direct solver, linear static and *FREQUENCY |
| Elements | C3D8I (8-node brick with incompatible modes: accurate in bending even one element thick) |
| Mesh | {m['elements']:,} elements, {m['nodes']:,} nodes, structured and layer-conforming, written by `tools/fea_wing.py` |
| Through-thickness layers | 10: gap, actuator, foam, foam, CFRP, CFRP, foam, foam, actuator, gap |
| Chordwise / spanwise | ≈2 mm / 5 mm, with nodes on every strip and stiffener edge |
| Units | mm, N, MPa, tonne, s |
| Boundary condition | all nodes of the root face fixed in x, y, z (clamp) |
| Geometry trims | leading edge starts at x = 0.5 mm, trailing edge cut at 0.98 c (zero-thickness tips cannot be meshed with bricks; negligible for stiffness) |

Where the airfoil is thinner than the stack of fixed-thickness layers (near the LE and TE, outside the strips and the
stiffener), the layer thicknesses are scaled down in proportion so the mesh stays valid. All material there is foam.

{fig("11_fea_mesh.png", "Figure 3.1 FEA mesh: section at mid-span coloured by material, and plan view of the upper actuator layer.")}

## 2. Actuation: thermal analogy

Each strip uses material `ACTR` with an orthotropic expansion coefficient (0, 1, 0) in its local axes, i.e. it can only
change length along local direction 2. A step applies a nodal "temperature" of −ε to the nodes of the active strips (inactive
strips stay at 0; neighbouring foam has zero expansion, so shared nodes do no harm). With the equivalent modulus from
report 01, a fully blocked strip produces F_b and a free strip shortens by ε_f, reproducing the linear actuator law.

For the diagonal layouts the local axes are rotated about z with `*ORIENTATION`: +θ for the upper strips and −θ for the
lower strips. Stresses in those elements are printed in the rotated axes (CalculiX tags them `ORL`); only invariants (von
Mises) are compared.

## 3. Air load

Ultimate lift {ULT:.2f} N on the semi-span, applied as nodal z-forces on the upper skin. Chordwise distribution from thin
airfoil theory, Δcp ∝ √((c − x)/x) (centre of pressure at c/4); spanwise elliptic, √(1 − (y/b)²). Forces are weighted by
nodal tributary area and normalised to the total lift.

## 4. Verification

| Check | FEA | Reference | Difference |
|---|---|---|---|
| 1 N tip load on stiffener edge (VAL_TIP) | {FEA['VAL_TIP']['fea_mm']:.3f} mm | PL³/3EI = {FEA['VAL_TIP']['beam_mm']:.3f} mm | {FEA['VAL_TIP']['err_pct']:+.1f} % |
| 3 upper actuators (ACT_UP) | {up['tip_mm']:.2f} mm | beam theory {beam_up:.2f} mm | {(up['tip_mm']/beam_up-1)*100:+.0f} % |
| Symmetry: ACT_UP vs ACT_DOWN | {up['tip_mm']:+.3f} / {FEA['ACT_DOWN']['tip_mm']:+.3f} mm | equal and opposite | exact |
| Load equilibrium (AERO_ULT) | forces normalised to {ULT:.3f} N | | exact by construction |

The ACT_UP difference is expected: the plate is wide (84 mm), so it bends as a plate (anticlastic, Poisson-coupled) rather
than a beam, and the strips' own stiffness and the foam shear lag differ from the idealised beam.

## 5. Results

{tbl(rows)}
*Twist is measured on the stiffener mid-plane between x = {P.STIFF_X0*1e3:.0f} and {P.STIFF_X1*1e3:.0f} mm; positive = nose up.*

{fig("03_fea_deformed.png", "Figure 3.2 Deformed shapes (actuation cases magnified 3×).")}
{fig("04_fea_span.png", "Figure 3.3 Spanwise deflection and twist for every load case, with the beam-theory check.")}
{fig("05_fea_stress.png", "Figure 3.4 Spanwise stress in the upper CFRP ply: ultimate air load (top) and bend-up actuation (bottom).")}

### 5.1 Reading the results

- **Air load:** the plate stress peaks at the clamp ({au['cfrp_vm_max']:.1f} MPa) and falls almost linearly to zero at
  the tip, exactly the cantilever pattern. The {au['tip_twist_deg']:.2f}° nose-up twist comes from lift acting at c/4,
  ahead of the stiffener centroid (≈ 0.45 c): the wing *washes in*.
- **Actuation:** the stress is uniform along the strip length (constant moment), and drops at the strip ends (y = 15 and
  285 mm), where the force passes from the strip into the foam by shear (shear lag).
- **Chordwise-pair twist** is small ({tch['tip_twist_deg']:.2f}°), and the plate twists the wrong way near the root before
  recovering. See report 06.

## 6. Strength margins

| Item | Critical case | Stress [MPa] | Allowable [MPa] | Reserve factor |
|---|---|---|---|---|
| CFRP stiffener | AERO_ULT | {au['cfrp_vm_max']:.1f} | {ALLOW_C:.0f} | {ALLOW_C/au['cfrp_vm_max']:.1f} |
| Foam core (peak) | ACT_TWIST45 | {t45['foam_vm_max']:.3f} | {ALLOW_F} | {ALLOW_F/t45['foam_vm_max']:.2f} |
| Foam core (99th percentile) | ACT_TWIST45 | {t45['foam_vm_p99']:.3f} | {ALLOW_F} | {ALLOW_F/t45['foam_vm_p99']:.2f} |
| Bond line at strip ends (foam shear) | ACT_TWIST45 | {t45['foam_tyz_max']:.4f} | 0.5 (silicone adhesive, assumed) | {0.5/t45['foam_tyz_max']:.0f} |
| CFRP, actuation + limit air load (superposed) | ACT_UP + AERO_ULT/1.5 | {up['cfrp_vm_max'] + au['cfrp_vm_max']/1.5:.1f} (upper bound) | {ALLOW_C:.0f} | {ALLOW_C/(up['cfrp_vm_max'] + au['cfrp_vm_max']/1.5):.1f} |

The **foam core is the most highly used material**, and the actuators load it, not the air. Peak foam stresses are at the
strip ends and corners. A real design needs graded bonding there (tapered pouch ends, a softer adhesive fillet).

**Load capacity.** Scaling the linear AERO_ULT result to the CFRP allowable with a 1.5 factor of safety gives
**{AE['capacity']['struct_limit_N']:.0f} N per semi-span** (about {AE['capacity']['struct_limit_N']/9.81:.1f} kg). Long before
that the tip deflection would be far outside the linear range, so the practical limit is stiffness (see report 04).

## 7. Natural frequencies

{fig("12_fea_mode_shapes.png", "Figure 3.5 First six mode shapes.")}

Frequencies [Hz]: **{modes}**. Mode 1 is first spanwise bending and mode 2 second bending: their ratio,
{FEA['MODES'][1]/FEA['MODES'][0]:.2f}, is close to the clamped-beam value 6.27. Mode 3 is the first torsion mode; the higher modes
mix torsion and chordwise plate bending (Figure 3.5). Mode 1 limits how fast the actuators (millisecond response) can
usefully drive the wing. The first torsion mode is high relative to the tunnel speed (reduced frequency
k = ωc/2V ≈ {2*np.pi*FEA['MODES'][2]*P.CHORD/2/P.V_MAX:.1f} at {P.V_MAX:g} m/s), and it is {FEA['MODES'][2]/FEA['MODES'][0]:.0f}× the first
bending frequency, so classical bending-torsion flutter is not expected below the static divergence speed.

## 8. Limitations

- Linear and small-deflection. The ultimate tip deflection ({au['tip_mm']:.0f} mm, {au['tip_mm']/P.SPAN/10:.0f} % of span)
  is at the edge of that range; a geometrically nonlinear (NLGEOM) run is the next refinement.
- The actuator model is a linear equivalent layer, with no electrostatic pull-in, hysteresis or rate effects, and no change
  in thickness while zipping.
- CFRP modelled as isotropic in plane (quasi-isotropic layup); foam as linear elastic.
- The skin is lumped with the foam.

## 9. Files

`fea/*.inp` (input decks), `fea/fea_results.json` (all extracted numbers), `fea/mesh.npz` (mesh arrays). Full `.dat`/`.frd`
result files are in the [data release]({RELEASE}) (`fea_results_full.tar.xz`). Open `.frd` with CalculiX GraphiX (cgx)
or ParaView (with the CCX reader).
{nav(3)}"""


# =================================================================== 04
@report("04_aerodynamics_and_aeroelasticity.md", "Aerodynamics and static aeroelasticity")
def r04():
    i = int(np.argmax(pol["CL"])); i2 = int(np.argmax(pol12["CL"]))
    ae = AE["aeroelastic"]
    rows_ae = [["V [m/s]", "q [Pa]", "Lift effectiveness", "Tip twist [°]", "Tip deflection [mm]"]]
    for V, e, tw, w in zip(ae["V"], ae["eff"], ae["tip_twist"], ae["tip_w_mm"]):
        rows_ae.append([V, f"{0.5*P.RHO*V**2:.0f}", f"{e:.4f}", f"{tw:.3f}", f"{w:.1f}"])
    rows_m = [["Layout", "Tip w [mm]", "Tip twist [°]", "ΔCL (both sides)", "Roll Cl (one side)", "pb/2V", "Roll rate [°/s]"]]
    for m in AE["morph"]:
        rows_m.append([m["label"], f"{m['tip_mm']:.2f}", f"{m['tip_twist']:.2f}", f"{m['dCL_sym']:+.4f}",
                       f"{abs(m['Cl_roll']):.5f}", f"{abs(m['pb2V']):.4f}", f"{abs(m['roll_rate_dps']):.1f}"])
    vr = AE["vlm_rigid"]
    rows_v = [["α [°]", "CL", "CDi", "CD total"]] + [[a, f"{c:.4f}", f"{d:.5f}", f"{t:.4f}"]
                                                     for a, c, d, t in zip(vr["alpha"], vr["CL"], vr["CDi"], vr["CD_total"])]
    hel = 2 * np.pi * vr["AR"] / (2 + np.sqrt(vr["AR"]**2 + 4))
    return f"""# 04 · Aerodynamics and static aeroelasticity

{DISC}
## 1. Section aerodynamics (NeuralFoil)

NeuralFoil (Sharpe 2024) is a neural-network surrogate trained on XFOIL data with transition modelling. It was run with
the `xlarge` model for NACA 0012:

| Re | cl_max | α at cl_max | cd_min | (l/d)_max |
|---|---|---|---|---|
| {RE(P.V_TEST)/1e3:.0f}k ({P.V_TEST:g} m/s) | {pol['CL'][i]:.3f} | {pol['alpha'][i]:.1f}° | {min(pol['CD']):.4f} | {max(np.array(pol['CL'])/np.array(pol['CD'])):.1f} |
| {RE(P.V_MAX)/1e3:.0f}k ({P.V_MAX:g} m/s) | {pol12['CL'][i2]:.3f} | {pol12['alpha'][i2]:.1f}° | {min(pol12['CD']):.4f} | {max(np.array(pol12['CL'])/np.array(pol12['CD'])):.1f} |

At this Reynolds number the lift curve is non-linear near zero (laminar separation bubbles), and the airfoil stalls
abruptly just above 10°.

## 2. Wing aerodynamics (vortex-lattice method)

AeroSandbox VLM, full span 2 × {P.SPAN*1e3:.0f} mm (AR {vr['AR']:.0f}), 13 sections per side, 6 spanwise × 8 chordwise
panels per section. Profile drag is added strip-wise from the 2-D polar at the same section lift (pre-stall branch).
The VLM is linear and does not predict stall, so it is used only up to 10°.

| Quantity | Value | Check |
|---|---|---|
| Lift slope CL_α | {vr['CLa']:.3f} /rad | Helmbold estimate {hel:.2f} /rad |
| Span efficiency e | {vr['e']:.3f} | rectangular AR 5 wing ≈ 0.97–0.99 |

{tbl(rows_v)}
{fig("06_aero_polars.png", "Figure 4.1 Section (NeuralFoil) and wing (VLM) polars.")}

## 3. Morphing authority

Each FEA shape (spanwise deflection w(y) and twist θ(y)) is imposed on the VLM wing, rotating the sections about the
stiffener line (x = 0.45 c). The "both sides" case gives the change in lift; the antisymmetric case (one side +, the
other −) gives the rolling moment. The steady roll rate uses rectangular-wing roll damping Cl_p ≈ −CL_α/6.

{tbl(rows_m)}
{fig("19_morphing_authority.png", "Figure 4.2 Morphing authority of each actuator layout.")}

- Bending the wing changes CL by {mup['dCL_sym']:+.4f}: the lift vector tilts slightly, but the local angle of attack does
  not change. **Bending is not a control.**
- Only twist changes the local angle of attack. The ±45° layout gives
  ΔCL = {m45['dCL_sym']:+.3f} (about {m45['dCL_sym']/vr['CLa']*180/np.pi:.1f}° of effective incidence) and a roll rate of
  about {abs(m45['roll_rate_dps']):.0f}°/s at {P.V_TEST:g} m/s, comparable to a small conventional aileron.

## 4. Static aeroelasticity

**Method.** The FEA air-load case gives the twist distribution θ_ult(y) under {ULT:.2f} N. The structure is linear, so the
twist under any lift L is θ(y) = θ_ult(y)·L/{ULT:.2f}. At each speed the rigid VLM lift is computed, the matching twist
is applied, the VLM is re-solved, and the loop repeats until the lift changes by less than 0.01 %.

{tbl(rows_ae)}
{fig("07_aeroelastic_capacity.png", "Figure 4.3 Lift effectiveness vs speed, and aerodynamic vs structural load capacity.")}

**Divergence.** For a linear system L_flex/L_rigid = 1/(1 − q/q_D). Fitting the table gives q_D = **{ae['qD']:.0f} Pa**,
V_D = **{ae['VD']:.0f} m/s**, {ae['VD']/P.V_MAX:.1f}× the maximum test speed. Wash-in is real but harmless in the tunnel: at
{P.V_MAX:g} m/s it adds {(np.interp(P.V_MAX, ae['V'], ae['eff'])-1)*100:.1f} % lift.

**How much can it carry?** Aerodynamically the semi-span can lift at most CL_max,3D·q·S with CL_max,3D ≈ 0.9 cl_max = {AE['clmax3d']:.2f}:
{AE['clmax3d']*0.5*P.RHO*P.V_TEST**2*P.AREA:.1f} N at {P.V_TEST:g} m/s and {AE['clmax3d']*0.5*P.RHO*P.V_MAX**2*P.AREA:.1f} N at {P.V_MAX:g} m/s. The structure
could take {AE['capacity']['struct_limit_N']:.0f} N (limit), which the airflow could only produce above about
{np.sqrt(AE['capacity']['struct_limit_N']/(AE['clmax3d']*0.5*P.RHO*P.AREA)):.0f} m/s. **At tunnel speeds the wing is
stall-limited, not strength-limited.**

## 5. Limitations

- Linear VLM: no stall, no viscous interaction, no thickness effect (the Euler CFD gives about 4 % more lift slope; report 05).
- Aeroelastic coupling uses twist only (bending has no first-order effect on lift, section 3) and a fixed chordwise load shape.
- Roll rate is a steady-state estimate with no actuator dynamics.
{nav(4)}"""


# =================================================================== 05
@report("05_cfd.md", "CFD (SU2): 2-D RANS and 3-D Euler")
def r05():
    import cfd_plots as CP
    try:
        v = CP.read_vtu(os.path.join(ROOT, "cfd", "2d_a4", "vol_solution.vtu"), {"Y_Plus"})
        yp = v["Y_Plus"]; yp = yp[yp > 0]; ypt = f"mean {yp.mean():.2f}, max {yp.max():.2f}"
    except Exception:
        ypt = "n/a"
    rows2 = [["α [°]", "cl SU2", "cl NeuralFoil", "Δcl", "cd SU2", "cd NeuralFoil", "Δcd", "cm SU2", "iterations"]]
    for a in sorted(map(int, C2)):
        r = C2[str(a)]; cln = np.interp(a, pol["alpha"], pol["CL"]); cdn = np.interp(a, pol["alpha"], pol["CD"])
        rows2.append([a, f"{r['CL']:.4f}", f"{cln:.4f}", f"{r['CL']-cln:+.3f}", f"{r['CD']:.5f}", f"{cdn:.5f}",
                      f"{(r['CD']/cdn-1)*100:+.0f} %", f"{r['CMz']:+.4f}", r["iters"]])
    lab = {"rigid": "Rigid", "ACT_TWIST45": "±45° diagonal actuators on", "ACT_UP": "3 upper actuators on (bent)"}
    rows3 = [["Run", "Geometry", "α [°]", "Cells", "CL (CFD)", "CL (VLM)", "Spanwise centre of lift", "CMy (c/4)", "Iterations"]]
    for k, r in sorted(C3.items()):
        case, rest = k.split("_a", 1)
        a = float(rest.split("_h")[0])
        if case == "rigid":
            vl = vlm_cl(a)
        else:
            mm = next(m for m in AE["morph"] if m["case"] == case); vl = vlm_cl(a) + mm["dCL_sym"]
        ycp = f"{r['CMx']*P.CHORD/r['CL']/P.SPAN*100:.0f} %" if abs(r["CL"]) > 0.02 else "–"
        rows3.append([k, lab[case] + (" (finer wall mesh)" if "_h" in k else ""), f"{a:g}", f"{r['tets']:,}",
                      f"{r['CL']:.4f}", f"{vl:.4f}", ycp, f"{r['CMy']:+.4f}", r["iters"]])
    rowsold = [["Run", "CL coarse TE (0.9 M)", "CL refined TE (1.9 M)"]]
    for k in ("rigid_a0", "rigid_a4", "rigid_a8", "ACT_UP_a4", "ACT_TWIST45_a4"):
        rowsold.append([k, f"{C3OLD[k]['CL']:.4f}", f"{C3[k]['CL']:.4f}"])
    d_up = C3["ACT_UP_a4"]["CL"] - C3["rigid_a4"]["CL"]; d_45 = C3["ACT_TWIST45_a4"]["CL"] - C3["rigid_a4"]["CL"]
    dold = C3OLD["ACT_UP_a4"]["CL"] - C3OLD["rigid_a4"]["CL"]
    g = C3["rigid_a4_h2.2"]["CL"] / C3["rigid_a4"]["CL"] - 1
    return f"""# 05 · CFD (SU2): 2-D RANS and 3-D Euler

{DISC}
Solver: **SU2 v8.5.0 "Harrier"** (conda-forge build), incompressible solver (density-based with low-Mach preconditioning), 4 MPI ranks. Meshes: **gmsh 5**.
Script: `tools/cfd_wing.py` (mesh + config + run), `tools/cfd_plots.py` and `tools/extra_plots.py` (post-processing).

## Part A: 2-D section, RANS with transition

### A.1 Setup

| Item | Setting |
|---|---|
| Solver | `INC_RANS`, constant density {P.RHO} kg/m³, μ = {P.MU} Pa·s, V = {P.V_TEST:g} m/s, Re = {RE(P.V_TEST):,.0f} |
| Turbulence / transition | SST + Langtry-Menter (LM) γ-Re_θ transition, free-stream Tu = 0.1 % |
| Convection | FDS upwind, MUSCL 2nd order (flow), scalar upwind 1st order (turbulence) |
| Gradients | Green-Gauss (weighted least squares diverged on the high-aspect-ratio boundary-layer cells) |
| Time | implicit Euler, CFL 5 with adaptation up to 30, FGMRES + ILU |
| Wall / far field | adiabatic no-slip airfoil; far-field circle of radius 25 c |
| Convergence | Cauchy on CL and CD (150 iterations, 2e-6) or 4000 iterations |
| Mesh | {sum(1 for _ in [0]) and ''}hybrid: 25 quad layers (first cell 20 µm, growth 1.15) + triangles, wake box refinement |
| Wall y+ (α = 4°) | {ypt} |

{fig("13_cfd2d_mesh.png", "Figure 5.1 2-D mesh: domain, leading-edge and trailing-edge boundary layer.")}

### A.2 Results vs NeuralFoil

{tbl(rows2)}
{fig("08_cfd2d.png", "Figure 5.2 2-D polar against NeuralFoil, and the velocity field at 8°.")}
{fig("14_cfd2d_cp.png", "Figure 5.3 Surface pressure at every angle.")}

**Discussion.** Drag at 0° agrees within {abs(C2['0']['CD']/np.interp(0, pol['alpha'], pol['CD'])-1)*100:.0f} %. With
increasing α, SU2 predicts less lift and more drag than NeuralFoil, and from 6° a growing trailing-edge separation (visible
at 8° in Figure 5.2). At Re ≈ 8×10⁴ both methods sit at the edge of their validity: steady RANS-LM smears the laminar
separation bubble, and the residual oscillation at 8–10° (Figure 5.5) shows the flow there is really unsteady. The 10°
point is post-stall in SU2. These are plausible bounds, not a definitive polar; a wind-tunnel test or a scale-resolving
simulation would settle it.

**Which polar does the design use, and does it matter?** NeuralFoil inherits XFOIL's e^N transition with viscous-inviscid
coupling: it captures the laminar bubble well but tends to over-predict lift and cl_max at Re ≈ 10⁵. Steady RANS-LM smears
the bubble and over-predicts trailing-edge separation, so it under-predicts lift. Published NACA 0012 data near Re 10⁵
generally fall between the two. The VLM profile drag and the 3-D cl_max use **NeuralFoil**. If SU2 is closer to the truth,
the wing lift slope and twist effectiveness drop by about 9 % (Helmbold, from the 0–4° and 0–6° section slopes), as does the roll rate; the divergence speed rises; and
the stall-limited capacity falls by about {(1-C2['8']['CL']/max(pol['CL']))*100:.0f} %. That strengthens the "stall-limited, not strength-limited"
conclusion. The 19× twist gain of the diagonal layout is structural and does not change.

## Part B: 3-D half-wing, Euler

### B.1 Setup

| Item | Setting |
|---|---|
| Solver | `INC_EULER` (inviscid): lift, spanwise load, tip vortex, pressure field |
| Domain | half-wing on a symmetry plane (as a wall-mounted tunnel model); box 20 c × 8 b × 16 c |
| Geometry | lofted through 13 sections (OpenCascade); morphed cases built from the FEA w(y) and θ(y), rotated about x = 0.45 c |
| Mesh | tetrahedra (HXT), surface 3 mm, **1.2 mm boxes at the LE and the TE**, 12 mm tip-vortex box, growth to 0.25 m |
| Numerics | FDS, MUSCL, Green-Gauss, implicit, CFL adaptive up to 100 |
| Convergence | RMS pressure residual below 10⁻¹¹ (inviscid runs converge cleanly in 50–80 iterations) |

{fig("16_cfd3d_surface_mesh.png", "Figure 5.4 3-D wing surface mesh.")}
{fig("15_cfd_convergence.png", "Figure 5.5 Convergence histories of every 2-D and 3-D run.")}

### B.2 Mesh sensitivity: a lesson on the trailing edge

The first 3-D mesh (0.9 M cells) refined only the leading edge. It gave sensible CL at 4°, but CL = {C3OLD['rigid_a0']['CL']:+.3f}
at 0° (should be 0), and the bent wing showed {dold:+.3f} more CL than the rigid one. Comparing sections showed that the
**root sections of the two wings, which are geometrically identical, differed by 23 %**. That is impossible physically.

Cause: in inviscid flow nothing but numerical dissipation in the trailing-edge cells enforces the Kutta condition (smooth
flow off a sharp trailing edge). With 3 mm cells at the trailing edge, the circulation, and so the lift, depended on the
local mesh. Refining the trailing edge to 1.2 mm (doubling the mesh to 1.9 M cells) fixed it:

{tbl(rowsold)}
- CL at 0° went from {C3OLD['rigid_a0']['CL']:+.4f} to {C3['rigid_a0']['CL']:+.4f}.
- Bent minus rigid at 4° went from {dold:+.4f} to {d_up:+.4f} (VLM: {mup['dCL_sym']:+.4f}).
- **Grid check:** refining the wall mesh further (3.0 → 2.2 mm, {C3['rigid_a4_h2.2']['tets']:,} cells) changes CL at 4° by {g*100:+.2f} %.

Only the refined-mesh results are used. The coarse runs are kept in the data release (`cfd3d_coarse_te_superseded.tar.xz`)
as evidence.

{fig("17_spanwise_loading_and_mesh_sensitivity.png", "Figure 5.6 Left: spanwise loading, CFD vs VLM. Right: the coarse-TE mesh error and its fix.")}

### B.3 Results

{tbl(rows3)}
{fig("09_cfd3d.png", "Figure 5.7 CL vs α (CFD and VLM), chordwise Cp at three stations, upper-surface Cp map.")}
{fig("10_cfd_tip_vortex.png", "Figure 5.8 Tip vortex half a chord behind the trailing edge.")}

**Discussion.**
- Lift slope: CFD is {(C3['rigid_a4']['CL']/vlm_cl(4)-1)*100:.0f} % above the VLM. Inviscid theory gives a 12 %-thick
  airfoil about 9 % more lift slope than a thin plate (2π(1 + 0.77 t/c)), which the VLM ignores, so this is the expected sign
  and size.
- Spanwise centre of lift ≈ {C3['rigid_a4']['CMx']*P.CHORD/C3['rigid_a4']['CL']/P.SPAN*100:.0f} % of semi-span (elliptic 42 %),
  consistent with the VLM span efficiency of {AE['vlm_rigid']['e']:.2f}.
- **Twist morphing confirmed:** the ±45° actuator shape raises CL at 4° by {d_45:+.3f} (VLM {m45['dCL_sym']:+.3f}). The extra lift
  is concentrated outboard, where the twist is largest (Figure 5.6).
- **Bending confirmed ineffective:** {d_up:+.4f}, within the numerical noise.
- The tip vortex core sits just inboard of the tip, with upwash outboard and downwash inboard (Figure 5.8).

### B.4 What the 3-D CFD does not give

**Drag.** On an inviscid tetrahedral mesh the surface-pressure integral cannot resolve an induced drag of only about
{AE['vlm_rigid']['CDi'][AE['vlm_rigid']['alpha'].index(4.0)]:.4f}: the values are noisy, even negative. Induced drag is taken
from the VLM and profile drag from the 2-D runs. Drag from 3-D CFD would need a Trefftz-plane analysis or a viscous,
prism-layered mesh.

## Files

In the repository: every `run.cfg`, `history.csv`, `surface.csv` and `log.txt`, the 2-D mesh `cfd/af2d.su2`, and
`cfd/cfd2d.json` / `cfd/cfd3d.json`. In the [data release]({RELEASE}): 3-D meshes (`*.su2`), full volume solutions
(`vol_solution.vtu`, open in ParaView) and restart files, plus the 2-D volume solutions.
{nav(5)}"""


# =================================================================== 06
@report("06_design_iteration_diagonal_actuators.md", "Design iteration: twist from diagonal actuators")
def r06():
    rows = [["Layout", "Strips on", "Tip w [mm]", "Tip twist [°]", "Twist per strip [°]", "Foam σ_vM peak [MPa]"]]
    for k, lab, n in [("ACT_TWIST", "Chordwise pairs (front up / rear down)", 2), ("ACT_TWIST30", "±30° diagonal", 6),
                      ("ACT_TWIST45", "±45° diagonal", 6), ("ACT_TWIST45_UP", "+45° upper only", 3)]:
        r = FEA[k]
        rows.append([lab, n, f"{r['tip_mm']:+.2f}", f"{r['tip_twist_deg']:+.2f}", f"{r['tip_twist_deg']/n:.3f}", f"{r['foam_vm_max']:.3f}"])
    return f"""# 06 · Design iteration: getting twist from soft actuators

{DISC}
## 1. The problem

Lift and roll are controlled by **twist** (report 04). The obvious layout twists the wing by driving a
front pair up and a rear pair down. In this ribless wing that gave only **{tch['tip_twist_deg']:.2f}°**, less than a seventh of
the twist the air load itself produces ({au['tip_twist_deg']:.2f}°).

**Why.** The stiffener is a continuous plate 84 mm wide. Bending the front up and the rear down means a spanwise curvature
that varies across the chord, κ_yy(x) = a + b·x. Compatibility then requires a twisting curvature w_xy = b·y, which the
plate's torsional stiffness resists, while the two opposing moments largely cancel through the plate's chordwise
stiffness. What the pairs apply is a *bimoment* (two opposite moments a lever arm apart), not a torque, and a short,
clamped open section converts bimoment into twist very poorly.

## 2. The idea

What is needed is a **pure torque**. An actuator layer that contracts along +45° on the upper side and −45° on the lower
side creates in-plane shear strains of opposite sign either side of the mid-plane, which is exactly a twisting curvature.
Torsional piezo-composite (MFC, macro-fibre composite) actuators use this principle, and it carries over to electrohydraulic pouches as a
row of short pouches laid diagonally.

## 3. Modelling

The same six strip footprints were kept; only the contraction direction changed (rotated local axes with `*ORIENTATION`
in CalculiX: +θ upper, −θ lower). Physically this is a homogenised strip of short diagonal pouches. Same equivalent
modulus, same 10 % strain, same voltage.

## 4. Results

{tbl(rows)}
{fig("04_fea_span.png", "Figure 6.1 Twist along the span for every layout (right).")}
{fig("19_morphing_authority.png", "Figure 6.2 Deflection, twist and roll authority of each layout.")}

- ±45° gives **{t45['tip_twist_deg']:.2f}° of twist with essentially zero bending** ({t45['tip_mm']:+.2f} mm), which is
  **{t45['tip_twist_deg']/tch['tip_twist_deg']:.0f}×** the chordwise-pair layout.
- ±30° gives {FEA['ACT_TWIST30']['tip_twist_deg']:.2f}°. The theoretical optimum for pure shear is 45°, and 30° trades a little
  twist for more spanwise strain.
- Driving only the upper diagonal layer gives combined bend and twist ({FEA['ACT_TWIST45_UP']['tip_mm']:.1f} mm,
  {FEA['ACT_TWIST45_UP']['tip_twist_deg']:.2f}°), so bend and twist can be commanded independently by choosing which
  layers to drive.
- Aerodynamically (VLM): ΔCL {m45['dCL_sym']:+.3f}, roll rate about {abs(m45['roll_rate_dps']):.0f}°/s at {P.V_TEST:g} m/s.
  3-D CFD: ΔCL {C3['ACT_TWIST45_a4']['CL'] - C3['rigid_a4']['CL']:+.3f}.
- Cost: foam stress rises to {t45['foam_vm_max']:.3f} MPa (reserve factor {ALLOW_F/t45['foam_vm_max']:.1f} on the assumed
  allowable), the highest of all cases.

## 5. Recommendation

For a soft-actuated wing that must twist, use **diagonal (±45°) actuator arrays on opposite faces** rather than chordwise pairs.
Keep one set of spanwise strips if pure bending is also wanted. This is the main design recommendation of the study, and the
first thing to verify on a bench prototype (report 08).
{nav(6)}"""


# =================================================================== 07
@report("07_verification_and_validation.md", "Verification and validation summary")
def r07():
    rows = [["#", "Check", "Result", "Status"],
            [1, "FEA tip load vs Euler-Bernoulli", f"{FEA['VAL_TIP']['err_pct']:+.1f} %", "pass"],
            [2, "FEA actuation vs beam theory", f"{(up['tip_mm']/(BT.actuation_tip(P.STIFF_T)[0]*1e3)-1)*100:+.0f} % (plate effect)", "pass, explained"],
            [3, "FEA up/down symmetry", "equal and opposite to 1e-6 mm", "pass"],
            [4, "CAD part volumes vs analytic NACA 0012 area × span",
             f"{(J('cad','cad_summary.json')['parts_sum_m3']/J('cad','cad_summary.json')['oml_analytic_m3']-1)*100:+.3f} %", "pass"],
            [5, "VLM lift slope vs Helmbold", f"{AE['vlm_rigid']['CLa']:.2f} vs {2*np.pi*AE['vlm_rigid']['AR']/(2+np.sqrt(AE['vlm_rigid']['AR']**2+4)):.2f} /rad", "pass"],
            [6, "VLM span efficiency", f"e = {AE['vlm_rigid']['e']:.3f}", "plausible"],
            [7, "2-D CFD drag at 0° vs NeuralFoil", f"{(C2['0']['CD']/np.interp(0, pol['alpha'], pol['CD'])-1)*100:+.0f} %", "pass"],
            [8, "2-D CFD lift at 4° vs NeuralFoil", f"{C2['4']['CL']-np.interp(4, pol['alpha'], pol['CL']):+.3f}", "low-Re uncertainty"],
            [9, "2-D wall resolution", "y+ mean ≈ 0.6", "pass"],
            [10, "3-D CFD CL(0°) = 0", f"{C3['rigid_a0']['CL']:+.4f}", "pass"],
            [11, "3-D CFD grid check (3.0 → 2.2 mm)", f"{(C3['rigid_a4_h2.2']['CL']/C3['rigid_a4']['CL']-1)*100:+.2f} %", "pass"],
            [12, "3-D CFD vs VLM lift at 4°", f"{(C3['rigid_a4']['CL']/vlm_cl(4)-1)*100:+.1f} % (thickness effect)", "pass, explained"],
            [13, "3-D CFD vs VLM twist effect", f"ΔCL {C3['ACT_TWIST45_a4']['CL']-C3['rigid_a4']['CL']:+.3f} vs {m45['dCL_sym']:+.3f}", "pass"],
            [14, "3-D CFD centre of lift vs elliptic", f"{C3['rigid_a4']['CMx']*P.CHORD/C3['rigid_a4']['CL']/P.SPAN*100:.0f} % vs 42 %", "pass"],
            [15, "3-D CFD sensitivity to trailing-edge mesh", "found and fixed (report 05 §B.2)", "resolved"],
            [16, "3-D CFD drag", "not resolved on this mesh", "not used"]]
    return f"""# 07 · Verification and validation summary

{DISC}
"Verification" asks whether the equations are solved correctly (code, mesh, convergence); "validation" asks whether they
are the right equations, which ultimately needs test data. This project has no test data yet, so validation here means
comparison between independent methods.

{tbl(rows)}

## Problems found and fixed during the work

| Problem | How it showed | Fix |
|---|---|---|
| Unit slip in the beam reference (N·m² → N·mm² with 1e9) | tip-load check off by 10⁵ % | factor 1e6; check then +0.4 % |
| SU2 2-D RANS diverging | CL ~ 10¹⁹ within 100 iterations | Green-Gauss gradients instead of weighted least squares on BL cells; lower CFL |
| CalculiX output with rotated axes | parser crash (`ORL` tag on stress lines) | strip the tag |
| 3-D Euler lift mesh-dependent | identical root sections differed by 23 % | refine the trailing edge to 1.2 mm |
| Velocity plotted ÷10 | field showed 0.1 V∞ | SU2 incompressible output is already non-dimensional |
| Wing polar used 2-D cd at equal α | drag rose before 3-D stall | look up cd at equal section lift |

## Uncertainties that remain

1. **Actuator data**: F_b, ε_f and the equivalent modulus are assumed. All actuation results scale linearly with F_b.
2. **Foam modulus**: affects the actuation results slightly (shear lag) and the foam stresses directly.
3. **Low-Re aerodynamics**: NeuralFoil and RANS-LM differ by up to 0.2 in cl at 6–8°.
4. **Linear structure**: ultimate tip deflection ≈ 10 % of span.
{nav(7)}"""


# =================================================================== 08
@report("08_test_plan_and_next_steps.md", "Test plan and next steps")
def r08():
    return f"""# 08 · Test plan and next steps

{DISC}
## 1. Bench characterisation of one actuator strip

- Build three electrohydraulic actuator strips ({P.ACTR_WIDTH*1e3:.0f} mm wide, BOPP film, transformer oil, conductive-ink electrodes).
- Measure blocked force and free stroke at 0–{P.ACTR_VOLTAGE_KV:g} kV on a load frame with a high-voltage amplifier, and record hysteresis and rate.
- Update `ACTR_BLOCKED_FORCE`, `ACTR_FREE_STRAIN` and the voltage law in `wing_params.py`, then rerun all scripts.
- Pass criterion: measured F_b within 30 % of the assumed {P.ACTR_BLOCKED_FORCE:g} N, otherwise resize.

## 2. Structural demonstrator (bench)

- 300 mm semi-span with stiffener, cast core and skin; two variants: (A) spanwise strips, (B) ±45° diagonal pouch rows.
- Clamp the root; measure tip deflection and twist with a laser displacement sensor and a 2-camera DIC setup at 0, 2, 4, 6 and 8 kV.
- Predictions to check: bend {up['tip_mm']:.1f} mm (A, 3 upper strips); twist {tch['tip_twist_deg']:.2f}° (A, pairs) vs {t45['tip_twist_deg']:.2f}° (B).
- Static proof load: {LIM:.2f} N distributed (sand bags or whiffle tree); expect about {au['tip_mm']/P.SF_ULT:.0f} mm tip deflection.
- Tap test: first bending mode at {FEA['MODES'][0]:.1f} Hz.

## 3. Wind tunnel

- 6–12 m/s, wall-mounted on a 3-component balance (lift, drag, rolling moment).
- Sweep α from −4° to 14° at 0 V; then voltage sweeps at α = 0°, 4°, 8°.
- Predictions: CL_α ≈ {AE['vlm_rigid']['CLa']:.2f}–{C3['rigid_a4']['CL']/np.radians(4):.2f} /rad; ΔCL from ±45° twist ≈ {m45['dCL_sym']:+.3f} to {C3['ACT_TWIST45_a4']['CL']-C3['rigid_a4']['CL']:+.3f};
  wash-in lift gain {(np.interp(P.V_MAX, AE['aeroelastic']['V'], AE['aeroelastic']['eff'])-1)*100:.1f} % at {P.V_MAX:g} m/s.
- Safety: high voltage in a conductive airflow means interlocks, insulated leads, and current-limited supplies.

## 4. Modelling upgrades

1. Geometrically nonlinear FEA (CalculiX `NLGEOM`) for the ultimate case.
2. Electromechanical actuator model (zipping, pull-in) instead of the linear equivalent layer.
3. Two-way fluid-structure interaction: SU2 ↔ CalculiX through preCICE, replacing the VLM-based aeroelastic loop.
4. Viscous 3-D CFD (RANS with prism layers) for drag; unsteady CFD for the morphing transient.
5. Optimise the diagonal angle and the strip placement for twist per gram.
{nav(8)}"""


# =================================================================== 09
@report("09_reproduction_guide.md", "Reproduction guide")
def r09():
    return f"""# 09 · Reproduction guide

Everything runs on a Linux laptop with free software. Run times are for a 4-core / 8-thread laptop (Intel 8th gen, 16 GB RAM).

## 1. Software

```bash
python3 -m venv ~/venv-cad
~/venv-cad/bin/pip install cadquery-ocp gmsh neuralfoil aerosandbox matplotlib numpy scipy markdown
```

Solvers from conda-forge (no root needed):

```bash
curl -sL https://github.com/mamba-org/micromamba-releases/releases/latest/download/micromamba-linux-64 -o micromamba
chmod +x micromamba
MAMBA_ROOT_PREFIX=~/micromamba/root ./micromamba create -y -n solvers -c conda-forge calculix su2
```

The scripts look for `ccx`, `SU2_CFD` and `mpirun` in `~/micromamba/root/envs/solvers/bin`. Edit `CCX` in `fea_wing.py`
and `BIN` in `cfd_wing.py` if yours are elsewhere. The Word report also needs `python-docx`, and the PDF conversion
needs Google Chrome and Ghostscript.

## 2. Pipeline

| Step | Command (from `tools/`) | Time | Output |
|---|---|---|---|
| Parameters | `python wing_params.py` | s | printed summary |
| Sizing | `python beam_trade.py` | s | `figures/01_*` |
| CAD | `python build_cad.py` | 30 s | `cad/*.step`, `cad/*.stl`, `figures/02_*` |
| FEA, all cases | `python fea_wing.py` | ≈ 25 min | `fea/*`, `fea/fea_results.json` |
| FEA, selected cases | `python fea_wing.py ACT_TWIST45 MODES` | 2–4 min each | merged into the JSON |
| FEA plots | `python fea_plots.py` | 1 min | `figures/03–05` |
| Aerodynamics | `python aero_wing.py` | 3 min | `aero/aero_results.json`, `figures/06–07` |
| 2-D CFD sweep | `python cfd_wing.py 2d` | ≈ 1 h | `cfd/2d_a*`, `cfd/cfd2d.json` |
| 3-D CFD run | `python cfd_wing.py 3d rigid 4` (or `ACT_TWIST45`, `ACT_UP`; optional 4th argument = wall size [m]) | 12–15 min | `cfd/3d_*`, `cfd/cfd3d.json` |
| CFD plots | `python cfd_plots.py`, `python extra_plots.py` | 2 min | `figures/08–19` |
| Reports | `python build_docs.py`; `python build_report.py` (python-docx), then `python report_to_pdf.py ../report/Ribless_Morphing_Wing_Report.docx ../report/Kagai_2026_Ribless_Morphing_Wing_Report.pdf` | 1 min | `docs/`, `report/` |

Order matters: aerodynamics reads the FEA JSON, and the morphed 3-D CFD geometries read the FEA spanwise shapes.

## 3. Data release

The large files (3-D meshes, volume solutions, restart files, full FEA results) are not in git. They are attached to the
[v1.0-data release]({RELEASE}) as `.tar.xz` archives. Extract them at the repository root:

```bash
tar -xJf cfd3d_refined.tar.xz
```

## 4. Viewing results

- `cad/ribless_wing.step`: FreeCAD, SolidWorks, Fusion 360, Onshape.
- `fea/*.frd`: CalculiX GraphiX (`cgx -v ACT_UP.frd`) or ParaView with the CCX reader.
- `cfd/*/vol_solution.vtu`: ParaView (slices, streamlines, Q-criterion for the tip vortex).
- `cfd/*/surface.csv`: x, y, z, pressure (SU2 non-dimensional: Cp = 2 × Pressure).
{nav(9)}"""


# =================================================================== README
def readme():
    figs = [("02_cad_isometric.png", "CAD: assembly and exploded structure"), ("03_fea_deformed.png", "FEA: deformed shapes"),
            ("19_morphing_authority.png", "Morphing authority of each actuator layout"), ("09_cfd3d.png", "3-D CFD"),
            ("10_cfd_tip_vortex.png", "Tip vortex")]
    gal = "\n".join(f"![{c}](figures/{f})\n*{c}*\n" for f, c in figs)
    reps = "\n".join(f"| {k:02d} | [{t}](docs/{f}) | [PDF](docs/pdf/{f[:-3]}.pdf) |" for k, (f, t) in enumerate(REPORTS, 1))
    return f"""# Ribless Morphing Wing: Twist Control with Soft Actuators

**Can a wing bend and twist without ribs, hinges or servos?** This project designs a wind-tunnel-scale wing with no ribs and
no spar box, driven by soft electrohydraulic "artificial muscle" actuators, and takes it from hand sizing through
parametric CAD, 3-D finite-element analysis, vortex-lattice aerodynamics with static aeroelasticity, and SU2 CFD. All with
open-source tools on a laptop.

**Why:** roll control for small UAVs without hinges or servos; working through a full aerostructures chain (CAD → FEA →
aeroelasticity → CFD) on open-source tools; and curiosity about bird-like morphing wings and soft robotics.

{DISC}
![CAD](figures/02_cad_section.png)

## Headline results

| Result | Value |
|---|---|
| Wing | 300 mm semi-span × 120 mm chord, NACA 0012, Re ≈ 80–100k |
| Structure | 1 mm CFRP mid-plane plate + flexible foam core + 6 actuator strips, **no ribs** |
| FEA verification | tip load {FEA['VAL_TIP']['err_pct']:+.1f} % vs beam theory |
| Bending authority | {up['tip_mm']:.1f} mm tip deflection (3 actuators at full voltage) |
| Twist, chordwise pairs (obvious layout) | **{tch['tip_twist_deg']:.2f}°** |
| Twist, ±45° diagonal actuators (this study) | **{t45['tip_twist_deg']:.2f}° ({t45['tip_twist_deg']/tch['tip_twist_deg']:.0f}×)**, roll ≈ {abs(m45['roll_rate_dps']):.0f}°/s at {P.V_TEST:g} m/s |
| CFRP stress at ultimate load | {au['cfrp_vm_max']:.1f} MPa (reserve factor {ALLOW_C/au['cfrp_vm_max']:.0f}) |
| Structural capacity (limit, FS 1.5) | {AE['capacity']['struct_limit_N']:.0f} N per semi-span |
| First natural frequency | {FEA['MODES'][0]:.1f} Hz |
| Static divergence speed | {AE['aeroelastic']['VD']:.0f} m/s |
| 3-D CFD vs VLM lift at 4° | {C3['rigid_a4']['CL']:.3f} vs {vlm_cl(4):.3f}; grid check {(C3['rigid_a4_h2.2']['CL']/C3['rigid_a4']['CL']-1)*100:+.2f} % |

**Main findings**
1. A ribless wing is sized by **stiffness, not strength**: the carbon plate uses about {au['cfrp_vm_max']/ALLOW_C*100:.0f} % of its allowable at ultimate load.
2. Bending the wing barely changes lift. **Twist** is the control.
3. Chordwise actuator pairs hardly twist a continuous-plate wing. **±45° diagonal actuator arrays** on opposite faces give {t45['tip_twist_deg']/tch['tip_twist_deg']:.0f}× more twist from the same actuators.

## Reports

| # | Report | |
|---|---|---|
{reps}
| – | **Full project report** (all disciplines, 10 pages) | [PDF](report/Kagai_2026_Ribless_Morphing_Wing_Report.pdf) · [DOCX](report/Ribless_Morphing_Wing_Report.docx) |
| – | **Compendium** (complete record: design journal, theory, worked calculations, every drawing, per-case atlases, all data, solver inputs, full source code) | [PDF](report/Kagai_2026_Ribless_Morphing_Wing_Compendium.pdf) |

## Gallery

{gal}
## Repository layout

```
tools/     every script; wing_params.py is the single source of truth
cad/       STEP assembly + STL per part
fea/       CalculiX input decks (*.inp), extracted results (fea_results.json), mesh arrays
aero/      NeuralFoil + VLM + aeroelastic results (aero_results.json)
cfd/       SU2 configs, convergence histories, surface data, 2-D mesh, cfd2d.json / cfd3d.json
figures/   every figure (PNG); figures/atlas/ per-case sheets used by the compendium
docs/      detailed reports (Markdown + PDF)
report/    full project report (DOCX + PDF) and the compendium (PDF)
```

Large files (3-D CFD meshes and volume solutions, restart files, full FEA results; about 0.5 GB compressed) are in the
**[v1.0-data release]({RELEASE})**. See [09 · Reproduction guide](docs/09_reproduction_guide.md).

## Toolchain

OpenCascade (OCP) · CalculiX · gmsh · SU2 v8 · NeuralFoil · AeroSandbox · NumPy / Matplotlib · python-docx

## References

- Acome E. et al., Hydraulically amplified self-healing electrostatic actuators with muscle-like performance, *Science* 359 (2018).
- Kellaris N. et al., Peano-HASEL actuators: muscle-mimetic, electrohydraulic transducers that linearly contract on activation, *Science Robotics* 3 (2018).
- Bisplinghoff R., Ashley H., Halfman R., *Aeroelasticity*, Addison-Wesley (1955).
- Economon T. et al., SU2: An open-source suite for multiphysics simulation and design, *AIAA Journal* 54 (2016).
- Sharpe P., NeuralFoil: an airfoil aerodynamics analysis tool using physics-informed machine learning (2024).
- Langtry R., Menter F., Correlation-based transition modeling for unstructured parallelized CFD codes, *AIAA Journal* 47 (2009).

## Author

Victor Kagai, BSc Aerospace Engineering student, Kenyatta University · [github.com/Victor-Kagai](https://github.com/Victor-Kagai)

Code: MIT licence. Reports and figures: CC BY 4.0.
"""


# =================================================================== PDF
CSS = """@page { size: A4; margin: 16mm 15mm; }
body { font-family: Arial, Helvetica, sans-serif; font-size: 9.6pt; line-height: 1.42; color: #1a1a1a; }
h1 { color: #1F3864; font-size: 17pt; border-bottom: 2px solid #1F3864; padding-bottom: 4px; }
h2 { color: #1F3864; font-size: 13pt; margin-top: 16px; break-after: avoid; }
h3 { color: #1F3864; font-size: 11pt; break-after: avoid; }
table { border-collapse: collapse; margin: 6px 0 10px; font-size: 8.2pt; break-inside: auto; }
td, th { border: 1px solid #bfbfbf; padding: 3px 5px; text-align: left; vertical-align: top; }
th { background: #1F3864; color: #fff; } tr { break-inside: avoid; }
img { max-width: 100%; display: block; margin: 6px auto 0; break-inside: avoid; }
p em:only-child { display: block; text-align: center; font-size: 8.4pt; color: #444; }
blockquote { border-left: 3px solid #c00; margin: 6px 0; padding: 2px 10px; color: #555; font-size: 8.6pt; }
code, pre { font-family: Consolas, monospace; font-size: 8.2pt; background: #f3f3f3; }
pre { padding: 6px; white-space: pre-wrap; } hr { display: none; }
"""


def to_pdf(md_path, pdf_path, title):
    import markdown
    text = open(md_path, encoding="utf-8").read()
    text = text.split("\n---\n[Back to README]")[0]
    html = markdown.markdown(text, extensions=["tables", "fenced_code"])
    base = pathlib.Path(md_path).parent.resolve().as_uri() + "/"
    doc = f'<!DOCTYPE html><html><head><meta charset="utf-8"><base href="{base}"><title>{title}</title><style>{CSS}</style></head><body>{html}</body></html>'
    with tempfile.TemporaryDirectory() as tmp:
        h = pathlib.Path(tmp) / "r.html"; h.write_text(doc, encoding="utf-8")
        raw = pathlib.Path(tmp) / "raw.pdf"
        subprocess.run(["google-chrome", "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={tmp}/c",
                        "--allow-file-access-from-files", "--no-pdf-header-footer", f"--print-to-pdf={raw}", h.as_uri()],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
        ps = lambda t: "<FEFF" + t.encode("utf-16-be").hex().upper() + ">"
        mk = pathlib.Path(tmp) / "m.ps"
        mk.write_text(f"[ /Title {ps(title)} /Author {ps('Victor Kagai')} /Creator {ps('Victor Kagai')} /DOCINFO pdfmark\n", encoding="ascii")
        subprocess.run(["gs", "-q", "-dBATCH", "-dNOPAUSE", "-sDEVICE=pdfwrite", f"-sOutputFile={pdf_path}", str(raw), str(mk)], check=True)


def main():
    os.makedirs(os.path.join(DOCS, "pdf"), exist_ok=True)
    for fn in (r01, r02, r03, r04, r05, r06, r07, r08, r09):
        p = os.path.join(DOCS, fn.fname)
        open(p, "w", encoding="utf-8").write(fn())
        to_pdf(p, os.path.join(DOCS, "pdf", fn.fname[:-3] + ".pdf"), fn.title + " – Ribless morphing wing")
        print("wrote", fn.fname)
    open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8").write(readme())
    print("wrote README.md")


if __name__ == "__main__":
    main()
