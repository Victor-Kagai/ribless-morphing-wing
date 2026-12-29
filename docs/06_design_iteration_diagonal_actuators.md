# 06 · Design iteration: getting twist from soft actuators

> Academic concept study by Victor Kagai, December 2026. Material and actuator properties are labelled assumptions from typical published ranges; nothing has been tested physically. Not a qualified design.

## 1. The problem

Lift and roll are controlled by **twist** (report 04). The obvious layout twists the wing by driving a
front pair up and a rear pair down. In this ribless wing that gave only **0.12°**, less than a seventh of
the twist the air load itself produces (0.84°).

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

| Layout | Strips on | Tip w [mm] | Tip twist [°] | Twist per strip [°] | Foam σ_vM peak [MPa] |
|---|---|---|---|---|---|
| Chordwise pairs (front up / rear down) | 2 | +0.74 | +0.12 | 0.060 | 0.042 |
| ±30° diagonal | 6 | -0.01 | +1.95 | 0.324 | 0.065 |
| ±45° diagonal | 6 | -0.01 | +2.25 | 0.375 | 0.077 |
| +45° upper only | 3 | +6.31 | +1.18 | 0.392 | 0.076 |


![Figure 6.1 Twist along the span for every layout (right).](../figures/04_fea_span.png)

*Figure 6.1 Twist along the span for every layout (right).*


![Figure 6.2 Deflection, twist and roll authority of each layout.](../figures/19_morphing_authority.png)

*Figure 6.2 Deflection, twist and roll authority of each layout.*


- ±45° gives **2.25° of twist with essentially zero bending** (-0.01 mm), which is
  **19×** the chordwise-pair layout.
- ±30° gives 1.95°. The theoretical optimum for pure shear is 45°, and 30° trades a little
  twist for more spanwise strain.
- Driving only the upper diagonal layer gives combined bend and twist (6.3 mm,
  1.18°), so bend and twist can be commanded independently by choosing which
  layers to drive.
- Aerodynamically (VLM): ΔCL +0.063, roll rate about 43°/s at 10 m/s.
  3-D CFD: ΔCL +0.074.
- Cost: foam stress rises to 0.077 MPa (reserve factor 2.0 on the assumed
  allowable), the highest of all cases.

## 5. Recommendation

For a soft-actuated wing that must twist, use **diagonal (±45°) actuator arrays on opposite faces** rather than chordwise pairs.
Keep one set of spanwise strips if pure bending is also wanted. This is the main design recommendation of the study, and the
first thing to verify on a bench prototype (report 08).

---
[Back to README](../README.md) · Reports: [01](01_design_basis_and_sizing.md) · [02](02_cad_model.md) · [03](03_finite_element_analysis.md) · [04](04_aerodynamics_and_aeroelasticity.md) · [05](05_cfd.md) · [06](06_design_iteration_diagonal_actuators.md) · [07](07_verification_and_validation.md) · [08](08_test_plan_and_next_steps.md) · [09](09_reproduction_guide.md)
