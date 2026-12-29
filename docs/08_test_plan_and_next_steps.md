# 08 · Test plan and next steps

> Academic concept study by Victor Kagai, December 2026. Material and actuator properties are labelled assumptions from typical published ranges; nothing has been tested physically. Not a qualified design.

## 1. Bench characterisation of one actuator strip

- Build three electrohydraulic actuator strips (20 mm wide, BOPP film, transformer oil, conductive-ink electrodes).
- Measure blocked force and free stroke at 0–8 kV on a load frame with a high-voltage amplifier, and record hysteresis and rate.
- Update `ACTR_BLOCKED_FORCE`, `ACTR_FREE_STRAIN` and the voltage law in `wing_params.py`, then rerun all scripts.
- Pass criterion: measured F_b within 30 % of the assumed 6 N, otherwise resize.

## 2. Structural demonstrator (bench)

- 300 mm semi-span with stiffener, cast core and skin; two variants: (A) spanwise strips, (B) ±45° diagonal pouch rows.
- Clamp the root; measure tip deflection and twist with a laser displacement sensor and a 2-camera DIC setup at 0, 2, 4, 6 and 8 kV.
- Predictions to check: bend 10.0 mm (A, 3 upper strips); twist 0.12° (A, pairs) vs 2.25° (B).
- Static proof load: 3.18 N distributed (sand bags or whiffle tree); expect about 19 mm tip deflection.
- Tap test: first bending mode at 7.0 Hz.

## 3. Wind tunnel

- 6–12 m/s, wall-mounted on a 3-component balance (lift, drag, rolling moment).
- Sweep α from −4° to 14° at 0 V; then voltage sweeps at α = 0°, 4°, 8°.
- Predictions: CL_α ≈ 3.95–4.10 /rad; ΔCL from ±45° twist ≈ +0.063 to +0.074;
  wash-in lift gain 2.4 % at 12 m/s.
- Safety: high voltage in a conductive airflow means interlocks, insulated leads, and current-limited supplies.

## 4. Modelling upgrades

1. Geometrically nonlinear FEA (CalculiX `NLGEOM`) for the ultimate case.
2. Electromechanical actuator model (zipping, pull-in) instead of the linear equivalent layer.
3. Two-way fluid-structure interaction: SU2 ↔ CalculiX through preCICE, replacing the VLM-based aeroelastic loop.
4. Viscous 3-D CFD (RANS with prism layers) for drag; unsteady CFD for the morphing transient.
5. Optimise the diagonal angle and the strip placement for twist per gram.

---
[Back to README](../README.md) · Reports: [01](01_design_basis_and_sizing.md) · [02](02_cad_model.md) · [03](03_finite_element_analysis.md) · [04](04_aerodynamics_and_aeroelasticity.md) · [05](05_cfd.md) · [06](06_design_iteration_diagonal_actuators.md) · [07](07_verification_and_validation.md) · [08](08_test_plan_and_next_steps.md) · [09](09_reproduction_guide.md)
