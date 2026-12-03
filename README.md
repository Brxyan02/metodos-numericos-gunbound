# Gunbound Numérico — Motor Físico 2D (Versión E)

Juego de artillería por turnos estilo *Gunbound* (tanques, viento, potencia, terreno destruible, CPU rival) sobre un motor físico 2D, con los algoritmos
numéricos programados **desde cero** (sin scipy ni cajas negras):

| Etapa | Método | Archivo | Rol |
|---|---|---|---|
| 1 | Spline cúbico natural (Thomas) | `src/numerics/splines.py` | Terreno suave y su pendiente |
| 2 | Euler / Verlet / **RK4** | `src/numerics/integrators.py` | Vuelo con gravedad, arrastre y viento |
| 3 | Bisección / Newton / Secante | `src/numerics/roots.py` | Instante exacto del impacto |

Pipeline: `puntos de control -> spline -> RK4 -> raíz g(t)=y(t)-S(x(t))=0 -> rebote`.

## Capturas del juego

<p align="center">
    <img src="docs/img/captura_juego_apuntado.png" alt="Turno de apuntado con los dos tanques, el terreno spline y el panel numérico" width="49%">
    <img src="docs/img/captura_juego_impacto.png" alt="Impacto directo con trayectoria, cráter y datos numéricos de la colisión" width="49%">
</p>
<p align="center"><em>Izquierda: preparación del disparo y nodos del spline. Derecha: impacto, deformación del terreno y estado numérico.</em></p>

## Instalación y ejecución
```bash
pip install -r requirements.txt
python main.py                              # Gunbound Numérico (juego)
python main.py --lab                        # laboratorio con sliders (análisis)
python -m pytest -q                         # pruebas unitarias (25)
python experiments/analisis_error.py        # gráficas de error -> results/
```

## Juego (Gunbound Numérico)
`← →` mover · `↑ ↓` ángulo · `ESPACIO` mantener = potencia, soltar = disparar ·
`F1` panel numérico · `I` integrador (RK4/Euler/Verlet) · `R` método de raíz · `C` exportar CSV · `P` guardar PNG · `ESC` menú.
- **Terreno destruible:** cada explosión baja los nodos del spline y se recalcula (sistema tridiagonal).
- **CPU:** resuelve `E(p) = x_impacto(p) - x_rival = 0` con bisección para cada ángulo candidato.
- **Impacto exacto:** raíz de `g(t) = y(t) - S(x(t))`. El daño depende de la distancia a la explosión.
- Prueba con `I` = Euler para ver cómo se desvían los tiros frente a RK4.

## Controles del modo laboratorio (`--lab`)
Sliders: ángulo, velocidad, restitución, arrastre, viento, gravedad, paso h.
Teclas: `ESPACIO` lanzar · `N` terreno nuevo · `E` Euler on/off · `R` método de raíz ·
`C` exportar CSV · `P` guardar PNG · `ESC` salir.
La línea gris es Euler con el mismo h: sirve para mostrar por qué RK4 es mejor
(prueba con h = 0.1 o 0.2).

## Estructura
```
main.py
src/numerics/   splines.py, roots.py, integrators.py   (algoritmos puros)
src/models/     model.py (EDO), engine.py (colisión+rebote), terrain.py
src/models/battle.py   terreno destruible, disparo, daño, IA
src/ui/         gunbound.py (juego), game.py (laboratorio)
docs/           entregables, reporte QA, paper IEEE y presentación
tests/          test_numerics.py, test_battle.py
experiments/    analisis_error.py  (convergencia, raíces, spline)
results/        gráficas y CSV generados
exports/        CSV/PNG exportados desde la GUI
```

## Modelo matemático
- Estado `u=[x,y,vx,vy]`; `x'=vx`, `y'=vy`, `a = -(k/m)|v_rel| v_rel - g·ŷ`, `v_rel = v - viento`.
- Colisión: `g(τ)=y(τ)-S(x(τ))`, con `g(0)>0` y `g(h)≤0`; se resuelve con bisección,
  Newton seguro (usa `g'=vy - S'(x)vx`) o secante.
- Rebote: `v' = v - (1+e)(v·n)n`, `n = (-S', 1)/√(1+S'²)`.
- Validación: arrastre lineal con solución analítica (`linear_drag_exact`).

## Resultados de validación (ya medidos)
- Orden observado: Euler 1.01, Verlet 2.01, RK4 4.01.
- Iteraciones del impacto (tol 1e-12): bisección 34, Newton 4, secante 4.
- Spline interpolando sin(x): orden ≈ 4 en la zona interior.
