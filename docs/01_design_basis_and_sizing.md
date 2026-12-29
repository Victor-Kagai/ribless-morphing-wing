# 01 · Design basis, requirements and hand sizing

> Academic concept study by Victor Kagai, December 2026. Material and actuator properties are labelled assumptions from typical published ranges; nothing has been tested physically. Not a qualified design.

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
| Semi-span b | 300 mm | clamped root, wall-mounted tunnel model |
| Chord c | 120 mm, rectangular | area 360 cm² per semi-span |
| Airfoil | NACA 0012 | symmetric; thickness hosts the actuators |
| Test speed / max speed | 10 / 12 m/s | Re 81k / 97k |
| Limit lift | 3.18 N per semi-span | CL 1.0 at 12 m/s |
| Ultimate lift | 4.76 N | factor of safety 1.5 |
| Structure | no ribs, no spar box | one mid-plane CFRP plate + foam core + elastomer skin |
| Actuation | 6 actuator strips, 3 chordwise pairs | bend up/down and twist |

## 4. Material and actuator assumptions

| Material | E | ν | ρ [kg/m³] | Allowable | Basis |
|---|---|---|---|---|---|
| CFRP plate (woven, quasi-isotropic in plane) | 60 GPa | 0.1 | 1550 | 600 MPa | typical woven carbon/epoxy, knocked down |
| Foam core (flexible PU / silicone) | 0.6 MPa | 0.3 | 60 | 0.15 MPa | shape-giving only |
| Actuator equivalent layer | 2.0 MPa | 0.45 | 1100 | n/a | derived below |

Actuator strip: width 20 mm, modelled thickness 1.5 mm, span 15–285 mm,
0.3 mm of foam between strip and skin. Assumed performance at 8 kV: free strain
ε_f = 10 %, blocked force F_b = 6 N per strip.

**Equivalent layer.** A linear elastic layer with modulus E_h, area A_h and an imposed contraction ε_f produces exactly
the law F = F_b (1 − ε/ε_f) if E_h A_h ε_f = F_b, so

E_h = F_b / (A_h ε_f) = 6 / (30 mm² × 0.1) = **2.00 MPa**.

Below full voltage the strain is scaled with (V/V_full)², the first-order behaviour of electrostatic zipping before pull-in.

## 5. Lever arms

The moment a strip applies is F times its distance h from the stiffener mid-plane:

| Pair | x/c | arm h [mm] |
|---|---|---|
| 1 | 0.20 | 5.83 |
| 2 | 0.40 | 5.91 |
| 3 | 0.60 | 4.41 |

## 6. Hand sizing (composite Euler-Bernoulli beam)

Section bending stiffness of the baseline (1.0 mm plate):

| Part | EI [N m²] | Share |
|---|---|---|
| CFRP plate | 0.4200 | 95.7 % |
| Foam core | 0.0084 | 1.9 % |
| actuator strips (parallel axis) | 0.0106 | 2.4 % |
| **Total** | **0.4390** | |

Three upper strips at full voltage apply M = Σ E_h A_h ε_f h = 96.9 N·mm, giving curvature κ = M/EI = 0.221 1/m over
the strip length and a tip deflection of **8.9 mm**. Under ultimate lift (uniform for the hand check) the root
moment is 0.714 N·m and the plate stress 49 MPa.

### Thickness trade

| Stiffener t [mm] | EI [N m²] | Actuation tip [mm] | Limit-load tip [mm] | Root stress at ultimate [MPa] | Reserve factor |
|---|---|---|---|---|---|
| 0.5 | 0.072 | 54.9 | 149.8 | 150 | 4.0 |
| 0.6 | 0.110 | 35.8 | 97.6 | 117 | 5.1 |
| 0.8 | 0.234 | 16.8 | 45.8 | 73 | 8.2 |
| 1.0 | 0.439 | 8.9 | 24.4 | 49 | 12.3 |
| 1.2 | 0.745 | 5.3 | 14.4 | 35 | 17.4 |
| 1.5 | 1.437 | 2.7 | 7.5 | 22 | 26.8 |


![Figure 1.1 Stiffener thickness trade: actuation vs air-load deflection, and root stress.](../figures/01_beam_trade.png)

*Figure 1.1 Stiffener thickness trade: actuation vs air-load deflection, and root stress.*


**Key observation.** Actuation deflection and air-load deflection both scale with 1/EI, so their ratio
(≈ 0.37) does not depend on thickness. Thickness cannot buy
more control authority relative to the air load; only stronger actuators or longer lever arms can. Stress is never
critical (reserve factor above 8 for every thickness above 0.8 mm), so the thickness was chosen from deflection:
**1.0 mm**, giving about 8 % of span tip deflection at limit load and about 9 mm of actuation stroke.

---
[Back to README](../README.md) · Reports: [01](01_design_basis_and_sizing.md) · [02](02_cad_model.md) · [03](03_finite_element_analysis.md) · [04](04_aerodynamics_and_aeroelasticity.md) · [05](05_cfd.md) · [06](06_design_iteration_diagonal_actuators.md) · [07](07_verification_and_validation.md) · [08](08_test_plan_and_next_steps.md) · [09](09_reproduction_guide.md)
