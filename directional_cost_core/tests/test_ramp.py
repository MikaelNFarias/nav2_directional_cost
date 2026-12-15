"""Testes da metrica da rampa: energia e risco de tombamento (Secao 4.5)."""
import doctest
import math

import numpy as np
import pytest

from directional_cost_core import ramp
from directional_cost_core.cost import randers_cost
from directional_cost_core.metric import asymmetry_ratio, is_well_formed
from directional_cost_core.ramp import RampParams, descent_risk, ramp_metric, slope_tangent

RNG_SEED = 20261218
K = 500
P = RampParams()


@pytest.fixture
def rng():
    return np.random.default_rng(RNG_SEED)


def grad_for(deg, heading=0.0):
    """Gradiente de uma rampa de 'deg' graus subindo na direcao 'heading' (rad)."""
    t = math.tan(math.radians(deg))
    return t * np.array([math.cos(heading), math.sin(heading)])


def directions(g):
    """Direcoes unitarias: sobe (ao longo de g), desce e lateral (ao longo da curva de nivel)."""
    up = g / np.linalg.norm(g)
    return up, -up, np.array([-up[1], up[0]])


def random_cells(rng, k=K, max_deg=20.0):
    c0 = rng.uniform(1.0, 3.0, k)
    deg = rng.uniform(0.0, max_deg, k)
    heading = rng.uniform(0.0, 2 * np.pi, k)
    t = np.tan(np.radians(deg))
    return c0, np.column_stack((t * np.cos(heading), t * np.sin(heading)))


def test_parametros_padrao():
    assert (P.phi_lim_deg, P.eps, P.delta_max, P.rho_f, P.rho_l) == (15.0, 4.0, 8.0, 10.0, 20.0)
    assert not hasattr(P, 'C_rr')         # c_b = c0: a resistencia ao rolamento esta no c0
    assert P.tan_phi_lim == pytest.approx(math.tan(math.radians(15.0)))
    with pytest.raises(Exception):
        P.eps = 5.0                       # imutavel


@pytest.mark.parametrize('kwargs', [dict(phi_lim_deg=0.0), dict(phi_lim_deg=90.0), dict(eps=-1.0), dict(rho_l=-0.1)])
def test_parametros_invalidos(kwargs):
    with pytest.raises(ValueError):
        RampParams(**kwargs)


def test_slope_tangent_e_descent_risk():
    assert slope_tangent([0.0, 0.0]) == 0.0
    np.testing.assert_allclose(slope_tangent([[3.0, 4.0], [0.0, -0.1]]), [5.0, 0.1])
    assert descent_risk(0.0, 8.0, 15.0) == 0.0
    assert descent_risk(P.tan_phi_lim, 8.0, 15.0) == pytest.approx(8.0)
    assert descent_risk(P.tan_phi_lim / 2, 8.0, 15.0) == pytest.approx(2.0)   # cresce com t^2
    with pytest.raises(ValueError):
        descent_risk(-0.1, 8.0, 15.0)


def test_plano_e_isotropico(rng):
    """grad_h = 0: M = c_b^2 I e omega = 0."""
    c0 = rng.uniform(1.0, 3.0, K)
    M, omega = ramp_metric(c0, np.zeros((K, 2)))
    cb = c0
    np.testing.assert_allclose(M, (cb ** 2)[:, None, None] * np.eye(2), rtol=1e-15)
    np.testing.assert_array_equal(omega, 0.0)


def test_q_bate_com_a_formula(rng):
    """asymmetry_ratio = |eps - delta| t / sqrt(c_b^2 + rho_f t^2)."""
    c0, g = random_cells(rng)
    M, omega = ramp_metric(c0, g)
    t = np.linalg.norm(g, axis=1)
    delta = P.delta_max * (t / P.tan_phi_lim) ** 2
    cb = c0
    expected = np.abs(P.eps - delta) * t / np.sqrt(cb ** 2 + P.rho_f * t ** 2)
    np.testing.assert_allclose(asymmetry_ratio(M, omega), expected, rtol=1e-12, atol=1e-15)


@pytest.mark.parametrize('deg, sobe, desce, lateral, q', [
    (5.0, 1.3129, 0.7622, 1.0738, 0.2654),
    (10.0, 1.2394, 1.0505, 1.2735, 0.0825),
])
def test_custos_de_referencia(deg, sobe, desce, lateral, q):
    """c0 = 1 (c_b = c0), valores padrao: custos subindo, descendo e de lado e q
    (valores de referencia com 4 casas; tolerancia 5e-5)."""
    for heading in (0.0, 1.0, math.pi, -2.3):           # nao depende da orientacao da rampa
        g = grad_for(deg, heading)
        M, omega = ramp_metric(1.0, g)
        up, down, side = directions(g)
        assert randers_cost(M, omega, up) == pytest.approx(sobe, abs=5e-5)
        assert randers_cost(M, omega, down) == pytest.approx(desce, abs=5e-5)
        assert randers_cost(M, omega, side) == pytest.approx(lateral, abs=5e-5)
        assert randers_cost(M, omega, -side) == pytest.approx(lateral, abs=5e-5)
        assert asymmetry_ratio(M, omega) == pytest.approx(q, abs=5e-5)


def test_cruzamento_subir_descer():
    """Subir custa mais que descer abaixo de ~10,7 graus e menos acima."""
    t_cross = P.tan_phi_lim * math.sqrt(P.eps / P.delta_max)
    deg_cross = math.degrees(math.atan(t_cross))
    assert deg_cross == pytest.approx(10.73, abs=0.01)
    assert P.crossover_tangent == pytest.approx(t_cross)
    for deg in np.arange(0.5, 15.01, 0.1):
        if abs(deg - deg_cross) < 0.05:
            continue
        g = grad_for(deg, 0.7)
        M, omega = ramp_metric(1.0, g)
        up, down, _ = directions(g)
        diff = randers_cost(M, omega, up) - randers_cost(M, omega, down)
        assert (diff > 0) == (deg < deg_cross), deg
    g = np.array([t_cross, 0.0])                          # no cruzamento: iguais
    M, omega = ramp_metric(1.0, g)
    assert randers_cost(M, omega, [1.0, 0.0]) == pytest.approx(randers_cost(M, omega, [-1.0, 0.0]), rel=1e-12)


def test_lateral_mais_caro_que_frente_sem_parte_impar(rng):
    """Com rho_l > rho_f, a parte par e maior de lado do que ao longo do gradiente."""
    _, g = random_cells(rng, max_deg=15.0)
    g = g[np.linalg.norm(g, axis=1) > 1e-3]
    M, _ = ramp_metric(1.0, g)
    up = g / np.linalg.norm(g, axis=1, keepdims=True)
    side = np.column_stack((-up[:, 1], up[:, 0]))
    assert np.all(np.einsum('ki,kij,kj->k', side, M, side) > np.einsum('ki,kij,kj->k', up, M, up))


def test_bem_formada_ate_phi_lim(rng):
    c0, g = random_cells(rng, max_deg=15.0)
    M, omega = ramp_metric(c0, g)
    assert is_well_formed(M, omega).all()


def test_acima_de_phi_lim_nao_quebra():
    """Celulas com phi > phi_lim (viram obstaculo no I3) sao calculadas sem erro."""
    g = np.array([grad_for(d) for d in (16.0, 30.0, 60.0, 85.0)])
    M, omega = ramp_metric(np.ones(4), g)
    assert np.isfinite(M).all() and np.isfinite(omega).all()
    assert M.shape == (4, 2, 2) and omega.shape == (4, 2)


def test_lote_igual_celula_a_celula(rng):
    c0, g = random_cells(rng)
    M, omega = ramp_metric(c0, g)
    assert M.shape == (K, 2, 2) and omega.shape == (K, 2)
    for i in range(K):
        Mi, wi = ramp_metric(c0[i], g[i])
        assert Mi.shape == (2, 2) and wi.shape == (2,)
        np.testing.assert_allclose(M[i], Mi, rtol=1e-15)
        np.testing.assert_allclose(omega[i], wi, rtol=1e-15)


def test_escalares_repetidos_para_K_celulas(rng):
    c0, g = random_cells(rng)
    M1, w1 = ramp_metric(1.5, g)
    M2, w2 = ramp_metric(np.full(K, 1.5), g)
    np.testing.assert_array_equal(M1, M2)
    np.testing.assert_array_equal(w1, w2)
    M3, _ = ramp_metric(c0, grad_for(5.0))
    assert M3.shape == (K, 2, 2)


def test_parametros_personalizados():
    """Com eps = delta_max = 0 e rho_f = rho_l = 0 a rampa nao muda o custo."""
    p = RampParams(eps=0.0, delta_max=0.0, rho_f=0.0, rho_l=0.0)
    M, omega = ramp_metric(2.0, grad_for(10.0, 0.3), p)
    np.testing.assert_allclose(M, 4.0 * np.eye(2))
    np.testing.assert_allclose(omega, 0.0)


@pytest.mark.parametrize('c0, g', [
    (0.0, [0.1, 0.0]),
    (1.0, [0.1, 0.0, 0.0]),
    (np.ones(3), np.zeros((4, 2))),
    (np.ones((2, 2)), [0.1, 0.0]),
])
def test_entradas_invalidas(c0, g):
    with pytest.raises(ValueError):
        ramp_metric(c0, g)


def test_exemplos_das_docstrings():
    result = doctest.testmod(ramp, extraglobs={'math': math})
    assert result.attempted > 0 and result.failed == 0
