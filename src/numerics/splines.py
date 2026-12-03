"""Spline cúbico natural programado desde cero (sin scipy).

Fundamento: en cada intervalo [x_i, x_{i+1}] el spline es un polinomio cúbico.
Las segundas derivadas M_i en los nodos se obtienen resolviendo un sistema
tridiagonal (algoritmo de Thomas), con condiciones naturales M_0 = M_n = 0.
"""


def solve_tridiagonal(a, b, c, d):
    """Algoritmo de Thomas para resolver el sistema tridiagonal A x = d.

    Args:
        a (list[float]): Subdiagonal de longitud n (a[0] no se usa).
        b (list[float]): Diagonal principal de longitud n.
        c (list[float]): Superdiagonal de longitud n (c[n-1] no se usa).
        d (list[float]): Vector del lado derecho de longitud n.

    Returns:
        list[float]: Vector solución x de longitud n.

    Raises:
        ZeroDivisionError: Si algún pivote resulta menor a 1e-14 en valor absoluto.

    Complejidad:
        Temporal O(n), Espacial O(n).
    """
    n = len(b)
    cp = [0.0] * n
    dp = [0.0] * n
    if abs(b[0]) < 1e-14:
        raise ZeroDivisionError("Pivote nulo en sistema tridiagonal (matriz singular).")
    cp[0] = c[0] / b[0]
    dp[0] = d[0] / b[0]
    for i in range(1, n):
        den = b[i] - a[i] * cp[i - 1]
        if abs(den) < 1e-14:
            raise ZeroDivisionError("Pivote nulo en sistema tridiagonal (matriz singular).")
        cp[i] = c[i] / den
        dp[i] = (d[i] - a[i] * dp[i - 1]) / den
    x = [0.0] * n
    x[-1] = dp[-1]
    for i in range(n - 2, -1, -1):
        x[i] = dp[i] - cp[i] * x[i + 1]
    return x


class CubicSpline:
    """Spline cúbico natural S(x) de clase C^2 con evaluación de S'(x) y S''(x).

    Construye polinomios cúbicos por tramos con condiciones de frontera
    naturales (M_0 = M_{n-1} = 0) resolviendo un sistema tridiagonal mediante
    el algoritmo de Thomas.
    """

    def __init__(self, xs, ys):
        """Inicializa y calcula los momentos M_i del spline cúbico natural.

        Args:
            xs (Sequence[float]): Coordenadas x estrictamente crecientes (mínimo 3).
            ys (Sequence[float]): Coordenadas y de igual longitud que xs.

        Raises:
            ValueError: Si len(xs) != len(ys), len(xs) < 3 o xs no es creciente.

        Complejidad:
            Temporal O(n), Espacial O(n) donde n = len(xs).
        """
        xs = [float(v) for v in xs]
        ys = [float(v) for v in ys]
        if len(xs) != len(ys):
            raise ValueError("xs e ys deben tener la misma longitud.")
        if len(xs) < 3:
            raise ValueError("Se necesitan al menos 3 puntos de control.")
        for i in range(len(xs) - 1):
            if xs[i + 1] <= xs[i]:
                raise ValueError("Los x deben ser estrictamente crecientes (sin repetidos).")
        self.x, self.y = xs, ys
        n = len(xs)
        self.h = [xs[i + 1] - xs[i] for i in range(n - 1)]
        self.M = [0.0] * n
        m = n - 2  # incógnitas interiores
        a = [0.0] * m
        b = [0.0] * m
        c = [0.0] * m
        d = [0.0] * m
        for k in range(m):
            i = k + 1
            a[k] = self.h[i - 1]
            b[k] = 2.0 * (self.h[i - 1] + self.h[i])
            c[k] = self.h[i]
            d[k] = 6.0 * ((ys[i + 1] - ys[i]) / self.h[i] - (ys[i] - ys[i - 1]) / self.h[i - 1])
        sol = solve_tridiagonal(a, b, c, d)
        for k in range(m):
            self.M[k + 1] = sol[k]

    def _interval(self, x):
        """Localiza el índice i del tramo [x_i, x_{i+1}] mediante búsqueda binaria.

        Args:
            x (float): Punto de evaluación (extrapola en los extremos).

        Returns:
            int: Índice i en [0, n - 2].

        Complejidad:
            Temporal O(log n), Espacial O(1).
        """
        lo, hi = 0, len(self.x) - 2
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if x >= self.x[mid]:
                lo = mid
            else:
                hi = mid - 1
        return lo

    def __call__(self, x):
        """Evalúa el spline cúbico S(x) en un punto dado.

        Args:
            x (float): Abscisa de evaluación.

        Returns:
            float: Valor interpolado S(x).

        Complejidad:
            Temporal O(log n) por la búsqueda binaria, Espacial O(1).
        """
        i = self._interval(x)
        h, xi, xj = self.h[i], self.x[i], self.x[i + 1]
        Mi, Mj, yi, yj = self.M[i], self.M[i + 1], self.y[i], self.y[i + 1]
        return (Mi * (xj - x) ** 3 / (6 * h) + Mj * (x - xi) ** 3 / (6 * h)
                + (yi / h - Mi * h / 6) * (xj - x) + (yj / h - Mj * h / 6) * (x - xi))

    def derivative(self, x):
        """Evalúa la primera derivada S'(x) en un punto dado.

        Args:
            x (float): Abscisa de evaluación.

        Returns:
            float: Pendiente S'(x) del terreno o función.

        Complejidad:
            Temporal O(log n), Espacial O(1).
        """
        i = self._interval(x)
        h, xi, xj = self.h[i], self.x[i], self.x[i + 1]
        Mi, Mj, yi, yj = self.M[i], self.M[i + 1], self.y[i], self.y[i + 1]
        return (-Mi * (xj - x) ** 2 / (2 * h) + Mj * (x - xi) ** 2 / (2 * h)
                - (yi / h - Mi * h / 6) + (yj / h - Mj * h / 6))

    def second_derivative(self, x):
        """Evalúa la segunda derivada S''(x) (interpolación lineal de momentos).

        Args:
            x (float): Abscisa de evaluación.

        Returns:
            float: Curvatura aproximada S''(x).

        Complejidad:
            Temporal O(log n), Espacial O(1).
        """
        i = self._interval(x)
        h, xi, xj = self.h[i], self.x[i], self.x[i + 1]
        return (self.M[i] * (xj - x) + self.M[i + 1] * (x - xi)) / h
