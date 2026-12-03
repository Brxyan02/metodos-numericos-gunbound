"""Búsqueda de raíces programada desde cero: bisección, Newton-Raphson y secante.

Todas devuelven un RootResult con la raíz, el número de iteraciones y el
historial de aproximaciones (útil para graficar la convergencia).
"""
from dataclasses import dataclass, field


@dataclass
class RootResult:
    """Resultado de un algoritmo de búsqueda de raíces.

    Attributes:
        root (float): Aproximación final de la raíz.
        iterations (int): Número de iteraciones ejecutadas.
        converged (bool): True si alcanzó la tolerancia antes de max_iter.
        history (list[float]): Secuencia de aproximaciones por iteración.
    """
    root: float
    iterations: int
    converged: bool
    history: list = field(default_factory=list)


def bisection(f, a, b, tol=1e-10, max_iter=200):
    """Método de bisección en el intervalo [a, b].

    Convergencia lineal garantizada (el error se reduce a la mitad por paso).

    Args:
        f (Callable[[float], float]): Función continua a anular.
        a (float): Extremo izquierdo del intervalo.
        b (float): Extremo derecho del intervalo.
        tol (float): Tolerancia de semiancho del intervalo.
        max_iter (int): Máximo de iteraciones permitidas.

    Returns:
        RootResult: Raíz aproximada, iteraciones, estado e historial.

    Raises:
        ValueError: Si f(a) * f(b) > 0 (sin cambio de signo garantizado).

    Complejidad:
        Temporal O(log((b - a) / tol)) evaluaciones de f, Espacial O(k) donde k = iteraciones.
    """
    fa, fb = f(a), f(b)
    if fa * fb > 0:
        raise ValueError("f(a) y f(b) deben tener signos opuestos.")
    hist = []
    for it in range(1, max_iter + 1):
        m = 0.5 * (a + b)
        fm = f(m)
        hist.append(m)
        if fm == 0 or 0.5 * (b - a) < tol:
            return RootResult(m, it, True, hist)
        if fa * fm < 0:
            b, fb = m, fm
        else:
            a, fa = m, fm
    return RootResult(m, max_iter, False, hist)


def newton(f, df, x0, tol=1e-10, max_iter=100, bracket=None):
    """Método de Newton-Raphson (con respaldo opcional de bisección).

    Convergencia cuadrática local cerca de raíces simples. Si se provee
    bracket=(a, b), opera en modo 'Newton seguro' manteniendo la raíz acotada
    ante derivadas cercanas a cero o pasos fuera de rango.

    Args:
        f (Callable[[float], float]): Función objetivo.
        df (Callable[[float], float]): Derivada analítica f'(x).
        x0 (float): Estimación inicial.
        tol (float): Tolerancia absoluta entre iterados consecutivos.
        max_iter (int): Máximo de iteraciones permitidas.
        bracket (tuple[float, float] | None): Intervalo opcional (a, b) de respaldo.

    Returns:
        RootResult: Raíz aproximada, iteraciones, estado e historial.

    Raises:
        ZeroDivisionError: Si |df(x)| < 1e-14 y no se proporcionó bracket.

    Complejidad:
        Temporal O(k) evaluaciones de f y df (típicamente O(log log(1/tol))), Espacial O(k).
    """
    x = x0
    hist = []
    lo, hi = bracket if bracket else (None, None)
    flo = f(lo) if bracket else None
    for it in range(1, max_iter + 1):
        fx = f(x)
        d = df(x)
        if bracket:  # mantener el intervalo que encierra la raíz
            if flo * fx <= 0:
                hi = x
            else:
                lo, flo = x, fx
        if abs(d) < 1e-14:
            if not bracket:
                raise ZeroDivisionError("Derivada nula en Newton.")
            xn = 0.5 * (lo + hi)
        else:
            xn = x - fx / d
            if bracket and not (min(lo, hi) <= xn <= max(lo, hi)):
                xn = 0.5 * (lo + hi)
        hist.append(xn)
        if abs(xn - x) < tol:
            return RootResult(xn, it, True, hist)
        x = xn
    return RootResult(x, max_iter, False, hist)


def secant(f, x0, x1, tol=1e-10, max_iter=100):
    """Método de la secante (aproximación en diferencias finitas sin derivada).

    Posee orden de convergencia superlineal igual al número áureo (phi ~ 1.618).

    Args:
        f (Callable[[float], float]): Función objetivo.
        x0 (float): Primera aproximación inicial.
        x1 (float): Segunda aproximación inicial.
        tol (float): Tolerancia absoluta entre iterados consecutivos.
        max_iter (int): Máximo de iteraciones permitidas.

    Returns:
        RootResult: Raíz aproximada, iteraciones, estado e historial.

    Raises:
        ZeroDivisionError: Si |f(x1) - f(x0)| < 1e-300.

    Complejidad:
        Temporal O(k) evaluaciones de f, Espacial O(k) donde k = iteraciones.
    """
    f0, f1 = f(x0), f(x1)
    hist = []
    for it in range(1, max_iter + 1):
        if abs(f1 - f0) < 1e-300:
            raise ZeroDivisionError("f(x1) = f(x0) en secante.")
        x2 = x1 - f1 * (x1 - x0) / (f1 - f0)
        hist.append(x2)
        if abs(x2 - x1) < tol:
            return RootResult(x2, it, True, hist)
        x0, f0 = x1, f1
        x1, f1 = x2, f(x2)
    return RootResult(x1, max_iter, False, hist)
