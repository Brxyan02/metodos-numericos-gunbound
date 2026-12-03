"""Integradores para EDO u' = f(t, u), con u una lista [x, y, vx, vy].

- euler_step : orden 1
- rk4_step   : Runge-Kutta clásico, orden 4
- verlet_step: velocity-Verlet (u = [x, y, vx, vy]), orden 2
"""


def _axpy(u, k, s):
    """Calcula la combinación lineal u + s * k elemento a elemento.

    Args:
        u (Sequence[float]): Vector base de dimensión d.
        k (Sequence[float]): Vector dirección/pendiente de dimensión d.
        s (float): Escalar multiplicador.

    Returns:
        list[float]: Nuevo vector resultante.

    Complejidad:
        Temporal O(d), Espacial O(d).
    """
    return [ui + s * ki for ui, ki in zip(u, k)]


def euler_step(f, t, u, h):
    """Ejecuta un paso del método de Euler explícito (orden 1).

    Error de truncamiento local O(h^2), error global O(h).

    Args:
        f (Callable[[float, list[float]], list[float]]): Campo vectorial u' = f(t, u).
        t (float): Tiempo actual.
        u (list[float]): Estado actual [x, y, vx, vy] de dimensión d.
        h (float): Tamaño de paso temporal.

    Returns:
        list[float]: Estado aproximado en t + h.

    Complejidad:
        Temporal O(d) (1 evaluación de f), Espacial O(d).
    """
    k1 = f(t, u)
    return _axpy(u, k1, h)


def rk4_step(f, t, u, h):
    """Ejecuta un paso del método clásico de Runge-Kutta de 4to orden (RK4).

    Error de truncamiento local O(h^5), error global O(h^4).

    Args:
        f (Callable[[float, list[float]], list[float]]): Campo vectorial u' = f(t, u).
        t (float): Tiempo actual.
        u (list[float]): Estado actual [x, y, vx, vy] de dimensión d.
        h (float): Tamaño de paso temporal.

    Returns:
        list[float]: Estado aproximado en t + h.

    Complejidad:
        Temporal O(d) (4 evaluaciones de f), Espacial O(d).
    """
    k1 = f(t, u)
    k2 = f(t + h / 2, _axpy(u, k1, h / 2))
    k3 = f(t + h / 2, _axpy(u, k2, h / 2))
    k4 = f(t + h, _axpy(u, k3, h))
    return [ui + (h / 6.0) * (a + 2 * b + 2 * c + d)
            for ui, a, b, c, d in zip(u, k1, k2, k3, k4)]


def verlet_step(f, t, u, h):
    """Ejecuta un paso del integrador Velocity-Verlet (orden 2).

    Usa únicamente las componentes de aceleración de f (índices 2 y 3).
    Para fuerzas dependientes de la velocidad predice v(t+h) = v(t) + a(t)*h.
    Error de truncamiento local O(h^3), error global O(h^2).

    Args:
        f (Callable[[float, list[float]], list[float]]): Campo vectorial u' = f(t, u).
        t (float): Tiempo actual.
        u (list[float]): Estado actual [x, y, vx, vy].
        h (float): Tamaño de paso temporal.

    Returns:
        list[float]: Estado aproximado [x, y, vx, vy] en t + h.

    Complejidad:
        Temporal O(1) (2 evaluaciones de f sobre 4 variables), Espacial O(1).
    """
    x, y, vx, vy = u
    ax, ay = f(t, u)[2:]
    xn = x + vx * h + 0.5 * ax * h * h
    yn = y + vy * h + 0.5 * ay * h * h
    ax2, ay2 = f(t + h, [xn, yn, vx + ax * h, vy + ay * h])[2:]
    return [xn, yn, vx + 0.5 * (ax + ax2) * h, vy + 0.5 * (ay + ay2) * h]


INTEGRATORS = {"euler": euler_step, "rk4": rk4_step, "verlet": verlet_step}
