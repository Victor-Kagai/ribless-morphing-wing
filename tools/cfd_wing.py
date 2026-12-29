"""
CFD of the ribless morphing wing with SU2 v8 (incompressible solver).

2-D : NACA 0012 section, gmsh hybrid mesh (quad boundary layer + tris),
      INC_RANS SST with Langtry-Menter transition (Re ~ 8e4 is transitional),
      alpha sweep -> compared with NeuralFoil.
3-D : half-wing on a symmetry plane (wind-tunnel wall), gmsh tet mesh,
      INC_EULER (inviscid: lift, induced drag, tip vortex, Cp). Geometry can be
      the rigid wing or a morphed shape w(y), twist(y) taken from the FEA.

usage: python cfd_wing.py 2d            # 2-D sweep
       python cfd_wing.py 3d <case> <alpha_deg>
"""
import os, sys, json, subprocess, shutil
import numpy as np
import gmsh
import wing_params as P

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "cfd")
BIN = os.path.expanduser("~/micromamba/root/envs/solvers/bin")
C, B = P.CHORD, P.SPAN
X_EA = 0.45 * C          # twist axis for morphed geometry (stiffener centroid line)
NP = 8


def section_pts(n=90):
    b = np.linspace(0, np.pi, n)
    xc = 0.5 * (1 - np.cos(b))
    h = P.naca4_sym(xc)
    return xc * C, h * C


# ----------------------------------------------------------------- 2-D
def mesh2d(path):
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("af2d")
    x, h = section_pts(160)
    up = [gmsh.model.geo.addPoint(xi, hi, 0) for xi, hi in zip(x[::-1], h[::-1])]   # TE..LE
    lo = [up[-1]] + [gmsh.model.geo.addPoint(xi, -hi, 0) for xi, hi in zip(x[1:-1], h[1:-1])] + [up[0]]
    s1 = gmsh.model.geo.addSpline(up); s2 = gmsh.model.geo.addSpline(lo)
    R = 25 * C
    pc = gmsh.model.geo.addPoint(0.25 * C, 0, 0)
    pts = [gmsh.model.geo.addPoint(0.25 * C + R * np.cos(t), R * np.sin(t), 0) for t in (0, np.pi / 2, np.pi, 1.5 * np.pi)]
    arcs = [gmsh.model.geo.addCircleArc(pts[i], pc, pts[(i + 1) % 4]) for i in range(4)]
    cl_far = gmsh.model.geo.addCurveLoop(arcs); cl_af = gmsh.model.geo.addCurveLoop([s1, s2])
    surf = gmsh.model.geo.addPlaneSurface([cl_far, cl_af])
    gmsh.model.geo.synchronize()
    gmsh.model.mesh.setTransfiniteCurve(s1, 200, "Bump", 0.15)
    gmsh.model.mesh.setTransfiniteCurve(s2, 200, "Bump", 0.15)
    for a in arcs:
        gmsh.model.mesh.setTransfiniteCurve(a, 24)
    bl = gmsh.model.mesh.field.add("BoundaryLayer")
    gmsh.model.mesh.field.setNumbers(bl, "CurvesList", [s1, s2])
    gmsh.model.mesh.field.setNumbers(bl, "PointsList", [up[0]])
    gmsh.model.mesh.field.setNumbers(bl, "FanPointsList", [up[0]])
    gmsh.model.mesh.field.setNumber(bl, "Size", 2e-5)
    gmsh.model.mesh.field.setNumber(bl, "Ratio", 1.15)
    gmsh.model.mesh.field.setNumber(bl, "Thickness", 0.006)
    gmsh.model.mesh.field.setNumber(bl, "Quads", 1)
    gmsh.model.mesh.field.setAsBoundaryLayer(bl)
    d = gmsh.model.mesh.field.add("Distance"); gmsh.model.mesh.field.setNumbers(d, "CurvesList", [s1, s2])
    gmsh.model.mesh.field.setNumber(d, "Sampling", 300)
    th = gmsh.model.mesh.field.add("Threshold")
    gmsh.model.mesh.field.setNumber(th, "InField", d)
    gmsh.model.mesh.field.setNumber(th, "SizeMin", 0.0012); gmsh.model.mesh.field.setNumber(th, "SizeMax", 0.4 * C * 10)
    gmsh.model.mesh.field.setNumber(th, "DistMin", 0.01); gmsh.model.mesh.field.setNumber(th, "DistMax", R)
    # wake refinement box
    bx = gmsh.model.mesh.field.add("Box")
    for k, v in dict(VIn=0.003, VOut=10, XMin=0, XMax=3 * C, YMin=-0.15 * C, YMax=0.15 * C, Thickness=0.3 * C).items():
        gmsh.model.mesh.field.setNumber(bx, k, v)
    mn = gmsh.model.mesh.field.add("Min"); gmsh.model.mesh.field.setNumbers(mn, "FieldsList", [th, bx])
    gmsh.model.mesh.field.setAsBackgroundMesh(mn)
    gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 0)
    gmsh.model.addPhysicalGroup(1, [s1, s2], name="airfoil")
    gmsh.model.addPhysicalGroup(1, arcs, name="farfield")
    gmsh.model.addPhysicalGroup(2, [surf], name="fluid")
    gmsh.model.mesh.generate(2)
    n = len(gmsh.model.mesh.getElementsByType(2)[0]) + len(gmsh.model.mesh.getElementsByType(3)[0])
    gmsh.write(path); gmsh.finalize()
    return n


# ----------------------------------------------------------------- 3-D
def mesh3d(path, w=None, tw=None, h_wall=0.003):
    """w(y) [m] and tw(y) [deg] are callables giving the morphed shape."""
    w = w or (lambda y: 0.0); tw = tw or (lambda y: 0.0)
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 1); gmsh.option.setNumber("General.Verbosity", 3)
    gmsh.model.add("wing3d")
    occ = gmsh.model.occ
    x, h = section_pts(70)
    wires = []
    for y in np.linspace(0, B, 13):
        a = np.radians(tw(y))
        def T(xx, zz):
            dx, dz = xx - X_EA, zz
            return (X_EA + dx * np.cos(a) + dz * np.sin(a), y, -dx * np.sin(a) + dz * np.cos(a) + w(y))
        up = [occ.addPoint(*T(xi, hi)) for xi, hi in zip(x[::-1], h[::-1])]
        lo = [up[-1]] + [occ.addPoint(*T(xi, -hi)) for xi, hi in zip(x[1:-1], h[1:-1])] + [up[0]]
        c1 = occ.addSpline(up); c2 = occ.addSpline(lo)
        wires.append(occ.addWire([c1, c2]))
    wing = occ.addThruSections(wires, makeSolid=True, makeRuled=False)
    box = occ.addBox(-8 * C, 0, -8 * C, 20 * C, 8 * B, 16 * C)
    fluid, _ = occ.cut([(3, box)], wing)
    occ.synchronize()
    surfs = gmsh.model.getBoundary(fluid, oriented=False)
    wall, sym, far = [], [], []
    for d, s in surfs:
        com = occ.getCenterOfMass(d, s)
        bb = gmsh.model.getBoundingBox(d, s)
        if abs(bb[1]) < 1e-5 and abs(bb[4]) < 1e-5:
            sym.append(s)
        elif bb[0] > -C and bb[3] < 2 * C and bb[5] < 4 * C and bb[2] > -4 * C and bb[4] < B + 0.05:
            wall.append(s)
        else:
            far.append(s)
    d = gmsh.model.mesh.field.add("Distance"); gmsh.model.mesh.field.setNumbers(d, "SurfacesList", wall)
    gmsh.model.mesh.field.setNumber(d, "Sampling", 120)
    th = gmsh.model.mesh.field.add("Threshold")
    gmsh.model.mesh.field.setNumber(th, "InField", d)
    gmsh.model.mesh.field.setNumber(th, "SizeMin", h_wall); gmsh.model.mesh.field.setNumber(th, "SizeMax", 0.25)
    gmsh.model.mesh.field.setNumber(th, "DistMin", 0.004); gmsh.model.mesh.field.setNumber(th, "DistMax", 1.2)
    th.__class__  # noqa
    # tip-vortex / wake refinement
    bx = gmsh.model.mesh.field.add("Box")
    for k, v in dict(VIn=0.012, VOut=1, XMin=0.5 * C, XMax=4 * C, YMin=0.5 * B, YMax=1.2 * B,
                     ZMin=-0.5 * C, ZMax=0.5 * C, Thickness=0.5 * C).items():
        gmsh.model.mesh.field.setNumber(bx, k, v)
    # finer at leading and trailing edges
    le = gmsh.model.mesh.field.add("Box")
    for k, v in dict(VIn=0.0015, VOut=1, XMin=-0.01, XMax=0.012, YMin=0, YMax=B + 0.003,
                     ZMin=-0.05, ZMax=0.05, Thickness=0.01).items():
        gmsh.model.mesh.field.setNumber(le, k, v)
    # trailing edge: in inviscid flow the Kutta condition is set by the dissipation in these cells,
    # so the TE needs the same resolution as the LE or the circulation (lift) becomes mesh-dependent
    te = gmsh.model.mesh.field.add("Box")
    for k, v in dict(VIn=0.0012, VOut=1, XMin=C - 0.012, XMax=C + 0.006, YMin=0, YMax=B + 0.003,
                     ZMin=-0.05, ZMax=0.05, Thickness=0.01).items():
        gmsh.model.mesh.field.setNumber(te, k, v)
    mn = gmsh.model.mesh.field.add("Min"); gmsh.model.mesh.field.setNumbers(mn, "FieldsList", [th, bx, le, te])
    gmsh.model.mesh.field.setAsBackgroundMesh(mn)
    for k in ("Mesh.MeshSizeExtendFromBoundary", "Mesh.MeshSizeFromPoints", "Mesh.MeshSizeFromCurvature"):
        gmsh.option.setNumber(k, 0)
    gmsh.option.setNumber("Mesh.Algorithm", 6); gmsh.option.setNumber("Mesh.Algorithm3D", 10)
    gmsh.option.setNumber("General.NumThreads", NP)
    gmsh.model.addPhysicalGroup(2, wall, name="wing")
    gmsh.model.addPhysicalGroup(2, sym, name="symmetry")
    gmsh.model.addPhysicalGroup(2, far, name="farfield")
    gmsh.model.addPhysicalGroup(3, [t for _, t in fluid], name="fluid")
    gmsh.model.mesh.generate(3)
    n = len(gmsh.model.mesh.getElementsByType(4)[0])
    gmsh.write(path); gmsh.finalize()
    return n


# ----------------------------------------------------------------- SU2
def cfg(mesh, alpha, dim, solver, iters):
    V = P.V_TEST; a = np.radians(alpha)
    vel = (V * np.cos(a), V * np.sin(a), 0.0) if dim == 2 else (V * np.cos(a), 0.0, V * np.sin(a))
    s = f"""SOLVER= {solver}
MATH_PROBLEM= DIRECT
RESTART_SOL= NO
INC_DENSITY_MODEL= CONSTANT
INC_DENSITY_INIT= {P.RHO}
INC_VELOCITY_INIT= ( {vel[0]:.6f}, {vel[1]:.6f}, {vel[2]:.6f} )
AOA= {alpha}
VISCOSITY_MODEL= CONSTANT_VISCOSITY
MU_CONSTANT= {P.MU}
REF_ORIGIN_MOMENT_X= {0.25*C}
REF_ORIGIN_MOMENT_Y= 0.0
REF_ORIGIN_MOMENT_Z= 0.0
REF_LENGTH= {C}
REF_AREA= {C if dim == 2 else P.AREA}
MARKER_FAR= ( farfield )
MARKER_PLOTTING= ( {'airfoil' if dim == 2 else 'wing'} )
MARKER_MONITORING= ( {'airfoil' if dim == 2 else 'wing'} )
NUM_METHOD_GRAD= GREEN_GAUSS
INC_ENERGY_EQUATION= NO
CFL_NUMBER= {5 if dim == 2 else 10}
CFL_ADAPT= YES
CFL_ADAPT_PARAM= ( 0.5, 1.1, 1.0, {30 if dim == 2 else 100} )
LINEAR_SOLVER= FGMRES
LINEAR_SOLVER_PREC= ILU
LINEAR_SOLVER_ERROR= 1E-4
LINEAR_SOLVER_ITER= 20
CONV_NUM_METHOD_FLOW= FDS
MUSCL_FLOW= YES
SLOPE_LIMITER_FLOW= NONE
TIME_DISCRE_FLOW= EULER_IMPLICIT
ITER= {iters}
CONV_FIELD= ( LIFT, DRAG )
CONV_CAUCHY_ELEMS= 150
CONV_CAUCHY_EPS= 2E-6
CONV_STARTITER= 300
MESH_FILENAME= {mesh}
MESH_FORMAT= SU2
SCREEN_OUTPUT= ( INNER_ITER, RMS_PRESSURE, LIFT, DRAG, MOMENT_Y, MOMENT_Z )
HISTORY_OUTPUT= ( ITER, RMS_RES, AERO_COEFF )
OUTPUT_FILES= ( RESTART, SURFACE_CSV, PARAVIEW )
SCREEN_WRT_FREQ_INNER= 50
"""
    if dim == 2:
        s += """MARKER_HEATFLUX= ( airfoil, 0.0 )
KIND_TURB_MODEL= SST
KIND_TRANS_MODEL= LM
FREESTREAM_TURBULENCEINTENSITY= 0.001
FREESTREAM_TURB2LAMVISCRATIO= 1.0
CONV_NUM_METHOD_TURB= SCALAR_UPWIND
MUSCL_TURB= NO
TIME_DISCRE_TURB= EULER_IMPLICIT
"""
    else:
        s += "MARKER_EULER= ( wing )\nMARKER_SYM= ( symmetry )\n"
        # inviscid 3-D converges cleanly: stop on the pressure residual
        s = (s.replace("CONV_FIELD= ( LIFT, DRAG )", "CONV_FIELD= ( RMS_PRESSURE )\nCONV_RESIDUAL_MINVAL= -11")
              .replace("CONV_STARTITER= 300", "CONV_STARTITER= 10"))
    return s


def run_su2(wd, text, np_=4):
    os.makedirs(wd, exist_ok=True)
    open(os.path.join(wd, "run.cfg"), "w").write(text)
    env = {**os.environ, "OMPI_MCA_rmaps_base_oversubscribe": "1", "PATH": BIN + ":" + os.environ["PATH"]}
    with open(os.path.join(wd, "log.txt"), "w") as lg:
        subprocess.run([f"{BIN}/mpirun", "-np", str(np_), "--bind-to", "none", f"{BIN}/SU2_CFD", "run.cfg"], cwd=wd, stdout=lg,
                       stderr=subprocess.STDOUT, env=env)
    import csv
    rows = list(csv.DictReader(open(os.path.join(wd, "history.csv")), skipinitialspace=True))
    last = {k.strip().strip('"'): float(v) for k, v in rows[-1].items()}
    return {"CL": last["CL"], "CD": last["CD"], "CMy": last.get("CMy", np.nan), "CMz": last.get("CMz", np.nan),
            "CMx": last.get("CMx", np.nan), "iters": len(rows)}


def sweep2d():
    os.makedirs(OUT, exist_ok=True)
    m = os.path.join(OUT, "af2d.su2")
    print("2-D mesh cells:", mesh2d(m))
    res = {}
    for a in [0, 2, 4, 6, 8, 10]:
        wd = os.path.join(OUT, f"2d_a{a}")
        os.makedirs(wd, exist_ok=True); shutil.copy(m, os.path.join(wd, "af2d.su2"))
        r = run_su2(wd, cfg("af2d.su2", a, 2, "INC_RANS", 4000))
        res[a] = r
        print(f"2D a={a:2d}  CL {r['CL']:.4f}  CD {r['CD']:.5f}  CM {r['CMz']:.4f}  ({r['iters']} it)", flush=True)
    json.dump(res, open(os.path.join(OUT, "cfd2d.json"), "w"), indent=1)


def shape(case):
    """Morphed shape callables from FEA spanwise output (w in mm -> m)."""
    if case == "rigid":
        return None, None
    fr = json.load(open(os.path.join(HERE, "..", "fea", "fea_results.json")))[case]
    y = np.array(fr["span_y"]) / 1e3
    wv = np.array(fr["span_w"]) / 1e3; tv = np.array(fr["span_twist"])
    return (lambda yy: float(np.interp(yy, y, wv))), (lambda yy: float(np.interp(yy, y, tv)))


def run3d(case, alpha, h_wall=0.003):
    tag = "" if abs(h_wall - 0.003) < 1e-9 else f"_h{h_wall*1e3:g}"
    wd = os.path.join(OUT, f"3d_{case}_a{alpha:g}{tag}")
    os.makedirs(wd, exist_ok=True)
    w, tw = shape(case)
    n = mesh3d(os.path.join(wd, "wing3d.su2"), w, tw, h_wall)
    print(f"3D {case} a={alpha}: {n:,} tets", flush=True)
    r = run_su2(wd, cfg("wing3d.su2", alpha, 3, "INC_EULER", 1000))
    r["tets"] = n
    jp = os.path.join(OUT, "cfd3d.json")
    allr = json.load(open(jp)) if os.path.exists(jp) else {}
    allr[f"{case}_a{alpha:g}{tag}"] = r
    json.dump(allr, open(jp, "w"), indent=1)
    print(f"3D {case} a={alpha}: CL {r['CL']:.4f}  CDi {r['CD']:.5f}  CMy {r['CMy']:.4f}  CMx {r['CMx']:.4f}", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "2d":
        sweep2d()
    elif sys.argv[1] == "3d":
        run3d(sys.argv[2], float(sys.argv[3]), float(sys.argv[4]) if len(sys.argv) > 4 else 0.003)
    elif sys.argv[1] == "meshtest":
        print(mesh3d(os.path.join(OUT, "test.su2")))
