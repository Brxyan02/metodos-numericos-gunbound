"""Pruebas del modo Gunbound: terreno destruible, disparo y CPU."""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pytest
from src.models import battle as B


def _tanks():
    return [B.Tank("a", B.SPAWN_X[0], 1, (0, 0, 255)), B.Tank("b", B.SPAWN_X[1], -1, (255, 0, 0))]


def test_terreno_en_rango_y_plataformas():
    for seed in range(20):
        t = B.Terrain(seed)
        assert all(B.MIN_H <= y <= 31 for y in t.ys)
        for sx in B.SPAWN_X:
            assert abs(t.derivative(sx)) < 0.6  # zona de aparición casi plana


def test_crater_baja_el_terreno_y_mantiene_el_spline():
    t = B.Terrain(1)
    antes = t(60.0)
    t.crater(60.0)
    assert t(60.0) < antes - 1.0
    assert t(0.0) == pytest.approx(B.Terrain(1)(0.0), abs=0.2)  # lejos no cambia
    assert t.version == 1
    assert min(t.ys) >= B.MIN_H


def test_disparo_termina_en_el_terreno():
    t, tk = B.Terrain(2), _tanks()
    r = B.shoot(t, B.battle_params(0.0), tk[0], 45, 60)
    assert r.impacts and r.impacts[0].y == pytest.approx(t(r.impacts[0].x), abs=1e-6)


def test_viento_desplaza_el_impacto():
    t, tk = B.Terrain(2), _tanks()
    a = B.shoot(t, B.battle_params(-8), tk[0], 45, 60).range_x
    b = B.shoot(t, B.battle_params(8), tk[0], 45, 60).range_x
    assert b > a + 3


def test_impacto_directo_corta_la_trayectoria():
    t, tk = B.Terrain(3), _tanks()
    p = B.battle_params(0.0)
    best = min(((abs(B.shoot(t, p, tk[0], 45, pw).range_x - tk[1].x), pw) for pw in range(30, 101)))
    r = B.shoot(t, p, tk[0], 45, best[1], tanks=tk, shooter_idx=0)
    assert r.hit_tank in (None, 1)


def test_ia_acierta_cerca_sin_ruido():
    t, tk = B.Terrain(4), _tanks()
    p = B.battle_params(3.0)
    ang, pw = B.ai_solve(t, p, tk[1], tk[0], random.Random(0), noise=False)
    r = B.shoot(t, p, tk[1], ang, pw)
    assert abs(r.range_x - tk[0].x) < 3.0


def test_dano_decrece_con_la_distancia():
    t, tk = B.Terrain(5), _tanks()
    cy = t(tk[0].x) + 2.0
    cerca = dict(B.explosion_damage(t, tk, tk[0].x + 1, cy)).get(0, 0)
    lejos = dict(B.explosion_damage(t, tk, tk[0].x + 5, cy)).get(0, 0)
    assert cerca > lejos > 0
    assert B.explosion_damage(t, tk, 60.0, 10.0) == []
