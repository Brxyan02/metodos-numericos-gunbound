"""Modelo físico del proyectil: EDO con gravedad, arrastre y viento.

Estado u = [x, y, vx, vy]. Con v_rel = v - viento:
  arrastre cuadrático: a = -(k/m) |v_rel| v_rel
  arrastre lineal    : a = -(k/m) v_rel      (tiene solución analítica; sirve para validar)
"""
from dataclasses import dataclass
import math


@dataclass
class PhysicsParams:
    g: float = 9.81
    mass: float = 1.0
    k: float = 0.002          # coeficiente de arrastre
    wind_x: float = 0.0       # viento horizontal (m/s)
    restitution: float = 0.5  # coeficiente de restitución e
    drag_model: str = "quadratic"  # "quadratic" | "linear"

    def validate(self):
        if self.mass <= 0:
            raise ValueError("La masa debe ser > 0.")
        if self.g <= 0:
            raise ValueError("La gravedad debe ser > 0.")
        if self.k < 0:
            raise ValueError("El coeficiente de arrastre no puede ser negativo.")
        if not (0.0 <= self.restitution <= 1.0):
            raise ValueError("La restitución debe estar en [0, 1].")


def make_deriv(p: PhysicsParams):
    """Devuelve f(t, u) para los integradores."""
    c = p.k / p.mass
    quad = p.drag_model == "quadratic"

    def f(t, u):
        vrx = u[2] - p.wind_x
        vry = u[3]
        s = math.hypot(vrx, vry) if quad else 1.0
        return [u[2], u[3], -c * s * vrx, -p.g - c * s * vry]

    return f


def linear_drag_exact(p: PhysicsParams, u0, t):
    """Solución analítica con arrastre lineal (drag_model='linear', c = k/m > 0)."""
    c = p.k / p.mass
    x0, y0, vx0, vy0 = u0
    w = p.wind_x
    e = math.exp(-c * t)
    x = x0 + w * t + (vx0 - w) * (1 - e) / c
    y = y0 - p.g * t / c + (vy0 + p.g / c) * (1 - e) / c
    vx = w + (vx0 - w) * e
    vy = -p.g / c + (vy0 + p.g / c) * e
    return [x, y, vx, vy]


def mechanical_energy(p: PhysicsParams, u):
    """E = 1/2 m v^2 + m g y (se conserva solo sin arrastre)."""
    return 0.5 * p.mass * (u[2] ** 2 + u[3] ** 2) + p.mass * p.g * u[1]
