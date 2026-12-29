# 04 · Aerodynamics and static aeroelasticity

> Academic concept study by Victor Kagai, December 2026. Material and actuator properties are labelled assumptions from typical published ranges; nothing has been tested physically. Not a qualified design.

## 1. Section aerodynamics (NeuralFoil)

NeuralFoil (Sharpe 2024) is a neural-network surrogate trained on XFOIL data with transition modelling. It was run with
the `xlarge` model for NACA 0012:

| Re | cl_max | α at cl_max | cd_min | (l/d)_max |
|---|---|---|---|---|
| 81k (10 m/s) | 0.959 | 10.0° | 0.0161 | 33.5 |
| 97k (12 m/s) | 0.989 | 10.5° | 0.0145 | 36.3 |

At this Reynolds number the lift curve is non-linear near zero (laminar separation bubbles), and the airfoil stalls
abruptly just above 10°.

## 2. Wing aerodynamics (vortex-lattice method)

AeroSandbox VLM, full span 2 × 300 mm (AR 5), 13 sections per side, 6 spanwise × 8 chordwise
panels per section. Profile drag is added strip-wise from the 2-D polar at the same section lift (pre-stall branch).
The VLM is linear and does not predict stall, so it is used only up to 10°.

| Quantity | Value | Check |
|---|---|---|
| Lift slope CL_α | 3.949 /rad | Helmbold estimate 4.25 /rad |
| Span efficiency e | 0.983 | rectangular AR 5 wing ≈ 0.97–0.99 |

| α [°] | CL | CDi | CD total |
|---|---|---|---|
| -2.0 | -0.1380 | 0.00123 | 0.0194 |
| -1.0 | -0.0690 | 0.00031 | 0.0186 |
| 0.0 | -0.0000 | -0.00000 | 0.0179 |
| 1.0 | 0.0690 | 0.00031 | 0.0186 |
| 2.0 | 0.1380 | 0.00123 | 0.0194 |
| 3.0 | 0.2068 | 0.00276 | 0.0207 |
| 4.0 | 0.2755 | 0.00490 | 0.0223 |
| 5.0 | 0.3440 | 0.00764 | 0.0245 |
| 6.0 | 0.4122 | 0.01099 | 0.0272 |
| 7.0 | 0.4801 | 0.01495 | 0.0311 |
| 8.0 | 0.5477 | 0.01949 | 0.0363 |
| 9.0 | 0.6148 | 0.02463 | 0.0430 |
| 10.0 | 0.6814 | 0.03034 | 0.0515 |


![Figure 4.1 Section (NeuralFoil) and wing (VLM) polars.](../figures/06_aero_polars.png)

*Figure 4.1 Section (NeuralFoil) and wing (VLM) polars.*


## 3. Morphing authority

Each FEA shape (spanwise deflection w(y) and twist θ(y)) is imposed on the VLM wing, rotating the sections about the
stiffener line (x = 0.45 c). The "both sides" case gives the change in lift; the antisymmetric case (one side +, the
other −) gives the rolling moment. The steady roll rate uses rectangular-wing roll damping Cl_p ≈ −CL_α/6.

| Layout | Tip w [mm] | Tip twist [°] | ΔCL (both sides) | Roll Cl (one side) | pb/2V | Roll rate [°/s] |
|---|---|---|---|---|---|---|
| Bend up (3 upper strips) | 9.95 | 0.08 | -0.0015 | 0.00034 | 0.0005 | 1.0 |
| Twist: chordwise pairs (obvious layout) | 0.74 | 0.12 | -0.0030 | 0.00051 | 0.0008 | 1.5 |
| Twist: +-30 deg diagonal strips | -0.01 | 1.95 | +0.0548 | 0.01284 | 0.0195 | 37.2 |
| Twist: +-45 deg diagonal strips | -0.01 | 2.25 | +0.0633 | 0.01482 | 0.0225 | 43.0 |


![Figure 4.2 Morphing authority of each actuator layout.](../figures/19_morphing_authority.png)

*Figure 4.2 Morphing authority of each actuator layout.*


- Bending the wing changes CL by -0.0015: the lift vector tilts slightly, but the local angle of attack does
  not change. **Bending is not a control.**
- Only twist changes the local angle of attack. The ±45° layout gives
  ΔCL = +0.063 (about 0.9° of effective incidence) and a roll rate of
  about 43°/s at 10 m/s, comparable to a small conventional aileron.

## 4. Static aeroelasticity

**Method.** The FEA air-load case gives the twist distribution θ_ult(y) under 4.76 N. The structure is linear, so the
twist under any lift L is θ(y) = θ_ult(y)·L/4.76. At each speed the rigid VLM lift is computed, the matching twist
is applied, the VLM is re-solved, and the loop repeats until the lift changes by less than 0.01 %.

| V [m/s] | q [Pa] | Lift effectiveness | Tip twist [°] | Tip deflection [mm] |
|---|---|---|---|---|
| 4 | 10 | 1.0026 | 0.017 | 0.6 |
| 6 | 22 | 1.0059 | 0.039 | 1.3 |
| 8 | 39 | 1.0105 | 0.069 | 2.4 |
| 10 | 61 | 1.0165 | 0.109 | 3.7 |
| 12 | 88 | 1.0240 | 0.158 | 5.4 |
| 15 | 138 | 1.0379 | 0.251 | 8.5 |
| 20 | 245 | 1.0696 | 0.459 | 15.6 |
| 25 | 383 | 1.1132 | 0.747 | 25.4 |
| 30 | 551 | 1.1716 | 1.134 | 38.6 |
| 40 | 980 | 1.3529 | 2.332 | 79.4 |
| 50 | 1531 | 1.6912 | 4.565 | 155.4 |
| 60 | 2205 | 2.4513 | 9.558 | 325.3 |


![Figure 4.3 Lift effectiveness vs speed, and aerodynamic vs structural load capacity.](../figures/07_aeroelastic_capacity.png)

*Figure 4.3 Lift effectiveness vs speed, and aerodynamic vs structural load capacity.*


**Divergence.** For a linear system L_flex/L_rigid = 1/(1 − q/q_D). Fitting the table gives q_D = **3768 Pa**,
V_D = **78 m/s**, 6.5× the maximum test speed. Wash-in is real but harmless in the tunnel: at
12 m/s it adds 2.4 % lift.

**How much can it carry?** Aerodynamically the semi-span can lift at most CL_max,3D·q·S with CL_max,3D ≈ 0.9 cl_max = 0.86:
1.9 N at 10 m/s and 2.7 N at 12 m/s. The structure
could take 53 N (limit), which the airflow could only produce above about
53 m/s. **At tunnel speeds the wing is
stall-limited, not strength-limited.**

## 5. Limitations

- Linear VLM: no stall, no viscous interaction, no thickness effect (the Euler CFD gives about 4 % more lift slope; report 05).
- Aeroelastic coupling uses twist only (bending has no first-order effect on lift, section 3) and a fixed chordwise load shape.
- Roll rate is a steady-state estimate with no actuator dynamics.

---
[Back to README](../README.md) · Reports: [01](01_design_basis_and_sizing.md) · [02](02_cad_model.md) · [03](03_finite_element_analysis.md) · [04](04_aerodynamics_and_aeroelasticity.md) · [05](05_cfd.md) · [06](06_design_iteration_diagonal_actuators.md) · [07](07_verification_and_validation.md) · [08](08_test_plan_and_next_steps.md) · [09](09_reproduction_guide.md)
