# 09 · Reproduction guide

Everything runs on a Linux laptop with free software. Run times are for a 4-core / 8-thread laptop (Intel 8th gen, 16 GB RAM).

## 1. Software

```bash
python3 -m venv ~/venv-cad
~/venv-cad/bin/pip install cadquery-ocp gmsh neuralfoil aerosandbox matplotlib numpy scipy markdown
```

Solvers from conda-forge (no root needed):

```bash
curl -sL https://github.com/mamba-org/micromamba-releases/releases/latest/download/micromamba-linux-64 -o micromamba
chmod +x micromamba
MAMBA_ROOT_PREFIX=~/micromamba/root ./micromamba create -y -n solvers -c conda-forge calculix su2
```

The scripts look for `ccx`, `SU2_CFD` and `mpirun` in `~/micromamba/root/envs/solvers/bin`. Edit `CCX` in `fea_wing.py`
and `BIN` in `cfd_wing.py` if yours are elsewhere. The Word report also needs `python-docx`, and the PDF conversion
needs Google Chrome and Ghostscript.

## 2. Pipeline

| Step | Command (from `tools/`) | Time | Output |
|---|---|---|---|
| Parameters | `python wing_params.py` | s | printed summary |
| Sizing | `python beam_trade.py` | s | `figures/01_*` |
| CAD | `python build_cad.py` | 30 s | `cad/*.step`, `cad/*.stl`, `figures/02_*` |
| FEA, all cases | `python fea_wing.py` | ≈ 25 min | `fea/*`, `fea/fea_results.json` |
| FEA, selected cases | `python fea_wing.py ACT_TWIST45 MODES` | 2–4 min each | merged into the JSON |
| FEA plots | `python fea_plots.py` | 1 min | `figures/03–05` |
| Aerodynamics | `python aero_wing.py` | 3 min | `aero/aero_results.json`, `figures/06–07` |
| 2-D CFD sweep | `python cfd_wing.py 2d` | ≈ 1 h | `cfd/2d_a*`, `cfd/cfd2d.json` |
| 3-D CFD run | `python cfd_wing.py 3d rigid 4` (or `ACT_TWIST45`, `ACT_UP`; optional 4th argument = wall size [m]) | 12–15 min | `cfd/3d_*`, `cfd/cfd3d.json` |
| CFD plots | `python cfd_plots.py`, `python extra_plots.py` | 2 min | `figures/08–19` |
| Reports | `python build_docs.py`; `python build_report.py` (python-docx), then `python report_to_pdf.py ../report/Ribless_Morphing_Wing_Report.docx ../report/Kagai_2026_Ribless_Morphing_Wing_Report.pdf` | 1 min | `docs/`, `report/` |

Order matters: aerodynamics reads the FEA JSON, and the morphed 3-D CFD geometries read the FEA spanwise shapes.

## 3. Data release

The large files (3-D meshes, volume solutions, restart files, full FEA results) are not in git. They are attached to the
[v1.0-data release](https://github.com/Victor-Kagai/ribless-morphing-wing/releases/tag/v1.0-data) as `.tar.xz` archives. Extract them at the repository root:

```bash
tar -xJf cfd3d_refined.tar.xz
```

## 4. Viewing results

- `cad/ribless_wing.step`: FreeCAD, SolidWorks, Fusion 360, Onshape.
- `fea/*.frd`: CalculiX GraphiX (`cgx -v ACT_UP.frd`) or ParaView with the CCX reader.
- `cfd/*/vol_solution.vtu`: ParaView (slices, streamlines, Q-criterion for the tip vortex).
- `cfd/*/surface.csv`: x, y, z, pressure (SU2 non-dimensional: Cp = 2 × Pressure).

---
[Back to README](../README.md) · Reports: [01](01_design_basis_and_sizing.md) · [02](02_cad_model.md) · [03](03_finite_element_analysis.md) · [04](04_aerodynamics_and_aeroelasticity.md) · [05](05_cfd.md) · [06](06_design_iteration_diagonal_actuators.md) · [07](07_verification_and_validation.md) · [08](08_test_plan_and_next_steps.md) · [09](09_reproduction_guide.md)
