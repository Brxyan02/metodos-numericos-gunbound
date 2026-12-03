"""Lógica de batalla estilo Gunbound sobre el motor numérico.

- Terrain: terreno DESTRUIBLE. Los nodos del spline cúbico se bajan con cada
  explosión y el spline se recalcula (sistema tridiagonal) -> el cráter es suave.
- shoot(): RK4 + raíz (impacto exacto) + corte por impacto directo en un tanque.
- ai_solve(): la CPU busca la potencia que hace caer el proyectil en el rival
  resolviendo  E(p) = x_impacto(p) - x_objetivo = 0  con BISECCIÓN.
"""
import math
import random
from dataclasses import dataclass

from src.numerics.splines import CubicSpline
from src.numerics import roots
from src.models.engine import simulate
from src.models.model import PhysicsParams

WORLD_W = 120.0
NODE_DX = 4.0
MIN_H = 1.5
BLAST_R = 7.0
CRATER_R = 5.0
CRATER_DEPTH = 3.4
TANK_HIT_R = 2.8
PIVOT_H = 2.9
BARREL_L = 3.3
SPAWN_X = (14.0, 106.0)


def power_to_speed(p):
    """Potencia 0..100 -> velocidad inicial (m/s)."""
    return 6.0 + 0.34 * p


def battle_params(wind):
    return PhysicsParams(g=9.81, mass=1.0, k=0.003, wind_x=wind, restitution=0.0)


class Terrain:
    """Terreno destruible basado en un spline cúbico natural."""

    def __init__(self, seed=0):
        rng = random.Random(seed)
        n = int(WORLD_W / NODE_DX) + 1
        self.xs = [i * NODE_DX for i in range(n)]
        p1, p2, p3 = (rng.uniform(0, 6.28) for _ in range(3))
        base = rng.uniform(12, 17)
        ys = []
        for x in self.xs:
            y = (base + 6 * math.sin(0.055 * x + p1) + 3.5 * math.sin(0.14 * x + p2)
                 + 1.4 * math.sin(0.31 * x + p3))
            ys.append(min(30.0, max(4.0, y)))
        for sx in SPAWN_X:  # plataformas de aparición casi planas
            near = [ys[i] for i, x in enumerate(self.xs) if abs(x - sx) <= 6]
            h = sum(near) / len(near)
            for i, x in enumerate(self.xs):
                d = abs(x - sx)
                if d < 12:
                    w = 1.0 if d < 6 else (12 - d) / 6
                    ys[i] = ys[i] * (1 - w) + h * w
        self.ys = ys
        self.version = 0
        self.spline = CubicSpline(self.xs, self.ys)

    # interfaz compatible con el motor (engine.simulate)
    @property
    def x(self):
        return self.xs

    def __call__(self, x):
        return self.spline(x)

    def derivative(self, x):
        return self.spline.derivative(x)

    def crater(self, cx, radius=CRATER_R, depth=CRATER_DEPTH):
        """Baja los nodos cercanos (perfil de cuenco) y recalcula el spline."""
        for i, x in enumerate(self.xs):
            d = abs(x - cx)
            if d < radius:
                self.ys[i] = max(MIN_H, self.ys[i] - depth * math.sqrt(1 - (d / radius) ** 2))
        self.spline = CubicSpline(self.xs, self.ys)
        self.version += 1


@dataclass
class Tank:
    name: str
    x: float
    facing: int
    color: tuple
    hp: int = 100
    angle: float = 45.0
    move_left: float = 12.0
    dy: float = 0.0


def barrel_pivot(terrain, tank):
    """Punto del cañón (mundo): PIVOT_H sobre el suelo, siguiendo la normal."""
    sl = terrain.derivative(tank.x)
    nrm = math.sqrt(1 + sl * sl)
    return tank.x - sl / nrm * PIVOT_H, terrain(tank.x) + PIVOT_H / nrm


def launch_state(terrain, tank, angle_deg, power):
    a = math.radians(angle_deg)
    dx, dy = tank.facing * math.cos(a), math.sin(a)
    px, py = barrel_pivot(terrain, tank)
    x0, y0 = px + BARREL_L * dx, py + BARREL_L * dy
    y0 = max(y0, terrain(x0) + 0.2)
    v = power_to_speed(power)
    return [x0, y0, v * dx, v * dy]


def _closest(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    s = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - (ax + s * dx), py - (ay + s * dy)), s


def shoot(terrain, params, tank, angle, power, integrator="rk4", root_method="bisection",
          h=0.02, tanks=None, shooter_idx=0, t_cut=0.4):
    """Simula el disparo. Devuelve SimResult con .hit_tank (índice o None)."""
    u0 = launch_state(terrain, tank, angle, power)
    res = simulate(params, terrain, u0, h=h, integrator=integrator, root_method=root_method,
                   max_bounces=1, t_max=40.0)
    res.hit_tank = None
    if tanks:
        pts = res.points
        for i in range(len(pts) - 1):
            for k, tk in enumerate(tanks):
                if tk.hp <= 0 or (k == shooter_idx and pts[i][0] < t_cut):
                    continue
                cy = terrain(tk.x) + 2.0
                d, s = _closest(tk.x, cy, pts[i][1], pts[i][2], pts[i + 1][1], pts[i + 1][2])
                if d <= TANK_HIT_R:
                    a, b = pts[i], pts[i + 1]
                    mid = tuple(a[j] + s * (b[j] - a[j]) for j in range(5))
                    res.points = pts[:i + 1] + [mid]
                    res.impacts = []
                    res.hit_tank = k
                    res.reason = "impacto directo"
                    return res
    return res


def explosion_damage(terrain, tanks, ex, ey, direct=None):
    """Daño por distancia al centro de la explosión. Devuelve lista de (índice, daño)."""
    out = []
    for k, tk in enumerate(tanks):
        if tk.hp <= 0:
            continue
        d = math.hypot(tk.x - ex, terrain(tk.x) + 2.0 - ey)
        if d < BLAST_R:
            dmg = int(40 * (1 - d / BLAST_R)) + 4 + (10 if direct == k else 0)
            out.append((k, dmg))
    return out


def ai_solve(terrain, params, shooter, target, rng, noise=True, h=0.05):
    """La CPU calcula (ángulo, potencia) resolviendo con bisección E(p)=0.

    E(p) = (x de impacto - x del rival) * sentido. Para varios ángulos se busca un
    cambio de signo escaneando p y se refina con bisección. Luego se agrega un
    pequeño error humano (ruido) para que no sea perfecta.
    """
    sgn = shooter.facing
    cands = []
    for ang in (30, 38, 46, 54, 62, 70, 78):
        def err(p, ang=ang):
            r = shoot(terrain, params, shooter, ang, p, h=h)
            return sgn * (r.range_x - target.x)
        ps = [12 + 8 * i for i in range(12)]
        prev = err(ps[0])
        for i in range(1, len(ps)):
            cur = err(ps[i])
            if prev * cur <= 0:
                cands.append((ang, roots.bisection(err, ps[i - 1], ps[i], tol=0.05, max_iter=40).root))
                break
            prev = cur
    if not cands:
        return 45.0, 70.0
    ang, pw = rng.choice(cands)
    if noise:
        ang += rng.gauss(0, 1.6)
        pw *= 1 + rng.gauss(0, 0.035)
    return max(5.0, min(88.0, ang)), max(10.0, min(100.0, pw))
