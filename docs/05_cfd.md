# 05 · CFD (SU2): 2-D RANS and 3-D Euler

> Academic concept study by Victor Kagai, December 2026. Material and actuator properties are labelled assumptions from typical published ranges; nothing has been tested physically. Not a qualified design.

Solver: **SU2 v8.5.0 "Harrier"** (conda-forge build), incompressible solver (density-based with low-Mach preconditioning), 4 MPI ranks. Meshes: **gmsh 5**.
Script: `tools/cfd_wing.py` (mesh + config + run), `tools/cfd_plots.py` and `tools/extra_plots.py` (post-processing).

## Part A: 2-D section, RANS with transition

### A.1 Setup

| Item | Setting |
|---|---|
| Solver | `INC_RANS`, constant density 1.225 kg/m³, μ = 1.81e-05 Pa·s, V = 10 m/s, Re = 81,215 |
| Turbulence / transition | SST + Langtry-Menter (LM) γ-Re_θ transition, free-stream Tu = 0.1 % |
| Convection | FDS upwind, MUSCL 2nd order (flow), scalar upwind 1st order (turbulence) |
| Gradients | Green-Gauss (weighted least squares diverged on the high-aspect-ratio boundary-layer cells) |
| Time | implicit Euler, CFL 5 with adaptation up to 30, FGMRES + ILU |
| Wall / far field | adiabatic no-slip airfoil; far-field circle of radius 25 c |
| Convergence | Cauchy on CL and CD (150 iterations, 2e-6) or 4000 iterations |
| Mesh | hybrid: 25 quad layers (first cell 20 µm, growth 1.15) + triangles, wake box refinement |
| Wall y+ (α = 4°) | mean 0.62, max 2.53 |


![Figure 5.1 2-D mesh: domain, leading-edge and trailing-edge boundary layer.](../figures/13_cfd2d_mesh.png)

*Figure 5.1 2-D mesh: domain, leading-edge and trailing-edge boundary layer.*


### A.2 Results vs NeuralFoil

| α [°] | cl SU2 | cl NeuralFoil | Δcl | cd SU2 | cd NeuralFoil | Δcd | cm SU2 | iterations |
|---|---|---|---|---|---|---|---|---|
| 0 | -0.0000 | -0.0000 | -0.000 | 0.01810 | 0.01795 | +1 % | -0.0000 | 2552 |
| 2 | 0.2672 | 0.3794 | -0.112 | 0.02098 | 0.01654 | +27 % | +0.0264 | 4000 |
| 4 | 0.4615 | 0.5389 | -0.077 | 0.02191 | 0.01666 | +32 % | +0.0116 | 3964 |
| 6 | 0.5905 | 0.6854 | -0.095 | 0.02715 | 0.02139 | +27 % | -0.0093 | 4000 |
| 8 | 0.6562 | 0.8511 | -0.195 | 0.04251 | 0.03131 | +36 % | -0.0227 | 4000 |
| 10 | 0.4425 | 0.9591 | -0.517 | 0.09891 | 0.05111 | +94 % | +0.0142 | 4000 |


![Figure 5.2 2-D polar against NeuralFoil, and the velocity field at 8°.](../figures/08_cfd2d.png)

*Figure 5.2 2-D polar against NeuralFoil, and the velocity field at 8°.*


![Figure 5.3 Surface pressure at every angle.](../figures/14_cfd2d_cp.png)

*Figure 5.3 Surface pressure at every angle.*


**Discussion.** Drag at 0° agrees within 1 %. With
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
the stall-limited capacity falls by about 32 %. That strengthens the "stall-limited, not strength-limited"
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


![Figure 5.4 3-D wing surface mesh.](../figures/16_cfd3d_surface_mesh.png)

*Figure 5.4 3-D wing surface mesh.*


![Figure 5.5 Convergence histories of every 2-D and 3-D run.](../figures/15_cfd_convergence.png)

*Figure 5.5 Convergence histories of every 2-D and 3-D run.*


### B.2 Mesh sensitivity: a lesson on the trailing edge

The first 3-D mesh (0.9 M cells) refined only the leading edge. It gave sensible CL at 4°, but CL = -0.022
at 0° (should be 0), and the bent wing showed +0.048 more CL than the rigid one. Comparing sections showed that the
**root sections of the two wings, which are geometrically identical, differed by 23 %**. That is impossible physically.

Cause: in inviscid flow nothing but numerical dissipation in the trailing-edge cells enforces the Kutta condition (smooth
flow off a sharp trailing edge). With 3 mm cells at the trailing edge, the circulation, and so the lift, depended on the
local mesh. Refining the trailing edge to 1.2 mm (doubling the mesh to 1.9 M cells) fixed it:

| Run | CL coarse TE (0.9 M) | CL refined TE (1.9 M) |
|---|---|---|
| rigid_a0 | -0.0221 | -0.0006 |
| rigid_a4 | 0.2700 | 0.2866 |
| rigid_a8 | 0.5373 | 0.5637 |
| ACT_UP_a4 | 0.3181 | 0.2894 |
| ACT_TWIST45_a4 | 0.3545 | 0.3604 |

- CL at 0° went from -0.0221 to -0.0006.
- Bent minus rigid at 4° went from +0.0481 to +0.0029 (VLM: -0.0015).
- **Grid check:** refining the wall mesh further (3.0 → 2.2 mm, 2,000,416 cells) changes CL at 4° by -0.03 %.

Only the refined-mesh results are used. The coarse runs are kept in the data release (`cfd3d_coarse_te_superseded.tar.xz`)
as evidence.


![Figure 5.6 Left: spanwise loading, CFD vs VLM. Right: the coarse-TE mesh error and its fix.](../figures/17_spanwise_loading_and_mesh_sensitivity.png)

*Figure 5.6 Left: spanwise loading, CFD vs VLM. Right: the coarse-TE mesh error and its fix.*


### B.3 Results

| Run | Geometry | α [°] | Cells | CL (CFD) | CL (VLM) | Spanwise centre of lift | CMy (c/4) | Iterations |
|---|---|---|---|---|---|---|---|---|
| ACT_TWIST45_a4 | ±45° diagonal actuators on | 4 | 1,855,019 | 0.3604 | 0.3388 | 48 % | -0.0063 | 70 |
| ACT_UP_a4 | 3 upper actuators on (bent) | 4 | 1,860,732 | 0.2894 | 0.2740 | 45 % | -0.0048 | 69 |
| rigid_a0 | Rigid | 0 | 1,856,924 | -0.0006 | -0.0000 | – | -0.0000 | 53 |
| rigid_a4 | Rigid | 4 | 1,859,290 | 0.2866 | 0.2755 | 46 % | -0.0035 | 68 |
| rigid_a4_h2.2 | Rigid (finer wall mesh) | 4 | 2,000,416 | 0.2865 | 0.2755 | 45 % | -0.0036 | 71 |
| rigid_a8 | Rigid | 8 | 1,859,679 | 0.5637 | 0.5477 | 46 % | -0.0082 | 75 |


![Figure 5.7 CL vs α (CFD and VLM), chordwise Cp at three stations, upper-surface Cp map.](../figures/09_cfd3d.png)

*Figure 5.7 CL vs α (CFD and VLM), chordwise Cp at three stations, upper-surface Cp map.*


![Figure 5.8 Tip vortex half a chord behind the trailing edge.](../figures/10_cfd_tip_vortex.png)

*Figure 5.8 Tip vortex half a chord behind the trailing edge.*


**Discussion.**
- Lift slope: CFD is 4 % above the VLM. Inviscid theory gives a 12 %-thick
  airfoil about 9 % more lift slope than a thin plate (2π(1 + 0.77 t/c)), which the VLM ignores, so this is the expected sign
  and size.
- Spanwise centre of lift ≈ 46 % of semi-span (elliptic 42 %),
  consistent with the VLM span efficiency of 0.98.
- **Twist morphing confirmed:** the ±45° actuator shape raises CL at 4° by +0.074 (VLM +0.063). The extra lift
  is concentrated outboard, where the twist is largest (Figure 5.6).
- **Bending confirmed ineffective:** +0.0029, within the numerical noise.
- The tip vortex core sits just inboard of the tip, with upwash outboard and downwash inboard (Figure 5.8).

### B.4 What the 3-D CFD does not give

**Drag.** On an inviscid tetrahedral mesh the surface-pressure integral cannot resolve an induced drag of only about
0.0049: the values are noisy, even negative. Induced drag is taken
from the VLM and profile drag from the 2-D runs. Drag from 3-D CFD would need a Trefftz-plane analysis or a viscous,
prism-layered mesh.

## Files

In the repository: every `run.cfg`, `history.csv`, `surface.csv` and `log.txt`, the 2-D mesh `cfd/af2d.su2`, and
`cfd/cfd2d.json` / `cfd/cfd3d.json`. In the [data release](https://github.com/Victor-Kagai/ribless-morphing-wing/releases/tag/v1.0-data): 3-D meshes (`*.su2`), full volume solutions
(`vol_solution.vtu`, open in ParaView) and restart files, plus the 2-D volume solutions.

---
[Back to README](../README.md) · Reports: [01](01_design_basis_and_sizing.md) · [02](02_cad_model.md) · [03](03_finite_element_analysis.md) · [04](04_aerodynamics_and_aeroelasticity.md) · [05](05_cfd.md) · [06](06_design_iteration_diagonal_actuators.md) · [07](07_verification_and_validation.md) · [08](08_test_plan_and_next_steps.md) · [09](09_reproduction_guide.md)
