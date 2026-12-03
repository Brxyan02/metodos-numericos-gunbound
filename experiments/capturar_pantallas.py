"""Genera capturas de pantalla del juego (con apuntador) y del modo laboratorio en docs/img/."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
IMG_DIR = os.path.join(ROOT, "docs", "img")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
from src.ui.gunbound import Game as BattleGame
from src.ui.game import Game as LabGame


def main():
    os.makedirs(IMG_DIR, exist_ok=True)

    # 1. Modo juego con apuntador, rastro previo, crater y panel numerico
    g = BattleGame()
    g.start_battle("pvp")
    g.show_num = True
    g.tanks[0].angle = 48.0
    g.power = 64.0
    g.fire()
    g.shot_t = g.shot.points[-1][0]
    g.explode()
    g.after_boom()

    g.turn = 0
    g.begin_turn()
    g.charging = True
    g.power = 58.0
    g.tanks[0].angle = 52.0
    g.banner = None
    g.flash = 0.0
    g.shake = 0.0
    g.render()
    pygame.image.save(g.screen, os.path.join(IMG_DIR, "captura_juego_apuntador.png"))
    pygame.quit()

    # 2. Modo laboratorio comparando RK4 vs Euler (h = 0.15)
    app = LabGame()
    app.sliders["h"].value = 0.15
    app.launch()
    app.anim_t = app.result.points[-1][0]
    app.message = "Comparacion numerica: RK4 frente a Euler (h=0.15 s)"
    app.render()
    pygame.image.save(app.screen, os.path.join(IMG_DIR, "captura_lab.png"))
    pygame.quit()
    print(f"Capturas guardadas en {IMG_DIR}")


if __name__ == "__main__":
    main()
