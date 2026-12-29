# 07 · Verification and validation summary

> Academic concept study by Victor Kagai, December 2026. Material and actuator properties are labelled assumptions from typical published ranges; nothing has been tested physically. Not a qualified design.

"Verification" asks whether the equations are solved correctly (code, mesh, convergence); "validation" asks whether they
are the right equations, which ultimately needs test data. This project has no test data yet, so validation here means
comparison between independent methods.

| # | Check | Result | Status |
|---|---|---|---|
| 1 | FEA tip load vs Euler-Bernoulli | +0.4 % | pass |
| 2 | FEA actuation vs beam theory | +11 % (plate effect) | pass, explained |
| 3 | FEA up/down symmetry | equal and opposite to 1e-6 mm | pass |
| 4 | CAD part volumes vs analytic NACA 0012 area × span | -0.002 % | pass |
| 5 | VLM lift slope vs Helmbold | 3.95 vs 4.25 /rad | pass |
| 6 | VLM span efficiency | e = 0.983 | plausible |
| 7 | 2-D CFD drag at 0° vs NeuralFoil | +1 % | pass |
| 8 | 2-D CFD lift at 4° vs NeuralFoil | -0.077 | low-Re uncertainty |
| 9 | 2-D wall resolution | y+ mean ≈ 0.6 | pass |
| 10 | 3-D CFD CL(0°) = 0 | -0.0006 | pass |
| 11 | 3-D CFD grid check (3.0 → 2.2 mm) | -0.03 % | pass |
| 12 | 3-D CFD vs VLM lift at 4° | +4.0 % (thickness effect) | pass, explained |
| 13 | 3-D CFD vs VLM twist effect | ΔCL +0.074 vs +0.063 | pass |
| 14 | 3-D CFD centre of lift vs elliptic | 46 % vs 42 % | pass |
| 15 | 3-D CFD sensitivity to trailing-edge mesh | found and fixed (report 05 §B.2) | resolved |
| 16 | 3-D CFD drag | not resolved on this mesh | not used |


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

---
[Back to README](../README.md) · Reports: [01](01_design_basis_and_sizing.md) · [02](02_cad_model.md) · [03](03_finite_element_analysis.md) · [04](04_aerodynamics_and_aeroelasticity.md) · [05](05_cfd.md) · [06](06_design_iteration_diagonal_actuators.md) · [07](07_verification_and_validation.md) · [08](08_test_plan_and_next_steps.md) · [09](09_reproduction_guide.md)
