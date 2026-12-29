# 02 · CAD model

> Academic concept study by Victor Kagai, December 2026. Material and actuator properties are labelled assumptions from typical published ranges; nothing has been tested physically. Not a qualified design.

## 1. Approach

The geometry is built in code on the **OpenCascade** kernel (OCP Python bindings) by `tools/build_cad.py`, reading the
same parameter file as every analysis, so a change in `wing_params.py` updates the CAD, the FEA mesh and the CFD mesh
together.

Axes: x chordwise (leading edge = 0, aft positive), y spanwise (root = 0), z up.

## 2. Construction

1. **Outer mould line:** NACA 0012 upper and lower surfaces as two cubic B-splines (121 cosine-spaced points, 1e-7 m
   tolerance), extruded 300 mm along y.
2. **Stiffener:** box from x = 12 to 96 mm, z = ±0.5 mm, ending 5 mm short of the tip.
3. **Actuator strips (6):** each strip is the region between two offsets of the local skin (gap 0.3 mm and
   gap + 1.5 mm), 20 mm wide, centred at x/c = 0.2, 0.4, 0.6, so they follow the skin curvature.
4. **Foam core:** outer mould line minus the stiffener and the six strips (Boolean cuts).
5. **Root clamp:** aluminium jaw block representing the tunnel mount (fixture only, not part of the wing mass).

## 3. Outputs

| File | Content |
|---|---|
| `cad/ribless_wing.step` | all solids in one STEP (AP214) file |
| `cad/foam_core.stl`, `cad/stiffener.stl`, `cad/actuator_*_upper/lower.stl`, `cad/root_clamp.stl` | one STL per part |


![Figure 2.1 Assembly (core transparent) and exploded internal structure. There are no ribs.](../figures/02_cad_isometric.png)

*Figure 2.1 Assembly (core transparent) and exploded internal structure. There are no ribs.*


![Figure 2.2 Section through the wing.](../figures/02_cad_section.png)

*Figure 2.2 Section through the wing.*


## 4. Mass breakdown

| Part | Volume [cm³] | Mass [g] |
|---|---|---|
| foam_core | 279.58 | 16.77 |
| stiffener | 24.78 | 38.41 |
| actuator_1_upper | 8.10 | 8.91 |
| actuator_1_lower | 8.10 | 8.91 |
| actuator_2_upper | 8.10 | 8.91 |
| actuator_2_lower | 8.10 | 8.91 |
| actuator_3_upper | 8.10 | 8.91 |
| actuator_3_lower | 8.10 | 8.91 |
| **Total (semi-span)** |  | **108.6** |

The actuator strips (liquid dielectric plus film) are the heaviest group. Actuator mass, not structure, sets the weight of a
soft-actuated wing, which argues for thinner pouches or fewer, better-placed strips in a flight design. Skin, electrodes and
high-voltage wiring add an estimated 4–6 g.

## 5. Manufacturing notes (for a demonstrator)

- Stiffener: laser- or waterjet-cut from 1 mm woven CFRP sheet; a root tab extends into the clamp.
- Core: cast flexible PU foam in a 3-D-printed two-part airfoil mould with the stiffener in place.
- Actuator pouches: heat-sealed BOPP film filled with transformer oil, carbon-ink or aluminised electrodes. For the ±45°
  layout (report 06) these become a row of short diagonal pouches.
- Skin: 0.2 mm latex or TPU sleeve; high-voltage leads run along the stiffener to the root.

---
[Back to README](../README.md) · Reports: [01](01_design_basis_and_sizing.md) · [02](02_cad_model.md) · [03](03_finite_element_analysis.md) · [04](04_aerodynamics_and_aeroelasticity.md) · [05](05_cfd.md) · [06](06_design_iteration_diagonal_actuators.md) · [07](07_verification_and_validation.md) · [08](08_test_plan_and_next_steps.md) · [09](09_reproduction_guide.md)
