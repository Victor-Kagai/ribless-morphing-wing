# Ribless Morphing Wing: Twist Control with Soft Actuators

**Can a wing bend and twist without ribs, hinges or servos?** This project designs a wind-tunnel-scale wing with no ribs and
no spar box, driven by soft electrohydraulic "artificial muscle" actuators, and takes it from hand sizing through
parametric CAD, 3-D finite-element analysis, vortex-lattice aerodynamics with static aeroelasticity, and SU2 CFD. All with
open-source tools on a laptop.

**Why:** roll control for small UAVs without hinges or servos; working through a full aerostructures chain (CAD → FEA →
aeroelasticity → CFD) on open-source tools; and curiosity about bird-like morphing wings and soft robotics.

> Academic concept study by Victor Kagai, December 2026. Material and actuator properties are labelled assumptions from typical published ranges; nothing has been tested physically. Not a qualified design.

![CAD](figures/02_cad_section.png)

## Headline results

| Result | Value |
|---|---|
| Wing | 300 mm semi-span × 120 mm chord, NACA 0012, Re ≈ 80–100k |
| Structure | 1 mm CFRP mid-plane plate + flexible foam core + 6 actuator strips, **no ribs** |
| FEA verification | tip load +0.4 % vs beam theory |
| Bending authority | 10.0 mm tip deflection (3 actuators at full voltage) |
| Twist, chordwise pairs (obvious layout) | **0.12°** |
| Twist, ±45° diagonal actuators (this study) | **2.25° (19×)**, roll ≈ 43°/s at 10 m/s |
| CFRP stress at ultimate load | 35.6 MPa (reserve factor 17) |
| Structural capacity (limit, FS 1.5) | 53 N per semi-span |
| First natural frequency | 7.0 Hz |
| Static divergence speed | 78 m/s |
| 3-D CFD vs VLM lift at 4° | 0.287 vs 0.276; grid check -0.03 % |

**Main findings**
1. A ribless wing is sized by **stiffness, not strength**: the carbon plate uses about 6 % of its allowable at ultimate load.
2. Bending the wing barely changes lift. **Twist** is the control.
3. Chordwise actuator pairs hardly twist a continuous-plate wing. **±45° diagonal actuator arrays** on opposite faces give 19× more twist from the same actuators.

## Reports

| # | Report | |
|---|---|---|
| 01 | [Design basis, requirements and hand sizing](docs/01_design_basis_and_sizing.md) | [PDF](docs/pdf/01_design_basis_and_sizing.pdf) |
| 02 | [CAD model](docs/02_cad_model.md) | [PDF](docs/pdf/02_cad_model.pdf) |
| 03 | [Finite-element analysis (CalculiX)](docs/03_finite_element_analysis.md) | [PDF](docs/pdf/03_finite_element_analysis.pdf) |
| 04 | [Aerodynamics and static aeroelasticity](docs/04_aerodynamics_and_aeroelasticity.md) | [PDF](docs/pdf/04_aerodynamics_and_aeroelasticity.pdf) |
| 05 | [CFD (SU2): 2-D RANS and 3-D Euler](docs/05_cfd.md) | [PDF](docs/pdf/05_cfd.pdf) |
| 06 | [Design iteration: twist from diagonal actuators](docs/06_design_iteration_diagonal_actuators.md) | [PDF](docs/pdf/06_design_iteration_diagonal_actuators.pdf) |
| 07 | [Verification and validation summary](docs/07_verification_and_validation.md) | [PDF](docs/pdf/07_verification_and_validation.pdf) |
| 08 | [Test plan and next steps](docs/08_test_plan_and_next_steps.md) | [PDF](docs/pdf/08_test_plan_and_next_steps.pdf) |
| 09 | [Reproduction guide](docs/09_reproduction_guide.md) | [PDF](docs/pdf/09_reproduction_guide.pdf) |
| – | **Full project report** (all disciplines, 10 pages) | [PDF](report/Kagai_2026_Ribless_Morphing_Wing_Report.pdf) · [DOCX](report/Ribless_Morphing_Wing_Report.docx) |
| – | **Compendium** (complete record: design journal, theory, worked calculations, every drawing, per-case atlases, all data, solver inputs, full source code) | [PDF](report/Kagai_2026_Ribless_Morphing_Wing_Compendium.pdf) |

## Gallery

![CAD: assembly and exploded structure](figures/02_cad_isometric.png)
*CAD: assembly and exploded structure*

![FEA: deformed shapes](figures/03_fea_deformed.png)
*FEA: deformed shapes*

![Morphing authority of each actuator layout](figures/19_morphing_authority.png)
*Morphing authority of each actuator layout*

![3-D CFD](figures/09_cfd3d.png)
*3-D CFD*

![Tip vortex](figures/10_cfd_tip_vortex.png)
*Tip vortex*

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
**[v1.0-data release](https://github.com/Victor-Kagai/ribless-morphing-wing/releases/tag/v1.0-data)**. See [09 · Reproduction guide](docs/09_reproduction_guide.md).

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
