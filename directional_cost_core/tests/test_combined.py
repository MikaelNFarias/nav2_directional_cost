"""Testes da metrica combinada de corredor e rampa (Secao 4.6)."""
import math

import numpy as np
import pytest

from directional_cost_core.combined import combined_metric
from directional_cost_core.corridor import corridor_metric
from directional_cost_core.cost import randers_cost
from directional_cost_core.metric import asymmetry_ratio
from directional_cost_core.ramp import RampParams, descent_risk, ramp_metric

RNG_SEED = 20261219
K = 500
P = RampParams()


@pytest.fixture
def rng():
    return np.random.default_rng(RNG_SEED)


def unit(theta):
    theta = np.asarray(theta, dtype=float)
    return np.stack((np.cos(theta), np.sin(theta)), axis=-1)


def random_cells(rng, k=K):
    c0 = rng.uniform(1.0, 3.0, k)
    t = np.tan(np.radians(rng.uniform(0.0, 15.0, k)))
    grad_h = t[:, None] * unit(rng.uniform(0, 2 * np.pi, k))
    kappa = rng.uniform(0.0, 1.0, k)
    e = unit(rng.uniform(0, 2 * np.pi, k))
    return c0, grad_h, kappa, e


def test_formula_explicita(rng):
    """M = (1 + a)^2 c_b^2 I + rho_f g g^T + rho_l n n^T; omega = (eps - delta) g - a c_b e."""
    c0, g, kappa, e = random_cells(rng)
    lam = 2.0
    M, omega = combined_metric(c0, g, kappa, e, lam)
    a = lam * kappa / 2
    cb = c0 + P.eps * P.C_rr
    n = np.column_stack((-g[:, 1], g[:, 0]))
    delta = descent_risk(np.linalg.norm(g, axis=1), P.delta_max, P.phi_lim_deg)
    M_exp = ((1 + a) * cb)[:, None, None] ** 2 * np.eye(2) \
        + P.rho_f * np.einsum('ki,kj->kij', g, g) + P.rho_l * np.einsum('ki,kj->kij', n, n)
    omega_exp = (P.eps - delta)[:, None] * g - (a * cb)[:, None] * e
    np.testing.assert_allclose(M, M_exp, rtol=1e-12)
    np.testing.assert_allclose(omega, omega_exp, rtol=1e-12, atol=1e-15)


def test_sem_rampa_igual_ao_corredor(rng):
    """grad_h = 0: igual a corridor_metric(c_b, lam, kappa, e)."""
    c0, _, kappa, e = random_cells(rng)
    for lam in (0.5, 2.0, 10.0):
        M, omega = combined_metric(c0, np.zeros((K, 2)), kappa, e, lam)
        Mc, wc = corridor_metric(c0 + P.eps * P.C_rr, lam, kappa, e)
        np.testing.assert_allclose(M, Mc, rtol=1e-14)
        np.testing.assert_allclose(omega, wc, rtol=1e-14, atol=1e-15)


def test_sem_corredor_igual_a_rampa(rng):
    """kappa = 0: igual a ramp_metric(c0, grad_h, params)."""
    c0, g, _, e = random_cells(rng)
    for params in (P, RampParams(eps=2.0, rho_l=5.0)):
        M, omega = combined_metric(c0, g, np.zeros(K), e, 3.0, params)
        Mr, wr = ramp_metric(c0, g, params)
        np.testing.assert_allclose(M, Mr, rtol=1e-14)
        np.testing.assert_allclose(omega, wr, rtol=1e-14, atol=1e-15)


def test_sem_rampa_e_sem_corredor_isotropico(rng):
    """grad_h = 0 e kappa = 0: M = c_b^2 I e omega = 0."""
    c0, _, _, e = random_cells(rng)
    M, omega = combined_metric(c0, np.zeros((K, 2)), np.zeros(K), e, 2.0)
    cb = c0 + P.eps * P.C_rr
    np.testing.assert_allclose(M, (cb ** 2)[:, None, None] * np.eye(2), rtol=1e-15)
    np.testing.assert_array_equal(omega, 0.0)
    M1, w1 = combined_metric(1.0, [0.0, 0.0], 0.0, [0.0, 0.0], 2.0)     # e nulo aceito com kappa = 0
    np.testing.assert_allclose(M1, (1 + P.eps * P.C_rr) ** 2 * np.eye(2))
    np.testing.assert_array_equal(w1, 0.0)


def test_celula_de_corredor_com_rampa_relatorio():
    """Corredor (kappa = 1, lam = 2, e = +x) com rampa de 5 graus ao longo dele.

    So calcula e mostra q e os custos nos quatro sentidos; nao afirma nada sobre eles.
    Rode com 'pytest -s' para ver a tabela.
    """
    t = math.tan(math.radians(5.0))
    e = np.array([1.0, 0.0])
    sentidos = {'a favor (+x)': e, 'contra (-x)': -e,
                'lateral (+y)': np.array([0.0, 1.0]), 'lateral (-y)': np.array([0.0, -1.0])}
    print('\nc0 = 1, kappa = 1, lam = 2, e = +x, rampa de 5 graus, parametros padrao')
    for nome, g in (('rampa sobe a favor do corredor', t * e), ('rampa desce a favor do corredor', -t * e)):
        M, omega = combined_metric(1.0, g, 1.0, e, 2.0)
        q = asymmetry_ratio(M, omega)
        custos = {s: randers_cost(M, omega, u) for s, u in sentidos.items()}
        print(f'  {nome}: q = {q:.4f}; ' + '; '.join(f'{s} = {c:.4f}' for s, c in custos.items()))
        assert np.isfinite(q) and all(np.isfinite(list(custos.values())))


def test_lote_igual_celula_a_celula(rng):
    c0, g, kappa, e = random_cells(rng)
    M, omega = combined_metric(c0, g, kappa, e, 2.0)
    assert M.shape == (K, 2, 2) and omega.shape == (K, 2)
    for i in range(K):
        Mi, wi = combined_metric(c0[i], g[i], kappa[i], e[i], 2.0)
        assert Mi.shape == (2, 2) and wi.shape == (2,)
        np.testing.assert_allclose(M[i], Mi, rtol=1e-15)
        np.testing.assert_allclose(omega[i], wi, rtol=1e-15, atol=1e-16)


def test_entradas_unicas_repetidas(rng):
    c0, g, kappa, e = random_cells(rng)
    M, omega = combined_metric(1.5, g, 0.5, [1.0, 0.0], 2.0)
    M2, w2 = combined_metric(np.full(K, 1.5), g, np.full(K, 0.5), np.tile([1.0, 0.0], (K, 1)), 2.0)
    np.testing.assert_array_equal(M, M2)
    np.testing.assert_array_equal(omega, w2)


@pytest.mark.parametrize('args', [
    (np.ones(3), np.zeros((4, 2)), 0.5, [1.0, 0.0], 1.0),
    (1.0, [0.1, 0.0, 0.0], 0.5, [1.0, 0.0], 1.0),
    (1.0, [0.1, 0.0], 0.5, [2.0, 0.0], 1.0),
    (1.0, [0.1, 0.0], 1.5, [1.0, 0.0], 1.0),
    (1.0, [0.1, 0.0], 0.5, [1.0, 0.0], 0.0),
    (0.0, [0.1, 0.0], 0.5, [1.0, 0.0], 1.0),
])
def test_entradas_invalidas(args):
    with pytest.raises(ValueError):
        combined_metric(*args)
