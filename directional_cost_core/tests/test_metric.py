"""Testes da razao de assimetria, da boa formacao e do limite inferior (Secoes 4.2 e 4.7)."""
import numpy as np
import pytest

from directional_cost_core.cost import even_part, randers_cost
from directional_cost_core.metric import asymmetry_ratio, cost_lower_bound, is_well_formed

RNG_SEED = 20261216
K = 400
N_DIRS = 3600
DIRS = np.column_stack((np.cos(np.arange(N_DIRS) * 2 * np.pi / N_DIRS),
                        np.sin(np.arange(N_DIRS) * 2 * np.pi / N_DIRS)))


@pytest.fixture
def rng():
    return np.random.default_rng(RNG_SEED)


def random_spd(rng, k):
    """K matrizes simetricas definidas positivas, autovalores em [0.2, 5] e rotacao aleatoria."""
    lam = rng.uniform(0.2, 5.0, (k, 2))
    th = rng.uniform(0.0, np.pi, k)
    R = np.stack((np.stack((np.cos(th), -np.sin(th)), -1),
                  np.stack((np.sin(th), np.cos(th)), -1)), -2)
    return R @ (lam[:, :, None] * np.swapaxes(R, -1, -2))


def omega_with_q(rng, M, q):
    """omega em direcao aleatoria, escalado para ter razao de assimetria q com cada M."""
    v = rng.normal(size=(len(M), 2))
    norm = np.sqrt(np.einsum('ki,ki->k', v, np.linalg.solve(M, v[..., None])[..., 0]))
    return v / norm[:, None] * np.asarray(q)[..., None]


def random_pairs(rng, k=K, q_low=0.0, q_high=2.0, gap=(0.99, 1.01)):
    """K pares (M, omega) com q uniforme em [q_low, q_high], fora do intervalo gap."""
    q = rng.uniform(q_low, q_high, k)
    q = q[(q < gap[0]) | (q > gap[1])]
    M = random_spd(rng, len(q))
    return M, omega_with_q(rng, M, q), q


def min_sampled_cost(M, omega):
    return randers_cost(M, omega, DIRS).min()


def test_isotropico_q_igual_norma_sobre_c0(rng):
    """M = c0^2 I: q = |omega| / c0."""
    for _ in range(50):
        c0 = rng.uniform(0.1, 10.0)
        omega = rng.normal(size=2) * rng.uniform(0.0, 3.0)
        assert asymmetry_ratio(c0 ** 2 * np.eye(2), omega) == pytest.approx(np.linalg.norm(omega) / c0, rel=1e-12)


def test_q_recupera_o_valor_gerado(rng):
    M, omega, q = random_pairs(rng)
    np.testing.assert_allclose(asymmetry_ratio(M, omega), q, rtol=1e-10)


def test_boa_formacao_concorda_com_custo_amostrado(rng):
    """is_well_formed == (menor custo em 3600 direcoes > 0), fora de q em [0.99, 1.01]."""
    M, omega, q = random_pairs(rng)
    assert (q < 1).sum() > 50 and (q > 1).sum() > 50      # os dois casos aparecem
    expected = np.array([min_sampled_cost(m, w) > 0.0 for m, w in zip(M, omega)])
    np.testing.assert_array_equal(is_well_formed(M, omega), expected)


def test_limite_inferior_abaixo_do_menor_custo(rng):
    """Para q < 1: cost_lower_bound <= menor custo amostrado."""
    M, omega, q = random_pairs(rng, q_high=0.99, gap=(1.0, 1.0))
    bound = cost_lower_bound(M, omega)
    sampled = np.array([min_sampled_cost(m, w) for m, w in zip(M, omega)])
    assert np.all(bound > 0.0)
    assert np.all(bound <= sampled + 1e-12)


def test_igualdade_na_direcao_menos_Minv_omega(rng):
    """Em u* = -M^-1 omega normalizado: C(u*) = sqrt(u*^T M u*) * (1 - q)."""
    M, omega, q = random_pairs(rng, q_low=0.01, q_high=2.0, gap=(1.0, 1.0))
    x = np.linalg.solve(M, omega[..., None])[..., 0]
    U = -x / np.linalg.norm(x, axis=1, keepdims=True)
    for m, w, u, qq in zip(M, omega, U, q):
        assert randers_cost(m, w, u) == pytest.approx(even_part(m, u) * (1.0 - qq), rel=1e-10, abs=1e-12)


def test_limite_atingido_no_caso_isotropico(rng):
    """M = c0^2 I: o minimo do custo e exatamente c0 (1 - q), atingido em u* = -omega/|omega|."""
    for _ in range(50):
        c0 = rng.uniform(0.1, 10.0)
        omega = rng.normal(size=2)
        omega *= rng.uniform(0.0, 0.99) * c0 / np.linalg.norm(omega)
        M = c0 ** 2 * np.eye(2)
        u_star = -omega / np.linalg.norm(omega)
        assert randers_cost(M, omega, u_star) == pytest.approx(cost_lower_bound(M, omega), rel=1e-10)


def test_lote_igual_par_a_par(rng):
    """As tres funcoes com K pares de uma vez dao o mesmo que par a par."""
    M, omega, _ = random_pairs(rng, q_high=0.99, gap=(1.0, 1.0))
    q = asymmetry_ratio(M, omega)
    ok = is_well_formed(M, omega, q_max=0.8)
    lb = cost_lower_bound(M, omega)
    assert q.shape == ok.shape == lb.shape == (len(M),)
    np.testing.assert_allclose(q, [asymmetry_ratio(m, w) for m, w in zip(M, omega)], rtol=1e-12)
    np.testing.assert_array_equal(ok, [is_well_formed(m, w, q_max=0.8) for m, w in zip(M, omega)])
    np.testing.assert_allclose(lb, [cost_lower_bound(m, w) for m, w in zip(M, omega)], rtol=1e-12)
    assert np.ndim(asymmetry_ratio(M[0], omega[0])) == 0
    assert isinstance(bool(is_well_formed(M[0], omega[0])), bool)


def test_um_M_com_varios_omega(rng):
    M = random_spd(rng, 1)[0]
    omega = rng.normal(size=(10, 2)) * 0.1
    np.testing.assert_allclose(asymmetry_ratio(M, omega), [asymmetry_ratio(M, w) for w in omega])


def test_q_max_exige_folga(rng):
    M = random_spd(rng, 1)
    omega = omega_with_q(rng, M, [0.9])
    assert is_well_formed(M[0], omega[0])
    assert not is_well_formed(M[0], omega[0], q_max=0.8)


def test_q_igual_a_um_limite_zero_e_nao_bem_formada(rng):
    M = random_spd(rng, 1)
    omega = omega_with_q(rng, M, [1.0])
    assert asymmetry_ratio(M[0], omega[0]) == pytest.approx(1.0, rel=1e-12)
    assert cost_lower_bound(M[0], omega[0]) == pytest.approx(0.0, abs=1e-12)
    assert not is_well_formed(M[0], omega[0] * (1.0 + 1e-9))
    assert is_well_formed(M[0], omega[0] * (1.0 - 1e-9))


def test_limite_inferior_recusa_q_maior_que_um(rng):
    M = random_spd(rng, 3)
    omega = omega_with_q(rng, M, [0.5, 1.2, 0.7])
    with pytest.raises(ValueError, match=r'q > 1 em 1 par\(es\) \(indices \[1\]'):
        cost_lower_bound(M, omega)
    with pytest.raises(ValueError, match='q > 1'):
        cost_lower_bound(M[1], omega[1])


def test_M_invalida():
    with pytest.raises(ValueError, match='simetrica'):
        asymmetry_ratio([[1.0, 0.5], [0.0, 1.0]], [0.1, 0.0])
    with pytest.raises(ValueError, match='definida positiva'):
        cost_lower_bound([[1.0, 0.0], [0.0, -1.0]], [0.1, 0.0])
    assert not is_well_formed([[1.0, 0.0], [0.0, -1.0]], [0.1, 0.0])
    np.testing.assert_array_equal(
        is_well_formed(np.stack([np.eye(2), -np.eye(2)]), np.zeros((2, 2))), [True, False])


@pytest.mark.parametrize('M, omega', [
    (np.eye(3), np.zeros(2)),
    (np.eye(2), np.zeros(3)),
    (np.stack([np.eye(2)] * 3), np.zeros((2, 2))),
])
def test_formas_invalidas(M, omega):
    with pytest.raises(ValueError):
        asymmetry_ratio(M, omega)


def test_q_max_invalido():
    with pytest.raises(ValueError):
        is_well_formed(np.eye(2), np.zeros(2), q_max=1.5)
