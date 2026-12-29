"""
Parametric CAD of the ribless morphing wing, built on the OpenCascade kernel (OCP).

Axes: x chordwise (LE = 0, aft +), y spanwise (root = 0), z up.
Parts: foam core (with skin), CFRP mid-plane stiffener, 6 actuator strips, root clamp.
Outputs: cad/ribless_wing.step (all solids), cad/<part>.stl, figures/02_cad_*.png
"""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

from OCP.gp import gp_Pnt, gp_Vec
from OCP.collections import Array1_gp_Pnt
from OCP.Approx import Approx_ParametrizationType
from OCP.GeomAbs import GeomAbs_Shape
from OCP.GeomAPI import GeomAPI_PointsToBSpline
from OCP.BRepBuilderAPI import (BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeWire,
                                BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakePolygon)
from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism, BRepPrimAPI_MakeBox
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCP.BRep import BRep_Builder, BRep_Tool
from OCP.TopoDS import TopoDS_Compound, TopoDS
from OCP.STEPControl import STEPControl_Writer, STEPControl_AsIs
from OCP.StlAPI import StlAPI_Writer
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
from OCP.TopLoc import TopLoc_Location
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp

import wing_params as P

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "cad")
FIG = os.path.join(HERE, "..", "figures")
C = P.CHORD


def bspline(pts):
    arr = Array1_gp_Pnt(1, len(pts))
    for i, (x, z) in enumerate(pts, 1):
        arr.SetValue(i, gp_Pnt(x, 0.0, z))
    return BRepBuilderAPI_MakeEdge(GeomAPI_PointsToBSpline(arr, Approx_ParametrizationType.Approx_ChordLength, 3, 8, GeomAbs_Shape.GeomAbs_C2, 1e-7).Curve()).Edge()


def prism(face, length):
    return BRepPrimAPI_MakePrism(face, gp_Vec(0, length, 0)).Shape()


def airfoil_solid(span):
    b = np.linspace(0, np.pi, 121)
    xc = 0.5 * (1 - np.cos(b))
    h = P.naca4_sym(xc)
    up = [(C * x, C * z) for x, z in zip(xc[::-1], h[::-1])]   # TE -> LE
    lo = [(C * x, -C * z) for x, z in zip(xc, h)]               # LE -> TE
    w = BRepBuilderAPI_MakeWire(bspline(up), bspline(lo)).Wire()
    return prism(BRepBuilderAPI_MakeFace(w).Face(), P.SPAN)


def strip_solid(xc_mid, side):
    """actuator strip that follows the inner skin surface (offset by the gap)."""
    x = np.linspace(xc_mid * C - P.ACTR_WIDTH / 2, xc_mid * C + P.ACTR_WIDTH / 2, 25)
    hs = P.naca4_sym(x / C) * C
    outer = hs - P.ACTR_GAP
    inner = outer - P.ACTR_THK
    pts = list(zip(x, side * outer)) + list(zip(x[::-1], side * inner[::-1]))
    poly = BRepBuilderAPI_MakePolygon()
    for px, pz in pts:
        poly.Add(gp_Pnt(px, P.ACTR_Y0, pz))
    poly.Close()
    return prism(BRepBuilderAPI_MakeFace(poly.Wire()).Face(), P.ACTR_Y1 - P.ACTR_Y0)


def box(x0, y0, z0, x1, y1, z1):
    return BRepPrimAPI_MakeBox(gp_Pnt(x0, y0, z0), gp_Pnt(x1, y1, z1)).Shape()


def volume(shape):
    g = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, g)
    return g.Mass()


def triangles(shape, tol=2e-4):
    BRepMesh_IncrementalMesh(shape, tol, False, 0.3, True)
    tris = []
    exp = TopExp_Explorer(shape, TopAbs_FACE)
    while exp.More():
        f = TopoDS.Face(exp.Current())
        loc = TopLoc_Location()
        t = BRep_Tool.Triangulation_s(f, loc)
        if t is not None:
            tr = loc.Transformation()
            nodes = [t.Node(i).Transformed(tr) for i in range(1, t.NbNodes() + 1)]
            rev = f.Orientation() == TopAbs_REVERSED
            for i in range(1, t.NbTriangles() + 1):
                a, b_, c = t.Triangle(i).Get()
                if rev:
                    b_, c = c, b_
                tris.append([[nodes[k - 1].X(), nodes[k - 1].Y(), nodes[k - 1].Z()] for k in (a, b_, c)])
        exp.Next()
    return np.array(tris)


def build():
    oml = airfoil_solid(P.SPAN)
    stiff = box(P.STIFF_X0, 0.0, -P.STIFF_T / 2, P.STIFF_X1, P.SPAN - 0.005, P.STIFF_T / 2)
    strips = {}
    for i, xc in enumerate(P.ACTR_PAIRS_XC, 1):
        strips[f"actuator_{i}_upper"] = strip_solid(xc, +1)
        strips[f"actuator_{i}_lower"] = strip_solid(xc, -1)
    core = BRepAlgoAPI_Cut(oml, stiff).Shape()
    for s in strips.values():
        core = BRepAlgoAPI_Cut(core, s).Shape()
    # root clamp: two aluminium jaws gripping the stiffener tab (fixture, not flown)
    clamp = box(-0.01, -0.030, -0.012, C + 0.01, 0.0, 0.012)
    return {"foam_core": core, "stiffener": stiff, **strips, "root_clamp": clamp}


def main():
    os.makedirs(OUT, exist_ok=True)
    parts = build()
    comp = TopoDS_Compound()
    bld = BRep_Builder(); bld.MakeCompound(comp)
    for s in parts.values():
        bld.Add(comp, s)
    w = STEPControl_Writer(); w.Transfer(comp, STEPControl_AsIs); w.Write(os.path.join(OUT, "ribless_wing.step"))

    dens = {"foam_core": P.MAT["foam"][2], "stiffener": P.MAT["cfrp"][2]}
    total = 0.0
    print(f"{'part':18s} {'volume cm3':>10s} {'mass g':>8s}")
    for n, s in parts.items():
        BRepMesh_IncrementalMesh(s, 2e-4, False, 0.3, True)
        StlAPI_Writer().Write(s, os.path.join(OUT, n + ".stl"))
        if n == "root_clamp":
            continue
        rho = dens.get(n, P.MAT["actuator"][2])
        m = volume(s) * rho
        total += m
        print(f"{n:18s} {volume(s)*1e6:10.2f} {m*1e3:8.2f}")
    print(f"{'wing total':18s} {'':10s} {total*1e3:8.2f}   (+ ~4 g elastomer skin, electrodes, wiring)")
    import json
    x = np.linspace(0, 1, 200001)
    oml = np.trapezoid(2 * P.naca4_sym(x), x) * C**2 * P.SPAN
    summ = {n: dict(volume_m3=volume(s), mass_kg=volume(s) * dens.get(n, P.MAT["actuator"][2]))
            for n, s in parts.items() if n != "root_clamp"}
    json.dump(dict(parts=summ, oml_analytic_m3=oml,
                   parts_sum_m3=sum(v["volume_m3"] for v in summ.values())),
              open(os.path.join(OUT, "cad_summary.json"), "w"), indent=1)

    # ---- renders
    colours = {"foam_core": (0.80, 0.80, 0.72, 0.18), "stiffener": (0.25, 0.25, 0.28, 1.0),
               "root_clamp": (0.6, 0.6, 0.65, 1.0)}
    hc = [(0.90, 0.30, 0.20, 1), (0.95, 0.65, 0.10, 1), (0.20, 0.55, 0.85, 1)]
    light = np.array([0.3, -0.5, 0.8]); light /= np.linalg.norm(light)

    def draw(ax, names, elev, azim, title, explode=0.0):
        allT, allC = [], []
        for n in names:
            T = triangles(parts[n]) * 1e3
            if n.startswith("actuator"):
                base = np.array(hc[int(n.split("_")[1]) - 1])
                T = T + np.array([0, 0, explode if "upper" in n else -explode])
            else:
                base = np.array(colours[n])
            nrm = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
            nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
            shade = 0.45 + 0.55 * np.abs(nrm @ light)
            fc = np.clip(base[None, :3] * shade[:, None], 0, 1)
            allT.append(T); allC.append(np.hstack([fc, np.full((len(T), 1), base[3])]))
        ax.add_collection3d(Poly3DCollection(np.vstack(allT), facecolors=np.vstack(allC), edgecolors="none"))
        ax.set_xlim(-15, 135); ax.set_ylim(-30, 300); ax.set_zlim(-60, 60)
        ax.set_box_aspect((150, 330, 120))
        ax.view_init(elev, azim); ax.set_axis_off(); ax.set_title(title, fontsize=10)

    fig = plt.figure(figsize=(12, 5.5))
    ax = fig.add_subplot(1, 2, 1, projection="3d")
    draw(ax, list(parts), 22, -50, "Assembly (foam core + skin transparent)")
    ax = fig.add_subplot(1, 2, 2, projection="3d")
    draw(ax, [n for n in parts if n not in ("foam_core", "root_clamp")], 28, -50,
         "Exploded: CFRP stiffener + 3 actuator pairs (no ribs)", explode=25)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "02_cad_isometric.png"), dpi=170)

    # section drawing
    fig, ax = plt.subplots(figsize=(10, 2.6))
    x = np.linspace(0, C, 400); h = P.naca4_sym(x / C) * C
    ax.fill_between(x * 1e3, -h * 1e3, h * 1e3, color="#e6e2cf", label="foam core + elastomer skin")
    ax.plot(x * 1e3, h * 1e3, "k", lw=1); ax.plot(x * 1e3, -h * 1e3, "k", lw=1)
    ax.fill_between([P.STIFF_X0 * 1e3, P.STIFF_X1 * 1e3], -P.STIFF_T / 2 * 1e3, P.STIFF_T / 2 * 1e3,
                    color="k", label=f"CFRP stiffener {P.STIFF_T*1e3:.1f} mm")
    for i, xc in enumerate(P.ACTR_PAIRS_XC):
        xs = np.linspace(xc * C - P.ACTR_WIDTH / 2, xc * C + P.ACTR_WIDTH / 2, 30)
        hs = P.naca4_sym(xs / C) * C
        for sgn in (1, -1):
            ax.fill_between(xs * 1e3, sgn * (hs - P.ACTR_GAP) * 1e3, sgn * (hs - P.ACTR_GAP - P.ACTR_THK) * 1e3,
                            color=hc[i][:3], label=f"Actuator pair {i+1} (x/c={xc})" if sgn > 0 else None)
    ax.set_aspect("equal"); ax.set_xlabel("x [mm]"); ax.set_ylabel("z [mm]")
    ax.legend(fontsize=7, ncol=3, loc="lower center", bbox_to_anchor=(0.5, 1.0))
    ax.set_title("Ribless section, NACA 0012, c = 120 mm", fontsize=10, pad=40)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "02_cad_section.png"), dpi=170)


if __name__ == "__main__":
    main()
