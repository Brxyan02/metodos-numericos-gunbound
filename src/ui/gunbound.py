"""Gunbound Numérico: juego de artillería por turnos (Pygame, gráficos procedurales).

Física: terreno = spline cúbico destruible, proyectil = RK4, impacto = búsqueda de raíz.
Controles: <- -> mover | ^ v ángulo | Click/arrastrar = apuntar | ESPACIO mantener=potencia, soltar=disparar
           F1 panel numérico | I integrador | R método de raíz | C CSV | P PNG | ESC menú
"""
import array
import csv
import math
import os
import random
import time

import pygame

from src.models import battle as B

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EXPORT_DIR = os.path.join(ROOT, "exports")

W, H = 1080, 640
SCALE = 9.0
GROUND_OFF = 30
MOVE_BUDGET = 12.0
BLUE, RED = (60, 145, 245), (235, 78, 68)
GOLD = (255, 214, 90)
CYAN = (110, 225, 255)


def w2s(x, y):
    return x * SCALE, H - GROUND_OFF - y * SCALE


def font(size, bold=True):
    return pygame.font.SysFont("dejavusans,arial,liberationsans", size, bold=bold)


def text(surf, f, s, pos, color=(255, 255, 255), center=False, shadow=True, right=False):
    img = f.render(s, True, color)
    r = img.get_rect()
    if center:
        r.center = pos
    elif right:
        r.topright = pos
    else:
        r.topleft = pos
    if shadow:
        surf.blit(f.render(s, True, (0, 0, 0)), r.move(2, 2))
    surf.blit(img, r)


def draw_glass_rect(surf, rect, fill=(12, 16, 28, 195), border=(255, 255, 255, 45), radius=10):
    box = pygame.Surface((rect[2], rect[3]), pygame.SRCALPHA)
    pygame.draw.rect(box, fill, (0, 0, rect[2], rect[3]), border_radius=radius)
    if border:
        pygame.draw.rect(box, border, (0, 0, rect[2], rect[3]), 1, border_radius=radius)
    surf.blit(box, (rect[0], rect[1]))


# ---------------------------------------------------------------- recursos procedurales
def make_sounds():
    try:
        pygame.mixer.init(22050, -16, 1)
        rnd = random.Random(5)

        def boom():
            out, lp = array.array("h"), 0.0
            for i in range(int(22050 * 0.9)):
                t = i / 22050
                lp += (rnd.uniform(-1, 1) - lp) * 0.12
                out.append(int(max(-1, min(1, lp * 3 * math.exp(-t * 4.5))) * 20000))
            return pygame.mixer.Sound(buffer=out.tobytes())

        def shot():
            out = array.array("h")
            for i in range(int(22050 * 0.25)):
                t = i / 22050
                f = 220 - 600 * t
                v = math.sin(2 * math.pi * f * t) * 0.6 + rnd.uniform(-1, 1) * 0.3
                out.append(int(v * math.exp(-t * 12) * 18000))
            return pygame.mixer.Sound(buffer=out.tobytes())

        return {"boom": boom(), "shot": shot()}
    except Exception:
        return None


def make_tank_sprite(main):
    dark = tuple(int(c * 0.52) for c in main)
    mid = tuple(int(c * 0.78) for c in main)
    light = tuple(min(255, int(c * 1.32) + 25) for c in main)
    s = pygame.Surface((70, 44), pygame.SRCALPHA)
    # Orugas con eslabones y ruedas
    pygame.draw.rect(s, (26, 28, 34), (6, 26, 58, 15), border_radius=7)
    pygame.draw.rect(s, (52, 56, 66), (8, 28, 54, 11), 1, border_radius=6)
    for cx in (14, 24, 35, 46, 56):
        pygame.draw.circle(s, (92, 96, 108), (cx, 33), 5)
        pygame.draw.circle(s, (30, 32, 38), (cx, 33), 2)
    # Chasis blindado con bisel
    pygame.draw.polygon(s, main, [(11, 26), (17, 14), (51, 14), (59, 26)])
    pygame.draw.polygon(s, light, [(17, 14), (51, 14), (48, 17), (19, 17)])
    pygame.draw.polygon(s, dark, [(11, 26), (59, 26), (57, 29), (13, 29)])
    pygame.draw.polygon(s, (20, 22, 28), [(11, 26), (17, 14), (51, 14), (59, 26)], 1)
    # Torreta y escotilla
    pygame.draw.circle(s, mid, (35, 14), 11)
    pygame.draw.circle(s, main, (35, 13), 10)
    pygame.draw.circle(s, light, (31, 9), 4)
    pygame.draw.rect(s, dark, (29, 2, 12, 4), border_radius=2)
    pygame.draw.circle(s, dark, (35, 13), 11, 2)
    return s


def build_dirt_texture():
    s = pygame.Surface((W, H), pygame.SRCALPHA)
    top, bot = (126, 88, 52), (48, 32, 22)
    for y in range(H):
        t = min(1.0, max(0.0, (y - 150) / (H - 150)))
        pygame.draw.line(s, tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)), (0, y), (W, y))
    rng = random.Random(1)
    for _ in range(2800):
        x, y = rng.randrange(W), rng.randrange(150, H)
        d = rng.randint(-26, 22)
        base = s.get_at((x, y))
        pygame.draw.circle(s, (max(0, base[0] + d), max(0, base[1] + d), max(0, base[2] + d), 255), (x, y), rng.randint(1, 3))
    for _ in range(95):
        x, y = rng.randrange(W), rng.randrange(190, H)
        w, h = rng.randint(10, 22), rng.randint(6, 13)
        g = rng.randint(92, 128)
        pygame.draw.ellipse(s, (g, g - 8, g - 18), (x, y, w, h))
        pygame.draw.ellipse(s, (g + 32, g + 26, g + 14), (x + 2, y + 1, w // 2, h // 2))
    return s


# ---------------------------------------------------------------- juego
class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((W, H))
        pygame.display.set_caption("Gunbound Numérico - Splines + RK4 + Raíces")
        self.canvas = pygame.Surface((W, H))
        self.fx = pygame.Surface((W, H), pygame.SRCALPHA)
        self.clock = pygame.time.Clock()
        self.f_title, self.f_big, self.f_mid = font(74), font(42), font(23)
        self.f_sm, self.f_xs = font(16), font(13, False)
        self.snd = make_sounds()
        self.dirt_tex = build_dirt_texture()
        self.sprites = {}
        self.clouds = [[random.uniform(0, W), random.uniform(28, 185), random.uniform(0.55, 1.25),
                        random.uniform(5, 15)] for _ in range(8)]
        self.build_background()
        self.integrator, self.root_method = "rk4", "bisection"
        self.show_num = False
        self.mode = "cpu"
        self.hud_buttons = []
        self.menu_buttons = []
        self.mouse_aiming = False
        self.recoil = [0.0, 0.0]
        self.crater_marks = []
        self.start_battle("cpu")
        self.state = "menu"

    # ------------------------------------------------ fondo
    def build_background(self):
        bg = pygame.Surface((W, H))
        top, mid, bot = (36, 82, 168), (112, 174, 232), (218, 238, 252)
        for y in range(H):
            t = y / H
            if t < 0.55:
                u = t / 0.55
                col = tuple(int(top[i] + (mid[i] - top[i]) * u) for i in range(3))
            else:
                u = (t - 0.55) / 0.45
                col = tuple(int(mid[i] + (bot[i] - mid[i]) * u) for i in range(3))
            pygame.draw.line(bg, col, (0, y), (W, y))
        glow = pygame.Surface((340, 340), pygame.SRCALPHA)
        for r in range(170, 0, -5):
            pygame.draw.circle(glow, (255, 240, 185, int(115 * (1 - r / 170) ** 2) + 3), (170, 170), r)
        bg.blit(glow, (760, -55))
        pygame.draw.circle(bg, (255, 250, 222), (930, 115), 32)
        for col, base, amp, f1, f2, ph in [((120, 156, 200), H - 200, 86, 0.0055, 0.016, 1.2),
                                           ((92, 134, 172), H - 150, 68, 0.0085, 0.022, 3.1),
                                           ((72, 112, 142), H - 110, 48, 0.012, 0.029, 0.4)]:
            pts = [(0, H)]
            for x in range(0, W + 8, 8):
                pts.append((x, base - amp * (0.5 + 0.35 * math.sin(x * f1 + ph) + 0.15 * math.sin(x * f2 + ph * 2))))
            pts.append((W, H))
            pygame.draw.polygon(bg, col, pts)
        self.bg = bg
        cl = pygame.Surface((220, 90), pygame.SRCALPHA)
        for cx, cy, rx, ry in [(60, 55, 50, 26), (105, 40, 58, 32), (150, 55, 50, 26), (100, 62, 80, 22)]:
            pygame.draw.ellipse(cl, (255, 255, 255, 195), (cx - rx, cy - ry, rx * 2, ry * 2))
        self.cloud_img = cl

    # ------------------------------------------------ partida
    def start_battle(self, mode):
        self.mode = mode
        self.ai_set = {"cpu": {1}, "pvp": set(), "demo": {0, 1}}[mode]
        self.seed = random.randrange(10 ** 6)
        self.terrain = B.Terrain(self.seed)
        self.tanks = [B.Tank("Jugador 1", B.SPAWN_X[0], 1, BLUE),
                      B.Tank("CPU" if mode == "cpu" else "Jugador 2", B.SPAWN_X[1], -1, RED)]
        if mode == "demo":
            self.tanks[0].name = "CPU 1"
        for t in self.tanks:
            t.dy = self.terrain(t.x)
        self.turn = 0
        self.wind = random.uniform(-9, 9)
        self.params = B.battle_params(self.wind)
        self.power = 0.0
        self.last_power = None
        self.last_angle = None
        self.charging = False
        self.mouse_aiming = False
        self.shot = None
        self.last_shot = None
        self.shot_t = 0.0
        self.particles, self.texts = [], []
        self.crater_marks = []
        self.recoil = [0.0, 0.0]
        self.shake = self.flash = 0.0
        self.banner = None
        self.info = {}
        self.terrain_key = None
        self.winner = None
        self.begin_turn(first=True)

    def begin_turn(self, first=False):
        t = self.cur()
        t.move_left = MOVE_BUDGET
        self.power = 0.0
        self.charging = False
        self.mouse_aiming = False
        self.state = "aim"
        self.ai_wait, self.ai_plan = 1.1, None
        self.ai_rng = random.Random(self.seed + self.turn + int(self.wind * 100))
        self.set_banner(f"Turno de {t.name}", t.color, 1.4)

    def cur(self):
        return self.tanks[self.turn]

    def is_ai(self):
        return self.turn in self.ai_set

    def set_banner(self, s, color=(255, 255, 255), dur=1.6):
        self.banner = [s, color, dur, dur]

    def play(self, name):
        if self.snd:
            try:
                self.snd[name].play()
            except Exception:
                pass

    # ------------------------------------------------ acciones
    def move_tank(self, t, mv, dt):
        other = self.tanks[1 - self.turn]
        nx = max(3.0, min(B.WORLD_W - 3.0, t.x + mv * 4.0 * dt))
        if abs(nx - other.x) < 6.0 or abs(self.terrain.derivative(nx)) > 1.4:
            return
        t.move_left -= abs(nx - t.x)
        t.x = nx

    def aim_at_screen_pos(self, mx, my):
        t = self.cur()
        gx, gy = w2s(t.x, t.dy)
        sl = self.terrain.derivative(t.x)
        nrm = math.sqrt(1 + sl * sl)
        px, py = gx - sl / nrm * 26, gy - 1 / nrm * 26
        dx = (mx - px) * t.facing
        dy = py - my
        if dx <= 2:
            ang = 90.0 if dy >= 0 else 0.0
        else:
            ang = math.degrees(math.atan2(max(0.0, dy), dx))
        t.angle = max(0.0, min(90.0, ang))

    def fire(self):
        t = self.cur()
        p = max(8.0, self.power)
        self.charging = False
        self.mouse_aiming = False
        try:
            res = B.shoot(self.terrain, self.params, t, t.angle, p, integrator=self.integrator,
                          root_method=self.root_method, h=0.02, tanks=self.tanks, shooter_idx=self.turn)
        except ValueError as e:
            self.set_banner(f"Error: {e}", (255, 120, 120))
            return
        self.shot, self.last_shot, self.shot_t = res, res, 0.0
        self.last_power, self.last_angle = p, t.angle
        self.state = "fly"
        self.recoil[self.turn] = 1.0
        px, py = B.barrel_pivot(self.terrain, t)
        a = math.radians(t.angle)
        mx, my = w2s(px + t.facing * math.cos(a) * B.BARREL_L, py + math.sin(a) * B.BARREL_L)
        for _ in range(16):
            ang = random.uniform(0, 6.28)
            self.particles.append([mx, my, math.cos(ang) * 95, math.sin(ang) * 95, 0.3, 0.3,
                                   random.uniform(3, 7), random.choice([(255, 225, 130), (255, 150, 60)]), "fire"])
        self.flash = 0.05
        self.play("shot")

    def explode(self):
        res = self.shot
        ex, ey = res.points[-1][1], res.points[-1][2]
        if not res.impacts and res.hit_tank is None:
            self.set_banner("¡Fuera del mapa!", (255, 230, 150), 1.2)
            self.boom_t = 0.9
            self.state = "boom"
            return
        ex = max(0.0, min(B.WORLD_W, ex))
        im = res.impacts[0] if res.impacts else None
        self.info = {"t": res.points[-1][0], "iters": im.iterations if im else None,
                     "root": im.method if im else "(impacto directo)", "x": ex, "y": ey}
        dmg = B.explosion_damage(self.terrain, self.tanks, ex, ey, res.hit_tank)
        self.terrain.crater(ex)
        self.crater_marks.append(ex)
        self.spawn_explosion(*w2s(ex, ey))
        for k, d in dmg:
            tk = self.tanks[k]
            tk.hp = max(0, tk.hp - d)
            sx, sy = w2s(tk.x, self.terrain(tk.x) + 4)
            self.texts.append([sx, sy, f"-{d}", 1.4, 1.4])
        if res.hit_tank is not None:
            self.set_banner("¡IMPACTO DIRECTO!", GOLD, 1.5)
        self.boom_t = 1.4
        self.state = "boom"

    def spawn_explosion(self, sx, sy):
        for _ in range(52):
            a, sp = random.uniform(0, 6.28), random.uniform(40, 340)
            life = random.uniform(0.35, 0.85)
            self.particles.append([sx, sy, math.cos(a) * sp, math.sin(a) * sp, life, life, random.uniform(6, 17),
                                   random.choice([(255, 235, 140), (255, 170, 50), (240, 90, 30)]), "fire"])
        for _ in range(24):
            a, sp = random.uniform(0, 6.28), random.uniform(10, 90)
            life = random.uniform(0.9, 1.8)
            self.particles.append([sx, sy, math.cos(a) * sp, math.sin(a) * sp - 20, life, life,
                                   random.uniform(12, 26), (70, 70, 74), "smoke"])
        for _ in range(30):
            a, sp = random.uniform(-3.0, -0.15), random.uniform(120, 420)
            life = random.uniform(0.8, 1.5)
            self.particles.append([sx, sy, math.cos(a) * sp, math.sin(a) * sp, life, life, random.uniform(2, 4.5),
                                   random.choice([(110, 78, 50), (84, 58, 38), (140, 100, 62)]), "debris"])
        self.shake, self.flash = 14.0, 0.12
        self.play("boom")

    # ------------------------------------------------ actualización
    def update(self, dt):
        for c in self.clouds:
            c[0] = (c[0] + c[3] * dt) % (W + 260)
        for i in range(2):
            self.recoil[i] = max(0.0, self.recoil[i] - dt * 5.0)
        for t in self.tanks:
            t.dy += (self.terrain(t.x) - t.dy) * min(1.0, dt * 8)
        for p in self.particles:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[4] -= dt
            if p[8] == "debris":
                p[3] += 700 * dt
            elif p[8] == "fire":
                p[3] -= 40 * dt
            else:
                p[3] -= 25 * dt
        self.particles = [p for p in self.particles if p[4] > 0]
        for tx in self.texts:
            tx[1] -= 30 * dt
            tx[3] -= dt
        self.texts = [tx for tx in self.texts if tx[3] > 0]
        self.shake = max(0.0, self.shake - 40 * dt)
        self.flash = max(0.0, self.flash - dt)
        if self.banner:
            self.banner[2] -= dt
            if self.banner[2] <= 0:
                self.banner = None
        if self.state == "aim":
            if self.is_ai():
                self.update_ai(dt)
            else:
                self.update_human(dt)
        elif self.state == "fly":
            self.update_fly(dt)
        elif self.state == "boom":
            self.boom_t -= dt
            if self.boom_t <= 0:
                self.after_boom()

    def update_human(self, dt):
        k = pygame.key.get_pressed()
        t = self.cur()
        if k[pygame.K_UP] or k[pygame.K_w]:
            t.angle = min(90.0, t.angle + 42 * dt)
        if k[pygame.K_DOWN] or k[pygame.K_s]:
            t.angle = max(0.0, t.angle - 42 * dt)
        mv = (k[pygame.K_RIGHT] or k[pygame.K_d]) - (k[pygame.K_LEFT] or k[pygame.K_a])
        if mv and t.move_left > 0 and not self.charging:
            self.move_tank(t, mv, dt)
        if self.charging:
            self.power = min(100.0, self.power + 70 * dt)

    def update_ai(self, dt):
        t = self.cur()
        if self.ai_plan is None:
            self.ai_wait -= dt
            if self.ai_wait <= 0:
                self.ai_plan = B.ai_solve(self.terrain, self.params, t, self.tanks[1 - self.turn], self.ai_rng)
            return
        ang, pw = self.ai_plan
        if abs(t.angle - ang) > 0.8:
            t.angle += math.copysign(min(abs(ang - t.angle), 45 * dt), ang - t.angle)
        elif self.power < pw:
            self.power = min(pw, self.power + 75 * dt)
        else:
            self.fire()

    def point_at(self, tt):
        pts = self.shot.points
        if tt >= pts[-1][0]:
            return pts[-1]
        lo = 0
        while lo + 1 < len(pts) and pts[lo + 1][0] <= tt:
            lo += 1
        a, b = pts[lo], pts[lo + 1]
        d = b[0] - a[0]
        r = 0.0 if d <= 0 else (tt - a[0]) / d
        return tuple(a[i] + r * (b[i] - a[i]) for i in range(5))

    def update_fly(self, dt):
        self.shot_t += dt * 1.3
        cur = self.point_at(self.shot_t)
        sx, sy = w2s(cur[1], cur[2])
        self.particles.append([sx, sy, random.uniform(-8, 8), random.uniform(-8, 8), 0.7, 0.7,
                               random.uniform(4, 7), (205, 210, 220), "smoke"])
        if self.shot_t >= self.shot.points[-1][0]:
            self.explode()

    def after_boom(self):
        alive = [t for t in self.tanks if t.hp > 0]
        if len(alive) < 2:
            self.winner = alive[0].name if alive else None
            self.state = "over"
            return
        self.turn = 1 - self.turn
        self.wind = max(-10.0, min(10.0, self.wind + random.uniform(-4, 4)))
        self.params = B.battle_params(self.wind)
        self.begin_turn()

    # ------------------------------------------------ dibujo
    def refresh_terrain(self):
        key = (id(self.terrain), self.terrain.version)
        if key == self.terrain_key:
            return
        self.terrain_key = key
        pts = [(px, H - GROUND_OFF - self.terrain(px / SCALE) * SCALE) for px in range(0, W + 1, 2)]
        mask = pygame.Surface((W, H), pygame.SRCALPHA)
        pygame.draw.polygon(mask, (255, 255, 255, 255), pts + [(W, H), (0, H)])
        surf = self.dirt_tex.copy()
        surf.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        # Borde de tierra chamuscada en cráteres
        pygame.draw.lines(surf, (58, 40, 26), False, [(x, y + 6) for x, y in pts], 12)
        pygame.draw.lines(surf, (66, 142, 48), False, [(x, y + 2) for x, y in pts], 10)
        pygame.draw.lines(surf, (128, 212, 76), False, [(x, y - 1) for x, y in pts], 4)
        for cx in self.crater_marks:
            c_pts = [(px, H - GROUND_OFF - self.terrain(px / SCALE) * SCALE)
                     for px in range(max(0, int((cx - B.CRATER_R) * SCALE)),
                                     min(W + 1, int((cx + B.CRATER_R) * SCALE)), 2)]
            if len(c_pts) > 1:
                pygame.draw.lines(surf, (42, 34, 30), False, [(x, y + 1) for x, y in c_pts], 7)
        rng = random.Random(7)
        for x, y in pts[::3]:
            if any(abs(x / SCALE - cx) < B.CRATER_R * 0.85 for cx in self.crater_marks):
                continue
            h = rng.randint(3, 6)
            pygame.draw.line(surf, (104, 186, 66), (x, y - 1), (x + rng.randint(-2, 2), y - 1 - h), 1)
        self.terrain_surf = surf

    def sprite(self, tank):
        key = (tank.color, tank.facing)
        if key not in self.sprites:
            s = make_tank_sprite(tank.color)
            self.sprites[key] = pygame.transform.flip(s, True, False) if tank.facing < 0 else s
        return self.sprites[key]

    def draw_tank(self, idx, tank, active):
        c = self.canvas
        gx, gy = w2s(tank.x, tank.dy)
        sl = self.terrain.derivative(tank.x)
        nrm = math.sqrt(1 + sl * sl)
        nx, ny = -sl / nrm, 1 / nrm
        shadow = pygame.Surface((74, 16), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 75), (0, 0, 74, 16))
        c.blit(shadow, (gx - 37, gy - 5))
        if tank.hp > 0 and active and self.state == "aim":
            pulse = 0.5 + 0.5 * math.sin(pygame.time.get_ticks() / 220)
            aura = pygame.Surface((90, 26), pygame.SRCALPHA)
            pygame.draw.ellipse(aura, (*GOLD, int(55 + 45 * pulse)), (0, 0, 90, 26), 2)
            c.blit(aura, (gx - 45, gy - 10))
        rot = pygame.transform.rotate(self.sprite(tank), math.degrees(math.atan(sl)))
        c.blit(rot, rot.get_rect(center=(gx + nx * 18, gy - ny * 18)))
        px, py = gx + nx * 26, gy - ny * 26
        a = math.radians(tank.angle)
        rec = self.recoil[idx] * 5.0
        blen = 32.0 - rec
        ex, ey = px + tank.facing * math.cos(a) * blen, py - math.sin(a) * blen
        dark = tuple(int(v * 0.48) for v in tank.color)
        pygame.draw.line(c, (22, 24, 30), (px, py), (ex, ey), 10)
        pygame.draw.line(c, dark, (px, py), (ex, ey), 6)
        # Freno de boca en la punta del cañón
        mx, my = px + tank.facing * math.cos(a) * (blen + 2), py - math.sin(a) * (blen + 2)
        pygame.draw.circle(c, (34, 36, 44), (int(mx), int(my)), 5)
        pygame.draw.circle(c, tank.color, (int(px), int(py)), 6)
        if tank.hp > 0 and active and self.state == "aim":
            self.draw_aim_reticle(tank, px, py, ex, ey)
            bob = math.sin(pygame.time.get_ticks() / 180) * 4
            pygame.draw.polygon(c, (20, 20, 28), [(gx - 10, gy - 84 + bob), (gx + 10, gy - 84 + bob), (gx, gy - 67 + bob)])
            pygame.draw.polygon(c, GOLD, [(gx - 8, gy - 82 + bob), (gx + 8, gy - 82 + bob), (gx, gy - 69 + bob)])
        if tank.hp <= 0:
            text(c, self.f_sm, "KO", (gx, gy - 50), (255, 80, 80), center=True)

    def draw_aim_reticle(self, tank, px, py, ex, ey):
        """Dibuja sector de ángulo graduado, línea guía, mira táctica y vista previa parabólica."""
        fx = self.fx
        a = math.radians(tank.angle)
        dx, dy = tank.facing * math.cos(a), -math.sin(a)

        # Sector angular translúcido de 0° hasta el ángulo actual
        arc_r = 62
        wedge_pts = [(px, py)]
        steps = max(2, int(tank.angle / 3) + 1)
        for i in range(steps + 1):
            rad = math.radians(tank.angle * i / steps)
            wedge_pts.append((px + tank.facing * math.cos(rad) * arc_r, py - math.sin(rad) * arc_r))
        if len(wedge_pts) >= 3:
            pygame.draw.polygon(fx, (*tank.color, 36), wedge_pts)
            pygame.draw.lines(fx, (*GOLD, 160), False, wedge_pts[1:], 2)

        # Marcas graduadas cada 15 grados
        for deg in range(0, 91, 15):
            rad = math.radians(deg)
            r_in = arc_r - (7 if deg % 45 == 0 else 4)
            x0, y0 = px + tank.facing * math.cos(rad) * r_in, py - math.sin(rad) * r_in
            x1, y1 = px + tank.facing * math.cos(rad) * arc_r, py - math.sin(rad) * arc_r
            col = GOLD if abs(deg - tank.angle) < 4 else (225, 238, 255, 145)
            pygame.draw.line(fx, col, (x0, y0), (x1, y1), 2 if deg % 45 == 0 else 1)

        # Marca fantasma del último ángulo disparado
        if self.last_angle is not None:
            lrad = math.radians(self.last_angle)
            lx = px + tank.facing * math.cos(lrad) * (arc_r + 6)
            ly = py - math.sin(lrad) * (arc_r + 6)
            pygame.draw.circle(fx, (255, 255, 255, 150), (int(lx), int(ly)), 3)

        # Puntos guía desde la boca del cañón hasta la mira
        ret_dist = 108
        for step_d in (16, 34, 52, 70, 88):
            rx, ry = ex + dx * step_d, ey + dy * step_d
            alpha = int(225 - step_d * 1.4)
            pygame.draw.circle(fx, (255, 240, 150, alpha), (int(rx), int(ry)), 3)

        # Mira / Crosshair táctica en la punta del apuntador
        cx, cy = int(ex + dx * ret_dist), int(ey + dy * ret_dist)
        pygame.draw.circle(fx, (14, 18, 30, 150), (cx, cy), 16)
        pygame.draw.circle(fx, (255, 214, 90, 235), (cx, cy), 14, 2)
        pygame.draw.circle(fx, (110, 225, 255, 190), (cx, cy), 7, 1)
        pygame.draw.circle(fx, (255, 255, 255, 245), (cx, cy), 2)
        for ox, oy in ((19, 0), (-19, 0), (0, 19), (0, -19)):
            pygame.draw.line(fx, (255, 214, 90, 235), (cx + ox * 0.55, cy + oy * 0.55), (cx + ox, cy + oy), 2)

        # Etiqueta compacta junto a la mira
        badge = f"{tank.angle:.0f}° | {self.power:.0f}%" if self.charging else f"{tank.angle:.0f}°"
        bw = 74 if self.charging else 40
        bx = cx + 20 if tank.facing > 0 else cx - 20 - bw
        by = cy - 12
        draw_glass_rect(fx, (bx, by, bw, 22), fill=(12, 16, 28, 200), border=(255, 214, 90, 150), radius=6)
        text(fx, self.f_xs, badge, (bx + bw // 2, by + 11), GOLD, center=True, shadow=False)

        # Vista previa parabólica (con viento) al cargar potencia
        if self.charging and self.power > 2.0:
            v0 = B.power_to_speed(max(8.0, self.power))
            wx, wy = B.barrel_pivot(self.terrain, tank)
            wx += tank.facing * math.cos(a) * B.BARREL_L
            wy += math.sin(a) * B.BARREL_L
            vx0, vy0 = tank.facing * v0 * math.cos(a), v0 * math.sin(a)
            for i in range(1, 11):
                tt = i * 0.065
                px_w = wx + vx0 * tt + 0.5 * self.params.wind_x * self.params.k * 10.0 * tt * tt
                py_w = wy + vy0 * tt - 0.5 * self.params.g * tt * tt
                sx, sy = w2s(px_w, py_w)
                pygame.draw.circle(fx, (110, 225, 255, max(45, 235 - i * 20)), (int(sx), int(sy)), 4 if i < 5 else 3)

    def draw_world(self):
        c = self.canvas
        c.blit(self.bg, (0, 0))
        for x, y, s, _ in self.clouds:
            img = pygame.transform.rotozoom(self.cloud_img, 0, s)
            c.blit(img, (x - 220, y))
        self.refresh_terrain()
        c.blit(self.terrain_surf, (0, 0))
        self.fx.fill((0, 0, 0, 0))
        if self.show_num:
            for nx, ny in zip(self.terrain.xs, self.terrain.ys):
                sx, sy = w2s(nx, ny)
                pygame.draw.polygon(self.fx, (110, 225, 255, 220), [(sx, sy - 5), (sx + 4, sy), (sx, sy + 5), (sx - 4, sy)])
                pygame.draw.polygon(self.fx, (15, 22, 36, 230), [(sx, sy - 5), (sx + 4, sy), (sx, sy + 5), (sx - 4, sy)], 1)
        if self.last_shot and len(self.last_shot.points) > 2 and self.state == "aim":
            pts = [w2s(p[1], p[2]) for p in self.last_shot.points[::3]]
            for sx, sy in pts:
                if 0 <= sy <= H:
                    pygame.draw.circle(self.fx, (255, 255, 255, 75), (int(sx), int(sy)), 2)
            lx, ly = w2s(self.last_shot.points[-1][1], self.last_shot.points[-1][2])
            pygame.draw.line(self.fx, (255, 110, 90, 185), (lx - 6, ly - 6), (lx + 6, ly + 6), 2)
            pygame.draw.line(self.fx, (255, 110, 90, 185), (lx - 6, ly + 6), (lx + 6, ly - 6), 2)
        for k, t in enumerate(self.tanks):
            self.draw_tank(k, t, k == self.turn)
        for p in self.particles:
            fr = max(0.0, p[4] / p[5])
            if p[8] == "fire":
                pygame.draw.circle(self.fx, (*p[7], int(255 * fr)), (int(p[0]), int(p[1])), max(1, int(p[6] * (0.4 + fr))))
            elif p[8] == "smoke":
                pygame.draw.circle(self.fx, (*p[7], int(120 * fr)), (int(p[0]), int(p[1])), int(p[6] * (1.6 - fr)))
            else:
                pygame.draw.circle(self.fx, (*p[7], 255), (int(p[0]), int(p[1])), max(1, int(p[6])))
        if self.state == "fly" and self.shot:
            cur = self.point_at(self.shot_t)
            sx, sy = w2s(cur[1], cur[2])
            if sy < 0:
                pygame.draw.polygon(self.fx, (255, 255, 255, 230), [(sx - 8, 14), (sx + 8, 14), (sx, 2)])
                text(self.fx, self.f_xs, f"{cur[2]:.0f} m", (sx + 14, 2), shadow=False)
            else:
                pygame.draw.circle(self.fx, (255, 200, 80, 75), (int(sx), int(sy)), 18)
                pygame.draw.circle(self.fx, (255, 220, 120, 255), (int(sx), int(sy)), 7)
                pygame.draw.circle(self.fx, (255, 255, 255, 255), (int(sx - 2), int(sy - 2)), 3)
        c.blit(self.fx, (0, 0))

    def draw_hp(self, x, y, w, tank, right=False):
        draw_glass_rect(self.screen, (x - 10, y - 4, w + 20, 52), border=(*tank.color, 130), radius=10)
        text(self.screen, self.f_sm, tank.name, (x + w, y) if right else (x, y), tank.color, right=right)
        pygame.draw.rect(self.screen, (18, 22, 32), (x - 2, y + 21, w + 4, 20), border_radius=6)
        r = tank.hp / 100
        col = (76, 214, 108) if r > 0.5 else (244, 198, 58) if r > 0.25 else (234, 72, 62)
        if r > 0:
            pygame.draw.rect(self.screen, col, (x, y + 23, int(w * r), 16), border_radius=5)
            pygame.draw.rect(self.screen, (255, 255, 255, 60), (x + 2, y + 24, max(0, int(w * r) - 4), 4), border_radius=3)
        text(self.screen, self.f_xs, f"{tank.hp} HP", (x + w // 2, y + 31), center=True)

    def draw_hud(self):
        s = self.screen
        self.draw_hp(18, 10, 275, self.tanks[0])
        self.draw_hp(W - 18 - 275, 10, 275, self.tanks[1], right=True)
        cx = W // 2
        draw_glass_rect(s, (cx - 115, 6, 230, 54), border=(160, 200, 245, 110), radius=12)
        text(s, self.f_xs, "VIENTO", (cx, 14), (185, 210, 240), center=True, shadow=False)
        L = self.wind / 10 * 78
        pygame.draw.line(s, (60, 72, 96), (cx - 78, 33), (cx + 78, 33), 4)
        pygame.draw.line(s, CYAN, (cx, 33), (cx + L, 33), 5)
        if abs(L) > 4:
            d = 1 if L > 0 else -1
            pygame.draw.polygon(s, GOLD, [(cx + L + 9 * d, 33), (cx + L, 26), (cx + L, 40)])
        dir_lbl = "→" if self.wind > 0.2 else ("←" if self.wind < -0.2 else "•")
        text(s, self.f_sm, f"{dir_lbl} {abs(self.wind):.1f} m/s", (cx, 48), center=True)

        self.hud_buttons = []
        if self.state in ("aim", "fly", "boom"):
            t = self.cur()
            draw_glass_rect(s, (10, H - 68, W - 20, 58), fill=(10, 14, 26, 210), border=(255, 255, 255, 40), radius=12)
            # Dial de ángulo + barra de movimiento
            mv = t.move_left / MOVE_BUDGET
            text(s, self.f_xs, "MOV", (22, H - 60), (185, 210, 235), shadow=False)
            pygame.draw.rect(s, (26, 32, 46), (22, H - 40, 106, 16), border_radius=5)
            pygame.draw.rect(s, (100, 175, 245), (24, H - 38, int(102 * mv), 12), border_radius=4)

            ang_cx, ang_cy = 175, H - 24
            pygame.draw.arc(s, (120, 145, 180), (ang_cx - 24, ang_cy - 24, 48, 48), 0, math.pi, 2)
            arad = math.radians(t.angle)
            pygame.draw.line(s, GOLD, (ang_cx, ang_cy),
                             (ang_cx + t.facing * math.cos(arad) * 21, ang_cy - math.sin(arad) * 21), 3)
            pygame.draw.circle(s, CYAN, (ang_cx, ang_cy), 3)
            text(s, self.f_mid, f"{t.angle:.0f}°", (206, H - 44), CYAN)

            # Barra de potencia
            gx, gy = cx - 220, H - 42
            text(s, self.f_xs, "POTENCIA", (gx + 187, gy - 18), (220, 230, 245), center=True, shadow=False)
            pygame.draw.rect(s, (22, 26, 38), (gx - 4, gy - 4, 382, 30), border_radius=7)
            n = int(self.power / 4)
            for i in range(25):
                col = (int(60 + 195 * i / 24), int(220 - 150 * i / 24), 60)
                rect = (gx + i * 15 + 2, gy, 12, 22)
                pygame.draw.rect(s, col if i < n else (46, 52, 66), rect, border_radius=2)
            if self.last_power:
                lpx = gx + self.last_power / 100 * 375 + 2
                pygame.draw.line(s, (255, 255, 255), (lpx, gy - 4), (lpx, gy + 26), 2)
            text(s, self.f_mid, f"{self.power:.0f}%", (gx + 388, gy - 2), GOLD)

            # Botones rápidos interactivos a la derecha
            pills = [
                ("F1 Panel", "f1", self.show_num),
                (f"I: {self.integrator.upper()}", "int", False),
                (f"R: {self.root_method[:4]}", "root", False),
                ("C CSV", "csv", False),
                ("P PNG", "png", False),
            ]
            bx = W - 26
            for label, action, active in reversed(pills):
                pw = max(56, len(label) * 7 + 16)
                bx -= pw + 6
                rect = pygame.Rect(bx, H - 52, pw, 26)
                fill = (42, 86, 150, 220) if active else (26, 32, 48, 210)
                brd = GOLD if active else (130, 160, 210, 120)
                draw_glass_rect(s, rect, fill=fill, border=brd, radius=6)
                text(s, self.f_xs, label, rect.center, GOLD if active else (225, 235, 250), center=True, shadow=False)
                self.hud_buttons.append((rect, action))

        if self.show_num:
            self.draw_numerics()
        if self.banner:
            txt, col, left, tot = self.banner
            a = min(1.0, left / 0.4, (tot - left) / 0.15 + 0.2)
            img = self.f_big.render(txt, True, col)
            img.set_alpha(int(255 * max(0, a)))
            sh = self.f_big.render(txt, True, (0, 0, 0))
            sh.set_alpha(int(200 * max(0, a)))
            r = img.get_rect(center=(W // 2, 124))
            s.blit(sh, r.move(3, 3))
            s.blit(img, r)
        for x, y, t, left, tot in self.texts:
            im = self.f_big.render(t, True, (255, 90, 70))
            im.set_alpha(int(255 * min(1, left / 0.5)))
            s.blit(im, im.get_rect(center=(x, y)))
        if self.flash > 0:
            fl = pygame.Surface((W, H))
            fl.fill((255, 245, 210))
            fl.set_alpha(int(150 * self.flash / 0.12))
            s.blit(fl, (0, 0))

    def draw_numerics(self):
        s = self.screen
        draw_glass_rect(s, (W - 328, 72, 314, 206), fill=(10, 14, 26, 215), border=(255, 214, 90, 160), radius=10)
        i = self.info
        lines = [("PANEL NUMÉRICO (Nodos spline visibles)", GOLD),
                 (f"Terreno: spline cúbico C², {len(self.terrain.xs)} nodos", None),
                 (f"Cráteres aplicados: {self.terrain.version}", None),
                 (f"Integrador [I]: {self.integrator.upper()}  (h = 0.02 s)", None),
                 (f"Raíz [R]: {self.root_method}", None),
                 (f"Viento: {self.wind:+.2f} m/s   k = 0.003", None)]
        if i:
            lines += [(f"Último impacto: x={i['x']:.2f} m  y={i['y']:.2f} m", CYAN),
                      (f"  Tiempo vuelo t = {i['t']:.4f} s", None),
                      (f"  Iteraciones raíz: {i['iters']} ({i['root']})", None)]
        for n, (ln, col) in enumerate(lines):
            text(s, self.f_xs, ln, (W - 314, 82 + n * 21), col or (225, 235, 250))

    def draw_menu(self):
        s = self.screen
        dim = pygame.Surface((W, H), pygame.SRCALPHA)
        dim.fill((8, 12, 24, 165))
        s.blit(dim, (0, 0))
        text(s, self.f_title, "GUNBOUND", (W // 2, 126), GOLD, center=True)
        text(s, self.f_big, "NUMÉRICO", (W // 2, 194), (235, 240, 250), center=True)
        text(s, self.f_sm, "Splines cúbicos C²  ·  Runge-Kutta 4  ·  Búsqueda de raíces", (W // 2, 242), CYAN, center=True)
        self.menu_buttons = []
        mx, my = pygame.mouse.get_pos()
        for n, (k, lab, act) in enumerate([("1", "Jugador vs CPU", "cpu"),
                                           ("2", "Dos jugadores (mismo teclado)", "pvp"),
                                           ("ESC", "Salir", "quit")]):
            y = 322 + n * 58
            rect = pygame.Rect(W // 2 - 230, y - 22, 460, 46)
            hov = rect.collidepoint(mx, my)
            draw_glass_rect(s, rect, fill=(44, 62, 102, 225) if hov else (26, 36, 62, 210),
                            border=GOLD if hov else (255, 214, 90, 170), radius=10)
            text(s, self.f_mid, f"[{k}]  {lab}", (W // 2, y), GOLD if hov else (255, 255, 255), center=True)
            self.menu_buttons.append((rect, act))
        text(s, self.f_xs, "← → mover   ↑ ↓ / Mouse: apuntar   ESPACIO: mantener = potencia, soltar = disparar   F1: panel numérico",
             (W // 2, H - 36), (205, 220, 242), center=True)

    def draw_over(self):
        s = self.screen
        dim = pygame.Surface((W, H), pygame.SRCALPHA)
        dim.fill((8, 12, 24, 140))
        s.blit(dim, (0, 0))
        msg = f"¡{self.winner} GANA!" if self.winner else "¡EMPATE!"
        text(s, self.f_title, msg, (W // 2, 246), GOLD, center=True)
        text(s, self.f_mid, "ENTER: revancha     ESC: menú", (W // 2, 326), center=True)

    def render(self):
        self.draw_world()
        self.screen.fill((0, 0, 0))
        off = (random.uniform(-self.shake, self.shake), random.uniform(-self.shake, self.shake)) if self.shake > 0.5 else (0, 0)
        self.screen.blit(self.canvas, off)
        if self.state == "menu":
            self.draw_menu()
            return
        self.draw_hud()
        if self.state == "over":
            self.draw_over()

    # ------------------------------------------------ eventos
    def _trigger_hud_action(self, act):
        if act == "f1":
            self.show_num = not self.show_num
        elif act == "int":
            names = ["rk4", "euler", "verlet"]
            self.integrator = names[(names.index(self.integrator) + 1) % 3]
        elif act == "root":
            names = ["bisection", "newton", "secant"]
            self.root_method = names[(names.index(self.root_method) + 1) % 3]
        elif act == "csv":
            self.export_csv()
        elif act == "png":
            self.save_png()

    def handle(self, ev):
        if ev.type == pygame.QUIT:
            return False
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            if self.state == "menu":
                for rect, act in self.menu_buttons:
                    if rect.collidepoint(ev.pos):
                        if act == "quit":
                            return False
                        self.start_battle(act)
                        return True
            else:
                for rect, act in self.hud_buttons:
                    if rect.collidepoint(ev.pos):
                        self._trigger_hud_action(act)
                        return True
                if self.state == "aim" and not self.is_ai() and ev.pos[1] < H - 70:
                    self.mouse_aiming = True
                    self.aim_at_screen_pos(*ev.pos)
        if ev.type == pygame.MOUSEMOTION and self.mouse_aiming and self.state == "aim" and not self.is_ai():
            self.aim_at_screen_pos(*ev.pos)
        if ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
            self.mouse_aiming = False
        if ev.type == pygame.KEYDOWN:
            k = ev.key
            if self.state == "menu":
                if k == pygame.K_1:
                    self.start_battle("cpu")
                elif k == pygame.K_2:
                    self.start_battle("pvp")
                elif k == pygame.K_ESCAPE:
                    return False
                return True
            if k == pygame.K_ESCAPE:
                self.state = "menu"
            elif k == pygame.K_F1:
                self._trigger_hud_action("f1")
            elif k == pygame.K_c:
                self._trigger_hud_action("csv")
            elif k == pygame.K_p:
                self._trigger_hud_action("png")
            elif self.state == "over" and k == pygame.K_RETURN:
                self.start_battle(self.mode)
            elif self.state == "aim" and not self.is_ai():
                if k == pygame.K_SPACE and not self.charging:
                    self.charging, self.power = True, 0.0
                elif k == pygame.K_i:
                    self._trigger_hud_action("int")
                elif k == pygame.K_r:
                    self._trigger_hud_action("root")
        if ev.type == pygame.KEYUP and ev.key == pygame.K_SPACE:
            if self.state == "aim" and self.charging and not self.is_ai():
                self.fire()
        return True

    def export_csv(self):
        """Exporta la trayectoria del último disparo a exports/ en formato CSV."""
        if not self.last_shot or not self.last_shot.points:
            self.set_banner("Primero realiza un disparo", (255, 220, 120), 1.4)
            return
        os.makedirs(EXPORT_DIR, exist_ok=True)
        path = os.path.join(EXPORT_DIR, f"trayectoria_juego_{int(time.time())}.csv")
        with open(path, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["t", "x", "y", "vx", "vy"])
            w.writerows(self.last_shot.points)
        self.set_banner(f"CSV guardado: exports/{os.path.basename(path)}", (140, 240, 160), 1.8)

    def save_png(self):
        """Guarda una captura de pantalla del juego en exports/ en formato PNG."""
        os.makedirs(EXPORT_DIR, exist_ok=True)
        path = os.path.join(EXPORT_DIR, f"captura_juego_{int(time.time())}.png")
        pygame.image.save(self.screen, path)
        self.set_banner(f"PNG guardado: exports/{os.path.basename(path)}", (140, 240, 160), 1.8)

    def run(self):
        running = True
        while running:
            dt = min(self.clock.tick(60) / 1000.0, 0.05)
            for ev in pygame.event.get():
                running = self.handle(ev) and running
            self.update(dt)
            self.render()
            pygame.display.flip()
        pygame.quit()


def run():
    Game().run()
