# 03 · Finite-element analysis (CalculiX)

> Academic concept study by Victor Kagai, December 2026. Material and actuator properties are labelled assumptions from typical published ranges; nothing has been tested physically. Not a qualified design.

## 1. Model summary

| Item | Value |
|---|---|
| Solver | CalculiX (ccx 2.x, conda-forge), SPOOLES direct solver, linear static and *FREQUENCY |
| Elements | C3D8I (8-node brick with incompatible modes: accurate in bending even one element thick) |
| Mesh | 36,000 elements, 40,931 nodes, structured and layer-conforming, written by `tools/fea_wing.py` |
| Through-thickness layers | 10: gap, actuator, foam, foam, CFRP, CFRP, foam, foam, actuator, gap |
| Chordwise / spanwise | ≈2 mm / 5 mm, with nodes on every strip and stiffener edge |
| Units | mm, N, MPa, tonne, s |
| Boundary condition | all nodes of the root face fixed in x, y, z (clamp) |
| Geometry trims | leading edge starts at x = 0.5 mm, trailing edge cut at 0.98 c (zero-thickness tips cannot be meshed with bricks; negligible for stiffness) |

Where the airfoil is thinner than the stack of fixed-thickness layers (near the LE and TE, outside the strips and the
stiffener), the layer thicknesses are scaled down in proportion so the mesh stays valid. All material there is foam.


![Figure 3.1 FEA mesh: section at mid-span coloured by material, and plan view of the upper actuator layer.](../figures/11_fea_mesh.png)

*Figure 3.1 FEA mesh: section at mid-span coloured by material, and plan view of the upper actuator layer.*


## 2. Actuation: thermal analogy

Each strip uses material `ACTR` with an orthotropic expansion coefficient (0, 1, 0) in its local axes, i.e. it can only
change length along local direction 2. A step applies a nodal "temperature" of −ε to the nodes of the active strips (inactive
strips stay at 0; neighbouring foam has zero expansion, so shared nodes do no harm). With the equivalent modulus from
report 01, a fully blocked strip produces F_b and a free strip shortens by ε_f, reproducing the linear actuator law.

For the diagonal layouts the local axes are rotated about z with `*ORIENTATION`: +θ for the upper strips and −θ for the
lower strips. Stresses in those elements are printed in the rotated axes (CalculiX tags them `ORL`); only invariants (von
Mises) are compared.

## 3. Air load

Ultimate lift 4.76 N on the semi-span, applied as nodal z-forces on the upper skin. Chordwise distribution from thin
airfoil theory, Δcp ∝ √((c − x)/x) (centre of pressure at c/4); spanwise elliptic, √(1 − (y/b)²). Forces are weighted by
nodal tributary area and normalised to the total lift.

## 4. Verification

| Check | FEA | Reference | Difference |
|---|---|---|---|
| 1 N tip load on stiffener edge (VAL_TIP) | 19.569 mm | PL³/3EI = 19.491 mm | +0.4 % |
| 3 upper actuators (ACT_UP) | 9.95 mm | beam theory 8.94 mm | +11 % |
| Symmetry: ACT_UP vs ACT_DOWN | +9.953 / -9.953 mm | equal and opposite | exact |
| Load equilibrium (AERO_ULT) | forces normalised to 4.763 N | | exact by construction |

The ACT_UP difference is expected: the plate is wide (84 mm), so it bends as a plate (anticlastic, Poisson-coupled) rather
than a beam, and the strips' own stiffness and the foam shear lag differ from the idealised beam.

## 5. Results

| Case | What is applied | Tip w [mm] | Tip twist [°] | CFRP σ_vM [MPa] | Foam σ_vM [MPa] | Foam p99 [MPa] | Actuator σ_vM [MPa] | Foam shear [MPa] |
|---|---|---|---|---|---|---|---|---|
| ACT_UP | 3 upper strips, ε = −10 % | +9.95 | +0.08 | 6.35 | 0.0475 | 0.0353 | 0.208 | 0.0225 |
| ACT_DOWN | 3 lower strips, ε = −10 % | -9.95 | -0.08 | 6.35 | 0.0475 | 0.0353 | 0.208 | 0.0225 |
| ACT_TWIST | pair 1 upper + pair 3 lower | +0.74 | +0.12 | 3.61 | 0.0419 | 0.0264 | 0.208 | 0.0224 |
| ACT_TWIST30 | all 6, ±30° contraction | -0.01 | +1.95 | 5.14 | 0.0651 | 0.0608 | 0.200 | 0.0264 |
| ACT_TWIST45 | all 6, ±45° contraction | -0.01 | +2.25 | 5.91 | 0.0769 | 0.0698 | 0.189 | 0.0252 |
| ACT_TWIST45_UP | 3 upper, +45° contraction | +6.31 | +1.18 | 6.72 | 0.0760 | 0.0600 | 0.188 | 0.0250 |
| AERO_ULT | ultimate lift 4.76 N | +28.62 | +0.84 | 35.63 | 0.0074 | 0.0048 | 0.014 | 0.0007 |

*Twist is measured on the stiffener mid-plane between x = 12 and 96 mm; positive = nose up.*


![Figure 3.2 Deformed shapes (actuation cases magnified 3×).](../figures/03_fea_deformed.png)

*Figure 3.2 Deformed shapes (actuation cases magnified 3×).*


![Figure 3.3 Spanwise deflection and twist for every load case, with the beam-theory check.](../figures/04_fea_span.png)

*Figure 3.3 Spanwise deflection and twist for every load case, with the beam-theory check.*


![Figure 3.4 Spanwise stress in the upper CFRP ply: ultimate air load (top) and bend-up actuation (bottom).](../figures/05_fea_stress.png)

*Figure 3.4 Spanwise stress in the upper CFRP ply: ultimate air load (top) and bend-up actuation (bottom).*


### 5.1 Reading the results

- **Air load:** the plate stress peaks at the clamp (35.6 MPa) and falls almost linearly to zero at
  the tip, exactly the cantilever pattern. The 0.84° nose-up twist comes from lift acting at c/4,
  ahead of the stiffener centroid (≈ 0.45 c): the wing *washes in*.
- **Actuation:** the stress is uniform along the strip length (constant moment), and drops at the strip ends (y = 15 and
  285 mm), where the force passes from the strip into the foam by shear (shear lag).
- **Chordwise-pair twist** is small (0.12°), and the plate twists the wrong way near the root before
  recovering. See report 06.

## 6. Strength margins

| Item | Critical case | Stress [MPa] | Allowable [MPa] | Reserve factor |
|---|---|---|---|---|
| CFRP stiffener | AERO_ULT | 35.6 | 600 | 16.8 |
| Foam core (peak) | ACT_TWIST45 | 0.077 | 0.15 | 1.95 |
| Foam core (99th percentile) | ACT_TWIST45 | 0.070 | 0.15 | 2.15 |
| Bond line at strip ends (foam shear) | ACT_TWIST45 | 0.0252 | 0.5 (silicone adhesive, assumed) | 20 |
| CFRP, actuation + limit air load (superposed) | ACT_UP + AERO_ULT/1.5 | 30.1 (upper bound) | 600 | 19.9 |

The **foam core is the most highly used material**, and the actuators load it, not the air. Peak foam stresses are at the
strip ends and corners. A real design needs graded bonding there (tapered pouch ends, a softer adhesive fillet).

**Load capacity.** Scaling the linear AERO_ULT result to the CFRP allowable with a 1.5 factor of safety gives
**53 N per semi-span** (about 5.4 kg). Long before
that the tip deflection would be far outside the linear range, so the practical limit is stiffness (see report 04).

## 7. Natural frequencies


![Figure 3.5 First six mode shapes.](../figures/12_fea_mode_shapes.png)

*Figure 3.5 First six mode shapes.*


Frequencies [Hz]: **7.0, 43.9, 55.1, 121.9, 166.7, 233.1**. Mode 1 is first spanwise bending and mode 2 second bending: their ratio,
6.22, is close to the clamped-beam value 6.27. Mode 3 is the first torsion mode; the higher modes
mix torsion and chordwise plate bending (Figure 3.5). Mode 1 limits how fast the actuators (millisecond response) can
usefully drive the wing. The first torsion mode is high relative to the tunnel speed (reduced frequency
k = ωc/2V ≈ 1.7 at 12 m/s), and it is 8× the first
bending frequency, so classical bending-torsion flutter is not expected below the static divergence speed.

## 8. Limitations

- Linear and small-deflection. The ultimate tip deflection (29 mm, 10 % of span)
  is at the edge of that range; a geometrically nonlinear (NLGEOM) run is the next refinement.
- The actuator model is a linear equivalent layer, with no electrostatic pull-in, hysteresis or rate effects, and no change
  in thickness while zipping.
- CFRP modelled as isotropic in plane (quasi-isotropic layup); foam as linear elastic.
- The skin is lumped with the foam.

## 9. Files

`fea/*.inp` (input decks), `fea/fea_results.json` (all extracted numbers), `fea/mesh.npz` (mesh arrays). Full `.dat`/`.frd`
result files are in the [data release](https://github.com/Victor-Kagai/ribless-morphing-wing/releases/tag/v1.0-data) (`fea_results_full.tar.xz`). Open `.frd` with CalculiX GraphiX (cgx)
or ParaView (with the CCX reader).

---
[Back to README](../README.md) · Reports: [01](01_design_basis_and_sizing.md) · [02](02_cad_model.md) · [03](03_finite_element_analysis.md) · [04](04_aerodynamics_and_aeroelasticity.md) · [05](05_cfd.md) · [06](06_design_iteration_diagonal_actuators.md) · [07](07_verification_and_validation.md) · [08](08_test_plan_and_next_steps.md) · [09](09_reproduction_guide.md)
