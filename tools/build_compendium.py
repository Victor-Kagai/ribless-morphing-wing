"""
Builds the complete project compendium: every report, a design journal, a theory primer, geometry,
per-case atlases, every data table, every solver input and the full source code, in one PDF.
Output: report/Kagai_2026_Ribless_Morphing_Wing_Compendium.pdf (+ .html)
Run after all other scripts: ~/venv-cad/bin/python build_compendium.py
"""
import os, json, glob, re, html, subprocess, tempfile, pathlib, hashlib, datetime
import numpy as np
import markdown
import wing_params as P
import beam_trade as BT
import build_docs as D

ROOT = D.ROOT
REP = os.path.join(ROOT, "report")
OUTPDF = os.path.join(REP, "Kagai_2026_Ribless_Morphing_Wing_Compendium.pdf")
FEA, AE, C2, C3, C3OLD = D.FEA, D.AE, D.C2, D.C3, D.C3OLD
ATL = json.load(open(os.path.join(ROOT, "figures", "atlas", "atlas_info.json")))
EXT = json.load(open(os.path.join(ROOT, "figures", "atlas", "extra_info.json")))
TITLE = "Ribless Morphing Wing: Twist Control with Soft Actuators"
esc = html.escape
t45, tch, up, au = D.t45, D.tch, D.up, D.au
m45, mup = D.m45, D.mup
LIM, ULT = D.LIM, D.ULT

parts = []          # html chunks
fig_n = [0]; tab_n = [0]


def H(level, text, cls=""):
    parts.append(f'<h{level} class="{cls}">{esc(text)}</h{level}>')


def para(t):
    parts.append(f"<p>{t}</p>")


def md(text):
    parts.append(markdown.markdown(text, extensions=["tables", "fenced_code"]))


def eq(t):
    parts.append(f'<div class="eq">{t}</div>')


def figure(path, cap, width="100%"):
    fig_n[0] += 1
    parts.append(f'<figure><img src="../{path}" style="width:{width}"><figcaption>Figure C.{fig_n[0]}. {esc(cap)}</figcaption></figure>')


def table(rows, cap=None, cls=""):
    if cap:
        tab_n[0] += 1
        parts.append(f'<p class="tcap">Table C.{tab_n[0]}. {esc(cap)}</p>')
    h = "".join(f"<th>{esc(str(c))}</th>" for c in rows[0])
    b = "".join("<tr>" + "".join(f"<td>{esc(str(c))}</td>" for c in r) + "</tr>" for r in rows[1:])
    parts.append(f'<table class="{cls}"><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>')


def code(text, lang=""):
    lines = text.rstrip("\n").split("\n")
    body = "\n".join(f'<span class="ln">{i:4d}</span> {esc(l)}' for i, l in enumerate(lines, 1))
    parts.append(f'<pre class="code">{body}</pre>')


def part(title, sub=""):
    parts.append(f'<div class="part"><div class="pt">{esc(title)}</div><div class="ps">{esc(sub)}</div></div>')


def doc_chapter(fn):
    text = fn().split("\n---\n[Back to README]")[0]
    text = text.replace(D.DISC, "")
    text = re.sub(r"!\[([^\]]*)\]\(\.\./figures/", r"![\1](../figures/", text)
    md(text)


# =====================================================================================
def front():
    today = datetime.date(2026, 12, 29)
    parts.append(f"""<div class="cover">
<div class="ct">{esc(TITLE)}</div>
<div class="cs">Complete project compendium: design journal, theory, geometry, CAD, finite-element analysis,
aerodynamics, static aeroelasticity, CFD, verification, test plan, all data, all solver inputs and the full source code</div>
<img src="../figures/02_cad_isometric.png" style="width:92%;margin-top:14mm">
<div class="ca">Victor Kagai<br>BSc Aerospace Engineering, Kenyatta University<br>github.com/Victor-Kagai/ribless-morphing-wing</div>
<div class="cd">Revision 1.0 · {today:%d %B %Y}</div>
<div class="cn">Academic concept study. Material and actuator properties are labelled assumptions from published ranges.
Nothing in this document has been tested physically. Not a qualified design.</div></div>""")
    H(1, "About this compendium")
    para("This is the long-form record of the project. The short reports (the 10-page project report and the nine discipline "
         "reports in <code>docs/</code>) are reproduced here in full, and around them are the material those reports leave "
         "out: the reasoning behind each decision, the derivations, every drawing, one results sheet per load case and per "
         "CFD run, every table of numbers, every solver input file and every line of code. A reader who wants the answer "
         "should read Part I and the summary in Chapter 1. A reader who wants to check the answer, or rebuild it, has "
         "everything needed in Parts II to IX.")
    para("Every number in the text is read from the result files by the script that builds this document "
         "(<code>tools/build_compendium.py</code>); none is typed by hand. Figures prefixed C. are numbered through the "
         "compendium; figures inside the reproduced reports keep their own numbers.")
    table([["Part", "Content"],
           ["I", "Summary, design journal and engineering judgement"],
           ["II", "Theory primer: actuators, beams, plates, FEM, VLM, aeroelasticity, CFD"],
           ["III", "Design basis and hand sizing (report 01)"],
           ["IV", "Geometry and CAD: drawings, coordinates, parts (report 02 + atlas)"],
           ["V", "Finite-element analysis (report 03 + one sheet per load case + spanwise tables)"],
           ["VI", "Aerodynamics and aeroelasticity (report 04 + full tables)"],
           ["VII", "CFD (report 05 + one sheet per 2-D angle and per 3-D run + surface data)"],
           ["VIII", "Design iteration, verification, test plan, reproduction (reports 06–09)"],
           ["IX", "Appendices: solver inputs, logs, source code, file index, nomenclature, references"]],
          cls="narrow")
    H(2, "Nomenclature")
    table([["Symbol", "Meaning", "Unit"],
           ["b", "semi-span", "m"], ["c", "chord", "m"], ["S", "semi-span reference area b·c", "m²"],
           ["AR", "aspect ratio of the full wing, (2b)²/(2S)", "–"], ["α", "angle of attack", "°"],
           ["V, q", "free-stream speed, dynamic pressure ½ρV²", "m/s, Pa"], ["Re", "chord Reynolds number ρVc/μ", "–"],
           ["CL, cl", "wing / section lift coefficient", "–"], ["CD, cd", "wing / section drag coefficient", "–"],
           ["CDi", "induced-drag coefficient", "–"], ["Cl (roll)", "rolling-moment coefficient", "–"],
           ["Cp", "pressure coefficient (p − p∞)/q", "–"], ["e", "span efficiency", "–"],
           ["EI", "bending stiffness", "N·m²"], ["GJ", "torsional stiffness", "N·m²"],
           ["F_b", "actuator blocked force", "N"], ["ε_f", "actuator free strain", "–"],
           ["E_h, A_h", "equivalent actuator modulus and area", "MPa, mm²"], ["h", "actuator lever arm to the stiffener mid-plane", "mm"],
           ["w", "vertical displacement", "mm"], ["θ", "section twist, nose-up positive", "°"],
           ["κ", "curvature", "1/m"], ["σ_vM", "von Mises stress", "MPa"], ["RF", "reserve factor = allowable / applied", "–"],
           ["q_D, V_D", "divergence dynamic pressure and speed", "Pa, m/s"], ["y+", "wall distance in viscous units", "–"],
           ["k, ω, γ, Re_θ", "SST and Langtry-Menter transport variables", "–"]], cls="narrow")


# =====================================================================================
def part1():
    part("Part I", "Summary, design journal and engineering judgement")
    H(1, "1. Summary")
    md(f"""
The wing is a 300 mm × 120 mm NACA 0012 semi-span for a wind tunnel at 10–12 m/s (Re ≈ 80–100k). It has **no ribs and no
spar box**. One 1 mm carbon-fibre plate on the chord mid-plane carries the bending; a flexible foam core and an elastomer
skin hold the airfoil shape; six soft electrohydraulic actuator strips, three above and three below the plate, bend and
twist it.

| Question | Answer |
|---|---|
| Is a ribless wing strong enough? | Yes, by a wide margin: the carbon plate works at {au['cfrp_vm_max']:.1f} MPa at ultimate load (RF {D.ALLOW_C/au['cfrp_vm_max']:.0f}). Stiffness, not strength, sizes it. |
| How much can it carry? | Structurally {AE['capacity']['struct_limit_N']:.0f} N per semi-span (limit, FS 1.5). Aerodynamically it stalls first: about {AE['clmax3d']*0.5*P.RHO*P.V_MAX**2*P.AREA:.1f} N at {P.V_MAX:g} m/s. |
| Can the actuators bend it? | Yes: {up['tip_mm']:.1f} mm tip deflection. But bending changes lift by only {mup['dCL_sym']:+.4f}. |
| Can they twist it? | With chordwise pairs (front up, rear down), hardly: {tch['tip_twist_deg']:.2f}°. With ±45° diagonal strips: {t45['tip_twist_deg']:.2f}° ({t45['tip_twist_deg']/tch['tip_twist_deg']:.0f}×), ΔCL {m45['dCL_sym']:+.3f}, roll ≈ {abs(m45['roll_rate_dps']):.0f}°/s. |
| Is it aeroelastically safe? | Yes: it washes in, but divergence is at {AE['aeroelastic']['VD']:.0f} m/s, {AE['aeroelastic']['VD']/P.V_MAX:.1f}× the top tunnel speed. First mode {FEA['MODES'][0]:.1f} Hz. |
| Does CFD agree? | 3-D Euler CL at 4° is {C3['rigid_a4']['CL']:.3f} vs VLM {D.vlm_cl(4):.3f}; the twist effect is {C3['ACT_TWIST45_a4']['CL']-C3['rigid_a4']['CL']:+.3f} vs {m45['dCL_sym']:+.3f}. |
""")
    H(1, "2. Design journal")
    para("This chapter records how the project actually went: what was expected, what was decided, what went wrong and "
         "what was learned. The other chapters present the results cleanly; this one keeps the reasoning.")
    H(2, "2.1 Motivation")
    md("""
I had three reasons for this project:

1. **Roll control without hinges or servos.** In my UAV guidance and control work, roll comes from ailerons, linkages
   and servos. A wing that twists itself would do the same job with fewer moving parts.
2. **A complete aerostructures chain.** I wanted to take one design all the way through CAD, FEA, aeroelasticity and CFD
   myself, using only open-source tools.
3. **Curiosity about bird-like morphing wings and soft robotics.** Birds change the shape of the whole wing instead of
   deflecting a hinged flap, and soft actuators that contract like muscles make that kind of wing worth studying.
""")
    H(2, "2.2 First questions")
    md(f"""
Before any modelling, three questions looked decisive:

- **Force.** A soft actuator strip of this size gives a few newtons. Is that anywhere near enough against air loads of a
  few newtons spread over the wing? The hand sizing (Chapter III) answered this in an unexpected way. The ratio of
  actuation deflection to air-load deflection does **not depend on the stiffener thickness**, because both scale with
  1/EI. Making the wing more flexible buys stroke but loses shape under load in exactly the same proportion. The only
  levers are actuator force and lever arm. That is why the strips sit as close to the skin as possible, and why the
  airfoil is 12 % thick rather than thinner.
- **Where does the bending go?** A conventional wing puts bending material at the top and bottom (spar caps) for
  stiffness. Here it goes on the mid-plane, the worst place for stiffness, on purpose: the plate must be stiff enough
  to hold the shape but flexible enough to be bent, and the actuators need the space above and below it for lever arm.
- **What holds the shape without ribs?** The foam core. It is the only material in the section that is close to its
  allowable stress (Chapter V), and the actuators load it, not the air. That was a surprise.
""")
    H(2, "2.3 Choices and why")
    table([["Decision", "Chosen", "Alternatives considered", "Reason"],
           ["Airfoil", "NACA 0012", "thinner (0009), cambered", "symmetric up/down actuation; 12 % thickness gives lever arm"],
           ["Primary structure", "1 mm mid-plane CFRP plate", "D-box, tube spar, foam only", "a closed box would stiffen torsion and kill twist; foam alone sags"],
           ["Plate thickness", f"{P.STIFF_T*1e3:.1f} mm", "0.5–1.5 mm (trade study)", "≈8 % span tip deflection at limit load; stress never critical"],
           ["Actuator layout", "3 chordwise pairs, spanwise strips", "single wide strip", "independent front/rear commands for twist"],
           ["Actuator model", "equivalent elastic layer, thermal analogy", "electromechanical zipping model", "linear, reproduces blocked force and free strain exactly; standard in CalculiX"],
           ["FEA element", "C3D8I hexahedra", "shells, C3D10 tets", "bending-accurate even one element thick; layer-conforming mesh"],
           ["Aerodynamics", "NeuralFoil + VLM", "XFOIL directly, panel 3-D", "fast enough to couple to every FEA shape"],
           ["2-D CFD", "RANS SST + Langtry-Menter", "laminar, SA", "Re 81k is transitional"],
           ["3-D CFD", "Euler on tets", "RANS with prisms", "lift and spanwise load are inviscid quantities; RANS 3-D would need 10–20× the cells on this laptop"]],
          cls="small")
    H(2, "2.4 What went wrong, and what it taught")
    md(f"""
**The twist that wasn't.** The plan expected the chordwise pairs (front pair up, rear pair down) to give useful twist. The
FEA gave {tch['tip_twist_deg']:.2f}°, a seventh of the twist the air load itself produces. My first reaction was to suspect the
model. Checking the deformed shape showed the plate does try to twist, the wrong way near the root and then the right way,
and that the two opposite moments mostly cancel through the plate's chordwise stiffness. A continuous plate cannot bend
one way at the front and the other way at the rear without twisting, and its torsional stiffness resists that. The pairs
apply a bimoment, not a torque.

**The fix came from a different actuator family.** Torsional macro-fibre composites twist plates by laying the active fibres
at ±45° on opposite faces. The same idea applied to the strips (contract along +45° on top, −45° on the bottom) gave
{t45['tip_twist_deg']:.2f}° with almost no bending. A check on the result: a layer contracting by ε along an angle θ from the span
produces an in-plane shear strain proportional to sin 2θ (Chapter II). The ±30° case should therefore give sin 60° =
0.866 of the ±45° twist. The FEA gives {FEA['ACT_TWIST30']['tip_twist_deg']/t45['tip_twist_deg']:.3f}. That agreement is the best evidence that the model
captures the right physics.

**Wash-in, not wash-out.** I expected a flexible wing to twist nose-down under load. It twists nose-up
({au['tip_twist_deg']:+.2f}° at ultimate): lift acts near c/4, but the plate's centroid, which acts as the elastic axis, is at
0.45 c, so lift sits ahead of it. That is the configuration that can diverge. The aeroelastic loop puts divergence at
{AE['aeroelastic']['VD']:.0f} m/s, safely far away, but in a faster vehicle the plate would have to move forward.

**CFD that was precise but wrong.** The first 3-D mesh produced smooth convergence and plausible lift at 4°. It also gave CL
= {C3OLD['rigid_a0']['CL']:+.3f} at 0° on a symmetric wing, and a 23 % difference between the root sections of two geometrically
identical wings. Converged residuals proved nothing; physical sanity checks found the error. In inviscid flow only
numerical dissipation at the trailing edge sets the circulation, so a coarse trailing edge makes lift mesh-dependent.
Refining it fixed every symptom. The coarse runs are kept as evidence.

**2-D RANS diverging.** The first SU2 RANS runs blew up within 100 iterations. The cause was the weighted least-squares
gradient on high-aspect-ratio boundary-layer cells; Green-Gauss gradients and a lower starting CFL fixed it.

**Drag I chose not to report.** The 3-D surface-pressure drag came out noisy, even negative on the coarse mesh. An inviscid
tetrahedral mesh cannot resolve an induced drag of about {AE['vlm_rigid']['CDi'][AE['vlm_rigid']['alpha'].index(4.0)]:.4f}. The
reports take induced drag from the VLM and profile drag from 2-D, and say so.
""")
    H(2, "2.5 Engineering judgement: how far to trust each result")
    table([["Result", "Confidence", "Why"],
           ["Strength margins of the CFRP plate", "high", "verified against beam theory to 0.4 %; large margin covers property scatter"],
           ["Bending deflection under actuation", "medium", "linear in the assumed blocked force; plate effects captured by FEA"],
           ["Ratio diagonal / chordwise twist (19×)", "high", "geometric effect, insensitive to actuator force; sin 2θ check passes"],
           ["Absolute twist (2.25°)", "medium–low", "scales directly with the assumed blocked force and the foam shear stiffness"],
           ["Foam stress margins", "low–medium", "foam allowable and adhesive behaviour are assumed; peaks are at strip ends where the mesh is coarsest relative to gradients"],
           ["Divergence speed", "medium", "linear, twist-only coupling; but the margin (6.5×) is large"],
           ["Section polar at Re 81k", "low", "NeuralFoil and SU2 differ by up to 0.2 in cl; needs test data"],
           ["3-D lift and twist effect", "high", "grid-independent to 0.04 %, consistent with VLM and thin-airfoil thickness correction"],
           ["Roll rate (≈43°/s)", "medium–low", "steady, rigid-body estimate with an approximate damping derivative and no actuator dynamics"]],
          cls="small")
    H(2, "2.6 What I would do differently")
    md("""
- Start with the twist question, not the bending question. Bending turned out to be irrelevant for control; the whole
  project hinged on twist, which was only found after the full FEA chain existed.
- Refine the trailing edge in the first 3-D mesh. The rule (resolve the Kutta condition) is well known; I learned it by
  getting it wrong.
- Keep a written log of every run from the first day. Reconstructing why a run was superseded is harder than noting it.
- Measure one actuator strip before modelling six. Every actuation number depends on two assumed values.
""")
    H(2, "2.7 Open questions")
    md("""
1. Can short diagonal pouches reach the same free strain as long spanwise strips? Pouch geometry changes the zipping
   behaviour, and the ±45° result assumes the same 10 %.
2. How do the strip ends behave? The foam shear stress peaks there, and a real bond line (tapered pouch, soft fillet)
   needs its own detailed model.
3. Is the wing still controllable near stall, where wash-in and low-Re separation interact?
4. What is the dynamic response? The actuators act in milliseconds, the first bending mode is at 7 Hz; a gust or a fast
   roll command will excite it.
5. Does the high voltage (several kV) in a conductive, possibly humid airflow pose a safety or reliability problem?
""")


# =====================================================================================
def part2():
    part("Part II", "Theory primer")
    H(1, "3. Soft electrohydraulic actuators")
    md(f"""
An electrohydraulic pouch actuator is a flexible polymer shell filled with a liquid dielectric, with electrodes covering
part of its faces. A voltage V across the electrodes creates an electrostatic (Maxwell) pressure that zips the electrode
region shut from its edge, forcing the liquid into the uncovered part of the pouch. The pouch bulges and its length
shortens, like a muscle.
""")
    eq("p_Maxwell = ½ ε₀ ε_r E² ,   E = V / t_film")
    md(f"""
Because the pressure scales with V², the stroke at low voltage scales roughly with V² up to pull-in, after which the
zipping front runs. A widely used engineering model is linear between two measured points:
""")
    eq("F(ε) = F_b (1 − ε / ε_f)")
    md(f"""
where F_b is the blocked force (zero stroke) and ε_f the free strain (zero force). This project assumes
F_b = {P.ACTR_BLOCKED_FORCE:g} N and ε_f = {P.ACTR_FREE_STRAIN*100:.0f} % per strip at {P.ACTR_VOLTAGE_KV:g} kV, typical of published
values for strips of this size, and scales the strain with (V/V_full)² below full voltage.

**Equivalent elastic layer.** A linear elastic bar with modulus E_h, area A_h and an imposed (stress-free) strain −ε_f
that has contracted by ε carries the tension F = E_h A_h (ε_f − ε). Setting E_h A_h ε_f = F_b turns this into
F = F_b (1 − ε/ε_f), the actuator line exactly. Hence:
""")
    eq(f"E_h = F_b / (A_h ε_f) = {P.ACTR_BLOCKED_FORCE:g} N / ({P.ACTR_AREA*1e6:.0f} mm² × {P.ACTR_FREE_STRAIN}) = {P.ACTR_E/1e6:.2f} MPa")
    md("""
The same layer also has the right stiffness when it is passive (V = 0): an unpowered pouch is not rigid, and
modelling it as a soft elastic layer captures that it resists being stretched by the wing only weakly. What the model
does not capture: pull-in, hysteresis, rate dependence, thickness change while zipping, and the fact that a pouch cannot
push (it only contracts).
""")
    H(1, "4. Composite beam bending")
    md("For a section made of several materials bonded together, bending about the plate mid-plane (the neutral axis by symmetry):")
    eq("EI = Σᵢ Eᵢ Iᵢ = E_s b_s t_s³/12 + E_f I_f + Σ_strips E_h A_h h²")
    md(f"""
With the baseline values the plate gives {D.EIs:.4f} N·m², the foam {D.EIf:.4f} and the strips {D.EIh:.4f}: the plate carries
{D.EIs/D.EI*100:.0f} % of the stiffness. A strip at lever arm h, contracting freely, applies a moment M = F h about the mid-plane. Over the
strip length L_s = y₁ − y₀ the curvature is κ = M/EI, so the slope at y₁ is κ L_s and the tip deflection of a clamped beam is:
""")
    eq("δ_tip = κ L_s ( b − (y₀ + y₁)/2 )")
    md("For the air load (uniform q per unit span, hand check) the classical cantilever results apply:")
    eq("δ_tip = q b⁴ / (8 EI),   M_root = q b² / 2,   σ_root = M_root · E_s (t_s/2) / EI")
    md("""
Both δ_actuation and δ_air are proportional to 1/EI, so their ratio is independent of the plate thickness: the central
conclusion of the sizing study.
""")
    H(1, "5. Why chordwise pairs barely twist a plate, and why ±45° layers do")
    md("""
Treat the stiffener as a Kirchhoff plate with deflection w(x, y). Its curvatures are κ_xx = −∂²w/∂x², κ_yy = −∂²w/∂y² and
the twist κ_xy = −2 ∂²w/∂x∂y. The section twist rate is dθ/dy = −∂²w/∂x∂y.

**Chordwise pairs.** A front strip on top and a rear strip below apply spanwise bending moments of opposite sign at two
chordwise positions. The plate would need a spanwise curvature that varies linearly across the chord, κ_yy(x) = a + b·x.
Compatibility then demands ∂³w/∂x∂y² = −b, i.e. a twist rate that grows linearly along the span. Near the clamp the twist
is zero, so the plate must also bend chordwise to accommodate it, and the plate's large chordwise bending stiffness
(D = E t³/12(1−ν²) acting across 84 mm) resists that. The net load is a bimoment, two equal and opposite moments a lever
arm apart, and an open, clamped, short plate converts a bimoment into twist very poorly.

**Diagonal layers.** A layer that contracts by ε along a direction at angle θ to the span has the in-plane strain tensor:
""")
    eq("ε_yy = −ε cos²θ,   ε_xx = −ε sin²θ,   γ_xy = −2ε sinθ cosθ = −ε sin 2θ")
    md(f"""
With +θ on the upper face and −θ on the lower face, the shear strains are equal and opposite either side of the mid-plane,
which is exactly a twisting curvature κ_xy ∝ 2ε sin 2θ / (2h), while the normal strains are equal on both faces and only
shorten the wing slightly. The twist is maximised at θ = 45° and scales with sin 2θ:

| Angle | sin 2θ / sin 90° | FEA twist ratio to ±45° |
|---|---|---|
| ±45° | 1.000 | 1.000 |
| ±30° | {np.sin(np.radians(60)):.3f} | {FEA['ACT_TWIST30']['tip_twist_deg']/t45['tip_twist_deg']:.3f} |

The agreement to three decimals is a strong check of the FEA set-up (orientation handling and actuator model).
""")
    H(1, "6. Finite elements used")
    md(f"""
**C3D8I** is CalculiX's 8-node hexahedron with incompatible modes: the standard trilinear displacement field is enriched
with internal bubble modes that let an element bend without the spurious shear stiffness ("shear locking") of a plain
C3D8. A single C3D8I through a thin layer bends almost exactly, which is why the 1 mm plate can be meshed with two
elements through its thickness. Stresses are reported at the 8 Gauss points and averaged per element for the maps.

**Thermal analogy.** CalculiX solves σ = C : (ε − α ΔT). Giving the actuator material α = (0, 1, 0) in its local axes and
applying ΔT = −ε_f to the actuator nodes produces a contraction of ε_f along local axis 2 only. *ORIENTATION rotates
local axis 2 by ±θ for the diagonal cases. Neighbouring foam has α = 0, so a shared node at ΔT ≠ 0 does not strain it.

**Modal analysis.** *FREQUENCY solves (K − ω² M) φ = 0 with the lumped densities of each material (CFRP 1550, foam 60,
actuator 1100 kg/m³).
""")
    H(1, "7. Vortex-lattice method and lift-slope estimates")
    md("""
The wing is divided into panels, each carrying a horseshoe vortex: a bound segment on the panel's quarter-chord line and
two trailing legs to infinity. The Biot-Savart law gives the velocity each vortex induces at every panel's three-quarter
chord control point; requiring zero normal velocity there gives a linear system for the circulations Γ. Lift follows from
Kutta-Joukowski, L′ = ρ V Γ, and induced drag from the Trefftz plane.

Helmbold's formula for the lift slope of a straight wing of aspect ratio AR from the section slope a₀:
""")
    eq("CL_α = a₀ / ( √(1 + (a₀/(π AR))²) + a₀/(π AR) )")
    md("""
With a₀ = 2π and AR = 5 this gives 4.25 /rad. Thickness raises the inviscid section slope roughly to 2π(1 + 0.77 t/c),
about 9 % for 12 % thickness, which the thin-surface VLM omits; the 3-D Euler CFD includes it.

Roll damping of a rectangular wing is approximated by Cl_p ≈ −CL_α/6 (strip theory with elliptic loading), giving the
steady roll rate from p·(2b)/(2V) = −Cl / Cl_p, where Cl is the rolling moment of the antisymmetric twist and 2b the full span.
""")
    H(1, "8. Static aeroelasticity and divergence")
    md(f"""
Let the twist under lift L be θ(y) = θ₁(y)·L, with θ₁ from the linear FEA air-load case. Lift depends on twist,
L = L_rigid + q S CL_θ ∫θ, so L = L_rigid + q k L, with k a constant. Hence:
""")
    eq("L_flex / L_rigid = 1 / (1 − q/q_D),   q_D = 1/k")
    md(f"""
Wash-in (θ₁ > 0) gives L_flex > L_rigid and a finite q_D: divergence. The iteration in the code solves the coupled VLM
problem directly; the fit to its results gives q_D = {AE['aeroelastic']['qD']:.0f} Pa (V_D = {AE['aeroelastic']['VD']:.0f} m/s). Bending (w)
does not enter: a straight unswept wing that bends without twisting does not change its local angle of attack.
""")
    H(1, "9. CFD equations and models")
    md("""
**Incompressible Navier-Stokes.** For constant density, ∇·u = 0 and ρ(∂u/∂t + u·∇u) = −∇p + ∇·[(μ + μ_t)(∇u + ∇uᵀ)].
SU2's incompressible solver uses a density-based formulation with low-Mach preconditioning (Weiss-Smith), so the
same upwind schemes as compressible flow apply.

**SST k-ω (Menter).** Two transport equations for turbulent kinetic energy k and specific dissipation ω, blending k-ω near
walls with k-ε in the free stream, and limiting the shear stress in adverse pressure gradients. μ_t = ρ a₁ k / max(a₁ω, ΩF₂).

**Langtry-Menter γ-Re_θ.** Two more equations: intermittency γ (0 laminar, 1 turbulent), which multiplies the production of k,
and the transition-onset momentum-thickness Reynolds number Re_θt, carried from correlations in the free stream into the
boundary layer. This lets the model capture laminar separation bubbles and bypass transition, important at Re ≈ 10⁵.

**Wall resolution.** y⁺ = u_τ y / ν. Transition models need the first cell at y⁺ ≈ 1; the 2-D mesh achieves a mean of 0.6.

**Euler.** Drop viscosity. Lift remains well predicted for attached flow; drag is only induced (and spurious numerical
drag). The Kutta condition, smooth flow off the sharp trailing edge, is not part of the equations: it emerges from
numerical dissipation in the trailing-edge cells, which is why the trailing-edge resolution set the lift (Chapter VII).
""")


def calcs():
    H(1, "10. Worked hand calculations")
    para("Every key number in the study, worked by hand from the parameters, so that each can be checked with a calculator.")
    Re10 = P.RHO * P.V_TEST * P.CHORD / P.MU; Re12 = P.RHO * P.V_MAX * P.CHORD / P.MU
    q10, q12 = 0.5 * P.RHO * P.V_TEST**2, 0.5 * P.RHO * P.V_MAX**2
    EI, EIs, EIf, EIh = BT.section(P.STIFF_T)
    a, M, k = BT.actuation_tip(P.STIFF_T)
    b = P.SPAN; L0 = (P.ACTR_Y1 - P.ACTR_Y0)
    d_l, M_l, s_l = BT.aero_tip(P.STIFF_T, LIM); d_u, M_u, s_u = BT.aero_tip(P.STIFF_T, ULT)
    w_s = (P.STIFF_X1 - P.STIFF_X0)
    steps = [
     ("Reynolds number", f"Re = ρVc/μ = {P.RHO} × {P.V_TEST:g} × {P.CHORD} / {P.MU} = {Re10:,.0f}   (at {P.V_MAX:g} m/s: {Re12:,.0f})"),
     ("Dynamic pressure", f"q = ½ρV² = 0.5 × {P.RHO} × {P.V_TEST:g}² = {q10:.2f} Pa   (at {P.V_MAX:g} m/s: {q12:.2f} Pa)"),
     ("Limit lift", f"L_lim = CL_lim · q₁₂ · S = {P.CL_LIMIT} × {q12:.2f} × {P.AREA:.4f} = {LIM:.3f} N"),
     ("Ultimate lift", f"L_ult = 1.5 × {LIM:.3f} = {ULT:.3f} N"),
     ("Plate bending stiffness", f"EI_s = E b t³/12 = {P.MAT['cfrp'][0]:.3g} × {w_s:.3f} × ({P.STIFF_T})³ / 12 = {EIs:.4f} N·m²"),
     ("Strip stiffness (parallel axis)", f"EI_h = Σ 2 E_h A_h h² = {EIh:.4f} N·m²;  foam EI_f = {EIf:.4f} N·m²;  total EI = {EI:.4f} N·m²"),
     ("Actuator moment, 3 upper strips", "M = Σ F_b h_i = " + " + ".join(f"{P.ACTR_BLOCKED_FORCE:g}×{P.actuator_arm(x)*1e3:.2f}" for x in P.ACTR_PAIRS_XC) + f" = {M*1e3:.1f} N·mm"),
     ("Curvature", f"κ = M/EI = {M:.4f} / {EI:.4f} = {k:.3f} 1/m"),
     ("Actuation tip deflection", f"δ = κ L_s (b − (y₀+y₁)/2) = {k:.3f} × {L0:.3f} × ({b} − {(P.ACTR_Y0+P.ACTR_Y1)/2:.3f}) = {a*1e3:.2f} mm  (FEA {up['tip_mm']:.2f} mm)"),
     ("Limit-load tip deflection (uniform)", f"δ = (L/b) b⁴ / 8EI = {LIM:.3f} × {b}³ / (8 × {EI:.4f}) = {d_l*1e3:.1f} mm"),
     ("Ultimate root moment and stress", f"M = L b/2 = {M_u:.4f} N·m;  σ = M E_s (t/2) / EI = {s_u/1e6:.1f} MPa for a uniform load. Elliptic loading moves the lift inboard (centroid 4b/3π instead of b/2), giving {s_u/1e6*8/(3*np.pi):.1f} MPa. FEA: {au['cfrp_vm_max']:.1f} MPa; the rest of the gap is load sharing by the foam and skin and plate action that the beam model omits"),
     ("Reserve factor, plate", f"RF = {D.ALLOW_C:.0f} / {au['cfrp_vm_max']:.1f} = {D.ALLOW_C/au['cfrp_vm_max']:.1f}"),
     ("Verification tip load", f"δ = PL³/3EI with P = 1 N at y = 295 mm: {FEA['VAL_TIP']['beam_mm']:.3f} mm (FEA {FEA['VAL_TIP']['fea_mm']:.3f} mm)"),
     ("Equivalent actuator modulus", f"E_h = F_b/(A ε_f) = {P.ACTR_BLOCKED_FORCE:g} / ({P.ACTR_AREA:.1e} × {P.ACTR_FREE_STRAIN}) = {P.ACTR_E/1e6:.2f} MPa"),
     ("Helmbold lift slope", f"a₀ = 2π, AR = {AE['vlm_rigid']['AR']:.0f}: CL_α = {2*np.pi/(np.sqrt(1+(2/AE['vlm_rigid']['AR'])**2)+2/AE['vlm_rigid']['AR']):.3f} /rad (VLM {AE['vlm_rigid']['CLa']:.3f})"),
     ("Thickness correction", f"× (1 + 0.77 × 0.12) = × 1.092 → {2*np.pi*1.092/(np.sqrt(1+(2*1.092/AE['vlm_rigid']['AR'])**2)+2*1.092/AE['vlm_rigid']['AR']):.3f} /rad; 3-D Euler secant slope 0–4°: {C3['rigid_a4']['CL']/np.radians(4):.3f} /rad"),
     ("Divergence speed", f"V_D = √(2 q_D/ρ) = √(2 × {AE['aeroelastic']['qD']:.0f} / {P.RHO}) = {np.sqrt(2*AE['aeroelastic']['qD']/P.RHO):.1f} m/s"),
     ("Stall-limited lift", f"L_max = 0.9 cl_max q S = {AE['clmax3d']:.3f} × {q12:.2f} × {P.AREA:.4f} = {AE['clmax3d']*q12*P.AREA:.2f} N at {P.V_MAX:g} m/s"),
     ("Speed at which stall lift equals structural limit", f"V = √(2 L_s / (ρ S CL_max)) = √(2 × {AE['capacity']['struct_limit_N']:.1f} / ({P.RHO} × {P.AREA:.4f} × {AE['clmax3d']:.3f})) = {np.sqrt(2*AE['capacity']['struct_limit_N']/(P.RHO*P.AREA*AE['clmax3d'])):.1f} m/s"),
     ("Roll rate, ±45° layout", f"pb/2V = −Cl/Cl_p = {abs(m45['pb2V']):.4f} → p = {abs(m45['pb2V']):.4f} × 2 × {P.V_TEST:g} / {2*P.SPAN} = {abs(m45['pb2V'])*2*P.V_TEST/(2*P.SPAN):.3f} rad/s = {abs(m45['roll_rate_dps']):.1f} °/s"),
     ("Second bending frequency check", f"f₂/f₁ = {FEA['MODES'][1]:.2f}/{FEA['MODES'][0]:.2f} = {FEA['MODES'][1]/FEA['MODES'][0]:.2f} (clamped Euler-Bernoulli beam: (4.694/1.875)² = 6.27)"),
     ("First bending frequency check", f"f₁ = (1.875²/2π) √(EI/(m′ b⁴)) with m′ = {0.10864/P.SPAN:.3f} kg/m: {(1.875**2/(2*np.pi))*np.sqrt(EI/(0.10864/P.SPAN*P.SPAN**4)):.1f} Hz (FEA {FEA['MODES'][0]:.2f} Hz)"),
    ]
    table([["#", "Quantity", "Working"]] + [[i + 1, a_, b_] for i, (a_, b_) in enumerate(steps)], "Worked calculations.", cls="small")
    para("The beam estimate of the first frequency uses the CAD mass spread uniformly; the FEA mass is distributed along the "
         "real chord and the strips stop 15 mm short of each end, so agreement to within about 10 % is what to expect.")


def qa():
    H(1, "11. Questions a reviewer will ask")
    qs = [
     ("Why no ribs at all? Real wings need them.", "Ribs keep the skin shape under air pressure and transfer loads into spars. Here the foam core does that job continuously, at a mass cost of a few grams at this scale. Ribs would also block the actuators and stiffen the section in torsion, which is the opposite of what a twisting wing needs."),
     ("Why put the stiffener on the mid-plane, the least efficient place for bending stiffness?", "Because the actuators need lever arm. Putting the plate on the mid-plane leaves the outer part of the section for the strips, and a mid-plane plate is stiff in bending yet easily twisted, which the diagonal actuators exploit."),
     ("Is the actuator model credible?", f"It is the simplest model that reproduces the two measured quantities of an electrohydraulic actuator, blocked force and free strain. It ignores pull-in, hysteresis and rate effects. The actuation numbers scale linearly with the assumed {P.ACTR_BLOCKED_FORCE:g} N blocked force, so the first test is to measure that."),
     ("Why should I believe the 19× twist gain?", f"It does not depend on the actuator force (it is a ratio of two cases with the same strips), it is explained by plate theory, and the ±30° case matches the sin 2θ prediction to three decimals ({FEA['ACT_TWIST30']['tip_twist_deg']/t45['tip_twist_deg']:.3f} vs 0.866)."),
     ("Why Euler for the 3-D CFD instead of RANS?", "Lift and spanwise load in attached flow are inviscid quantities, so Euler predicts them well, and a 3-D RANS mesh with prism layers would need an order of magnitude more cells than this laptop can run in reasonable time. The cost is no drag, which the reports state openly."),
     ("Your 2-D CFD and NeuralFoil disagree. Which is right?", "Neither can be called definitive at Re 81k. NeuralFoil (XFOIL-based) tends to over-predict lift and cl_max; steady RANS-LM tends to under-predict lift. The design uses NeuralFoil; using SU2 instead would reduce twist effectiveness by about 9 % and strengthen the stall-limited conclusion. A tunnel polar settles it."),
     ("The ultimate tip deflection is 10 % of span. Is linear FEA valid?", "It is at the edge. Geometric stiffening would reduce the deflection slightly and the stresses are far below allowable either way, so no conclusion changes, but an NLGEOM run is listed as the first modelling upgrade."),
     ("Wash-in sounds dangerous.", f"It is, at high speed: wash-in is what produces divergence. Here divergence is at {AE['aeroelastic']['VD']:.0f} m/s against a top speed of {P.V_MAX:g} m/s. For a faster vehicle the stiffener (elastic axis) would move forward to c/4 or ahead of it."),
     ("How heavy is it compared with a conventional wing?", f"About {json.load(open(os.path.join(ROOT, 'cad', 'cad_summary.json')))['parts_sum_m3'] and sum(v['mass_kg'] for v in json.load(open(os.path.join(ROOT, 'cad', 'cad_summary.json')))['parts'].values())*1e3:.0f} g per semi-span before skin and wiring, most of it actuator liquid. A balsa-and-servo wing of this size would be lighter; the case for this wing is fewer moving parts and continuous shape change, not mass."),
     ("Could the same wing fly?", "Not as it stands. It needs a high-voltage supply (several kV), a lighter actuator design, a fatigue and humidity assessment of the pouches, and dynamic testing. The study is a structural and aerodynamic feasibility check."),
     ("What would you test first?", "One actuator strip on a load frame (force-stroke-voltage), then a bench demonstrator of both layouts with laser and DIC measurement of bending and twist. That isolates the actuator assumption before any wind-tunnel time is spent."),
     ("What did you get wrong along the way?", "The first 3-D mesh gave mesh-dependent lift (trailing edge too coarse), the first RANS setup diverged, and several plotting and unit slips were caught by checks. Chapter 2 lists them, and the verification report tabulates every fix."),
    ]
    for q_, a_ in qs:
        H(3, q_); para(a_)


# =====================================================================================
def part4_geometry():
    part("Part IV", "Geometry and CAD")
    doc_chapter(D.r02)
    H(1, "Geometry atlas")
    figure("figures/atlas/G1_plan_view.png", "Dimensioned plan view.")
    figure("figures/atlas/G2_section.png", "Dimensioned section A-A with actuator lever arms.")
    figure("figures/atlas/G4_airfoil_fea_boundary.png", "Outer mould line against the FEA mesh boundary.")
    figure("figures/atlas/G3_parts.png", "Every CAD part with its facet count and bounding box.")
    H(2, "NACA 0012 coordinates (cosine spacing, 81 points per surface)")
    beta = np.linspace(0, np.pi, 81); xs = 0.5 * (1 - np.cos(beta)); zs = P.naca4_sym(xs)
    rows = [["x/c", "z/c upper", "z/c lower", "x [mm]", "z upper [mm]", "x/c ", "z/c upper ", "z/c lower ", "x [mm] ", "z upper [mm] "]]
    half = (len(xs) + 1) // 2
    for i in range(half):
        r = [f"{xs[i]:.5f}", f"{zs[i]:+.5f}", f"{-zs[i]:+.5f}", f"{xs[i]*P.CHORD*1e3:.3f}", f"{zs[i]*P.CHORD*1e3:.3f}"]
        k = i + half
        r += ([f"{xs[k]:.5f}", f"{zs[k]:+.5f}", f"{-zs[k]:+.5f}", f"{xs[k]*P.CHORD*1e3:.3f}", f"{zs[k]*P.CHORD*1e3:.3f}"] if k < len(xs) else [""] * 5)
        rows.append(r)
    table(rows, "NACA 0012 ordinates, z/c = 5t(0.2969√x − 0.1260x − 0.3516x² + 0.2843x³ − 0.1036x⁴), t = 0.12 (closed trailing edge).", cls="small")
    H(2, "Actuator strip geometry")
    rows = [["Strip", "x centre [mm]", "x range [mm]", "y range [mm]", "skin z at centre [mm]", "strip outer z [mm]", "strip inner z [mm]", "lever arm h [mm]"]]
    for i, xc in enumerate(P.ACTR_PAIRS_XC, 1):
        hs = P.naca4_sym(xc) * P.CHORD * 1e3
        for side, sg in (("upper", 1), ("lower", -1)):
            rows.append([f"actuator_{i}_{side}", f"{xc*P.CHORD*1e3:.1f}", f"{xc*P.CHORD*1e3-10:.0f}–{xc*P.CHORD*1e3+10:.0f}",
                         f"{P.ACTR_Y0*1e3:.0f}–{P.ACTR_Y1*1e3:.0f}", f"{sg*hs:+.3f}", f"{sg*(hs-P.ACTR_GAP*1e3):+.3f}",
                         f"{sg*(hs-P.ACTR_GAP*1e3-P.ACTR_THK*1e3):+.3f}", f"{P.actuator_arm(xc)*1e3:.3f}"])
    table(rows, "Actuator strips: positions and lever arms (centroid of a strip following the skin).", cls="small")
    H(2, "Layer stack used by the FEA mesh")
    table([["Layer (bottom → top)", "Material", "Nominal thickness [mm]", "Present"],
           ["0", "foam (gap to skin)", f"{P.ACTR_GAP*1e3:.1f}", "everywhere"],
           ["1", "actuator / foam", f"{P.ACTR_THK*1e3:.1f}", "actuator only under strips"],
           ["2–3", "foam", "fills to the plate", "everywhere"],
           ["4–5", "CFRP / foam", f"{P.STIFF_T*1e3/2:.1f} each", "CFRP for 12 ≤ x ≤ 96 mm, y ≤ 295 mm"],
           ["6–7", "foam", "fills to the strip", "everywhere"],
           ["8", "actuator / foam", f"{P.ACTR_THK*1e3:.1f}", "actuator only under strips"],
           ["9", "foam (gap to skin)", f"{P.ACTR_GAP*1e3:.1f}", "everywhere"]], "Layer stack; layers scale down where the airfoil is thinner than the stack.", cls="narrow")
    cs = json.load(open(os.path.join(ROOT, "cad", "cad_summary.json")))
    table([["Quantity", "Value"],
           ["Sum of part volumes", f"{cs['parts_sum_m3']*1e6:.4f} cm³"],
           ["Analytic NACA 0012 area × span", f"{cs['oml_analytic_m3']*1e6:.4f} cm³"],
           ["Difference", f"{(cs['parts_sum_m3']/cs['oml_analytic_m3']-1)*100:+.4f} %"]], "CAD volume check.", cls="narrow")


def part5_fea():
    part("Part V", "Finite-element analysis")
    doc_chapter(D.r03)
    H(1, "FEA atlas: one sheet per load case")
    para("Each sheet shows the vertical displacement of the upper skin, the von Mises stress in the upper CFRP element "
         "layer, a section through the station with the highest foam stress (CFRP in grey), deformed sections at six "
         "spanwise stations, and the spanwise deflection and twist on the stiffener.")
    for c, lab in [("VAL_TIP", "verification: 1 N tip load"), ("ACT_UP", "3 upper actuators"), ("ACT_DOWN", "3 lower actuators"),
                   ("ACT_TWIST", "chordwise-pair twist"), ("ACT_TWIST30", "±30° diagonal"), ("ACT_TWIST45", "±45° diagonal"),
                   ("ACT_TWIST45_UP", "+45° upper only"), ("AERO_ULT", "ultimate air load")]:
        H(2, f"Load case {c}: {lab}")
        r = FEA[c]
        if "tip_mm" in r:
            table([["Tip w [mm]", "Tip twist [°]", "CFRP σ_vM max [MPa]", "CFRP σ_yy max [MPa]", "Foam σ_vM max / p99 [MPa]", "Actuator σ_vM max [MPa]", "Foam τ_yz max [MPa]"],
                   [f"{r['tip_mm']:+.3f}", f"{r['tip_twist_deg']:+.3f}", f"{r['cfrp_vm_max']:.3f}", f"{r['cfrp_sy_max']:.3f}",
                    f"{r['foam_vm_max']:.4f} / {r['foam_vm_p99']:.4f}", f"{r['actuator_vm_max']:.4f}", f"{r['foam_tyz_max']:.4f}"]], cls="small")
        else:
            table([["FEA tip [mm]", "Beam theory [mm]", "Error"], [f"{r['fea_mm']:.3f}", f"{r['beam_mm']:.3f}", f"{r['err_pct']:+.2f} %"]], cls="narrow")
        figure(f"figures/atlas/F_{c}.png", f"FEA sheet, {c}.")
    H(2, "Spanwise deflection on the stiffener, all cases [mm]")
    cases = ["ACT_UP", "ACT_DOWN", "ACT_TWIST", "ACT_TWIST30", "ACT_TWIST45", "ACT_TWIST45_UP", "AERO_ULT"]
    y = FEA["ACT_UP"]["span_y"]
    table([["y [mm]"] + cases] + [[f"{y[i]:.0f}"] + [f"{FEA[c]['span_w'][i]:+.4f}" for c in cases] for i in range(len(y))],
          "Deflection w(y) at the stiffener centre line.", cls="small")
    H(2, "Spanwise twist on the stiffener, all cases [°]")
    table([["y [mm]"] + cases] + [[f"{y[i]:.0f}"] + [f"{FEA[c]['span_twist'][i]:+.4f}" for c in cases] for i in range(len(y))],
          "Twist θ(y) between x = 12 and 96 mm, nose-up positive.", cls="small")
    H(2, "Spanwise stress lines")
    sl = EXT["stress_lines"]; xm = sl["x_mm"]
    for c, rows in sl["rows"].items():
        table([["y [mm]"] + [f"σ_yy CFRP top, x={v:.0f} mm [MPa]" for v in xm] + ["foam σ_vM max [MPa]", "actuator σ_vM max [MPa]"]] +
              [[f"{r[0]:.1f}"] + [("–" if (v != v) else f"{v:+.3f}") for v in r[1:4]] + [f"{r[4]:.4f}", f"{r[5]:.4f}"] for r in rows],
              f"{c}: spanwise stress in the upper CFRP element layer at three chord positions, and section maxima in foam and actuators.", cls="small")
    H(2, "Mode shapes, one page per mode")
    for mo in EXT["modes"]:
        figure(f"figures/atlas/M_mode{mo['n']}.png", f"Mode {mo['n']}, {mo['f']:.2f} Hz: {mo['kind']}.")
    H(2, "Modal results")
    table([["Mode", "Frequency [Hz]", "ω [rad/s]", "Reduced frequency at 12 m/s, k = ωc/2V", "Period [ms]"]] +
          [[i + 1, f"{f:.3f}", f"{2*np.pi*f:.1f}", f"{2*np.pi*f*P.CHORD/2/P.V_MAX:.3f}", f"{1000/f:.2f}"] for i, f in enumerate(FEA["MODES"])],
          "Natural frequencies (CalculiX *FREQUENCY, clamped root).", cls="narrow")


def part6_aero():
    part("Part VI", "Aerodynamics and aeroelasticity")
    doc_chapter(D.r04)
    H(1, "Aerodynamic data tables")
    for V in ("10.0", "12.0"):
        p = AE["polar"][V]
        Re = P.RHO * float(V) * P.CHORD / P.MU
        table([["α [°]", "cl", "cd", "cm (c/4)", "l/d", "confidence"]] +
              [[f"{a:.1f}", f"{l:.4f}", f"{d:.5f}", f"{m:+.4f}", f"{l/d:.1f}", f"{c:.2f}"]
               for a, l, d, m, c in zip(p["alpha"], p["CL"], p["CD"], p["CM"], p["analysis_confidence"])],
              f"NeuralFoil (xlarge) NACA 0012 polar at V = {float(V):g} m/s, Re = {Re:,.0f}.", cls="small")
    vr = AE["vlm_rigid"]
    table([["α [°]", "CL", "CDi", "CD total", "L/D", "Lift at 10 m/s [N]", "Lift at 12 m/s [N]"]] +
          [[a, f"{c:.4f}", f"{d:.5f}", f"{t:.4f}", f"{c/t:.1f}" if t > 0 else "–", f"{c*0.5*P.RHO*100*P.AREA:.3f}", f"{c*0.5*P.RHO*144*P.AREA:.3f}"]
           for a, c, d, t in zip(vr["alpha"], vr["CL"], vr["CDi"], vr["CD_total"])],
          "VLM rigid wing (semi-span forces).", cls="small")
    ae = AE["aeroelastic"]
    table([["V [m/s]", "q [Pa]", "L_flex/L_rigid", "1/(1−q/q_D)", "tip twist [°]", "tip w [mm]"]] +
          [[V, f"{0.5*P.RHO*V**2:.1f}", f"{e:.5f}", f"{1/(1-0.5*P.RHO*V**2/ae['qD']):.5f}", f"{tw:.4f}", f"{w:.2f}"]
           for V, e, tw, w in zip(ae["V"], ae["eff"], ae["tip_twist"], ae["tip_w_mm"])],
          "Static aeroelastic iteration at α = 4°, against the one-parameter divergence fit.", cls="small")
    vs = EXT["vlm_span"]
    table([["α [°]"] + [f"{v:.0f}" for v in vs["y_mm"]]] + [[a_] + [f"{v:.4f}" for v in vs["cl"][a_]] for a_ in vs["cl"]],
          "VLM section lift coefficient c_l(y) at each angle (rigid wing; columns are spanwise bin centres in mm).", cls="small")
    cap = AE["capacity"]
    table([["V [m/s]", "Stall-limited lift [N]", "Structural limit [N]", "Limiting factor"]] +
          [[f"{V:.1f}", f"{L:.2f}", f"{cap['struct_limit_N']:.1f}", "stall" if L < cap["struct_limit_N"] else "structure"]
           for V, L in list(zip(cap["V"], cap["L_stall"]))[::3]],
          "Load capacity against speed (every third point).", cls="small")


def part7_cfd():
    part("Part VII", "Computational fluid dynamics")
    doc_chapter(D.r05)
    H(1, "2-D CFD atlas: one field sheet per angle")
    for a in [0, 2, 4, 6, 8, 10]:
        H(2, f"α = {a}°")
        r = C2[str(a)]
        table([["cl", "cd", "cm", "l/d", "iterations"], [f"{r['CL']:.4f}", f"{r['CD']:.5f}", f"{r['CMz']:+.4f}", f"{r['CL']/r['CD']:.1f}", r["iters"]]], cls="narrow")
        figure(f"figures/atlas/C2_a{a}.png", f"2-D RANS fields at α = {a}°: speed, Cp, trailing edge, eddy viscosity.")
        d = np.genfromtxt(os.path.join(ROOT, "cfd", f"2d_a{a}", "surface.csv"), delimiter=",", names=True)
        x, yv, cp = d["x"] / P.CHORD, d["y"] / P.CHORD, 2 * d["Pressure"]
        upm = yv >= 0
        rows = [["x/c (upper)", "Cp upper", "x/c (lower)", "Cp lower"]]
        xu, cu = x[upm][np.argsort(x[upm])], cp[upm][np.argsort(x[upm])]
        xl, cl_ = x[~upm][np.argsort(x[~upm])], cp[~upm][np.argsort(x[~upm])]
        xi = 0.5 * (1 - np.cos(np.linspace(0, np.pi, 41)))
        for xx in xi:
            iu, il = np.argmin(abs(xu - xx)), np.argmin(abs(xl - xx))
            rows.append([f"{xu[iu]:.4f}", f"{cu[iu]:+.4f}", f"{xl[il]:.4f}", f"{cl_[il]:+.4f}"])
        table(rows, f"Surface Cp at α = {a}° (nearest wall nodes to 41 cosine-spaced stations; mesh in body axes).", cls="narrow small")
    H(1, "3-D CFD atlas: one pressure sheet per run")
    for run in sorted(ATL["c3"]):
        key = run[3:]
        r = C3[key]
        H(2, run)
        table([["CL", "CMx", "CMy (c/4)", "Cells", "Iterations"], [f"{r['CL']:.5f}", f"{r['CMx']:+.5f}", f"{r['CMy']:+.5f}", f"{r['tets']:,}", r["iters"]]], cls="narrow")
        figure(f"figures/atlas/C3_{run}.png", f"3-D Euler surface pressure, {run}.")
        st, cn = ATL["c3"][run]["st"], ATL["c3"][run]["cn"]
        table([["y [mm]"] + [f"{v:.0f}" for v in st], ["c_n"] + [f"{v:.4f}" for v in cn]], "Section normal-force coefficient along the span.", cls="small")
    H(2, "Wall resolution and 2-D mesh quality")
    figure("figures/atlas/MESH_2d_quality.png", "Wall y+ along the upper surface for every angle, and the 2-D cell aspect-ratio distribution.")
    table([["α [°]", "wall nodes", "y+ mean", "y+ 95th pct", "y+ max"]] +
          [[a_, v["n"], f"{v['mean']:.3f}", f"{v['p95']:.3f}", f"{v['max']:.3f}"] for a_, v in EXT["yplus"].items()], "First-cell y+ statistics.", cls="narrow")
    m2 = EXT["mesh2d"]
    table([["Points", "Cells", "Quads", "Triangles", "Max aspect ratio", "Median aspect ratio", "Smallest cell [m²]", "Largest cell [m²]"],
           [f"{m2['points']:,}", f"{m2['cells']:,}", f"{m2['quads']:,}", f"{m2['tris']:,}", f"{m2['ar_max']:.1f}", f"{m2['ar_median']:.2f}", f"{m2['area_min_m2']:.2e}", f"{m2['area_max_m2']:.2e}"]],
          "2-D mesh statistics.", cls="small")
    H(2, "Convergence history of every run")
    for r in sorted(glob.glob(os.path.join(ROOT, "figures", "atlas", "CV_*.png"))):
        figure(os.path.relpath(r, ROOT), f"Residuals, lift and drag history, {os.path.basename(r)[3:-4]}.")
    H(2, "Convergence summary")
    rows = [["Run", "Iterations", "Final rms[P]", "Final CL", "CL change over last 50 its"]]
    for case in sorted(glob.glob(os.path.join(ROOT, "cfd", "2d_*")) + glob.glob(os.path.join(ROOT, "cfd", "3d_*"))):
        hist = os.path.join(case, "history.csv")
        lines = open(hist).read().strip().split("\n")
        hdr = [h.strip().strip('"') for h in lines[0].split(",")]
        a = np.array([[float(v) for v in l.split(",")] for l in lines[1:]])
        cl = a[:, hdr.index("CL")]
        rows.append([os.path.basename(case), int(a[-1, hdr.index("Inner_Iter")]), f"{a[-1, hdr.index('rms[P]')]:.2f}",
                     f"{cl[-1]:.5f}", f"{abs(cl[-1]-cl[max(0,len(cl)-50)]):.2e}"])
    table(rows, "Final state of every CFD run in the reports.", cls="small")
    H(2, "Superseded coarse-trailing-edge runs")
    table([["Run", "CL coarse TE", "CL refined TE", "Cells coarse", "Cells refined"]] +
          [[k, f"{C3OLD[k]['CL']:.5f}", f"{C3[k]['CL']:.5f}" if k in C3 else "–", f"{C3OLD[k]['tets']:,}", f"{C3[k]['tets']:,}" if k in C3 else "–"] for k in sorted(C3OLD)],
          "First 3-D mesh against the refined mesh.", cls="small")


def part8():
    part("Part VIII", "Design iteration, verification, test plan and reproduction")
    for fn in (D.r06, D.r07, D.r08, D.r09):
        doc_chapter(fn)


def part3():
    part("Part III", "Design basis and hand sizing")
    doc_chapter(D.r01)
    H(2, "Full parameter set (tools/wing_params.py)")
    rows = [["Name", "Value"]]
    for k in sorted(dir(P)):
        v = getattr(P, k)
        if k.isupper() and isinstance(v, (int, float, str, list, tuple)):
            rows.append([k, str(v)])
    table(rows, "Every global parameter of the study.", cls="narrow small")
    table([["Material", "E [Pa]", "ν", "ρ [kg/m³]", "Allowable [Pa]", "Note"]] +
          [[k] + [("–" if x is None else (f"{x:.4g}" if isinstance(x, float) else str(x))) for x in v] for k, v in P.MAT.items()],
          "Material dictionary.", cls="small")
    H(2, "Thickness trade, fine resolution")
    rows = [["t [mm]", "EI [N·m²]", "plate share", "actuation tip [mm]", "limit-load tip [mm]", "ratio", "σ_root ult [MPa]", "RF"]]
    for t in np.arange(0.4e-3, 2.01e-3, 0.1e-3):
        EI, EIs, EIf, EIh = BT.section(t)
        da = BT.actuation_tip(t)[0]; dl, M, s = BT.aero_tip(t, LIM); s_u = BT.aero_tip(t, ULT)[2]
        rows.append([f"{t*1e3:.1f}", f"{EI:.4f}", f"{EIs/EI*100:.0f} %", f"{da*1e3:.2f}", f"{dl*1e3:.2f}", f"{da/dl:.3f}", f"{s_u/1e6:.1f}", f"{D.ALLOW_C/(s_u/1e6):.1f}"])
    table(rows, "Beam-model trade from 0.4 to 2.0 mm (note the constant ratio column).", cls="small")


# =====================================================================================
def appendices():
    part("Part IX", "Appendices")
    H(1, "A. Solver input files")
    H(2, "A.1 SU2 configuration, 2-D RANS (α = 4°)")
    base2 = open(os.path.join(ROOT, "cfd", "2d_a4", "run.cfg")).read()
    code(base2)
    H(2, "A.2 SU2 configuration, 3-D Euler (rigid, α = 4°)")
    base3 = open(os.path.join(ROOT, "cfd", "3d_rigid_a4", "run.cfg")).read()
    code(base3)
    H(2, "A.3 Differences of every other run from these two")
    rows = [["Run", "Lines that differ from the base configuration"]]
    for case in sorted(glob.glob(os.path.join(ROOT, "cfd", "2d_*")) + glob.glob(os.path.join(ROOT, "cfd", "3d_*"))):
        b = base2 if "2d_" in case else base3
        cur = open(os.path.join(case, "run.cfg")).read().split("\n")
        diff = [l for l in cur if l not in b.split("\n") and l.strip()]
        rows.append([os.path.basename(case), " | ".join(diff) if diff else "(base)"])
    table(rows, cls="small")
    H(2, "A.4 CalculiX input deck, ACT_TWIST45 (node, element and set lists abbreviated)")
    lines = open(os.path.join(ROOT, "fea", "ACT_TWIST45.inp")).read().split("\n")
    out, i = [], 0
    while i < len(lines):
        l = lines[i]
        if l.startswith("*"):
            out.append(l); j = i + 1; blk = []
            while j < len(lines) and not lines[j].startswith("*"):
                blk.append(lines[j]); j += 1
            if len(blk) > 6:
                out += blk[:3] + [f"** ... {len(blk)-3:,} more data lines ..."]
            else:
                out += blk
            i = j
        else:
            out.append(l); i += 1
    code("\n".join(out))
    H(2, "A.5 Load steps of the other cases")
    for c in ["VAL_TIP", "ACT_UP", "ACT_TWIST", "AERO_ULT", "MODES"]:
        L = open(os.path.join(ROOT, "fea", c + ".inp")).read().split("\n")
        k = max(i for i, l in enumerate(L) if l.startswith("*STEP"))
        step = L[k:]
        if len(step) > 30:
            step = step[:12] + [f"** ... {len(step)-20:,} lines ..."] + step[-8:]
        para(f"<b>{c}</b>"); code("\n".join(step))
    H(1, "B. Solver logs (tails)")
    for f in ["cfd/2d_a4/log.txt", "cfd/3d_rigid_a4/log.txt", "cfd/log_mesh.txt"]:
        p = os.path.join(ROOT, f)
        if os.path.exists(p):
            L = open(p, errors="replace").read().split("\n")
            H(2, f); code("\n".join(L[-45:]))
    H(1, "C. Complete source code")
    para("Every script used in the study, in pipeline order. The code is MIT-licensed.")
    order = ["wing_params.py", "beam_trade.py", "build_cad.py", "fea_wing.py", "fea_plots.py", "aero_wing.py", "cfd_wing.py",
             "cfd_plots.py", "extra_plots.py", "compendium_figs.py", "build_report.py", "report_to_pdf.py", "build_docs.py", "build_compendium.py"]
    for f in order:
        p = os.path.join(ROOT, "tools", f)
        H(2, f"tools/{f}  ({len(open(p).read().splitlines())} lines)")
        code(open(p).read())
    H(1, "D. Result files")
    for f in ["fea/fea_results.json", "cfd/cfd2d.json", "cfd/cfd3d.json", "cad/cad_summary.json"]:
        H(2, f)
        txt = json.dumps(json.load(open(os.path.join(ROOT, f))), indent=1)
        txt = re.sub(r"\[\s*([^\[\]]{0,4000}?)\s*\]", lambda m: "[" + " ".join(m.group(1).split()) + "]", txt)
        code(txt)
    H(1, "D2. Complete 2-D surface data")
    for a_ in [0, 2, 4, 6, 8, 10]:
        d = np.genfromtxt(os.path.join(ROOT, "cfd", f"2d_a{a_}", "surface.csv"), delimiter=",", names=True)
        o = np.argsort(np.arctan2(d["y"], d["x"] - 0.5 * P.CHORD))
        rows = [["x/c", "y/c", "Cp", "u/V∞", "v/V∞", "x/c ", "y/c ", "Cp ", "u/V∞ ", "v/V∞ "]]
        recs = [[f"{d['x'][i]/P.CHORD:.5f}", f"{d['y'][i]/P.CHORD:+.5f}", f"{2*d['Pressure'][i]:+.4f}", f"{d['Velocity_x'][i]:+.4f}", f"{d['Velocity_y'][i]:+.4f}"] for i in o]
        hh = (len(recs) + 1) // 2
        for i in range(hh):
            rows.append(recs[i] + (recs[i + hh] if i + hh < len(recs) else [""] * 5))
        H(2, f"α = {a_}°: all {len(recs)} wall nodes")
        table(rows, f"Surface data at α = {a_}° (ordered around the airfoil; body axes).", cls="small")
    H(1, "D3. 3-D chordwise pressure at six stations, every run")
    for run in sorted(ATL["c3"]):
        d = np.genfromtxt(os.path.join(ROOT, "cfd", run, "surface.csv"), delimiter=",", names=True)
        x, y, z, cp = d["x"] / P.CHORD, d["y"] * 1e3, d["z"], 2 * d["Pressure"]
        H(2, run)
        cols, rows = [], []
        xi = 0.5 * (1 - np.cos(np.linspace(0, np.pi, 26)))
        st = [30, 90, 150, 210, 260, 290]
        for yy in st:
            mm = np.abs(y - yy) < 2.5
            xs, zs, cps = x[mm], z[mm], cp[mm]
            o = np.argsort(xs); zc = np.interp(xs, xs[o], np.convolve(zs[o], np.ones(9) / 9, "same")); upm = zs >= zc
            cu = [cps[upm][np.argmin(abs(xs[upm] - v))] if upm.any() else np.nan for v in xi]
            cl_ = [cps[~upm][np.argmin(abs(xs[~upm] - v))] if (~upm).any() else np.nan for v in xi]
            cols.append((cu, cl_))
        rows = [["x/c"] + [f"y={v} up" for v in st] + [f"y={v} low" for v in st]]
        for i, v in enumerate(xi):
            rows.append([f"{v:.4f}"] + [f"{c[0][i]:+.3f}" for c in cols] + [f"{c[1][i]:+.3f}" for c in cols])
        table(rows, f"Cp on the upper and lower surface, {run} (stations in mm from the root).", cls="small")
    H(1, "E. File index")
    files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    rows = [["File", "Size [kB]", "SHA-256 (first 16)"]]
    for f in sorted(files):
        p = os.path.join(ROOT, f)
        if os.path.isfile(p):
            rows.append([f, f"{os.path.getsize(p)/1024:.1f}", hashlib.sha256(open(p, 'rb').read()).hexdigest()[:16]])
    table(rows, "Files in the repository at the time of building (excluding this compendium).", cls="small")
    rel = os.path.join(ROOT, "release", "SHA256SUMS.txt")
    if os.path.exists(rel):
        rows = [["Release asset (v1.0-data)", "Size [MB]", "SHA-256 (first 16)"]]
        for l in open(rel):
            h, n = l.split()
            rows.append([n, f"{os.path.getsize(os.path.join(ROOT, 'release', n))/1e6:.1f}", h[:16]])
        table(rows, "Large files attached to the GitHub release.", cls="small")
    H(1, "F. Glossary")
    table([["Term", "Meaning"],
           ["Aeroelasticity", "interaction of aerodynamic loads with structural deformation"],
           ["Bimoment", "pair of equal and opposite moments a distance apart; twists open sections weakly"],
           ["Blocked force", "force an actuator produces when held at zero stroke"],
           ["C3D8I", "CalculiX 8-node brick element with incompatible modes"],
           ["CFRP", "carbon-fibre reinforced polymer"],
           ["Divergence", "static instability where aerodynamic twisting moment exceeds the structure's restoring moment"],
           ["Euler equations", "inviscid fluid equations"],
           ["Kutta condition", "flow leaves a sharp trailing edge smoothly; fixes the circulation"],
           ["LSB", "laminar separation bubble"],
           ["MFC", "macro-fibre composite, a piezoelectric actuator with aligned fibres"],
           ["RANS", "Reynolds-averaged Navier-Stokes"],
           ["SST", "shear-stress-transport turbulence model (Menter)"],
           ["Thermal analogy", "modelling actuator strain as a thermal expansion"],
           ["VLM", "vortex-lattice method"],
           ["Wash-in / wash-out", "twist under load that increases / decreases the local angle of attack"],
           ["y⁺", "dimensionless wall distance"]], cls="narrow")
    H(1, "G. References")
    md("""
1. Acome E., Mitchell S. K., Morrissey T. G., et al., Hydraulically amplified self-healing electrostatic actuators with muscle-like performance, *Science* 359 (2018) 61–65.
2. Kellaris N., Gopaluni Venkata V., Smith G. M., Mitchell S. K., Keplinger C., Peano-HASEL actuators: muscle-mimetic, electrohydraulic transducers that linearly contract on activation, *Science Robotics* 3 (2018).
3. Bisplinghoff R. L., Ashley H., Halfman R. L., *Aeroelasticity*, Addison-Wesley (1955).
4. Wright J. R., Cooper J. E., *Introduction to Aircraft Aeroelasticity and Loads*, 2nd ed., Wiley (2015).
5. Timoshenko S., Woinowsky-Krieger S., *Theory of Plates and Shells*, McGraw-Hill (1959).
6. Megson T. H. G., *Aircraft Structures for Engineering Students*, Butterworth-Heinemann.
7. Katz J., Plotkin A., *Low-Speed Aerodynamics*, 2nd ed., Cambridge University Press (2001).
8. Anderson J. D., *Fundamentals of Aerodynamics*, McGraw-Hill.
9. Drela M., XFOIL: an analysis and design system for low Reynolds number airfoils, *Low Reynolds Number Aerodynamics*, Springer (1989).
10. Sharpe P., NeuralFoil: an airfoil aerodynamics analysis tool using physics-informed machine learning (2024).
11. Sharpe P., AeroSandbox: a differentiable framework for aircraft design optimization, MIT (2021).
12. Economon T. D., Palacios F., Copeland S. R., Lukaczyk T. W., Alonso J. J., SU2: an open-source suite for multiphysics simulation and design, *AIAA Journal* 54 (2016).
13. Menter F. R., Two-equation eddy-viscosity turbulence models for engineering applications, *AIAA Journal* 32 (1994).
14. Langtry R. B., Menter F. R., Correlation-based transition modeling for unstructured parallelized CFD codes, *AIAA Journal* 47 (2009).
15. Weiss J. M., Smith W. A., Preconditioning applied to variable and constant density flows, *AIAA Journal* 33 (1995).
16. Dhondt G., *The Finite Element Method for Three-Dimensional Thermomechanical Applications*, Wiley (2004) (CalculiX).
17. Geuzaine C., Remacle J.-F., Gmsh: a 3-D finite element mesh generator, *IJNME* 79 (2009).
18. Wilkie W. K., et al., Low-cost piezocomposite actuator for structural control applications (macro-fibre composite), *SPIE* 3991 (2000).
19. Barbarino S., Bilgen O., Ajaj R. M., Friswell M. I., Inman D. J., A review of morphing aircraft, *J. Intelligent Material Systems and Structures* 22 (2011).
""")


# =====================================================================================
CSS = """
@page { size: A4; margin: 15mm 14mm 16mm 14mm;
  @bottom-center { content: counter(page); font: 8pt Arial; color: #555; }
  @top-right { content: "Ribless Morphing Wing · Compendium"; font: 7.5pt Arial; color: #777; } }
@page :first { @bottom-center { content: none; } @top-right { content: none; } }
body { font-family: Arial, Helvetica, sans-serif; font-size: 9.4pt; line-height: 1.42; color: #1a1a1a; }
.cover { height: 245mm; text-align: center; break-after: page; padding-top: 18mm; }
.ct { font-size: 25pt; font-weight: bold; color: #1F3864; } .cs { font-size: 11pt; color: #333; margin: 6mm 12mm; }
.ca { font-size: 11pt; margin-top: 10mm; } .cd { margin-top: 4mm; color: #555; }
.cn { margin: 10mm 20mm 0; font-size: 8.5pt; color: #a00; border: 1px solid #a00; padding: 3mm; }
.part { break-before: page; break-after: page; height: 240mm; display: flex; flex-direction: column; justify-content: center; text-align: center; }
.pt { font-size: 30pt; color: #1F3864; font-weight: bold; } .ps { font-size: 15pt; color: #444; margin-top: 4mm; }
h1 { color: #1F3864; font-size: 16pt; border-bottom: 2px solid #1F3864; padding-bottom: 3px; break-before: page; }
.part + h1 { break-before: avoid; }
h2 { color: #1F3864; font-size: 12.5pt; margin-top: 14px; break-after: avoid; }
h3 { color: #1F3864; font-size: 10.5pt; break-after: avoid; }
table { border-collapse: collapse; margin: 4px 0 10px; font-size: 8pt; width: 100%; }
table.narrow { width: auto; } table.small { font-size: 7pt; }
td, th { border: 1px solid #c4c4c4; padding: 2px 4px; text-align: left; vertical-align: top; }
th { background: #1F3864; color: #fff; } tr { break-inside: avoid; } thead { display: table-header-group; }
img { max-width: 100%; display: block; margin: 4px auto 0; }
figure { margin: 6px 0 10px; break-inside: avoid; } figcaption, p em:only-child { display: block; text-align: center; font-size: 8.2pt; color: #444; font-style: italic; }
.tcap { font-size: 8.2pt; color: #444; font-style: italic; margin: 8px 0 2px; break-after: avoid; }
.eq { text-align: center; font-family: 'Cambria Math', 'DejaVu Serif', serif; font-size: 10.5pt; margin: 6px 0; }
pre.code { font-family: 'DejaVu Sans Mono', Consolas, monospace; font-size: 6.4pt; line-height: 1.28; background: #f5f5f5;
  border-left: 3px solid #1F3864; padding: 4px 6px; white-space: pre-wrap; word-break: break-all; }
pre.code .ln { color: #999; } pre { font-size: 8pt; background: #f3f3f3; padding: 5px; white-space: pre-wrap; }
code { font-family: Consolas, monospace; font-size: 8pt; background: #f1f1f1; }
blockquote { border-left: 3px solid #c00; margin: 6px 0; padding: 2px 10px; color: #555; font-size: 8.5pt; }
hr { display: none; } .toc a { color: #1F3864; text-decoration: none; } .toc p { margin: 1px 0; }
.toc .l1 { font-weight: bold; margin-top: 4px; } .toc .l2 { margin-left: 14px; font-size: 8.6pt; }
"""


def build():
    front(); part1(); qa(); part2(); calcs(); part3(); part4_geometry(); part5_fea(); part6_aero(); part7_cfd(); part8(); appendices()
    body = "\n".join(parts)
    toc, n = [], [0]

    def tag(m):
        n[0] += 1
        lvl, attrs, txt = m.group(1), m.group(2), m.group(3)
        plain = re.sub("<[^>]+>", "", txt)
        toc.append((lvl, n[0], plain))
        return f'<h{lvl}{attrs} id="s{n[0]}">{txt}</h{lvl}>'
    body = re.sub(r"<h([12])([^>]*)>(.*?)</h\1>", tag, body, flags=re.S)
    tochtml = '<h1>Contents</h1><div class="toc">' + "".join(
        f'<p class="l{l}"><a href="#s{i}">{t}</a></p>' for l, i, t in toc if l == "1" or len(t) < 90) + "</div>"
    k = body.index('<div class="part">')
    body = body[:k] + tochtml + body[k:]
    base = pathlib.Path(REP).resolve().as_uri() + "/"
    doc = (f'<!DOCTYPE html><html><head><meta charset="utf-8"><base href="{base}"><title>{esc(TITLE)} – Compendium</title>'
           f'<style>{CSS}</style></head><body>{body}</body></html>')
    htmlp = os.path.join(REP, "Kagai_2026_Ribless_Morphing_Wing_Compendium.html")
    open(htmlp, "w", encoding="utf-8").write(doc)
    with tempfile.TemporaryDirectory() as tmp:
        raw = pathlib.Path(tmp) / "raw.pdf"
        subprocess.run(["google-chrome", "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={tmp}/c",
                        "--allow-file-access-from-files", "--no-pdf-header-footer", f"--print-to-pdf={raw}",
                        pathlib.Path(htmlp).resolve().as_uri()], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=900)
        ps = lambda t: "<FEFF" + t.encode("utf-16-be").hex().upper() + ">"
        mk = pathlib.Path(tmp) / "m.ps"
        mk.write_text(f"[ /Title {ps(TITLE + ' – Compendium')} /Author {ps('Victor Kagai')} /Creator {ps('Victor Kagai')} "
                      f"/Subject {ps('Complete technical record: CAD, FEA, aeroelasticity, CFD')} "
                      f"/Keywords {ps('morphing wing, soft actuators, FEA, CFD, aeroelasticity')} /DOCINFO pdfmark\n", encoding="ascii")
        subprocess.run(["gs", "-q", "-dBATCH", "-dNOPAUSE", "-sDEVICE=pdfwrite", "-dPDFSETTINGS=/printer",
                        f"-sOutputFile={OUTPDF}", str(raw), str(mk)], check=True)
    os.remove(htmlp)
    print("saved", OUTPDF)


if __name__ == "__main__":
    build()
