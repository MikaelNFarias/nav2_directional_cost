"""Testes do campo dos corredores (Secao 4.6, passos 1 a 3) com grades sinteticas."""
import math

import numpy as np
import pytest

from directional_cost_core.field import Grid, corridor_field, read_pgm_size, smoothstep
from directional_cost_core.rules import CorridorRule

RES = 0.05
GRID = Grid(0.0, 0.0, RES, 80, 40)          # 4 m x 2 m
BETA = 0.2
BETA_C = 0.2


def cell(x, y, grid=GRID):
    """Indices (j, i) da celula que contem o ponto (x, y)."""
    return int((y - grid.origin_y) / grid.resolution), int((x - grid.origin_x) / grid.resolution)


def one_way(p0=(0.5, 1.0), p1=(3.5, 1.0), width=1.0, kappa0=1.0, name='U'):
    return CorridorRule(name, 'mao_unica', p0, p1, width, kappa0)


def two_way(p0=(0.5, 1.0), p1=(3.5, 1.0), width=1.0, kappa0=1.0, name='D'):
    return CorridorRule(name, 'mao_dupla', p0, p1, width, kappa0)


def check_invariants(kappa, e):
    assert kappa.shape == (GRID.height, GRID.width) and e.shape == kappa.shape + (2,)
    assert kappa.min() >= 0.0 and kappa.max() <= 1.0 + 1e-12
    on = kappa > 0
    np.testing.assert_allclose(np.linalg.norm(e[on], axis=-1), 1.0, rtol=1e-12)
    np.testing.assert_array_equal(e[~on], 0.0)


# --- s(x) e grade -----------------------------------------------------------------------

def test_smoothstep():
    x = np.linspace(0.0, 1.0, 101)
    np.testing.assert_allclose(smoothstep(x), 3 * x ** 2 - 2 * x ** 3)
    np.testing.assert_array_equal(smoothstep([1.0, 1.5, 10.0]), 1.0)
    np.testing.assert_array_equal(smoothstep([0.0, -1.0]), 0.0)
    assert np.all(np.diff(smoothstep(x)) >= 0)


def test_centros_das_celulas():
    X, Y = GRID.cell_centers()
    assert X.shape == (40, 80)
    assert X[0, 0] == pytest.approx(0.025) and Y[0, 0] == pytest.approx(0.025)
    assert X[0, -1] == pytest.approx(3.975) and Y[-1, 0] == pytest.approx(1.975)   # linha 0 = menor y


def test_grade_a_partir_do_yaml_do_mapa(tmp_path):
    (tmp_path / 'm.pgm').write_bytes(b'P5\n# comentario\n7 3\n255\n' + bytes(21))
    (tmp_path / 'm.yaml').write_text('image: m.pgm\nresolution: 0.1\norigin: [-1.0, 2.0, 0.0]\n'
                                     'negate: 0\noccupied_thresh: 0.65\nfree_thresh: 0.196\n')
    g = Grid.from_map_yaml(str(tmp_path / 'm.yaml'))
    assert g == Grid(-1.0, 2.0, 0.1, 7, 3)
    assert read_pgm_size(str(tmp_path / 'm.pgm')) == (7, 3)


# --- mao unica ----------------------------------------------------------------------------

def test_mao_unica():
    kappa, e = corridor_field(GRID, [one_way()], BETA, BETA_C)
    check_invariants(kappa, e)
    j, i = cell(2.0, 1.0)                                   # miolo: kappa = kappa0, e = +x
    assert kappa[j, i] == pytest.approx(1.0)
    np.testing.assert_allclose(e[j, i], [1.0, 0.0])
    j, i = cell(2.0, 0.55)                                  # centro em y = 0.575: d_b = 0.075
    assert kappa[j, i] == pytest.approx(float(smoothstep(0.075 / BETA)))
    j, i = cell(0.52, 1.0)                                  # perto da ponta: centro x = 0.525, d_b = 0.025
    assert kappa[j, i] == pytest.approx(float(smoothstep(0.025 / BETA)))
    for x, y in ((2.0, 0.47), (2.0, 1.53), (0.45, 1.0), (3.55, 1.0), (0.1, 0.1)):   # fora
        j, i = cell(x, y)
        assert kappa[j, i] == 0.0
        np.testing.assert_array_equal(e[j, i], 0.0)
    on = kappa > 0
    np.testing.assert_allclose(e[on], np.tile([1.0, 0.0], (on.sum(), 1)))      # e = t em todo o corredor


def test_mao_unica_sentido_segue_a_ordem_dos_pontos():
    kappa, e = corridor_field(GRID, [one_way((3.5, 1.0), (0.5, 1.0))], BETA, BETA_C)
    on = kappa > 0
    np.testing.assert_allclose(e[on], np.tile([-1.0, 0.0], (on.sum(), 1)))


def test_mao_unica_diagonal():
    th = math.radians(30.0)
    p0 = (0.8, 0.3)
    p1 = (p0[0] + 2.4 * math.cos(th), p0[1] + 2.4 * math.sin(th))
    kappa, e = corridor_field(GRID, [one_way(p0, p1, width=0.6)], BETA, BETA_C)
    check_invariants(kappa, e)
    on = kappa > 0
    assert on.sum() > 100
    np.testing.assert_allclose(e[on], np.tile([math.cos(th), math.sin(th)], (on.sum(), 1)), atol=1e-12)
    mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
    j, i = cell(*mid)
    assert kappa[j, i] == pytest.approx(1.0, abs=1e-9)


def test_kappa0_escala():
    k1, _ = corridor_field(GRID, [one_way(kappa0=1.0)], BETA, BETA_C)
    k2, _ = corridor_field(GRID, [one_way(kappa0=0.4)], BETA, BETA_C)
    np.testing.assert_allclose(k2, 0.4 * k1)


# --- mao dupla ----------------------------------------------------------------------------

def test_mao_dupla():
    kappa, e = corridor_field(GRID, [two_way()], BETA, BETA_C)
    check_invariants(kappa, e)
    X, Y = GRID.cell_centers()
    on = kappa > 0
    np.testing.assert_allclose(e[on & (Y < 1.0)], np.tile([1.0, 0.0], ((on & (Y < 1.0)).sum(), 1)))   # direita: +t
    np.testing.assert_allclose(e[on & (Y > 1.0)], np.tile([-1.0, 0.0], ((on & (Y > 1.0)).sum(), 1)))  # esquerda: -t
    j, i = cell(2.0, 1.01)                                 # centro y = 1.025: |d_c| = 0.025
    assert kappa[j, i] == pytest.approx(float(smoothstep(0.025 / BETA_C)))
    j, i = cell(2.0, 1.26)                                 # y = 1.275: |d_c| = 0.275, d_b = 0.225
    assert kappa[j, i] == pytest.approx(1.0)
    j, i = cell(2.0, 1.36)                                 # y = 1.375: d_b = 0.125, |d_c| = 0.375
    assert kappa[j, i] == pytest.approx(float(smoothstep(0.125 / BETA)))
    j, i = cell(2.0, 0.71)                                 # y = 0.725 (simetrico): d_b = 0.225, |d_c| = 0.275
    assert kappa[j, i] == pytest.approx(1.0)


def test_mao_dupla_invertida_troca_os_lados():
    k1, e1 = corridor_field(GRID, [two_way()], BETA, BETA_C)
    k2, e2 = corridor_field(GRID, [two_way((3.5, 1.0), (0.5, 1.0))], BETA, BETA_C)
    np.testing.assert_allclose(k1, k2, atol=1e-12)
    np.testing.assert_allclose(e1, e2, atol=1e-12)          # +x ao sul e -x ao norte nos dois casos


# --- sobreposicao -------------------------------------------------------------------------

def test_sobreposicao_perpendicular_limita_a_1():
    h = one_way((0.5, 1.0), (3.5, 1.0), width=1.0, name='H')
    v = one_way((2.0, 0.0), (2.0, 2.0), width=1.0, name='V')
    kappa, e = corridor_field(GRID, [h, v], BETA, BETA_C)
    check_invariants(kappa, e)
    j, i = cell(2.0, 1.0)                                  # cruzamento: soma (1, 1), limitada a 1
    assert kappa[j, i] == pytest.approx(1.0)
    np.testing.assert_allclose(e[j, i], [math.sqrt(0.5), math.sqrt(0.5)])
    j, i = cell(1.0, 1.0)                                  # so o horizontal
    np.testing.assert_allclose(e[j, i], [1.0, 0.0])
    j, i = cell(2.0, 0.2)                                  # so o vertical (y = 0.225)
    np.testing.assert_allclose(e[j, i], [0.0, 1.0])


def test_sobreposicao_soma_ate_1():
    a = one_way(kappa0=0.3, name='a')
    b = one_way(kappa0=0.3, name='b')
    c = one_way(kappa0=0.6, name='c')
    k2, _ = corridor_field(GRID, [a, b], BETA, BETA_C)
    k1, _ = corridor_field(GRID, [one_way(kappa0=0.6)], BETA, BETA_C)
    np.testing.assert_allclose(k2, k1, atol=1e-12)          # 0.3 + 0.3 = 0.6
    k3, _ = corridor_field(GRID, [a, b, c], BETA, BETA_C)
    j, i = cell(2.0, 1.0)
    assert k3[j, i] == pytest.approx(1.0)                   # 1.2 limitado a 1


def test_sobreposicao_oposta_se_anula():
    kappa, e = corridor_field(GRID, [one_way(name='ida'), one_way((3.5, 1.0), (0.5, 1.0), name='volta')],
                              BETA, BETA_C)
    np.testing.assert_allclose(kappa, 0.0, atol=1e-12)
    np.testing.assert_array_equal(e, 0.0)


def test_sem_regras():
    kappa, e = corridor_field(GRID, [], BETA, BETA_C)
    np.testing.assert_array_equal(kappa, 0.0)
    np.testing.assert_array_equal(e, 0.0)


def test_parametros_invalidos():
    with pytest.raises(ValueError):
        corridor_field(GRID, [one_way()], 0.0, BETA_C)
    with pytest.raises(ValueError):
        Grid(0.0, 0.0, 0.0, 10, 10)
    with pytest.raises(ValueError):
        CorridorRule('x', 'contramao', (0, 0), (1, 0), 1.0)
    with pytest.raises(ValueError):
        CorridorRule('x', 'mao_unica', (0, 0), (0, 0), 1.0)
    with pytest.raises(ValueError):
        CorridorRule('x', 'mao_unica', (0, 0), (1, 0), 1.0, kappa0=1.5)
