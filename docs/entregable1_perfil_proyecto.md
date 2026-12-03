# Primer Entregable: Perfil de Proyecto (Planteamiento y Modelado)

**Proyecto:** Desarrollo de un Motor Físico 2D para Videojuego de Artillería (*Gunbound Numérico*) mediante Splines Cúbicos Naturales, Integración Runge-Kutta de 4to Orden y Búsqueda de Raíces  
**Curso:** Métodos Numéricos — VI Semestre (2026-B)  
**Institución:** Universidad Nacional de San Agustín de Arequipa (UNSA) — Ingeniería de Sistemas  
**Tema:** Versión E — Motor Físico para Videojuego 2D (Integración + Raíces + Splines)  
**Integrantes:**
- Auccacusi Conde Brayan Carlos (`baucccacusic@unsa.edu.pe`)
- Layme Salas Rodrigo Fabricio (`rlaymes@unsa.edu.pe`)  
**Fecha:** 03 de diciembre de 2026  

## 1. Resumen Ejecutivo

El presente proyecto implementa desde cero un motor físico bidimensional aplicado a un videojuego de artillería por turnos (*Gunbound Numérico*), evitando el uso de librerías de caja negra (`scipy` o motores físicos externos) en el núcleo matemático. El sistema integra un **pipeline numérico de tres etapas secuenciales**:
1. **Interpolación mediante Splines Cúbicos Naturales** (resueltos con el algoritmo de Thomas en $O(n)$) para modelar un terreno continuo $S(x)$ de clase $C^2$, su pendiente $S'(x)$ y su deformación dinámica ante cráteres.
2. **Integración Numérica de EDO mediante Runge-Kutta de 4to Orden (RK4)** (comparado frente a Euler y Velocity-Verlet) para simular la trayectoria balística bajo gravedad, viento horizontal y arrastre aerodinámico cuadrático.
3. **Búsqueda de Raíces (Bisección, Newton-Raphson seguro y Secante)** para determinar el instante exacto de colisión $\tau \in [0, h]$ donde $g(\tau) = y(\tau) - S(x(\tau)) = 0$, detener el proyectil en el contacto y dotar a la CPU rival de puntería automática mediante bisección.

El resultado es un software interactivo en Python/Pygame con dos modos de ejecución (modo juego y modo laboratorio con sliders en tiempo real), 25 pruebas unitarias automatizadas y exportación directa de resultados en CSV y PNG.

---

## 2. Planteamiento del Problema y Justificación

### 2.1 Contexto del Problema
En la simulación física de videojuegos 2D sobre terrenos irregulares y destruibles surgen tres desafíos numéricos fundamentales:
1. **Representación discreta del terreno:** Un terreno definido únicamente por segmentos rectos presenta discontinuidades en la derivada $S'(x)$ y cambios angulosos en la superficie. Se requiere una interpolación suave de clase $C^2$ que además pueda recalcularse eficientemente cada vez que una explosión genera un cráter.
2. **Ausencia de solución analítica cerrada:** Al incorporar arrastre aerodinámico cuadrático proporcional a $|\mathbf{v}_{\text{rel}}|\mathbf{v}_{\text{rel}}$ y viento $\mathbf{w}$, el sistema de ecuaciones diferenciales ordinarias (EDO) acopladas deja de tener solución cerrada, exigiendo un integrador de alto orden estable y preciso.
3. **Detección continua de colisiones (*tunneling*):** Verificar la colisión solo en pasos discretos $t_k = k h$ provoca que proyectiles rápidos atraviesen el terreno o impacten por debajo de la superficie, introduciendo errores visuales y físicos.

### 2.2 Justificación de Algoritmos Desde Cero
Implementar los algoritmos numéricos directamente en Python puro (`src/numerics/`) garantiza:
- **Transparencia algorítmica:** Control total sobre tolerancias, criterios de parada, manejo de pivotes nulos y derivadas cercanas a cero.
- **Análisis empírico del error:** Posibilidad de alternar en tiempo real entre RK4 ($O(h^4)$), Velocity-Verlet ($O(h^2)$) y Euler ($O(h)$), así como entre Bisección, Newton seguro y Secante, evidenciando las diferencias de precisión y convergencia.

---

## 3. Objetivos

### 3.1 Objetivo General
Desarrollar e implementar un motor físico 2D y su interfaz gráfica interactiva (*Gunbound Numérico*) integrando splines cúbicos naturales, métodos de integración de EDO (RK4) y algoritmos de búsqueda de raíces programados desde cero, validando su precisión y orden de convergencia.

### 3.2 Objetivos Específicos
1. **Modelado de Terreno (Splines):** Implementar `CubicSpline` con algoritmo de Thomas ($O(n)$) para generar terrenos suaves $C^2$, evaluar pendientes $S'(x)$ y recalcular cráteres destructivos.
2. **Integración Balística (EDO):** Implementar `euler_step`, `verlet_step` y `rk4_step` para resolver el sistema $\mathbf{u}' = f(t, \mathbf{u})$ con gravedad, viento y arrastre cuadrático/lineal.
3. **Detección Exacta de Impactos e IA (Raíces):** Implementar `bisection`, `newton` (con respaldo de bisección) y `secant` para resolver $g(\tau) = y(\tau) - S(x(\tau)) = 0$ y resolver el problema inverso de puntería de la CPU.
4. **Interfaz Gráfica y Validación:** Construir la GUI en Pygame (modo juego + modo laboratorio) con exportación CSV/PNG y una suite de pruebas unitarias y experimentos de convergencia.

---

## 4. Marco Teórico y Formulación Matemática

### 4.1 Modelo Balístico (EDO)
El estado del proyectil se define como $\mathbf{u}(t) = [x(t), y(t), v_x(t), v_y(t)]^T$. Sea la velocidad relativa al viento $\mathbf{v}_{\text{rel}} = [v_x - w_x, v_y]^T$:
$$
\frac{dx}{dt} = v_x, \qquad \frac{dy}{dt} = v_y
$$
$$
\frac{dv_x}{dt} = -\frac{k}{m} \|\mathbf{v}_{\text{rel}}\| (v_x - w_x), \qquad \frac{dv_y}{dt} = -g - \frac{k}{m} \|\mathbf{v}_{\text{rel}}\| v_y
$$
Para validación analítica se contempla además el modelo de arrastre lineal $\mathbf{a} = -(k/m)\mathbf{v}_{\text{rel}} - g\hat{\mathbf{y}}$, cuya solución cerrada está implementada en `linear_drag_exact()`.

### 4.2 Módulo 1 — Spline Cúbico Natural
Dados $n \ge 3$ nodos $(x_i, y_i)$ estrictamente crecientes con $h_i = x_{i+1} - x_i$, las segundas derivadas $M_i = S''(x_i)$ satisfacen $M_0 = M_{n-1} = 0$ y el sistema tridiagonal para $i = 1, \dots, n-2$:
$$
h_{i-1} M_{i-1} + 2(h_{i-1} + h_i) M_i + h_i M_{i+1} = 6\left(\frac{y_{i+1} - y_i}{h_i} - \frac{y_i - y_{i-1}}{h_{i-1}}\right)
$$
Resuelto mediante el algoritmo de Thomas en complejidad $O(n)$. La evaluación en $x \in [x_i, x_{i+1}]$ localiza el intervalo por búsqueda binaria en $O(\log n)$.

#### Mini ejemplo numérico: Construcción paso a paso del terreno
Supongamos 4 nodos de control del terreno espaciados cada $\Delta x = 4\text{ m}$ (`NODE_DX = 4.0`):
$$(x_0, y_0) = (0, 10), \quad (x_1, y_1) = (4, 14), \quad (x_2, y_2) = (8, 12), \quad (x_3, y_3) = (12, 16)$$
1. **Condiciones naturales y pasos:** $h_0 = h_1 = h_2 = 4$, y $M_0 = M_3 = 0$.
2. **Sistema tridiagonal ($2 \times 2$ para $M_1, M_2$):**
   - Para $i=1$: $16 M_1 + 4 M_2 = 6\left(\frac{12-14}{4} - \frac{14-10}{4}\right) = -9$
   - Para $i=2$: $4 M_1 + 16 M_2 = 6\left(\frac{16-12}{4} - \frac{12-14}{4}\right) = +9$
3. **Resolución con el algoritmo de Thomas (`solve_tridiagonal`):**
   - Barrido hacia adelante: $c'_0 = 4/16 = 0.25$, $d'_0 = -9/16 = -0.5625$; $\text{den} = 16 - 4(0.25) = 15$, $d'_1 = (9 - 4(-0.5625))/15 = 0.75$.
   - Sustitución hacia atrás: $M_2 = 0.75$, $M_1 = -0.5625 - 0.25(0.75) = -0.75$.
4. **Evaluación en un punto intermedio ($x = 6\text{ m} \in [4, 8]$):**
   - Altura del terreno: $S(6) = (3.5 + 0.5)(2) + (3.0 - 0.5)(2) = \mathbf{13.0\text{ m}}$.
   - Pendiente local del terreno: $S'(6) = 0.375 + 0.375 - 4.0 + 2.5 = \mathbf{-0.75}$.

### 4.3 Módulo 2 — Integración Numérica (RK4)
En cada paso $t \to t + h$, el método clásico de Runge-Kutta de cuarto orden evalúa cuatro pendientes:
$$
\mathbf{k}_1 = f(t, \mathbf{u}), \quad \mathbf{k}_2 = f\left(t + \tfrac{h}{2}, \mathbf{u} + \tfrac{h}{2}\mathbf{k}_1\right), \quad \mathbf{k}_3 = f\left(t + \tfrac{h}{2}, \mathbf{u} + \tfrac{h}{2}\mathbf{k}_2\right), \quad \mathbf{k}_4 = f(t + h, \mathbf{u} + h\mathbf{k}_3)
$$
$$
\mathbf{u}_{n+1} = \mathbf{u}_n + \frac{h}{6}(\mathbf{k}_1 + 2\mathbf{k}_2 + 2\mathbf{k}_3 + \mathbf{k}_4)
$$
con error de truncamiento local $O(h^5)$ y error global $O(h^4)$.

### 4.4 Módulo 3 — Búsqueda de Raíces y Colisión Exacta
Cuando en un paso $[t_k, t_k + h]$ ocurre $g(0) > 0$ y $g(h) \le 0$ para $g(\tau) = y(\tau) - S(x(\tau))$, se busca la raíz $\tau^* \in [0, h]$ mediante:
- **Bisección:** Convergencia lineal garantizada.
- **Newton seguro:** Usa la derivada exacta $g'(\tau) = v_y(\tau) - S'(x(\tau))v_x(\tau)$ y recurre a bisección si $|g'(\tau)| < 10^{-14}$ o el paso sale del intervalo.
- **Secante:** Convergencia superlineal ($\varphi \approx 1.618$) sin requerir derivada.

Al encontrar $\tau^*$, el motor fija la altura del proyectil en $S(x^*)$ y registra el punto de contacto para cortar la trayectoria y procesar el impacto. En el modo de batalla, la restitución se configura en cero y el disparo termina en la primera colisión con el terreno. El modo Laboratorio conserva un control de restitución para experimentar con el simulador genérico.

---

## 5. Especificación de Requerimientos (SRS Simplificado)

### 5.1 Requerimientos Funcionales (RF)
- **RF1:** Generación procedural de terrenos suaves y deformación en tiempo real mediante cráteres.
- **RF2:** Simulación balística seleccionando integrador (`rk4`, `euler`, `verlet`) y paso $h$.
- **RF3:** Detección exacta de la colisión mediante `bisection`, `newton` o `secant`; el modo de batalla corta la trayectoria en el contacto.
- **RF4:** Dos interfaces interactivas en Pygame: Modo Juego (`main.py`, 1P vs CPU y 2P local) y Modo Laboratorio (`main.py --lab`, con sliders de parámetros físicos).
- **RF5:** Exportación de trayectorias en CSV (`t, x, y, vx, vy`) y capturas de pantalla en PNG en la carpeta `exports/`.

### 5.2 Requerimientos No Funcionales (RNF)
- **RNF1:** Implementación en Python 3 sin dependencias de caja negra (`scipy`) en `src/numerics/`.
- **RNF2:** Arquitectura modular desacoplada (`numerics` / `models` / `ui`).
- **RNF3:** Validación estricta de parámetros físicos ($m > 0, g > 0, k \ge 0, e \in [0, 1], h > 0$) y nodos del spline.
- **RNF4:** Cobertura mediante pruebas unitarias automatizadas con `pytest`.

---

## 6. Arquitectura del Sistema y Plan de Trabajo

### 6.1 Arquitectura Modular
- `src/numerics/`: `splines.py`, `integrators.py`, `roots.py` (algoritmos puros).
- `src/models/`: `model.py` (EDO), `terrain.py` (generación de terreno), `engine.py` (simulación y detección de colisiones), `battle.py` (reglas de juego, cráteres, daño e IA).
- `src/ui/`: `gunbound.py` (juego completo) y `game.py` (laboratorio interactivo).
- `tests/` y `experiments/`: verificación matemática y análisis de convergencia.

### 6.2 Cronograma (2 Semanas)
| Semana | Actividad Principal | Entregable |
|---|---|---|
| Semana 1 (Días 1–4) | Formulación matemática, algoritmo de Thomas, `CubicSpline`, integradores y raíces | Perfil de Proyecto (Entregable 1) |
| Semana 1 (Días 5–7) | Integración en `src/models/`, pruebas unitarias iniciales y modo laboratorio | Tag `v0.9-beta` + Reporte QA |
| Semana 2 (Días 8–11) | Modo Gunbound completo, IA, exportación CSV/PNG en ambos modos, docstrings | Tag `v1.0` |
| Semana 2 (Días 12–14) | Experimentos de error (`results/`), Paper IEEE 2 columnas y presentación | Sustentación Final |
