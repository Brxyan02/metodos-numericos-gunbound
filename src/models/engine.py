"""Motor físico: integra el vuelo, detecta impactos con el terreno (raíces) y rebota.

Pipeline:  Spline (terreno)  ->  Integrador (RK4)  ->  Raíz (instante exacto)  ->  Rebote
"""
from dataclasses import dataclass, field
import math

from src.numerics.integrators import INTEGRATORS
from src.numerics import roots
from src.models.model import PhysicsParams, make_deriv


@dataclass
class Impact:
    t: float
    x: float
    y: float
    speed: float
    iterations: int
    method: str


@dataclass
class SimResult:
    points: list = field(default_factory=list)   # (t, x, y, vx, vy)
    impacts: list = field(default_factory=list)
    hit: bool = False
    reason: str = ""
    integrator: str = "rk4"

    @property
    def flight_time(self):
        return self.impacts[0].t if self.impacts else (self.points[-1][0] if self.points else 0.0)

    @property
    def range_x(self):
        return self.impacts[0].x if self.impacts else (self.points[-1][1] if self.points else 0.0)

    @property
    def max_height(self):
        return max(p[2] for p in self.points) if self.points else 0.0


def _seg_dist(px, py, ax, ay, bx, by):
    """Distancia del punto P al segmento AB."""
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    s = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - (ax + s * dx), py - (ay + s * dy))


def find_impact_time(step, f, terrain, t, u, h, method="bisection", tol=1e-10):
    """Instante exacto tau en (0, h] donde g(tau) = y(tau) - S(x(tau)) = 0.

    El estado en tau se obtiene re-integrando un paso de tamaño tau desde u.
    Devuelve (tau, iteraciones).
    """
    def state(tau):
        return step(f, t, u, tau)

    def g(tau):
        s = state(tau)
        return s[1] - terrain(s[0])

    def dg(tau):  # g'(tau) = vy - S'(x) vx
        s = state(tau)
        return s[3] - terrain.derivative(s[0]) * s[2]

    g0, g1 = g(0.0), g(h)
    if method == "newton":
        x0 = h * g0 / (g0 - g1)  # estimación inicial por interpolación lineal
        r = roots.newton(g, dg, x0, tol=tol, bracket=(0.0, h))
    elif method == "secant":
        r = roots.secant(g, 0.0, h, tol=tol)
        if not (0.0 <= r.root <= h):  # respaldo robusto
            r = roots.bisection(g, 0.0, h, tol=tol)
    else:
        r = roots.bisection(g, 0.0, h, tol=tol)
    return min(max(r.root, 0.0), h), r.iterations


def simulate(params: PhysicsParams, terrain, u0, h=0.01, integrator="rk4",
             root_method="bisection", t_max=60.0, max_bounces=8, target=None,
             x_bounds=None, rest_speed=0.8, tol=1e-10):
    """Simula el vuelo con rebotes.

    u0: [x, y, vx, vy]. target: (xc, yc, radio) o None.
    Lanza ValueError ante parámetros inválidos (h <= 0, masa <= 0, ...).
    """
    if h <= 0:
        raise ValueError("El paso h debe ser > 0.")
    if integrator not in INTEGRATORS:
        raise ValueError(f"Integrador desconocido: {integrator}")
    params.validate()
    step = INTEGRATORS[integrator]
    f = make_deriv(params)
    xmin, xmax = x_bounds if x_bounds else (terrain.x[0], terrain.x[-1])

    res = SimResult(integrator=integrator)
    t, u = 0.0, list(u0)
    if u[1] <= terrain(u[0]):
        raise ValueError("El proyectil debe iniciar por encima del terreno.")
    res.points.append((t, *u))
    bounces = 0

    def check_target(a, b):
        if target and _seg_dist(target[0], target[1], a[0], a[1], b[0], b[1]) <= target[2]:
            res.hit = True

    while t < t_max:
        un = step(f, t, u, h)
        g0 = u[1] - terrain(u[0])
        g1 = un[1] - terrain(un[0])
        if g0 > 0 and g1 <= 0 and xmin <= un[0] <= xmax:
            tau, it = find_impact_time(step, f, terrain, t, u, h, root_method, tol)
            uc = step(f, t, u, tau)
            uc[1] = terrain(uc[0])
            tc = t + tau
            res.points.append((tc, *uc))
            check_target(u, uc)
            res.impacts.append(Impact(tc, uc[0], uc[1], math.hypot(uc[2], uc[3]), it, root_method))
            bounces += 1
            # Rebote: v' = v - (1+e)(v.n)n,   n = (-S', 1)/sqrt(1+S'^2)
            sl = terrain.derivative(uc[0])
            nrm = math.sqrt(1 + sl * sl)
            nx, ny = -sl / nrm, 1.0 / nrm
            vn = uc[2] * nx + uc[3] * ny
            if vn < 0:
                uc[2] -= (1 + params.restitution) * vn * nx
                uc[3] -= (1 + params.restitution) * vn * ny
            vn_after = uc[2] * nx + uc[3] * ny
            uc[0] += 1e-9 * nx  # separar mínimamente de la superficie
            uc[1] += 1e-9 * ny
            t, u = tc, uc
            if bounces >= max_bounces:
                res.reason = "máximo de rebotes"
                break
            if vn_after < rest_speed:
                res.reason = "en reposo"
                break
            res.points.append((t, *u))
            continue
        check_target(u, un)
        t += h
        u = un
        res.points.append((t, *u))
        if not (xmin <= u[0] <= xmax):
            res.reason = "fuera del mundo"
            break
    else:
        res.reason = "tiempo máximo"
    return res
