"""Testes do perfil das rampas e da inclinacao na grade (Secoes 4.5 e 4.6)."""
import math

import numpy as np
import pytest
import yaml

from directional_cost_core.field import Grid
from directional_cost_core.ramp_profile import (RampProfile, RampProfileError, load_ramp_profiles,
                                                ramp_slope_field)

# Copia das rampas de directional_cost_bringup/config/warehouse_spec.yaml (o nucleo nao le
# arquivos de outro pacote nos testes; a conferencia com o arquivo real e feita pelo script
# plot_ramp_slope.py).
BUMP_C = dict(name='bump_C', axis='x', along=[6.0, 9.2], across=[6.5, 7.9], height=0.10,
              slope_start_deg=10.0, slope_end_deg=5.0, transition_length=0.5)
RAMP_EAST = dict(name='ramp_east', axis='y', along=[2.4, 5.6], across=[12.35, 13.55], height=0.10,
                 slope_start_deg=6.0, slope_end_deg=6.0, transition_length=0.5)
GRID = Grid(0.0, 0.0, 0.05, 300, 160)          # mesma grade do mapa do armazem
TAN15 = math.tan(math.radians(15.0))


def sections(p):
    """Trechos do perfil: (nome, u_inicio, u_fim, inclinacao esperada em u)."""
    (c0, _, _, m0), (c1, _, _, _), (c2, _, _, m1), (c3, _, _, _) = p.corners()
    hl = p.lt / 2

    def ramp_lin(c, mi, mo):
        return lambda u: mi + (mo - mi) * (u - (c - hl)) / p.lt

    return [
        ('concordancia de baixo (inicio)', c0 - hl, c0 + hl, ramp_lin(c0, 0.0, m0)),
        ('subida reta', c0 + hl, c1 - hl, lambda u: m0 + 0 * u),
        ('concordancia de cima (inicio)', c1 - hl, c1 + hl, ramp_lin(c1, m0, 0.0)),
        ('plano', c1 + hl, c2 - hl, lambda u: 0 * u),
        ('concordancia de cima (fim)', c2 - hl, c2 + hl, ramp_lin(c2, 0.0, m1)),
        ('descida reta', c2 + hl, c3 - hl, lambda u: m1 + 0 * u),
        ('concordancia de baixo (fim)', c3 - hl, c3 + hl, ramp_lin(c3, m1, 0.0)),
    ]


@pytest.fixture(params=[BUMP_C, RAMP_EAST], ids=['bump_C', 'ramp_east'])
def prof(request):
    return RampProfile.from_spec(request.param)


# --- perfil -------------------------------------------------------------------------------

def test_inclinacao_por_trecho(prof):
    """|dz/du| = tan do angulo do perfil: tan(th) nas retas, 0 no plano, linear nas concordancias."""
    tol = 1e-12
    for name, u0, u1, expected in sections(prof):
        assert u1 > u0, name
        u = np.linspace(u0 + tol * 10, u1 - tol * 10, 41)
        np.testing.assert_allclose(prof.slope(u), expected(u), atol=1e-12, err_msg=name)
    u = np.linspace(prof.a + 0.6, prof.b - 0.6, 5)
    (c0, *_), (c1, *_), (c2, *_), (c3, *_) = prof.corners()
    hl = prof.lt / 2
    assert prof.slope(c0 + hl + 0.01) == pytest.approx(math.tan(prof.th0))
    assert prof.slope(c3 - hl - 0.01) == pytest.approx(-math.tan(prof.th1))
    assert prof.slope((c1 + c2) / 2) == 0.0


def test_inclinacao_e_derivada_da_altura(prof):
    u = np.linspace(prof.a - 0.3, prof.b + 0.3, 4001)
    du = 1e-6
    numeric = (prof.height(u + du) - prof.height(u - du)) / (2 * du)
    np.testing.assert_allclose(prof.slope(u), numeric, atol=2e-5)


def test_altura_continua_e_no_plano(prof):
    u = np.linspace(prof.a - 0.2, prof.b + 0.2, 20001)
    z = prof.height(u)
    assert np.max(np.abs(np.diff(z))) < 1e-3                   # sem degraus
    assert z.min() == 0.0 and z.max() == pytest.approx(prof.h)
    (_, _, _, _), (c1, *_), (c2, *_), _ = prof.corners()
    assert prof.height((c1 + c2) / 2) == pytest.approx(prof.h)


def test_inclinacao_continua(prof):
    """Com as concordancias a inclinacao nao salta (passo maximo ~ max|m|/lt * du)."""
    u = np.linspace(prof.a - 0.1, prof.b + 0.1, 20001)
    du = u[1] - u[0]
    jump = np.max(np.abs(np.diff(prof.slope(u))))
    assert jump <= (math.tan(prof.th0) + math.tan(prof.th1)) / prof.lt * du * 1.01


def test_polilinha_do_gazebo_sobre_o_perfil(prof):
    pts = np.array(prof.polyline(10))
    np.testing.assert_allclose(prof.height(pts[:, 0]), pts[:, 1], atol=1e-12)
    assert pts[0, 0] == pytest.approx(prof.a) and pts[-1, 0] == pytest.approx(prof.b)
    # a corda de cada segmento da concordancia tem a inclinacao do perfil no meio do segmento
    chord = np.diff(pts[:, 1]) / np.diff(pts[:, 0])
    mid = (pts[1:, 0] + pts[:-1, 0]) / 2
    np.testing.assert_allclose(chord, prof.slope(mid), atol=1e-9)


def test_sem_concordancia():
    p = RampProfile.from_spec(dict(BUMP_C, transition_length=0.0))
    assert p.slope(6.2) == pytest.approx(math.tan(math.radians(10.0)))
    assert p.slope(6.0 - 1e-6) == 0.0
    assert len(p.polyline(10)) == 4


@pytest.mark.parametrize('change, msg', [
    (dict(axis='z'), 'axis'),
    (dict(along=[6.0, 6.5]), 'nao cabem'),
    (dict(transition_length=0.6), 'transition_length'),
    (dict(height=0.0), 'altura'),
    (dict(slope_end_deg=90.0), 'angulos'),
    (dict(across=[7.9, 6.5]), 'intervalo'),
])
def test_especificacao_invalida(change, msg):
    with pytest.raises(RampProfileError, match=msg):
        RampProfile.from_spec(dict(BUMP_C, **change))


# --- grade --------------------------------------------------------------------------------

def test_grad_h_na_grade_sentido_da_subida():
    ramps = [RampProfile.from_spec(BUMP_C), RampProfile.from_spec(RAMP_EAST)]
    grad, steep = ramp_slope_field(GRID, ramps, 15.0)
    assert grad.shape == (160, 300, 2) and steep.shape == (160, 300) and steep.dtype == bool
    X, Y = GRID.cell_centers()
    for p in ramps:
        on = p.contains(X, Y)
        k, other = (0, 1) if p.axis == 'x' else (1, 0)
        u = X if p.axis == 'x' else Y
        np.testing.assert_allclose(grad[..., k][on], p.slope(u[on]), atol=0)
        np.testing.assert_array_equal(grad[..., other][on], 0.0)
        # aponta para a subida: andar um pouco no sentido de grad_h aumenta a altura
        g = grad[on]
        moving = np.linalg.norm(g, axis=1) > 1e-6
        step = 1e-4 * g[moving] / np.linalg.norm(g[moving], axis=1, keepdims=True)
        uu = u[on][moving]
        assert np.all(p.height(uu + step[:, k]) > p.height(uu))
        # |grad_h| = tan do angulo maximo nas retas
        assert np.max(np.linalg.norm(g, axis=1)) == pytest.approx(math.tan(max(p.th0, p.th1)))


def test_bump_C_sobe_para_leste_no_inicio_e_para_oeste_no_fim():
    grad, _ = ramp_slope_field(GRID, [RampProfile.from_spec(BUMP_C)])
    j = int(7.2 / 0.05)
    # nas retas: a de 10 graus vai so de x = 6.500 a 6.567 (centro 6.525); a de 5 graus de 8.057 a 8.700
    i_west, i_east = int(6.5 / 0.05), int(8.4 / 0.05)
    np.testing.assert_allclose(grad[j, i_west], [math.tan(math.radians(10)), 0.0])
    np.testing.assert_allclose(grad[j, i_east], [-math.tan(math.radians(5)), 0.0])


def test_zero_fora_e_no_plano():
    ramps = [RampProfile.from_spec(BUMP_C), RampProfile.from_spec(RAMP_EAST)]
    grad, steep = ramp_slope_field(GRID, ramps)
    X, Y = GRID.cell_centers()
    on = np.zeros(X.shape, dtype=bool)
    for p in ramps:
        on |= p.contains(X, Y)
        (_, _, _, _), (c1, *_), (c2, *_), _ = p.corners()
        u = X if p.axis == 'x' else Y
        top = p.contains(X, Y) & (u >= c1 + p.lt / 2) & (u <= c2 - p.lt / 2)
        assert top.sum() > 0
        np.testing.assert_array_equal(grad[top], 0.0)
    np.testing.assert_array_equal(grad[~on], 0.0)
    assert not steep.any()                    # o armazem atual nao tem trecho acima de 15 graus


def test_steep_acima_do_limite():
    p = RampProfile.from_spec(dict(BUMP_C, slope_start_deg=25.0, height=0.3, along=[4.0, 9.2]))
    grad, steep = ramp_slope_field(GRID, [p], 15.0)
    t = np.linalg.norm(grad, axis=-1)
    np.testing.assert_array_equal(steep, t > TAN15)
    assert steep.sum() > 0
    X, Y = GRID.cell_centers()
    assert np.all(X[steep] < 5.2)                          # so na subida de 25 graus (ate ~5.14)
    _, steep30 = ramp_slope_field(GRID, [p], 30.0)
    assert not steep30.any()


def test_rampas_sobrepostas_e_limite_invalido():
    p = RampProfile.from_spec(BUMP_C)
    with pytest.raises(RampProfileError, match='sobrepoe'):
        ramp_slope_field(GRID, [p, p])
    with pytest.raises(ValueError):
        ramp_slope_field(GRID, [p], 0.0)


def test_sem_rampas():
    grad, steep = ramp_slope_field(GRID, [])
    np.testing.assert_array_equal(grad, 0.0)
    assert not steep.any()


def test_load_ramp_profiles(tmp_path):
    path = tmp_path / 'spec.yaml'
    path.write_text(yaml.safe_dump({'ramps': [BUMP_C, RAMP_EAST]}))
    ps = load_ramp_profiles(str(path), ['ramp_east', 'bump_C'])
    assert [p.name for p in ps] == ['ramp_east', 'bump_C']
    with pytest.raises(RampProfileError, match='nao encontradas'):
        load_ramp_profiles(str(path), ['bump_X'])
