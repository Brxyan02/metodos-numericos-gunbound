"""Generación del terreno a partir de puntos de control (usa el spline cúbico)."""
import random
from src.numerics.splines import CubicSpline

DEFAULT_X = [i * 10.0 for i in range(12)]            # 0..110 m
DEFAULT_Y = [6, 7, 5, 9, 15, 11, 7, 10, 16, 12, 9, 8]


def default_terrain():
    return CubicSpline(DEFAULT_X, DEFAULT_Y)


def random_terrain(seed):
    """Terreno aleatorio suave (random walk acotado) reproducible por semilla."""
    rng = random.Random(seed)
    ys, y = [], rng.uniform(5, 8)
    for _ in DEFAULT_X:
        y = min(24.0, max(3.0, y + rng.uniform(-6, 6)))
        ys.append(y)
    return CubicSpline(DEFAULT_X, ys)
