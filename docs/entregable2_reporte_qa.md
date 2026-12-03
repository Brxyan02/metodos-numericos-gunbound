# Segundo Entregable: Reporte de Aseguramiento de Calidad (QA)

**Proyecto:** Gunbound Numérico — Motor Físico 2D (Versión E)  
**Integrantes:**
- Auccacusi Conde Brayan Carlos (`baucccacusic@unsa.edu.pe`)
- Layme Salas Rodrigo Fabricio (`rlaymes@unsa.edu.pe`)  
**Versión evaluada:** Transición `v0.9-beta` $\rightarrow$ `v1.0`  
**Fecha:** 03 de diciembre de 2026  
**Repositorio:** [github.com/Brxyan02/metodos-numericos-gunbound](https://github.com/Brxyan02/metodos-numericos-gunbound)<br>
**Ejecución de pruebas:** `python -m pytest -v`<br>

## 1. Alcance de la Versión Evaluada

El núcleo matemático (`src/numerics/`), el modelo físico (`src/models/`), los dos modos de interfaz gráfica (`src/ui/gunbound.py` y `src/ui/game.py`), la suite de pruebas (`tests/`) y los experimentos de convergencia (`experiments/analisis_error.py`) se encuentran implementados al **100%** sin librerías de caja negra.

### 1.1 Estructura del Proyecto

```text
gunbound-numerico/
|-- main.py
|-- requirements.txt
|-- src/
|   |-- numerics/ (splines, integrators, roots)
|   |-- models/ (model, terrain, engine, battle)
|   |-- ui/ (game, gunbound)
|-- tests/ (test_numerics, test_battle)
|-- experiments/ (analisis_error, capturar_pantallas)
|-- results/ (datos CSV y graficas de convergencia)
|-- exports/ (trayectorias CSV y capturas PNG)
|-- docs/ (entregables, paper IEEE, presentacion e imagenes)
```

El núcleo numérico se mantiene separado del modelo físico y de la interfaz. `results/` conserva salidas de experimentos; `exports/` recibe archivos generados desde el juego.

---

## 2. Pruebas Unitarias y Verificación Matemática (V&V)

La ejecución completa de `pytest -v` sobre `tests/test_numerics.py` y `tests/test_battle.py` arrojó **25/25 pruebas aprobadas (100% pass)** en **0.27 s**:

### 2.1 Verificación de Splines Cúbicos Naturales (`CubicSpline`)
- **Interpolación exacta en nodos (`test_spline_pasa_por_los_nodos`):** Error $< 10^{-12}$ en todos los nodos de control.
- **Continuidad $C^2$ (`test_spline_continuidad_C2`):** Verificada la igualdad de límites laterales de $S(x)$, $S'(x)$ y $S''(x)$ en cada nodo interior.
- **Condiciones naturales (`test_spline_segunda_derivada_natural`):** $S''(x_0) = S''(x_{n-1}) = 0$ dentro de tolerancia de punto flotante.
- **Convergencia sobre $\sin(x)$ (`test_spline_error_sin`, `analisis_error.py`):** Al duplicar nodos $n \in \{4, 8, 16, 32, 64\}$, el error máximo en la zona interior decrece de $2.002 \times 10^{-2}$ ($n=4$) a $2.422 \times 10^{-7}$ ($n=64$), con **orden observado $= 4.08$** (teórico $O(h^4)$).

### 2.2 Verificación de Integradores de EDO (`euler`, `verlet`, `rk4`)
Comparación frente a la solución analítica exacta con arrastre lineal (`linear_drag_exact`) en $t \in [0, 3]\text{ s}$ para $h \in \{0.2, 0.1, 0.05, 0.025, 0.0125, 0.00625\}$:

| Método | Orden Teórico | Orden Observado | Error con $h=0.2$ | Error con $h=0.00625$ |
|---|---|---|---|---|
| Euler explícito | $1.0$ | **1.01** | $2.1060$ | $6.411 \times 10^{-2}$ |
| Velocity-Verlet | $2.0$ | **2.01** | $4.290 \times 10^{-2}$ | $4.009 \times 10^{-5}$ |
| Runge-Kutta 4 (RK4) | $4.0$ | **4.01** | $7.758 \times 10^{-6}$ | $7.036 \times 10^{-12}$ |

- **Conservación de energía (`test_energia_sin_arrastre_rk4`):** Sin arrastre ($k=0$), RK4 conserva la energía mecánica $E = \frac{1}{2}mv^2 + mgy$ con deriva despreciable.

### 2.3 Verificación de Búsqueda de Raíces y Colisión Exacta
Comparación para el instante de impacto de referencia $t^* = 2.902730056194\text{ s}$:

| Tolerancia | Bisección (iter.) | Newton seguro (iter.) | Secante (iter.) |
|---|---|---|---|
| $10^{-2}$ | 1 | 1 | 1 |
| $10^{-6}$ | 14 | 3 | 3 |
| $10^{-10}$ | 27 | 3 | 4 |
| $10^{-12}$ | 34 | 4 | 4 |

- **Cero *tunneling* (`test_impacto_exacto_sobre_el_terreno`, `test_sin_atravesar_el_terreno`):** Todos los puntos de la trayectoria antes del impacto satisfacen $y_i \ge S(x_i) - 10^{-9}$, y el punto de impacto cumple $|y^* - S(x^*)| < 10^{-9}$.

---

## 3. Pruebas de Integración (Flujo End-to-End)

Las 7 pruebas en `tests/test_battle.py` validan el flujo completo del motor de juego:
1. **Generación de terreno y plataformas (`test_terreno_en_rango_y_plataformas`):** 20 semillas verifican alturas dentro de $[1.5, 31]$ y pendiente $|S'(x)| < 0.6$ en las zonas de aparición.
2. **Deformación destructiva (`test_crater_baja_el_terreno_y_mantiene_el_spline`):** Un cráter reduce la cota local manteniendo la continuidad $C^2$ del spline recalculado.
3. **Viento y desplazamiento (`test_viento_desplaza_el_impacto`):** Viento positivo desplaza $x_{\text{impacto}}$ hacia la derecha de forma consistente.
4. **Impacto directo y daño (`test_impacto_directo_corta_la_trayectoria`, `test_dano_decrece_con_la_distancia`):** Detección temprana sobre el tanque rival y atenuación radial del daño.
5. **IA por bisección (`test_ia_acierta_cerca_sin_ruido`):** La CPU resuelve $E(p) = x_{\text{impacto}}(p) - x_{\text{rival}} = 0$ acertando en el objetivo.

---

## 4. Pruebas de Usabilidad y Manejo de Errores (Casos de Borde)

| Caso de borde probado | Comportamiento verificado | Prueba asociada |
|---|---|---|
| Menos de 3 nodos o nodos $x_i$ repetidos/no crecientes | Lanza `ValueError` descriptivo | `test_spline_entradas_invalidas` |
| Intervalo de bisección sin cambio de signo $f(a)f(b)>0$ | Lanza `ValueError` | `test_biseccion_sin_cambio_de_signo` |
| Derivada nula $f'(x)=0$ en Newton sin `bracket` | Lanza `ZeroDivisionError` | `test_newton_derivada_nula` |
| Derivada nula en Newton seguro con `bracket` | Conmuta a paso de bisección y converge | `test_newton_seguro_con_derivada_nula` |
| Paso $h \le 0$, masa $m \le 0$, $g \le 0$, $k < 0$, $e \notin [0,1]$ | Lanza `ValueError` vía `PhysicsParams.validate()` | `test_parametros_invalidos` |
| Exportar CSV antes de disparar en GUI | Muestra mensaje informativo sin cerrar la app | Verificado en `game.py` y `gunbound.py` |

---

## 5. Registro de Incidencias y Correcciones (`v0.9-beta` $\rightarrow$ `v1.0`)

| ID | Hallazgo en Beta (`v0.9-beta`) | Severidad | Corrección aplicada para `v1.0` | Estado |
|---|---|---|---|---|
| QA-01 | Carpeta de modelos llamada `src/physics/` en lugar de `src/models/` | Baja | Renombrada a `src/models/` y actualizados todos los imports | **Resuelto** |
| QA-02 | `requirements.txt` listaba `numpy` sin ser utilizado en el código | Baja | Eliminado `numpy` de `requirements.txt` | **Resuelto** |
| QA-03 | Docstrings incompletos en `src/numerics/` (faltaba complejidad y args) | Media | Completados docstrings con `Args`, `Returns`, `Raises` y `Complejidad` | **Resuelto** |
| QA-04 | Modo juego (`gunbound.py`) no exportaba CSV ni PNG | Media | Agregados atajos `C` (CSV) y `P` (PNG) con feedback en pantalla | **Resuelto** |
| QA-05 | Carpeta `docs/` vacía sin documentación técnica ni QA | Alta | Generados Entregable 1, Reporte QA, Paper IEEE y Diapositivas | **Resuelto** |
