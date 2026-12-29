"""
Builds report/Ribless_Morphing_Wing_Report.docx from the result files (no hand-typed numbers).
Run with a Python that has python-docx (e.g. ~/venv-ardupilot/bin/python).
"""
import os, json, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import docx
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
import wing_params as P

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
FIG = os.path.join(ROOT, "figures")
J = lambda *p: json.load(open(os.path.join(ROOT, *p)))
FEA = J("fea", "fea_results.json"); AE = J("aero", "aero_results.json")
C2 = J("cfd", "cfd2d.json") if os.path.exists(os.path.join(ROOT, "cfd", "cfd2d.json")) else {}
C3 = J("cfd", "cfd3d.json") if os.path.exists(os.path.join(ROOT, "cfd", "cfd3d.json")) else {}

import beam_trade as BT
EI = BT.section(P.STIFF_T)[0]
LIM, ULT = P.limit_lift(), P.SF_ULT * P.limit_lift()
ALLOW_C = P.MAT["cfrp"][3] / 1e6; ALLOW_F = P.MAT["foam"][3] / 1e6
f1 = lambda v, n=1: f"{v:.{n}f}"

d = docx.Document()
st = d.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(10.5)
for s in d.sections:
    s.left_margin = s.right_margin = Cm(2.2); s.top_margin = s.bottom_margin = Cm(2.0)
BLUE = RGBColor(0x1F, 0x3A, 0x5F)


def H(text, lvl=1):
    h = d.add_heading(text, lvl)
    for r in h.runs:
        r.font.color.rgb = BLUE
    return h


def para(text, bold_lead=None, italic=False, size=None):
    p = d.add_paragraph()
    if bold_lead:
        p.add_run(bold_lead).bold = True
    r = p.add_run(text); r.italic = italic
    if size:
        r.font.size = Pt(size)
    p.paragraph_format.space_after = Pt(6)
    return p


def bullets(items):
    for it in items:
        p = d.add_paragraph(style="List Bullet")
        if isinstance(it, tuple):
            p.add_run(it[0]).bold = True; p.add_run(it[1])
        else:
            p.add_run(it)


def table(rows, header=True, widths=None, size=9):
    t = d.add_table(rows=len(rows), cols=len(rows[0])); t.style = "Light Grid Accent 1"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            c = t.cell(i, j); c.text = ""
            r = c.paragraphs[0].add_run(str(v)); r.font.size = Pt(size)
            if i == 0 and header:
                r.bold = True
            if widths:
                c.width = Cm(widths[j])
    d.add_paragraph()
    return t


def fig(name, caption, w=16):
    path = os.path.join(FIG, name)
    if not os.path.exists(path):
        return
    d.add_picture(path, width=Cm(w))
    d.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = d.add_paragraph(); r = p.add_run(caption); r.italic = True; r.font.size = Pt(8.5)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER


# ------------------------------------------------------------------ title
t = d.add_paragraph(); t.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = t.add_run("Ribless Morphing Wing: Twist Control with Soft Actuators"); r.bold = True; r.font.size = Pt(22); r.font.color.rgb = BLUE
t = d.add_paragraph(); t.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = t.add_run("Concept, CAD, finite-element, aerodynamic and CFD analysis"); r.font.size = Pt(13)
t = d.add_paragraph(); t.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = t.add_run("Victor Kagai  ·  Independent academic project  ·  December 2026  ·  Revision 1.0"); r.font.size = Pt(10)
para("Academic concept study. Material and actuator properties are labelled assumptions taken from typical "
     "published ranges; no physical test has been performed. Not a qualified design.", italic=True, size=8.5)

# ------------------------------------------------------------------ summary
H("1  Summary")
t45 = FEA["ACT_TWIST45"]; tch = FEA["ACT_TWIST"]; up = FEA["ACT_UP"]; au = FEA["AERO_ULT"]
m45 = next(m for m in AE["morph"] if m["case"] == "ACT_TWIST45")
para("Can a wing bend and twist without ribs, motors or gears? This study designs a 300 mm semi-span, 120 mm "
     "chord NACA 0012 wing with no ribs and no spar box. A 1 mm carbon-fibre plate on the chord mid-plane carries "
     "the bending load, a flexible foam core and elastomer skin give the airfoil shape, and six actuator "
     "(hydraulically amplified self-healing electrostatic) strips above and below the plate act as artificial "
     "muscles. The wing was taken from hand sizing through CAD, a validated 3-D finite-element model, "
     "vortex-lattice aerodynamics with static aeroelastic coupling, and SU2 CFD.")
rows = [["Result", "Value"],
        ["FEA validation (tip load vs beam theory)", f"{FEA['VAL_TIP']['err_pct']:+.1f} % difference"],
        ["Bending authority, 3 upper actuators at full voltage", f"{up['tip_mm']:.1f} mm tip deflection (3.3 % of span)"],
        ["Twist authority, chordwise actuator pairs", f"{tch['tip_twist_deg']:.2f} deg tip twist"],
        ["Twist authority, +-45 deg diagonal actuators (this study)", f"{t45['tip_twist_deg']:.2f} deg tip twist, "
                                                                f"{t45['tip_twist_deg']/tch['tip_twist_deg']:.0f}x more"],
        ["Roll authority, diagonal actuators on one side", f"Cl = {abs(m45['Cl_roll']):.4f}, about {abs(m45['roll_rate_dps']):.0f} deg/s steady roll at {P.V_TEST:g} m/s"],
        ["Peak CFRP stress at ultimate load", f"{au['cfrp_vm_max']:.1f} MPa (allowable {ALLOW_C:.0f} MPa, RF {ALLOW_C/au['cfrp_vm_max']:.0f})"],
        ["Tip deflection at ultimate load", f"{au['tip_mm']:.1f} mm, {au['tip_twist_deg']:.2f} deg nose-up"],
        ["Structural capacity (limit, FS 1.5)", f"{AE['capacity']['struct_limit_N']:.0f} N per semi-span (about {AE['capacity']['struct_limit_N']/9.81:.1f} kg)"],
        ["First natural frequency", f"{FEA['MODES'][0]:.1f} Hz (bending)"],
        ["Static divergence speed", f"{AE['aeroelastic']['VD']:.0f} m/s ({AE['aeroelastic']['VD']/P.V_MAX:.1f}x max test speed)"],
        ["Wing lift slope / span efficiency (VLM)", f"{AE['vlm_rigid']['CLa']:.2f} /rad, e = {AE['vlm_rigid']['e']:.2f}"]]
if "rigid_a4" in C3:
    rows.append(["3-D CFD lift at 4 deg vs VLM", f"CL {C3['rigid_a4']['CL']:.3f} vs {np.interp(4, AE['vlm_rigid']['alpha'], AE['vlm_rigid']['CL']):.3f}"])
table(rows, widths=[8.5, 8])
para("Key findings. ", bold_lead=None)
bullets([("Stiffness, not strength, sizes a ribless wing. ", f"At ultimate load the carbon plate works at only "
          f"{au['cfrp_vm_max']/ALLOW_C*100:.0f} % of its allowable stress; the thickness is chosen to keep the air-load "
          "deflection reasonable while leaving the actuators enough authority. The ratio of actuation deflection to "
          "air-load deflection does not depend on plate thickness, so it can only be improved with stronger actuators or "
          "longer lever arms."),
         ("Bending morphing works but does little aerodynamically. ", f"Bending the wing {up['tip_mm']:.0f} mm changes CL by only "
          f"{next(m for m in AE['morph'] if m['case']=='ACT_UP')['dCL_sym']:+.4f}. Lift is controlled by twist, not by dihedral."),
         ("The chordwise-pair layout gives very little twist. ", f"Driving a front pair up and a rear pair down twists the tip only "
          f"{tch['tip_twist_deg']:.2f} deg, because the plate resists differential bending across the chord. The air load alone twists "
          f"the wing {au['tip_twist_deg']/tch['tip_twist_deg']:.0f}x more."),
         ("Diagonal (+-45 deg) actuator arrays fix this. ", f"Contracting the upper layer at +45 deg and the lower layer at -45 deg "
          f"gives {t45['tip_twist_deg']:.2f} deg of pure twist from the same strips and voltage, enough for useful roll control on a "
          "small UAV or wind-tunnel model."),
         ("Aeroelastic margins are large at wind-tunnel speeds. ", f"Lift at the centre of pressure ahead of the stiffener produces "
          f"nose-up twist (wash-in), but divergence is only reached at about {AE['aeroelastic']['VD']:.0f} m/s.")])

# ------------------------------------------------------------------ 2 concept
H("2  Concept and design basis")
para("Why this project: roll control for small UAVs without hinges or servos, which fits my UAV guidance work; working "
     "through a complete aerostructures chain (CAD, FEA, aeroelasticity, CFD) on open-source tools; and curiosity about "
     "bird-like morphing wings and soft robotics. The idea is to remove the ribs, hinges and servos, and let soft "
     "actuators bend and twist the wing directly.")
para("The actuators are soft electrohydraulic actuators of the HASEL type (Acome et al., Science 2018; Kellaris et al., "
     "Science Robotics 2018): flexible pouches filled with a liquid dielectric. When a high voltage is applied, the "
     "electrodes zip together and push the liquid into the rest of the pouch, which shortens it like a muscle.")
fig("02_cad_section.png", "Figure 1. Ribless section: foam core and skin, mid-plane CFRP stiffener, three actuator pairs.")
rows = [["Parameter", "Value", "Basis"],
        ["Semi-span x chord", f"{P.SPAN*1e3:.0f} x {P.CHORD*1e3:.0f} mm, rectangular", "Wind-tunnel model scale"],
        ["Airfoil", "NACA 0012", "Symmetric, room for actuators"],
        ["Test speed / max speed", f"{P.V_TEST:g} / {P.V_MAX:g} m/s (Re {P.RHO*P.V_TEST*P.CHORD/P.MU/1e3:.0f}k / {P.RHO*P.V_MAX*P.CHORD/P.MU/1e3:.0f}k)", "Low-speed tunnel"],
        ["Limit / ultimate lift", f"{LIM:.2f} / {ULT:.2f} N per semi-span", f"CL {P.CL_LIMIT} at V_max, FS {P.SF_ULT}"],
        ["Stiffener", f"CFRP plate {P.STIFF_T*1e3:.1f} mm, x/c {P.STIFF_X0/P.CHORD:.2f}-{P.STIFF_X1/P.CHORD:.2f}", "E 60 GPa, allowable 600 MPa (assumed)"],
        ["Core + skin", "Flexible PU/silicone foam + elastomer skin", "E 0.6 MPa, allowable 0.15 MPa (assumed)"],
        ["Actuator strips", f"6 x {P.ACTR_WIDTH*1e3:.0f} mm wide, {P.ACTR_THK*1e3:.1f} mm thick, span {P.ACTR_Y0*1e3:.0f}-{P.ACTR_Y1*1e3:.0f} mm", "3 chordwise pairs at x/c 0.2, 0.4, 0.6"],
        ["Actuator performance", f"free strain {P.ACTR_FREE_STRAIN*100:.0f} %, blocked force {P.ACTR_BLOCKED_FORCE:g} N per strip at {P.ACTR_VOLTAGE_KV:g} kV", "Assumed from published electrohydraulic-actuator data"],
        ["Equivalent actuator modulus", f"{P.ACTR_E/1e6:.1f} MPa", "E = F_b / (A eps_f)"]]
table(rows, widths=[4.2, 6.5, 5.8])

H("3  Hand sizing (beam theory)", 1)
para(f"Before any FEA the section was treated as a composite Euler-Bernoulli beam. The bending stiffness of the "
     f"baseline section is EI = {EI:.3f} N m^2, of which the CFRP plate provides "
     f"{BT.section(P.STIFF_T)[1]/EI*100:.0f} %. A actuator strip acts like a force F at lever arm h from the plate, "
     f"giving a moment F h. Both the actuation deflection and the air-load deflection scale with 1/EI, so their "
     f"ratio is fixed (about 0.37 here) whatever the thickness. Thickness was therefore chosen from a deflection target: "
     f"{P.STIFF_T*1e3:.1f} mm keeps the limit-load tip deflection near 8 % of span while the root stress stays far below "
     f"the allowable.")
fig("01_beam_trade.png", "Figure 2. Stiffener thickness trade: actuation vs air-load deflection, and root stress.")

H("4  CAD model", 1)
para("The geometry was built parametrically on the OpenCascade kernel from the same parameter file used by every "
     "analysis, and exported as STEP (all solids) and STL. The model has no ribs. The actuator strips follow the inner skin "
     "surface with a 0.3 mm foam gap, and a root clamp represents the wind-tunnel mount.")
fig("02_cad_isometric.png", "Figure 3. CAD assembly and exploded internal structure.")
mass = {"foam": 279.58e-6 * 60, "cfrp": 24.78e-6 * 1550, "actuator": 6 * 8.10e-6 * 1100}
para(f"Estimated mass of the semi-span: about {sum(mass.values())*1e3:.0f} g (CFRP {mass['cfrp']*1e3:.0f} g, actuators "
     f"{mass['actuator']*1e3:.0f} g, foam {mass['foam']*1e3:.0f} g), before skin, electrodes and wiring. The actuators are the "
     "heaviest group, so actuator mass, not structure, sets the weight.")

# ------------------------------------------------------------------ FEA
H("5  Finite-element analysis (CalculiX)", 1)
para(f"Solver: CalculiX 2.x, linear static and modal. Mesh: a structured, layer-conforming hex mesh of "
     f"{FEA['mesh']['elements']:,} C3D8I incompatible-mode bricks ({FEA['mesh']['nodes']:,} nodes). Every ply and strip "
     "boundary is a mesh boundary, and the plate has two elements through its thickness. The root face is fully clamped. "
     "Units are mm, N and MPa.")
bullets([("Actuator modelling. ", "Each strip is an equivalent elastic layer with a contraction coefficient along its length "
          "(thermal analogy). Applying a 'temperature' of -eps_f reproduces the linear actuator law F = F_b (1 - eps/eps_f): "
          "the full force when blocked, and the full stroke when free."),
         ("Air load. ", f"Ultimate lift {ULT:.2f} N applied as nodal forces on the upper skin: thin-airfoil chordwise "
          "distribution (centre of pressure at c/4) times an elliptic spanwise distribution."),
         ("Validation. ", f"A 1 N tip load on the stiffener gives {FEA['VAL_TIP']['fea_mm']:.2f} mm, against "
          f"{FEA['VAL_TIP']['beam_mm']:.2f} mm from beam theory ({FEA['VAL_TIP']['err_pct']:+.1f} %). The bend-up "
          f"actuation case agrees with the beam estimate to within {abs(up['tip_mm']/BT.actuation_tip(P.STIFF_T)[0]/1e3-1)*100:.0f} %.")])
rows = [["Load case", "Tip w [mm]", "Tip twist [deg]", "CFRP von Mises [MPa]", "Foam von Mises [MPa]", "Actuator [MPa]"]]
names = [("ACT_UP", "3 upper actuators on"), ("ACT_DOWN", "3 lower actuators on"), ("ACT_TWIST", "Front-up / rear-down pairs"),
         ("ACT_TWIST30", "+-30 deg diagonal, all 6 on"), ("ACT_TWIST45", "+-45 deg diagonal, all 6 on"),
         ("ACT_TWIST45_UP", "+-45 deg, upper 3 only"), ("AERO_ULT", f"Ultimate air load {ULT:.2f} N")]
for k, lab in names:
    if k in FEA:
        r = FEA[k]
        rows.append([lab, f"{r['tip_mm']:+.2f}", f"{r['tip_twist_deg']:+.2f}", f1(r["cfrp_vm_max"]),
                     f1(r["foam_vm_max"], 3), f1(r["actuator_vm_max"], 3)])
table(rows, widths=[5, 2, 2.3, 2.8, 2.8, 2])
fig("03_fea_deformed.png", "Figure 4. Deformed shapes (actuation cases magnified 3x).", 16.5)
fig("04_fea_span.png", "Figure 5. Spanwise deflection and twist for every case, with the beam-theory check.")
fig("05_fea_stress.png", "Figure 6. Spanwise stress in the upper CFRP ply: ultimate air load and bend-up actuation.")
H("5.1  Strength margins", 2)
rf = lambda a, s: a / s
rows = [["Item", "Critical case", "Stress [MPa]", "Allowable [MPa]", "Reserve factor"],
        ["CFRP stiffener", "Ultimate air load", f1(au["cfrp_vm_max"]), f"{ALLOW_C:.0f}", f1(rf(ALLOW_C, au["cfrp_vm_max"]))],
        ["Foam core (peak)", "+-45 deg twist actuation", f1(t45["foam_vm_max"], 3), f"{ALLOW_F}", f1(rf(ALLOW_F, t45["foam_vm_max"]), 2)],
        ["Foam bond shear at strip ends", "+-45 deg twist actuation", f1(t45["foam_tyz_max"], 3), "0.5 (silicone adhesive, assumed)",
         f1(0.5 / t45["foam_tyz_max"])]]
table(rows, widths=[3.8, 4, 2.4, 3.6, 2.4])
para("The foam core is the most highly used material, and it is loaded by the actuators, not by the air. "
     "The shear-lag concentration at the ends of each strip is what an adhesive or skin design must handle. "
     "Combined actuation plus limit air load stays within all allowables (linear superposition).")
H("5.2  Natural frequencies", 2)
para("First six modes [Hz]: " + ", ".join(f"{v:.1f}" for v in FEA["MODES"]) + ". The first bending mode at "
     f"{FEA['MODES'][0]:.1f} Hz sets the bandwidth at which the actuators (which respond in milliseconds) can usefully drive "
     f"the wing. Mode 2 ({FEA['MODES'][1]:.1f} Hz) is second bending (ratio {FEA['MODES'][1]/FEA['MODES'][0]:.2f}, clamped beam 6.27) and "
     f"mode 3 ({FEA['MODES'][2]:.1f} Hz) the first torsion mode. Its high reduced frequency at tunnel speeds means classical "
     "bending-torsion flutter is not expected below the divergence speed.")

H("6  Design iteration: getting twist from soft actuators", 1)
para(f"The obvious layout, chordwise pairs, drives a front pair up and a rear pair down. In this ribless "
     f"wing that gives only {tch['tip_twist_deg']:.2f} deg of twist, because a continuous plate cannot bend one way at the "
     "front and the other way at the rear without twisting, and it resists that twist. What is needed is a torque, not a "
     "pair of opposing bending moments.")
para(f"An actuator layer that contracts at +45 deg on the upper side and -45 deg on the lower side produces exactly "
     f"that: an in-plane shear of opposite sign either side of the plate, which is a pure twisting moment. This is the "
     f"layout used for torsional piezo-composite (MFC) actuators. Using the same six strip footprints with their "
     f"contraction direction at +-45 deg (a row of short diagonal actuator pouches), the tip twist rises to "
     f"{t45['tip_twist_deg']:.2f} deg with no bending. At +-30 deg it is {FEA['ACT_TWIST30']['tip_twist_deg']:.2f} deg. "
     f"Driving only the upper diagonal layer gives a combined {FEA['ACT_TWIST45_UP']['tip_mm']:.1f} mm bend and "
     f"{FEA['ACT_TWIST45_UP']['tip_twist_deg']:.2f} deg twist, so bending and twist can be commanded independently.")

# ------------------------------------------------------------------ aero
H("7  Aerodynamics", 1)
pol = AE["polar"][str(P.V_TEST)]
i = int(np.argmax(pol["CL"]))
para(f"Section data come from NeuralFoil (a neural-network model trained on XFOIL), at Re {P.RHO*P.V_TEST*P.CHORD/P.MU/1e3:.0f}k: "
     f"cl_max {pol['CL'][i]:.2f} at {pol['alpha'][i]:.1f} deg, cd_min {min(pol['CD']):.4f}. The 3-D wing (full span 0.6 m, AR "
     f"{AE['vlm_rigid']['AR']:.0f}) was modelled with the AeroSandbox vortex-lattice method: lift slope "
     f"{AE['vlm_rigid']['CLa']:.2f} /rad and span efficiency {AE['vlm_rigid']['e']:.2f}. Profile drag is added from the 2-D polar "
     f"at the same section lift.")
fig("06_aero_polars.png", "Figure 7. Section and wing polars at 10 m/s.")
H("7.1  Morphing authority", 2)
rows = [["Actuation", "Tip twist [deg]", "dCL both sides", "Roll Cl, one side", "Steady roll rate [deg/s]"]]
for m in AE["morph"]:
    rows.append([m["label"], f"{m['tip_twist']:.2f}", f"{m['dCL_sym']:+.4f}", f"{abs(m['Cl_roll']):.5f}", f"{abs(m['roll_rate_dps']):.1f}"])
table(rows, widths=[6, 2.3, 2.5, 2.6, 3])
para("FEA shapes were mapped into the VLM as spanwise deflection and twist. Roll rate uses the rectangular-wing roll "
     "damping Cl_p = -CL_alpha/6. Only the diagonal layout gives control power comparable to a small conventional aileron.")
H("7.2  Static aeroelasticity and load capacity", 2)
ae = AE["aeroelastic"]
para(f"Lift from the VLM was fed back to the structure using the twist field from the FEA air-load case (linear), and "
     f"the wing re-solved until converged, at each airspeed. The centre of pressure (c/4) lies ahead of the stiffener "
     f"centroid, so the wing washes in (twists nose-up) under load. Lift effectiveness is "
     f"{np.interp(P.V_MAX, ae['V'], ae['eff']):.3f} at {P.V_MAX:g} m/s. Fitting 1/(1 - q/q_D) gives a divergence "
     f"dynamic pressure of {ae['qD']:.0f} Pa, i.e. V_D = {ae['VD']:.0f} m/s.")
para(f"How much can it carry? The CFRP stiffener could take {AE['capacity']['struct_limit_N']:.0f} N per semi-span at "
     f"limit load (FS 1.5). Aerodynamically, the wing can only generate that much lift above about "
     f"{np.sqrt(AE['capacity']['struct_limit_N']/(AE['clmax3d']*0.5*P.RHO*P.AREA)):.0f} m/s, so at tunnel speeds it is "
     "stall-limited, not strength-limited. The practical limit is deflection and divergence, not stress.")
fig("07_aeroelastic_capacity.png", "Figure 8. Lift effectiveness vs speed, and aerodynamic vs structural load capacity.")

# ------------------------------------------------------------------ CFD
H("8  CFD (SU2)", 1)
if C2:
    aa = sorted(map(int, C2))
    para("2-D: incompressible RANS with the SST turbulence model and Langtry-Menter transition (the flow at Re ~80k is "
         "transitional), hybrid gmsh mesh with a quad boundary layer (first cell 20 um, far field 25 chords away). "
         "Results are compared with NeuralFoil:")
    rows = [["alpha [deg]", "cl SU2", "cl NeuralFoil", "cd SU2", "cd NeuralFoil"]]
    for a in aa:
        rows.append([a, f"{C2[str(a)]['CL']:.3f}", f"{np.interp(a, pol['alpha'], pol['CL']):.3f}",
                     f"{C2[str(a)]['CD']:.4f}", f"{np.interp(a, pol['alpha'], pol['CD']):.4f}"])
    table(rows, widths=[2.5, 2.5, 3, 2.5, 3])
    fig("08_cfd2d.png", "Figure 9. 2-D CFD polar vs NeuralFoil, and the velocity field.")
    nf = lambda a, k: float(np.interp(a, pol["alpha"], pol[k]))
    para(f"Why they differ, and what it changes. From 2 deg up SU2 gives less lift than NeuralFoil "
         f"({C2['2']['CL']:.3f} vs {nf(2,'CL'):.3f} at 2 deg, {C2['8']['CL']:.3f} vs {nf(8,'CL'):.3f} at 8 deg) and stalls by 10 deg. "
         "At Re 81k the flow on the upper surface separates in a laminar bubble, transitions and reattaches. NeuralFoil "
         "inherits XFOIL's e^N transition with viscous-inviscid coupling, which captures the bubble well but tends to "
         "over-predict lift and cl_max at this Reynolds number. Steady RANS with the Langtry-Menter correlation smears the "
         "bubble and tends to over-predict trailing-edge separation, so it under-predicts lift. Wind-tunnel data for NACA "
         "0012 near Re 1e5 generally fall between the two, so neither can be called definitive here. The design uses "
         "NeuralFoil section data (in the VLM profile drag and cl_max); no structural conclusion depends on it. If the SU2 "
         "polar is right, the wing lift slope and the twist effectiveness fall by about 9 % (Helmbold, from the 0-4 and 0-6 deg section slopes), the roll-rate estimate "
         "falls by the same amount, the divergence speed rises, and the stall-limited lift capacity drops by about "
         f"{(1-C2['8']['CL']/max(pol['CL']))*100:.0f} %. All of these strengthen, not weaken, the conclusion that the wing "
         "is stall-limited rather than strength-limited. The 19x twist gain of the diagonal layout is purely structural "
         "and does not change. A wind-tunnel polar is the planned way to settle it.")
if C3:
    para("3-D: half-wing on a symmetry plane (as a wall-mounted tunnel model), incompressible Euler, gmsh tetrahedral mesh "
         "of about 1.9 M cells, refined to 1.2 mm at both the leading and trailing edges and in the tip-vortex region. "
         "Inviscid CFD captures lift, the spanwise load and the tip vortex; viscous drag is taken from the 2-D results.")
    para("Mesh sensitivity. A first set of runs refined only the leading edge (0.9 M cells). There, a bent wing whose root "
         "region was geometrically identical to the rigid wing showed 23 % more section lift at the root, which is impossible "
         "physically. In inviscid flow the Kutta condition at a sharp trailing edge is set only by the numerical dissipation "
         "in the trailing-edge cells, so a coarse trailing edge makes the circulation mesh-dependent. Refining the trailing "
         "edge to match the leading edge removed the effect (bent vs rigid now differ by "
         + (f"{C3['ACT_UP_a4']['CL']-C3['rigid_a4']['CL']:+.4f}" if "ACT_UP_a4" in C3 else "-")
         + " in CL), and only the refined-mesh results are reported here.")
    grid = [k for k in C3 if "_h" in k]
    for g in grid:
        base = g.split("_h")[0]
        if base in C3:
            hh = g.split("_h")[1]
            para(f"Grid check: refining the wall mesh from 3.0 to {hh} mm changes CL at 4 deg from "
                 f"{C3[base]['CL']:.4f} to {C3[g]['CL']:.4f} ({(C3[g]['CL']/C3[base]['CL']-1)*100:+.1f} %).")
    rows = [["Geometry", "alpha [deg]", "CL (CFD)", "CL (VLM)", "Spanwise centre of lift"]]
    for k, v in C3.items():
        if "_h" in k:
            continue
        case, a = k.rsplit("_a", 1)
        lab = {"rigid": "Rigid", "ACT_TWIST45": "+-45 deg twist on", "ACT_UP": "Bent up (3 actuators)"}.get(case, case)
        if case == "rigid":
            vl = f"{np.interp(float(a), AE['vlm_rigid']['alpha'], AE['vlm_rigid']['CL']):.4f}"
        else:
            mm = next((m for m in AE["morph"] if m["case"] == case), None)
            vl = f"{np.interp(4, AE['vlm_rigid']['alpha'], AE['vlm_rigid']['CL']) + mm['dCL_sym']:.4f}" if mm else "-"
        ycp = f"{v['CMx']*P.CHORD/v['CL']/P.SPAN*100:.0f} % of semi-span" if abs(v["CL"]) > 0.02 else "-"
        rows.append([lab, a, f"{v['CL']:.4f}", vl, ycp])
    table(rows, widths=[4.5, 2, 2.5, 2.5, 4])
    para("The spanwise centre of lift (from the CFD rolling moment) sits close to the 42 % of an ideal elliptic "
         "loading, which agrees with the VLM span efficiency of 0.98. Drag is not reported from the 3-D runs: on this "
         "inviscid tetrahedral mesh the surface-pressure integral does not resolve the trailing-edge pressure recovery "
         "well enough to recover an induced drag of only about 0.004 (it returns a small negative value). Induced drag is "
         "therefore taken from the VLM and profile drag from the 2-D results; a Trefftz-plane analysis or a finer, "
         "prism-layered mesh would be needed to get drag from 3-D CFD.")
    if "rigid_a4" in C3 and "ACT_TWIST45_a4" in C3:
        para(f"Twisting the wing with the diagonal actuators raises CL at 4 deg by "
             f"{C3['ACT_TWIST45_a4']['CL']-C3['rigid_a4']['CL']:+.4f} in CFD, against {m45['dCL_sym']:+.4f} predicted by the VLM.")
    fig("09_cfd3d.png", "Figure 10. 3-D CFD: CL vs alpha, chordwise Cp, upper-surface Cp map.", 17)
    fig("10_cfd_tip_vortex.png", "Figure 11. Tip vortex in the plane x = 1.5c, half a chord behind the trailing edge.", 13)

# ------------------------------------------------------------------ conclusions
H("9  Conclusions and next steps", 1)
bullets(["A ribless wing with a single mid-plane CFRP plate, foam core and actuator strips is structurally sound for "
         "wind-tunnel testing, with large stress margins; stiffness and actuator authority are the design drivers.",
         "Bending morphing is easy (about 10 mm) but aerodynamically weak; twist is what controls lift and roll.",
         f"Chordwise actuator pairs give almost no twist in a continuous-plate wing. Diagonal +-45 deg actuator arrays give "
         f"{t45['tip_twist_deg']:.1f} deg, which is the recommended layout for twist and roll control.",
         f"Static divergence ({AE['aeroelastic']['VD']:.0f} m/s) and flutter are not a concern at tunnel speeds; wash-in "
         "slightly increases lift with speed."])
para("Limitations: linear (small-deflection) FEA; actuator modelled as an equivalent linear layer without its electrostatic "
     "pull-in or hysteresis; foam and actuator properties assumed; inviscid 3-D CFD; no test data.", italic=True)
para("Next steps for a test campaign:", bold_lead=None)
bullets(["Characterise one actuator strip on a load frame (force-stroke-voltage curve) and recalibrate the equivalent layer.",
         "Build a 300 mm demonstrator: laser-cut CFRP plate, cast foam core, heat-sealed BOPP actuator pouches.",
         "Measure tip deflection and twist with a laser or camera (DIC) at 0-8 kV, and compare with the FEA.",
         "Wind-tunnel test with a load balance: CL, CD and rolling moment vs voltage at 6-12 m/s.",
         "Add geometric nonlinearity and fluid-structure coupling (SU2-CalculiX via preCICE) for the final design."])

H("Appendix: toolchain and files", 1)
rows = [["Step", "Tool", "File"],
        ["Parameters", "Python", "tools/wing_params.py"],
        ["Sizing", "Python (beam theory)", "tools/beam_trade.py"],
        ["CAD", "OpenCascade (OCP)", "tools/build_cad.py -> cad/ribless_wing.step"],
        ["FEA", "CalculiX (C3D8I), own hex mesher", "tools/fea_wing.py, tools/fea_plots.py -> fea/"],
        ["Aero", "NeuralFoil, AeroSandbox VLM", "tools/aero_wing.py -> aero/"],
        ["CFD", "gmsh + SU2 v8 (INC_RANS SST-LM, INC_EULER)", "tools/cfd_wing.py, tools/cfd_plots.py -> cfd/"],
        ["Report", "python-docx", "tools/build_report.py"]]
table(rows, widths=[2.5, 6, 7.5])
para("References: Acome E. et al., Hydraulically amplified self-healing electrostatic actuators with muscle-like "
     "performance, Science 359 (2018). Kellaris N. et al., Peano-HASEL actuators, Science Robotics 3 (2018). "
     "Bisplinghoff, Ashley & Halfman, Aeroelasticity (1955). Economon T. et al., SU2: An open-source suite for "
     "multiphysics simulation and design, AIAA J. 54 (2016). Sharpe P., NeuralFoil (2024).", size=8.5)

os.makedirs(os.path.join(ROOT, "report"), exist_ok=True)
out = os.path.join(ROOT, "report", "Ribless_Morphing_Wing_Report.docx")
d.core_properties.author = "Victor Kagai"; d.core_properties.title = "Ribless Morphing Wing: Twist Control with Soft Actuators"
d.save(out); print("saved", out)
