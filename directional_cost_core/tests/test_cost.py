"""Testes do custo de Randers (Secao 4.2): C(u) = sqrt(u^T M u) + <omega, u>."""
import doctest

import numpy as np
import pytest

from directional_cost_core import cost
from directional_cost_core.cost import even_part, odd_part, randers_cost

RNG_SEED = 20261215
N = 1000


def unit_directions(rng, n=N):
    """N direcoes unitarias com angulos uniformes em [0, 2 pi)."""
    theta = rng.uniform(0.0, 2.0 * np.pi, n)
    return np.column_stack((np.cos(theta), np.sin(theta)))


def random_spd(rng):
    """Matriz 2x2 simetrica definida positiva aleatoria."""
    A = rng.normal(size=(2, 2))
    return A @ A.T + 0.1 * np.eye(2)


def random_randers(rng):
    """M simetrica definida positiva e omega que satisfaz omega^T M^-1 omega < 1."""
    M = random_spd(rng)
    v = rng.normal(size=2)
    norm = np.sqrt(v @ np.linalg.solve(M, v))
    omega = v / norm * rng.uniform(0.0, 0.95)
    return M, omega


@pytest.fixture
def rng():
    return np.random.default_rng(RNG_SEED)


@pytest.mark.parametrize('c0', [0.5, 1.0, 2.0, 7.3])
def test_isotropico_custo_constante(rng, c0):
    """M = c0^2 I e omega = 0: o custo e c0 em qualquer direcao."""
    U = unit_directions(rng)
    C = randers_cost(c0 ** 2 * np.eye(2), np.zeros(2), U)
    np.testing.assert_allclose(C, c0, rtol=1e-12)


def test_diferenca_entre_sentidos_e_duas_vezes_omega(rng):
    """C(u) - C(-u) = 2 <omega, u> para direcoes aleatorias."""
    for _ in range(20):
        M, omega = random_randers(rng)
        U = unit_directions(rng)
        diff = randers_cost(M, omega, U) - randers_cost(M, omega, -U)
        np.testing.assert_allclose(diff, 2.0 * U @ omega, rtol=1e-12, atol=1e-12)


def test_paridade_das_partes(rng):
    """even_part(u) = even_part(-u) e odd_part(-u) = -odd_part(u)."""
    for _ in range(20):
        M, omega = random_randers(rng)
        U = unit_directions(rng)
        np.testing.assert_allclose(even_part(M, U), even_part(M, -U), rtol=1e-12)
        np.testing.assert_allclose(odd_part(omega, -U), -odd_part(omega, U), rtol=1e-12, atol=1e-15)


def test_vetorizado_igual_um_a_um(rng):
    """O custo de N direcoes de uma vez e igual ao calculado direcao por direcao."""
    M, omega = random_randers(rng)
    U = unit_directions(rng)
    batch = randers_cost(M, omega, U)
    one_by_one = np.array([randers_cost(M, omega, u) for u in U])
    assert batch.shape == (N,)
    assert np.ndim(randers_cost(M, omega, U[0])) == 0
    np.testing.assert_allclose(batch, one_by_one, rtol=0, atol=1e-14)


def test_partes_somam_o_custo(rng):
    """C(u) = even_part(M, u) + odd_part(omega, u)."""
    M, omega = random_randers(rng)
    U = unit_directions(rng)
    np.testing.assert_allclose(randers_cost(M, omega, U), even_part(M, U) + odd_part(omega, U))


def test_condicao_de_randers_da_custo_positivo(rng):
    """Com omega^T M^-1 omega < 1 o custo e positivo em toda direcao (sanidade dos geradores)."""
    for _ in range(20):
        M, omega = random_randers(rng)
        assert np.all(randers_cost(M, omega, unit_directions(rng)) > 0.0)


@pytest.mark.parametrize('u', [np.zeros(3), np.zeros((4, 3)), np.zeros((2, 2, 2))])
def test_forma_invalida_de_u(u):
    with pytest.raises(ValueError):
        randers_cost(np.eye(2), np.zeros(2), u)


def test_formas_invalidas_de_M_e_omega():
    with pytest.raises(ValueError):
        even_part(np.eye(3), [1.0, 0.0])
    with pytest.raises(ValueError):
        odd_part(np.zeros(3), [1.0, 0.0])


def test_exemplos_das_docstrings():
    result = doctest.testmod(cost)
    assert result.attempted > 0 and result.failed == 0
