"""Pruebas unitarias de verificación matemática. Ejecutar: python -m pytest -q"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from src.numerics.splines import CubicSpline
from src.numerics import roots
from src.numerics.integrators import INTEGRATORS
from src.models.model import PhysicsParams, make_deriv, linear_drag_exact, mechanical_energy
from src.models.engine import simulate
from src.models.terrain import default_terrain


# ---------- Splines ----------
def test_spline_pasa_por_los_nodos():
    xs = [0, 1, 2.5, 4, 6]
    ys = [1, 3, 2, 5, 4]
    s = CubicSpline(xs, ys)
    for x, y in zip(xs, ys):
        assert s(x) == pytest.approx(y, abs=1e-12)


def test_spline_continuidad_C2():
    s = CubicSpline([0, 1, 2, 3, 4], [0, 2, 1, 3, 0])
    for xk in (1, 2, 3):
        e = 1e-9
        assert s(xk - e) == pytest.approx(s(xk + e), abs=1e-6)
        assert s.derivative(xk - e) == pytest.approx(s.derivative(xk + e), abs=1e-6)
        assert s.second_derivative(xk - e) == pytest.approx(s.second_derivative(xk + e), abs=1e-6)


def test_spline_segunda_derivada_natural():
    s = CubicSpline([0, 1, 2, 3], [0, 1, 0, 1])
    assert s.second_derivative(0) == pytest.approx(0, abs=1e-12)
    assert s.second_derivative(3) == pytest.approx(0, abs=1e-12)


def test_spline_error_sin():
    n = 20
    xs = [2 * math.pi * i / n for i in range(n + 1)]
    s = CubicSpline(xs, [math.sin(x) for x in xs])
    err = max(abs(s(x) - math.sin(x)) for x in [0.5 + 0.1 * i for i in range(55)])
    assert err < 5e-3


def test_spline_entradas_invalidas():
    with pytest.raises(ValueError):
        CubicSpline([0, 1], [0, 1])
    with pytest.raises(ValueError):
        CubicSpline([0, 1, 1, 2], [0, 1, 2, 3])
    with pytest.raises(ValueError):
        CubicSpline([0, 2, 1, 3], [0, 1, 2, 3])


# ---------- Raíces ----------
def test_raices_sqrt2():
    f = lambda x: x * x - 2
    df = lambda x: 2 * x
    r1 = roots.bisection(f, 0, 2, tol=1e-12)
    r2 = roots.newton(f, df, 1.0, tol=1e-12)
    r3 = roots.secant(f, 0, 2, tol=1e-12)
    for r in (r1, r2, r3):
        assert r.root == pytest.approx(math.sqrt(2), abs=1e-10)
    assert r2.iterations < r3.iterations < r1.iterations


def test_biseccion_sin_cambio_de_signo():
    with pytest.raises(ValueError):
        roots.bisection(lambda x: x * x + 1, -1, 1)


def test_newton_derivada_nula():
    with pytest.raises(ZeroDivisionError):
        roots.newton(lambda x: x * x - 1, lambda x: 0.0, 0.0)


def test_newton_seguro_con_derivada_nula():
    r = roots.newton(lambda x: x ** 3 - 1, lambda x: 3 * x * x, 0.0, bracket=(0.0, 3.0))
    assert r.root == pytest.approx(1.0, abs=1e-8)


# ---------- Integradores ----------
def _err(integ, h, T=2.0):
    p = PhysicsParams(k=0.3, mass=1.0, drag_model="linear", wind_x=1.0)
    u0 = [0, 0, 20, 20]
    f, step = make_deriv(p), INTEGRATORS[integ]
    n = int(round(T / h))
    u, t = list(u0), 0.0
    for _ in range(n):
        u = step(f, t, u, h)
        t += h
    ex = linear_drag_exact(p, u0, T)
    return math.hypot(u[0] - ex[0], u[1] - ex[1])


@pytest.mark.parametrize("name,order", [("euler", 1), ("verlet", 2), ("rk4", 4)])
def test_orden_de_convergencia(name, order):
    e1, e2 = _err(name, 0.05), _err(name, 0.025)
    assert math.log2(e1 / e2) == pytest.approx(order, abs=0.35)


def test_rk4_mejor_que_euler():
    assert _err("rk4", 0.05) < 1e-4 * _err("euler", 0.05)


def test_energia_sin_arrastre_rk4():
    p = PhysicsParams(k=0.0)
    f, u, t = make_deriv(p), [0, 0, 15, 20], 0.0
    E0 = mechanical_energy(p, u)
    for _ in range(300):
        u = INTEGRATORS["rk4"](f, t, u, 0.01)
        t += 0.01
    assert mechanical_energy(p, u) == pytest.approx(E0, rel=1e-10)


# ---------- Motor completo ----------
def test_impacto_exacto_sobre_el_terreno():
    ter = default_terrain()
    for method in ("bisection", "newton", "secant"):
        r = simulate(PhysicsParams(), ter, [6, ter(6) + 1, 15, 15], h=0.05, root_method=method)
        assert r.impacts, "debe haber impacto"
        for im in r.impacts:
            assert im.y == pytest.approx(ter(im.x), abs=1e-9)


def test_sin_atravesar_el_terreno():
    ter = default_terrain()
    r = simulate(PhysicsParams(restitution=0.7), ter, [6, ter(6) + 1, 12, 20], h=0.05)
    for (_, x, y, _, _) in r.points:
        assert y >= ter(x) - 1e-6


def test_metodos_de_raiz_coinciden():
    ter = default_terrain()
    ts = []
    for m in ("bisection", "newton", "secant"):
        r = simulate(PhysicsParams(), ter, [6, ter(6) + 1, 15, 15], h=0.05, root_method=m)
        ts.append(r.impacts[0].t)
    assert max(ts) - min(ts) < 1e-8


def test_parametros_invalidos():
    ter = default_terrain()
    u0 = [6, ter(6) + 1, 10, 10]
    with pytest.raises(ValueError):
        simulate(PhysicsParams(), ter, u0, h=0)
    with pytest.raises(ValueError):
        simulate(PhysicsParams(), ter, u0, h=-0.1)
    with pytest.raises(ValueError):
        simulate(PhysicsParams(mass=-1), ter, u0)
    with pytest.raises(ValueError):
        simulate(PhysicsParams(), ter, [6, -50, 1, 1])
