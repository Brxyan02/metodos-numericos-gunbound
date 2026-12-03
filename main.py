"""Punto de entrada.
  python main.py          -> Gunbound Numérico (juego)
  python main.py --lab    -> laboratorio con sliders (análisis numérico)
"""
import sys

if __name__ == "__main__":
    if "--lab" in sys.argv:
        from src.ui.game import run
    else:
        from src.ui.gunbound import run
    run()
