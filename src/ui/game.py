"""Interfaz gráfica (Pygame): juego tipo Angry Birds sobre el motor físico numérico.

Teclas: ESPACIO lanzar | N terreno nuevo | E mostrar/ocultar Euler | R método de raíz
        C exportar CSV | P guardar PNG | ESC salir
"""
import csv
import math
import os
import time

import pygame

from src.models.engine import simulate
from src.models.model import PhysicsParams
from src.models.terrain import default_terrain, random_terrain

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EXPORT_DIR = os.path.join(ROOT, "exports")

W_GAME, H, W_PANEL = 880, 640, 280
SCALE = 8.0                      # píxeles por metro
GROUND_PX = 40                   # margen inferior
CANNON_X = 6.0
TARGET_R = 2.5
ROOT_METHODS = ["bisection", "newton", "secant"]

SKY, GRASS, DIRT = (135, 200, 235), (86, 160, 70), (110, 78, 50)
PANEL_BG, TXT = (34, 38, 48), (235, 235, 240)


class Slider:
    def __init__(self, label, vmin, vmax, value, x, y, w=240, fmt="{:.2f}"):
        self.label, self.vmin, self.vmax, self.value = label, vmin, vmax, value
        self.rect = pygame.Rect(x, y + 18, w, 8)
        self.fmt, self.drag = fmt, False

    def handle(self, ev):
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and self.rect.inflate(0, 20).collidepoint(ev.pos):
            self.drag = True
        if ev.type == pygame.MOUSEBUTTONUP:
            self.drag = False
        if self.drag and ev.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
            r = (ev.pos[0] - self.rect.x) / self.rect.w
            self.value = self.vmin + max(0.0, min(1.0, r)) * (self.vmax - self.vmin)

    def draw(self, scr, font):
        scr.blit(font.render(f"{self.label}: {self.fmt.format(self.value)}", True, TXT), (self.rect.x, self.rect.y - 18))
        pygame.draw.rect(scr, (80, 86, 100), self.rect, border_radius=4)
        frac = (self.value - self.vmin) / (self.vmax - self.vmin)
        pygame.draw.circle(scr, (255, 190, 60), (int(self.rect.x + frac * self.rect.w), self.rect.centery), 9)


class Button:
    def __init__(self, label, rect, cb):
        self.label, self.rect, self.cb = label, pygame.Rect(rect), cb

    def handle(self, ev):
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and self.rect.collidepoint(ev.pos):
            self.cb()

    def draw(self, scr, font):
        pygame.draw.rect(scr, (70, 110, 200), self.rect, border_radius=6)
        t = font.render(self.label, True, (255, 255, 255))
        scr.blit(t, t.get_rect(center=self.rect.center))


class Game:
    def __init__(self, headless=False):
        pygame.init()
        self.screen = pygame.display.set_mode((W_GAME + W_PANEL, H))
        pygame.display.set_caption("Motor físico 2D - Angry Birds numérico (Splines + RK4 + Raíces)")
        self.font = pygame.font.SysFont(None, 21)
        self.big = pygame.font.SysFont(None, 34)
        self.clock = pygame.time.Clock()
        self.seed = 0
        self.terrain = default_terrain()
        self.root_idx = 0
        self.show_euler = True
        self.result = self.euler_result = None
        self.anim_t = 0.0
        self.message = "Ajusta ángulo y velocidad y pulsa LANZAR (ESPACIO)."
        px = W_GAME + 20
        y = 14
        self.sliders = {}
        for key, lab, a, b, v, fmt in [
            ("angle", "Ángulo (°)", 5, 85, 45, "{:.0f}"),
            ("speed", "Velocidad (m/s)", 5, 50, 28, "{:.1f}"),
            ("rest", "Restitución e", 0, 0.95, 0.5, "{:.2f}"),
            ("drag", "Arrastre k", 0, 0.02, 0.002, "{:.4f}"),
            ("wind", "Viento (m/s)", -10, 10, 0, "{:.1f}"),
            ("g", "Gravedad (m/s²)", 1.6, 25, 9.81, "{:.2f}"),
            ("h", "Paso h (s)", 0.005, 0.2, 0.01, "{:.3f}"),
        ]:
            self.sliders[key] = Slider(lab, a, b, v, px, y, fmt=fmt)
            y += 44
        by = y + 4
        self.buttons = [
            Button("LANZAR", (px, by, 115, 32), self.launch),
            Button("Terreno nuevo", (px + 125, by, 115, 32), self.new_terrain),
            Button("Euler on/off", (px, by + 40, 115, 32), self.toggle_euler),
            Button("Raíz: método", (px + 125, by + 40, 115, 32), self.cycle_root),
            Button("Exportar CSV", (px, by + 80, 115, 32), self.export_csv),
            Button("Guardar PNG", (px + 125, by + 80, 115, 32), self.save_png),
        ]
        self.info_y = by + 125
        self._set_target()

    # ---------- utilidades de mundo ----------
    def _set_target(self):
        import random
        rng = random.Random(self.seed + 99)
        self.tx = 80.0 + rng.uniform(-6, 18) if self.seed else 88.0
        self.ty = self.terrain(self.tx)

    def w2s(self, x, y):
        return int(x * SCALE), int(H - GROUND_PX - y * SCALE)

    # ---------- acciones ----------
    def params(self):
        s = self.sliders
        return PhysicsParams(g=s["g"].value, mass=1.0, k=s["drag"].value, wind_x=s["wind"].value,
                             restitution=s["rest"].value)

    def launch(self):
        s = self.sliders
        ang = math.radians(s["angle"].value)
        v0 = s["speed"].value
        y0 = self.terrain(CANNON_X) + 1.0
        u0 = [CANNON_X, y0, v0 * math.cos(ang), v0 * math.sin(ang)]
        target = (self.tx, self.ty, TARGET_R)
        try:
            self.result = simulate(self.params(), self.terrain, u0, h=s["h"].value, integrator="rk4",
                                   root_method=ROOT_METHODS[self.root_idx], target=target)
            self.euler_result = simulate(self.params(), self.terrain, u0, h=s["h"].value, integrator="euler",
                                         root_method=ROOT_METHODS[self.root_idx], target=target)
        except ValueError as e:  # manejo de errores: entradas inválidas
            self.message = f"Error: {e}"
            self.result = self.euler_result = None
            return
        self.anim_t = 0.0
        self.message = "¡DIANA!" if self.result.hit else "Fallaste. Prueba otro ángulo/velocidad."

    def new_terrain(self):
        self.seed += 1
        self.terrain = random_terrain(self.seed)
        self._set_target()
        self.result = self.euler_result = None
        self.message = f"Terreno nuevo (semilla {self.seed})."

    def toggle_euler(self):
        self.show_euler = not self.show_euler

    def cycle_root(self):
        self.root_idx = (self.root_idx + 1) % len(ROOT_METHODS)
        self.message = f"Método de raíz: {ROOT_METHODS[self.root_idx]}"

    def export_csv(self):
        if not self.result:
            self.message = "Primero lanza un proyectil."
            return
        os.makedirs(EXPORT_DIR, exist_ok=True)
        path = os.path.join(EXPORT_DIR, f"trayectoria_{int(time.time())}.csv")
        with open(path, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["t", "x", "y", "vx", "vy"])
            w.writerows(self.result.points)
        self.message = f"CSV guardado: exports/{os.path.basename(path)}"

    def save_png(self):
        os.makedirs(EXPORT_DIR, exist_ok=True)
        path = os.path.join(EXPORT_DIR, f"captura_{int(time.time())}.png")
        pygame.image.save(self.screen, path)
        self.message = f"PNG guardado: exports/{os.path.basename(path)}"

    # ---------- dibujo ----------
    @staticmethod
    def _pos_at(points, t):
        if t >= points[-1][0]:
            return points[-1]
        lo = 0
        while lo + 1 < len(points) and points[lo + 1][0] <= t:
            lo += 1
        a, b = points[lo], points[min(lo + 1, len(points) - 1)]
        d = b[0] - a[0]
        r = 0.0 if d <= 0 else (t - a[0]) / d
        return tuple(a[i] + r * (b[i] - a[i]) for i in range(5))

    def draw_world(self):
        scr = self.screen
        pygame.draw.rect(scr, SKY, (0, 0, W_GAME, H))
        xs = [i * 0.5 for i in range(int(110 / 0.5) + 1)]
        pts = [self.w2s(x, self.terrain(x)) for x in xs]
        pygame.draw.polygon(scr, DIRT, pts + [(pts[-1][0], H), (0, H)])
        pygame.draw.lines(scr, GRASS, False, pts, 5)
        # puntos de control del spline
        for cx, cy in zip(self.terrain.x, self.terrain.y):
            pygame.draw.circle(scr, (255, 255, 255), self.w2s(cx, cy), 3)
        # diana
        c = self.w2s(self.tx, self.ty)
        for r, col in ((TARGET_R, (220, 40, 40)), (TARGET_R * 0.66, (255, 255, 255)), (TARGET_R * 0.33, (220, 40, 40))):
            pygame.draw.circle(scr, col, c, int(r * SCALE))
        # cañón
        cx, cy = self.w2s(CANNON_X, self.terrain(CANNON_X))
        a = math.radians(self.sliders["angle"].value)
        pygame.draw.line(scr, (50, 50, 55), (cx, cy - 6), (cx + 38 * math.cos(a), cy - 6 - 38 * math.sin(a)), 9)
        pygame.draw.circle(scr, (30, 30, 35), (cx, cy - 6), 12)
        # trayectorias
        if self.result:
            if self.show_euler and self.euler_result:
                pl = [self.w2s(p[1], p[2]) for p in self.euler_result.points]
                if len(pl) > 1:
                    pygame.draw.lines(scr, (120, 120, 120), False, pl, 1)
            cur = self._pos_at(self.result.points, self.anim_t)
            trail = [self.w2s(p[1], p[2]) for p in self.result.points if p[0] <= self.anim_t]
            trail.append(self.w2s(cur[1], cur[2]))
            if len(trail) > 1:
                pygame.draw.lines(scr, (40, 40, 160), False, trail, 2)
            for im in self.result.impacts:
                if im.t <= self.anim_t:
                    pygame.draw.circle(scr, (255, 220, 0), self.w2s(im.x, im.y), 6)
                    pygame.draw.circle(scr, (0, 0, 0), self.w2s(im.x, im.y), 6, 1)
            bx, by = self.w2s(cur[1], cur[2])
            pygame.draw.circle(scr, (210, 30, 30), (bx, by), 9)          # pájaro
            pygame.draw.circle(scr, (255, 255, 255), (bx + 3, by - 3), 3)
            pygame.draw.polygon(scr, (255, 170, 0), [(bx + 8, by), (bx + 14, by + 2), (bx + 8, by + 4)])
        scr.blit(self.font.render(self.message, True, (20, 20, 20)), (12, 10))
        leg = "Azul: RK4 | Gris: Euler (mismo h) | Amarillo: impacto exacto (raíz)"
        scr.blit(self.font.render(leg, True, (20, 20, 20)), (12, H - 24))

    def draw_panel(self):
        scr = self.screen
        pygame.draw.rect(scr, PANEL_BG, (W_GAME, 0, W_PANEL, H))
        for s in self.sliders.values():
            s.draw(scr, self.font)
        for b in self.buttons:
            b.draw(scr, self.font)
        y = self.info_y
        lines = [f"Raíz: {ROOT_METHODS[self.root_idx]}   Euler: {'sí' if self.show_euler else 'no'}"]
        if self.result:
            r = self.result
            lines += [f"Alcance (1er impacto): {r.range_x:.2f} m",
                      f"Altura máxima: {r.max_height:.2f} m",
                      f"Tiempo de vuelo: {r.flight_time:.3f} s",
                      f"Impactos: {len(r.impacts)}  ({r.reason})"]
            if r.impacts:
                lines.append(f"Iter. raíz (1er impacto): {r.impacts[0].iterations}")
            if self.euler_result and self.euler_result.impacts and r.impacts:
                d = math.hypot(self.euler_result.impacts[0].x - r.impacts[0].x,
                               self.euler_result.impacts[0].y - r.impacts[0].y)
                lines.append(f"Desvío Euler vs RK4: {d:.3f} m")
        for ln in lines:
            scr.blit(self.font.render(ln, True, TXT), (W_GAME + 20, y))
            y += 21

    # ---------- bucle ----------
    def handle(self, ev):
        if ev.type == pygame.QUIT:
            return False
        if ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_ESCAPE:
                return False
            {pygame.K_SPACE: self.launch, pygame.K_n: self.new_terrain, pygame.K_e: self.toggle_euler,
             pygame.K_r: self.cycle_root, pygame.K_c: self.export_csv, pygame.K_p: self.save_png}.get(ev.key, lambda: None)()
        for s in self.sliders.values():
            s.handle(ev)
        for b in self.buttons:
            b.handle(ev)
        return True

    def update(self, dt):
        if self.result:
            self.anim_t = min(self.anim_t + dt * 1.5, self.result.points[-1][0])

    def render(self):
        self.draw_world()
        self.draw_panel()

    def run(self):
        running = True
        while running:
            dt = self.clock.tick(60) / 1000.0
            for ev in pygame.event.get():
                running = self.handle(ev) and running
            self.update(dt)
            self.render()
            pygame.display.flip()
        pygame.quit()


def run():
    Game().run()
