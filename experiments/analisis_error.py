"""Análisis de error numérico (30% de la nota). Genera gráficas y tablas en results/.

Ejecutar desde la raíz del proyecto:  python experiments/analisis_error.py
"""
import csv
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.numerics.splines import CubicSpline
from src.numerics import roots
from src.numerics.integrators import INTEGRATORS
from src.models.model import PhysicsParams, make_deriv, linear_drag_exact
from src.models.terrain import default_terrain

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results")
os.makedirs(OUT, exist_ok=True)


def slope(hs, es):
    """Pendiente de log(error) vs log(h) por mínimos cuadrados (orden observado)."""
    lx, ly = [math.log(v) for v in hs], [math.log(v) for v in es]
    n = len(lx)
    mx, my = sum(lx) / n, sum(ly) / n
    return sum((a - mx) * (b - my) for a, b in zip(lx, ly)) / sum((a - mx) ** 2 for a in lx)


# ---------------- Exp 1: convergencia de integradores ----------------
def exp_integradores():
    p = PhysicsParams(k=0.3, mass=1.0, drag_model="linear", wind_x=1.0)
    u0, T = [0, 0, 20, 20], 3.0
    f = make_deriv(p)
    ex = linear_drag_exact(p, u0, T)
    hs = [0.2, 0.1, 0.05, 0.025, 0.0125, 0.00625]
    rows, data = [], {}
    for name, step in INTEGRATORS.items():
        errs = []
        for h in hs:
            u, t = list(u0), 0.0
            for _ in range(int(round(T / h))):
                u = step(f, t, u, h)
                t += h
            errs.append(math.hypot(u[0] - ex[0], u[1] - ex[1]))
        data[name] = errs
        for h, e in zip(hs, errs):
            rows.append([name, h, e])
        print(f"[Integración] {name:7s} orden observado = {slope(hs, errs):.2f}")
    with open(os.path.join(OUT, "convergencia_integradores.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["metodo", "h", "error"]); w.writerows(rows)
    plt.figure(figsize=(6, 4.5))
    for name, errs in data.items():
        plt.loglog(hs, errs, "o-", label=f"{name} (orden {slope(hs, errs):.2f})")
    plt.xlabel("paso h (s)"); plt.ylabel("error de posición en T=3 s (m)")
    plt.title("Convergencia: Euler vs Verlet vs RK4"); plt.grid(True, which="both", alpha=.3)
    plt.legend(); plt.tight_layout(); plt.savefig(os.path.join(OUT, "convergencia_integradores.png"), dpi=150)
    plt.close()


# ---------------- Exp 2: métodos de raíces ----------------
def exp_raices():
    ter = default_terrain()
    p = PhysicsParams(k=0.3, mass=1.0, drag_model="linear")
    u0 = [6.0, ter(6.0) + 1, 14.0, 18.0]
    g = lambda t: (lambda s: s[1] - ter(s[0]))(linear_drag_exact(p, u0, t))
    dg = lambda t: (lambda s: s[3] - ter.derivative(s[0]) * s[2])(linear_drag_exact(p, u0, t))
    t = 0.01
    while g(t) > 0:
        t += 0.01
    a, b = t - 0.01, t
    ref = roots.bisection(g, a, b, tol=1e-15).root
    tols = [10.0 ** -k for k in range(2, 13)]
    res = {"bisección": [], "newton": [], "secante": []}
    print(f"[Raíces] impacto de referencia t* = {ref:.12f} s")
    for tol in tols:
        res["bisección"].append(roots.bisection(g, a, b, tol=tol).iterations)
        res["newton"].append(roots.newton(g, dg, b, tol=tol, bracket=(a, b)).iterations)
        res["secante"].append(roots.secant(g, a, b, tol=tol).iterations)
    for k, v in res.items():
        print(f"  {k:10s} iteraciones (tol 1e-2 .. 1e-12): {v}")
    with open(os.path.join(OUT, "raices_iteraciones.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["tol"] + list(res))
        for i, tol in enumerate(tols):
            w.writerow([tol] + [res[k][i] for k in res])
    plt.figure(figsize=(6, 4.5))
    for k, v in res.items():
        plt.semilogx(tols, v, "o-", label=k)
    plt.gca().invert_xaxis()
    plt.xlabel("tolerancia"); plt.ylabel("iteraciones")
    plt.title("Búsqueda del instante de impacto"); plt.grid(True, alpha=.3)
    plt.legend(); plt.tight_layout(); plt.savefig(os.path.join(OUT, "raices_iteraciones.png"), dpi=150)
    plt.close()


# ---------------- Exp 3: error del spline ----------------
def exp_spline():
    ns = [4, 8, 16, 32, 64]
    errs, hs = [], []
    fine = [0.3 + (2 * math.pi - 0.6) * i / 2000 for i in range(2001)]  # zona interior
    for n in ns:
        xs = [2 * math.pi * i / n for i in range(n + 1)]
        s = CubicSpline(xs, [math.sin(x) for x in xs])
        errs.append(max(abs(s(x) - math.sin(x)) for x in fine))
        hs.append(2 * math.pi / n)
    print(f"[Spline] orden observado (zona interior) = {slope(hs, errs):.2f}")
    for n, e in zip(ns, errs):
        print(f"  n={n:3d}  error máx = {e:.3e}")
    plt.figure(figsize=(6, 4.5))
    plt.loglog(hs, errs, "o-", label=f"error máx (orden {slope(hs, errs):.2f})")
    plt.xlabel("espaciado h"); plt.ylabel("error máximo |S(x) - sin(x)|")
    plt.title("Spline cúbico natural interpolando sin(x)"); plt.grid(True, which="both", alpha=.3)
    plt.legend(); plt.tight_layout(); plt.savefig(os.path.join(OUT, "error_spline.png"), dpi=150)
    plt.close()


if __name__ == "__main__":
    exp_integradores()
    exp_raices()
    exp_spline()
    print(f"\nGráficas y CSV guardados en: {OUT}")
