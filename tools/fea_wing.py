"""
3-D FEA of the ribless morphing wing with CalculiX.

* Structured, layer-conforming hex mesh (C3D8I incompatible-mode bricks), built
  here from the same parameters as the CAD, so every ply / strip boundary is a
  mesh boundary. Units: mm, N, MPa, tonne, s.
* Actuation = thermal analogy: strip material has spanwise expansion
  coefficient 1.0, active strips get "temperature" = -strain.
* Load cases (separate linear jobs):
    VAL_TIP   1 N tip load on stiffener  -> checks the model against beam theory
    ACT_UP    3 upper strips on           -> bend up
    ACT_DOWN  3 lower strips on           -> bend down
    ACT_TWIST pair-1 upper + pair-3 lower -> nose-up twist
    AERO_ULT  ultimate lift, thin-airfoil chordwise x elliptic spanwise
    MODES     first 6 natural frequencies
"""
import os, subprocess, re, json
import numpy as np
import wing_params as P

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.join(HERE, "..", "fea")
CCX = os.path.expanduser("~/micromamba/root/envs/solvers/bin/ccx")
C = P.CHORD * 1e3; B = P.SPAN * 1e3
TP = P.STIFF_T * 1e3 / 2; GAP = P.ACTR_GAP * 1e3; THK = P.ACTR_THK * 1e3
SX0, SX1 = P.STIFF_X0 * 1e3, P.STIFF_X1 * 1e3
STIP = B - 5.0                     # stiffener ends 5 mm short of the tip
HY0, HY1 = P.ACTR_Y0 * 1e3, P.ACTR_Y1 * 1e3
STRIPS = [(xc * C - P.ACTR_WIDTH * 500, xc * C + P.ACTR_WIDTH * 500) for xc in P.ACTR_PAIRS_XC]


def hfun(x):
    return P.naca4_sym(np.asarray(x) / C) * C


def stations(breaks, d):
    out = [breaks[0]]
    for a, b in zip(breaks[:-1], breaks[1:]):
        n = max(1, int(np.ceil((b - a) / d)))
        out += list(np.linspace(a, b, n + 1)[1:])
    return np.array(out)


def build_mesh(dx=2.0, dy=5.0):
    xb = sorted({0.5, 3.0, SX0, SX1, 0.98 * C, *[v for s in STRIPS for v in s]})
    x = stations(xb, dx)
    y = stations(sorted({0.0, HY0, HY1, STIP, B}), dy)
    # half-thickness layer boundaries (from mid-plane up), 5 elements per half
    hmin = TP + THK + GAP + 0.6
    def zlev(xi):
        h = hfun(xi)
        s = min(1.0, h / hmin)
        z1 = TP * s; z3 = h - GAP * s; z2 = z3 - THK * s
        zf = z1 + (z2 - z1) * 0.5
        return np.array([0.0, z1, zf, z2, z3, h])
    zl = np.array([zlev(xi) for xi in x])               # (nx, 6)
    zfull = np.hstack([-zl[:, :0:-1], zl])               # (nx, 11) from bottom to top
    nx, ny, nz = len(x), len(y), zfull.shape[1]
    nid = lambda i, j, k: 1 + i + nx * (k + nz * j)
    nodes = np.zeros((nx * ny * nz, 3))
    for j in range(ny):
        for k in range(nz):
            for i in range(nx):
                nodes[nid(i, j, k) - 1] = (x[i], y[j], zfull[i, k])
    # layer index (bottom..top): 0 gap,1 actuator,2 foam,3 foam,4 plate,5 plate,6 foam,7 foam,8 actuator,9 gap
    elems, eset = [], {}
    def add(name, e):
        eset.setdefault(name, []).append(e)
    eid = 0
    for j in range(ny - 1):
        yc = 0.5 * (y[j] + y[j + 1])
        for k in range(nz - 1):
            for i in range(nx - 1):
                eid += 1
                xc = 0.5 * (x[i] + x[i + 1])
                elems.append([nid(i, j, k), nid(i + 1, j, k), nid(i + 1, j + 1, k), nid(i, j + 1, k),
                              nid(i, j, k + 1), nid(i + 1, j, k + 1), nid(i + 1, j + 1, k + 1), nid(i, j + 1, k + 1)])
                mat = "FOAM"
                if k in (4, 5) and SX0 <= xc <= SX1 and yc <= STIP:
                    mat = "CFRP"
                elif k in (1, 8) and HY0 <= yc <= HY1:
                    for si, (a, b) in enumerate(STRIPS, 1):
                        if a <= xc <= b:
                            mat = "ACTR"
                            add(f"H{si}{'U' if k == 8 else 'L'}", eid)
                add(mat, eid)
    grid = dict(x=x, y=y, z=zfull, nx=nx, ny=ny, nz=nz)
    return nodes, np.array(elems), eset, grid, nid


ANGLE = 0.0   # Actuator contraction angle from span [deg]; set per case


def write_common(f, nodes, elems, eset, grid, nid):
    f.write("*HEADING\nRibless morphing wing - academic concept study\n*NODE, NSET=NALL\n")
    for i, (a, b, c) in enumerate(nodes, 1):
        f.write(f"{i},{a:.6f},{b:.6f},{c:.6f}\n")
    f.write("*ELEMENT, TYPE=C3D8I, ELSET=EALL\n")
    for i, e in enumerate(elems, 1):
        f.write(f"{i}," + ",".join(map(str, e)) + "\n")
    for name, ids in eset.items():
        f.write(f"*ELSET, ELSET={name}\n")
        for c0 in range(0, len(ids), 12):
            f.write(",".join(map(str, ids[c0:c0 + 12])) + ",\n")
    root = [nid(i, 0, k) for i in range(grid["nx"]) for k in range(grid["nz"])]
    f.write("*NSET, NSET=ROOT\n" + "".join(f"{n},\n" for n in root))
    E, nu, rho = P.MAT["cfrp"][0] / 1e6, P.MAT["cfrp"][1], P.MAT["cfrp"][2] * 1e-12
    f.write(f"*MATERIAL, NAME=CFRP\n*ELASTIC\n{E},{nu}\n*DENSITY\n{rho}\n*EXPANSION\n0.\n")
    E, nu, rho = P.MAT["foam"][0] / 1e6, P.MAT["foam"][1], P.MAT["foam"][2] * 1e-12
    f.write(f"*MATERIAL, NAME=FOAM\n*ELASTIC\n{E},{nu}\n*DENSITY\n{rho}\n*EXPANSION\n0.\n")
    E, nu, rho = P.MAT["actuator"][0] / 1e6, P.MAT["actuator"][1], P.MAT["actuator"][2] * 1e-12
    # contraction along the strip (global y = direction 2) only
    f.write(f"*MATERIAL, NAME=ACTR\n*ELASTIC\n{E},{nu}\n*DENSITY\n{rho}\n*EXPANSION, TYPE=ORTHO\n0.,1.,0.\n")
    for m in ("CFRP", "FOAM"):
        f.write(f"*SOLID SECTION, ELSET={m}, MATERIAL={m}\n")
    # Actuator contraction direction = local axis 2. ANGLE rotates it about z:
    # upper strips +ANGLE, lower strips -ANGLE (0 = spanwise strips)
    a = np.radians(ANGLE)
    for side, sg in (("U", 1), ("L", -1)):
        c, s_ = np.cos(sg * a), np.sin(sg * a)
        f.write(f"*ORIENTATION, NAME=OR{side}, SYSTEM=RECTANGULAR\n{c:.6f},{s_:.6f},0.,{-s_:.6f},{c:.6f},0.\n")
        f.write(f"*ELSET, ELSET=HS{side}\n" + "".join(f"H{i}{side},\n" for i in (1, 2, 3)))
        f.write(f"*SOLID SECTION, ELSET=HS{side}, MATERIAL=ACTR, ORIENTATION=OR{side}\n")
    f.write("*BOUNDARY\nROOT,1,3,0.\n*INITIAL CONDITIONS, TYPE=TEMPERATURE\nNALL,0.\n")


def surface_nodes_top(grid, nid):
    return [[nid(i, j, grid["nz"] - 1) for i in range(grid["nx"])] for j in range(grid["ny"])]


def aero_forces(grid, nid, lift):
    """Nodal z-forces on the upper surface: thin-airfoil dCp(x) x elliptic(y)."""
    x, y = grid["x"], grid["y"]
    fx = np.sqrt(np.clip((C - x) / np.maximum(x, 0.5), 0, None))
    gy = np.sqrt(np.clip(1 - (y / B) ** 2, 0, None))
    wx = np.gradient(x); wy = np.gradient(y)
    wx[0] /= 2; wx[-1] /= 2; wy[0] /= 2; wy[-1] /= 2
    W = np.outer(gy * wy, fx * wx)
    W[0, :] = 0                              # root nodes are clamped
    W *= lift / W.sum()
    top = surface_nodes_top(grid, nid)
    return [(top[j][i], W[j, i]) for j in range(len(y)) for i in range(len(x)) if W[j, i] > 0]


def run_case(name, nodes, elems, eset, grid, nid, step):
    os.makedirs(RUN, exist_ok=True)
    inp = os.path.join(RUN, name + ".inp")
    with open(inp, "w") as f:
        write_common(f, nodes, elems, eset, grid, nid)
        f.write(step)
    r = subprocess.run([CCX, "-i", name], cwd=RUN, capture_output=True, text=True,
                       env={**os.environ, "OMP_NUM_THREADS": "8"})
    if "Job finished" not in r.stdout:
        print(r.stdout[-2000:]); raise RuntimeError(name)
    return os.path.join(RUN, name + ".dat")


def read_dat(path):
    """Parse *NODE PRINT (U) and *EL PRINT (S) blocks of a CalculiX .dat file."""
    U, S, freq = {}, {}, []
    mode = None
    for line in open(path):
        t = line.split()
        if "displacements" in line:
            mode = "U"; continue
        if "stresses" in line:
            mode = "S"; S.setdefault(re.search(r"set (\S+)", line).group(1), []); cur = S[re.search(r"set (\S+)", line).group(1)]; continue
        if "E I G E N V A L U E   O U T P U T" in line:
            mode = "F"; continue
        if not t:
            continue
        if mode == "S" and t[-1].startswith("OR"):
            t = t[:-1]            # elements with *ORIENTATION carry a tag
        try:
            v = [float(a) for a in t]
        except ValueError:
            if mode == "F" and t[0] == "P":
                mode = None
            continue
        if mode == "U" and len(v) == 4:
            U[int(v[0])] = v[1:]
        elif mode == "S" and len(v) == 8:
            cur.append([int(v[0])] + v[2:])
        elif mode == "F" and len(v) == 5:
            freq.append(v[3])
    return U, {k: np.array(a) for k, a in S.items()}, freq


def vm(s):
    sx, sy, sz, txy, txz, tyz = s.T
    return np.sqrt(0.5 * ((sx - sy) ** 2 + (sy - sz) ** 2 + (sz - sx) ** 2) + 3 * (txy**2 + txz**2 + tyz**2))


OUTPUT = ("*NODE PRINT, NSET=NALL\nU\n*EL PRINT, ELSET=CFRP\nS\n*EL PRINT, ELSET=FOAM\nS\n"
          "*EL PRINT, ELSET=ACTR\nS\n*NODE FILE\nU\n*EL FILE\nS\n")


def temp_step(active, strain):
    s = "*STEP\n*STATIC\n*TEMPERATURE\n"
    for a in active:
        s += f"N{a},{-strain}\n"
    return s + OUTPUT + "*END STEP\n"


def main(cases=None):
    global ANGLE
    want = lambda n: cases is None or n in cases
    nodes, elems, eset, grid, nid = build_mesh()
    nx, ny, nz = grid["nx"], grid["ny"], grid["nz"]
    print(f"mesh: {len(nodes)} nodes, {len(elems)} C3D8I elements "
          f"(CFRP {len(eset['CFRP'])}, actuators {len(eset['ACTR'])}, foam {len(eset['FOAM'])})")
    # node sets of each strip (for the temperature load)
    nsets = ""
    for k, ids in eset.items():
        if k.startswith("H") and len(k) == 3:
            ns = sorted(set(elems[np.array(ids) - 1].ravel()))
            nsets += f"*NSET, NSET=N{k}\n" + "".join(f"{n},\n" for n in ns)
    hdr = nsets
    eps = P.ACTR_FREE_STRAIN
    jpath = os.path.join(RUN, "fea_results.json")
    results = json.load(open(jpath)) if os.path.exists(jpath) else {}

    # tip / mid-plane probe nodes: mid-plane k index
    kmid = nz // 2
    j_tip = ny - 1
    j_st = int(np.argmin(abs(grid["y"] - STIP)))
    i_le = int(np.argmin(abs(grid["x"] - SX0))); i_te = int(np.argmin(abs(grid["x"] - SX1)))

    def probe(U, j):
        le, te = U[nid(i_le, j, kmid)][2], U[nid(i_te, j, kmid)][2]
        mid = np.mean([U[nid(i, j, kmid)][2] for i in range(i_le, i_te + 1)])
        twist = np.degrees(np.arctan((le - te) / (grid["x"][i_te] - grid["x"][i_le])))
        return mid, twist

    # ---------------- VAL_TIP: 1 N spread over stiffener tip-edge nodes
    if want("VAL_TIP"):
      tipn = [nid(i, j_st, kmid) for i in range(i_le, i_te + 1)]
      step = "*STEP\n*STATIC\n*CLOAD\n" + "".join(f"{n},3,{1.0/len(tipn)}\n" for n in tipn) + OUTPUT + "*END STEP\n"
      U, S, _ = read_dat(run_case("VAL_TIP", nodes, elems, eset, grid, nid, hdr + step))
      import beam_trade as BT
      EI = BT.section(P.STIFF_T)[0] * 1e6         # N m^2 -> N mm^2
      beam = 1.0 * STIP**3 / (3 * EI)
      fea = probe(U, j_st)[0]
      results["VAL_TIP"] = dict(fea_mm=fea, beam_mm=beam, err_pct=100 * (fea - beam) / beam)
      print(f"VAL_TIP  FEA {fea:.3f} mm vs beam {beam:.3f} mm  ({results['VAL_TIP']['err_pct']:+.1f} %)")

    def summarise(name, U, S):
        tip, tw = probe(U, j_tip)
        out = dict(tip_mm=tip, tip_twist_deg=tw,
                   cfrp_vm_max=float(vm(S["CFRP"][:, 1:]).max()),
                   cfrp_sy_max=float(np.abs(S["CFRP"][:, 2]).max()),
                   foam_vm_max=float(vm(S["FOAM"][:, 1:]).max()),
                   foam_vm_p99=float(np.percentile(vm(S["FOAM"][:, 1:]), 99)),
                   actuator_vm_max=float(vm(S["ACTR"][:, 1:]).max()),
                   foam_tyz_max=float(np.abs(S["FOAM"][:, 6]).max()))
        # spanwise deflection / twist line
        out["span_y"] = list(map(float, grid["y"]))
        pr = [probe(U, j) for j in range(ny)]
        out["span_w"] = [float(p[0]) for p in pr]; out["span_twist"] = [float(p[1]) for p in pr]
        results[name] = out
        print(f"{name:9s} tip {tip:7.2f} mm  twist {tw:6.2f} deg  CFRP vm {out['cfrp_vm_max']:6.1f} MPa  "
              f"foam vm {out['foam_vm_max']:.3f} (p99 {out['foam_vm_p99']:.3f}) MPa  actuator vm {out['actuator_vm_max']:.3f} MPa")

    allh = ["H1U", "H2U", "H3U", "H1L", "H2L", "H3L"]
    for name, act, ang in [("ACT_UP", ["H1U", "H2U", "H3U"], 0), ("ACT_DOWN", ["H1L", "H2L", "H3L"], 0),
                           ("ACT_TWIST", ["H1U", "H3L"], 0),
                           ("ACT_TWIST45", allh, 45), ("ACT_TWIST30", allh, 30),
                           ("ACT_TWIST45_UP", ["H1U", "H2U", "H3U"], 45)]:
        if not want(name):
            continue
        ANGLE = ang
        U, S, _ = read_dat(run_case(name, nodes, elems, eset, grid, nid, hdr + temp_step(act, eps)))
        summarise(name, U, S)
    ANGLE = 0.0

    ult = P.SF_ULT * P.limit_lift()
    if want("AERO_ULT"):
      F = aero_forces(grid, nid, ult)
      step = "*STEP\n*STATIC\n*CLOAD\n" + "".join(f"{n},3,{v:.8f}\n" for n, v in F) + OUTPUT + "*END STEP\n"
      U, S, _ = read_dat(run_case("AERO_ULT", nodes, elems, eset, grid, nid, hdr + step))
      summarise("AERO_ULT", U, S)
      results["AERO_ULT"]["lift_N"] = ult

    if want("MODES"):
        step = "*STEP\n*FREQUENCY\n6\n*NODE FILE\nU\n*END STEP\n"
        _, _, fr = read_dat(run_case("MODES", nodes, elems, eset, grid, nid, hdr + step))
        results["MODES"] = fr
        print("modes [Hz]:", ", ".join(f"{v:.1f}" for v in fr))
    results["mesh"] = dict(nodes=len(nodes), elements=len(elems))
    json.dump(results, open(jpath, "w"), indent=1)
    np.savez(os.path.join(RUN, "mesh.npz"), nodes=nodes, elems=elems, x=grid["x"], y=grid["y"], z=grid["z"])


if __name__ == "__main__":
    import sys
    main(sys.argv[1:] or None)
