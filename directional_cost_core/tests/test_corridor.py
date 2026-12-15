"""Testes do custo de base e da metrica do corredor na forma normalizada (Secao 4.4)."""
import doctest

import numpy as np
import pytest

from directional_cost_core import corridor
from directional_cost_core.corridor import base_cost, corridor_metric
from directional_cost_core.cost import randers_cost
from directional_cost_core.metric import asymmetry_ratio, cost_lower_bound, is_well_formed

RNG_SEED = 20261217
K = 500


@pytest.fixture
def rng():
    return np.random.default_rng(RNG_SEED)


def unit(theta):
    theta = np.asarray(theta, dtype=float)
    return np.stack((np.cos(theta), np.sin(theta)), axis=-1)


def random_cells(rng, k=K):
    """K celulas: c0 em [1, 3], kappa em [0, 1], e unitario em direcao aleatoria."""
    return rng.uniform(1.0, 3.0, k), rng.uniform(0.0, 1.0, k), unit(rng.uniform(0, 2 * np.pi, k))


# --- custo de base ---------------------------------------------------------------

def test_base_cost_formula():
    m = np.arange(0, 253)
    for w in (0.0, 0.5, 1.0, 4.0):
        np.testing.assert_allclose(base_cost(m, w), 1.0 + w * m / 252.0, rtol=1e-15)
    assert base_cost(0, 3.0) == 1.0
    assert base_cost(252, 3.0) == pytest.approx(4.0)
    assert isinstance(base_cost(10, 1.0), float)


@pytest.mark.parametrize('m', [253, 254, 255, [0, 10, 253], np.array([[0, 255], [3, 4]])])
def test_base_cost_recusa_obstaculo_e_desconhecido(m):
    with pytest.raises(ValueError, match='>= 253'):
        base_cost(m, 1.0)


def test_base_cost_recusa_negativos():
    with pytest.raises(ValueError):
        base_cost(-1, 1.0)
    with pytest.raises(ValueError):
        base_cost(10, -0.5)


# --- metrica do corredor -----------------------------------------------------------

def test_kappa_zero_e_isotropico(rng):
    """kappa = 0: M = c0^2 I e omega = 0."""
    c0, _, e = random_cells(rng)
    M, omega = corridor_metric(c0, 1.7, np.zeros(K), e)
    np.testing.assert_allclose(M, (c0 ** 2)[:, None, None] * np.eye(2), rtol=1e-15)
    np.testing.assert_array_equal(omega, 0.0)


def test_kappa_zero_aceita_e_nulo():
    M, omega = corridor_metric(2.0, 1.0, 0.0, [0.0, 0.0])
    np.testing.assert_allclose(M, 4.0 * np.eye(2))
    np.testing.assert_array_equal(omega, 0.0)


@pytest.mark.parametrize('lam', [0.1, 1.0, 2.0, 10.0])
def test_custos_a_favor_transversal_contra(rng, lam):
    """a favor = c0, transversal = c0 (1 + lam kappa / 2), contra = c0 (1 + lam kappa)."""
    c0, kappa, e = random_cells(rng)
    M, omega = corridor_metric(c0, lam, kappa, e)
    perp = np.column_stack((-e[:, 1], e[:, 0]))
    favor = np.array([randers_cost(m, w, u) for m, w, u in zip(M, omega, e)])
    trans = np.array([randers_cost(m, w, u) for m, w, u in zip(M, omega, perp)])
    trans_neg = np.array([randers_cost(m, w, u) for m, w, u in zip(M, omega, -perp)])
    contra = np.array([randers_cost(m, w, u) for m, w, u in zip(M, omega, -e)])
    np.testing.assert_allclose(favor, c0, rtol=1e-12)
    np.testing.assert_allclose(trans, c0 * (1 + lam * kappa / 2), rtol=1e-12)
    np.testing.assert_allclose(trans_neg, trans, rtol=1e-12)
    np.testing.assert_allclose(contra, c0 * (1 + lam * kappa), rtol=1e-12)


def test_forma_normalizada_em_qualquer_direcao(rng):
    """C(u) = c0 [1 + (lam kappa / 2)(1 - <e, u>)] em 360 direcoes."""
    U = unit(np.radians(np.arange(360)))
    for c0, kappa, e in zip(*random_cells(rng, 20)):
        M, omega = corridor_metric(c0, 3.0, kappa, e)
        np.testing.assert_allclose(randers_cost(M, omega, U),
                                   c0 * (1 + 1.5 * kappa * (1 - U @ e)), rtol=1e-12)


def test_q_e_boa_formacao_ate_lambda_kappa_100(rng):
    """q = (lam kappa / 2) / (1 + lam kappa / 2) e bem formada para lam kappa de 0 a 100."""
    lk = np.linspace(0.0, 100.0, 1001)
    c0 = rng.uniform(1.0, 3.0, lk.size)
    e = unit(rng.uniform(0, 2 * np.pi, lk.size))
    lam = 100.0                                  # kappa = lk / lam fica em [0, 1]
    M, omega = corridor_metric(c0, lam, lk / lam, e)
    a = lk / 2
    np.testing.assert_allclose(asymmetry_ratio(M, omega), a / (1 + a), rtol=1e-12, atol=1e-15)
    assert is_well_formed(M, omega).all()
    assert asymmetry_ratio(M, omega).max() < 1.0


def test_limite_inferior_igual_ao_custo_a_favor(rng):
    """cost_lower_bound = c0: o custo minimo e exatamente o custo a favor."""
    c0, kappa, e = random_cells(rng)
    for lam in (0.5, 2.0, 50.0):
        M, omega = corridor_metric(c0, lam, kappa, e)
        np.testing.assert_allclose(cost_lower_bound(M, omega), c0, rtol=1e-12)
        favor = np.array([randers_cost(m, w, u) for m, w, u in zip(M, omega, e)])
        np.testing.assert_allclose(favor, cost_lower_bound(M, omega), rtol=1e-12)


def test_lote_igual_celula_a_celula(rng):
    c0, kappa, e = random_cells(rng)
    M, omega = corridor_metric(c0, 2.5, kappa, e)
    assert M.shape == (K, 2, 2) and omega.shape == (K, 2)
    for i in range(K):
        Mi, wi = corridor_metric(c0[i], 2.5, kappa[i], e[i])
        assert Mi.shape == (2, 2) and wi.shape == (2,)
        np.testing.assert_allclose(M[i], Mi, rtol=1e-15)
        np.testing.assert_allclose(omega[i], wi, rtol=1e-15)


def test_escalares_repetidos_para_K_celulas(rng):
    _, kappa, _ = random_cells(rng)
    M, omega = corridor_metric(1.5, 2.0, kappa, [0.0, 1.0])
    assert M.shape == (K, 2, 2) and omega.shape == (K, 2)
    np.testing.assert_allclose(omega[:, 1], -1.5 * kappa)


def test_base_cost_alimenta_corridor_metric():
    """Cadeia mapa de custo -> c0 -> metrica: a favor custa c0."""
    m = np.array([0, 50, 120, 252])
    c0 = base_cost(m, 2.0)
    M, omega = corridor_metric(c0, 1.0, np.full(4, 0.8), unit(np.zeros(4)))
    np.testing.assert_allclose(randers_cost(M[3], omega[3], [1.0, 0.0]), 3.0)


@pytest.mark.parametrize('kwargs, msg', [
    (dict(c0=1.0, lam=0.0, kappa=0.5, e=[1.0, 0.0]), 'lambda'),
    (dict(c0=1.0, lam=-1.0, kappa=0.5, e=[1.0, 0.0]), 'lambda'),
    (dict(c0=0.0, lam=1.0, kappa=0.5, e=[1.0, 0.0]), 'c0'),
    (dict(c0=1.0, lam=1.0, kappa=1.2, e=[1.0, 0.0]), 'kappa'),
    (dict(c0=1.0, lam=1.0, kappa=-0.1, e=[1.0, 0.0]), 'kappa'),
    (dict(c0=1.0, lam=1.0, kappa=0.5, e=[2.0, 0.0]), 'unitario'),
    (dict(c0=1.0, lam=1.0, kappa=0.5, e=[0.0, 0.0]), 'unitario'),
    (dict(c0=np.ones(3), lam=1.0, kappa=np.ones(4) * 0.5, e=[1.0, 0.0]), 'numero de celulas'),
    (dict(c0=1.0, lam=1.0, kappa=0.5, e=[1.0, 0.0, 0.0]), 'forma'),
])
def test_entradas_invalidas(kwargs, msg):
    with pytest.raises(ValueError, match=msg):
        corridor_metric(**kwargs)


def test_exemplos_das_docstrings():
    result = doctest.testmod(corridor)
    assert result.attempted > 0 and result.failed == 0
