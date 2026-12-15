"""Propriedades da metrica de Randers (Secoes 4.2 e 4.7 do TCC).

Para o custo C(u) = sqrt(u^T M u) + <omega, u> (Secao 4.2), com M simetrica
definida positiva:

- razao de assimetria:   q = sqrt(omega^T M^{-1} omega);
- boa formacao:          C(u) > 0 em toda direcao  <=>  q < 1;
- limite inferior (q <= 1), para toda direcao unitaria u (Secao 4.7):

      C(u) >= sqrt(lambda_min(M)) * (1 - q).

  Na direcao u* = -M^{-1} omega / |M^{-1} omega| vale a igualdade
  C(u*) = sqrt(u*^T M u*) * (1 - q).

Todas as funcoes aceitam um par (M, omega), com M de forma (2, 2) e omega de
forma (2,), e devolvem um escalar; ou K pares de uma vez, com M de forma
(K, 2, 2) e omega de forma (K, 2), e devolvem um array de forma (K,). Um M unico
com K vetores omega (ou o contrario) tambem e aceito. O calculo e vetorizado,
para poder ser aplicado a todas as celulas do mapa (I3).
"""
import numpy as np

__all__ = ['asymmetry_ratio', 'is_well_formed', 'cost_lower_bound']

_SYM_TOL = 1e-9
_Q_TOL = 1e-12      # folga de arredondamento para q = 1 em cost_lower_bound


def _pairs(M, omega):
    """Converte (M, omega) para arrays (K, 2, 2) e (K, 2) e diz se era um par so."""
    M = np.asarray(M, dtype=float)
    omega = np.asarray(omega, dtype=float)
    if M.shape[-2:] != (2, 2) or M.ndim not in (2, 3):
        raise ValueError(f'M deve ter forma (2, 2) ou (K, 2, 2); recebido {M.shape}')
    if omega.shape[-1:] != (2,) or omega.ndim not in (1, 2):
        raise ValueError(f'omega deve ter forma (2,) ou (K, 2); recebido {omega.shape}')
    single = M.ndim == 2 and omega.ndim == 1
    Mk = M.reshape(-1, 2, 2)
    wk = omega.reshape(-1, 2)
    if Mk.shape[0] != wk.shape[0]:
        if Mk.shape[0] == 1:
            Mk = np.broadcast_to(Mk, (wk.shape[0], 2, 2))
        elif wk.shape[0] == 1:
            wk = np.broadcast_to(wk, (Mk.shape[0], 2))
        else:
            raise ValueError(f'numero de pares diferente: M tem {Mk.shape[0]} e omega tem {wk.shape[0]}')
    return Mk, wk, single


def _spd_eigenvalues(Mk):
    """Autovalores (crescentes) de cada M; erro se alguma nao for simetrica definida positiva."""
    asym = np.abs(Mk - np.swapaxes(Mk, -1, -2)).max(axis=(-1, -2))
    bad = np.flatnonzero(asym > _SYM_TOL * np.maximum(1.0, np.abs(Mk).max(axis=(-1, -2))))
    if bad.size:
        raise ValueError(f'M nao e simetrica nos pares {bad[:10].tolist()}')
    lam = np.linalg.eigvalsh(Mk)
    bad = np.flatnonzero(lam[:, 0] <= 0.0)
    if bad.size:
        raise ValueError(f'M nao e definida positiva nos pares {bad[:10].tolist()}')
    return lam


def _out(values, single):
    return values[0] if single else values


def _q(Mk, wk):
    x = np.linalg.solve(Mk, wk[..., np.newaxis])[..., 0]      # M^{-1} omega
    return np.sqrt(np.maximum(np.einsum('ki,ki->k', wk, x), 0.0))


def asymmetry_ratio(M, omega):
    """Razao de assimetria q = sqrt(omega^T M^{-1} omega) (Secao 4.2).

    q mede o peso da parte impar <omega, u> em relacao a parte par sqrt(u^T M u):
    q = 0 e custo simetrico; q -> 1 e o limite em que o custo chega a zero em
    alguma direcao.

    Parametros
    ----------
    M : array (2, 2) ou (K, 2, 2)
        Matriz(es) simetrica(s) definida(s) positiva(s).
    omega : array (2,) ou (K, 2)

    Retorna
    -------
    float ou array (K,)

    Levanta ValueError se alguma M nao for simetrica definida positiva.
    """
    Mk, wk, single = _pairs(M, omega)
    _spd_eigenvalues(Mk)
    return _out(_q(Mk, wk), single)


def is_well_formed(M, omega, q_max=1.0):
    """Diz se a metrica e bem formada: M simetrica definida positiva e q < q_max.

    Com q_max = 1 (padrao), equivale a C(u) > 0 em toda direcao (Secao 4.2).
    Um q_max menor que 1 exige uma folga: o custo minimo fica acima de
    sqrt(lambda_min(M)) * (1 - q_max) (Secao 4.7).

    Parametros
    ----------
    M : array (2, 2) ou (K, 2, 2)
    omega : array (2,) ou (K, 2)
    q_max : float em (0, 1]

    Retorna
    -------
    bool ou array de bool (K,)
        False tambem para pares em que M nao e simetrica definida positiva (aqui
        nao se levanta erro, para poder checar todas as celulas de um mapa).
    """
    if not 0.0 < q_max <= 1.0:
        raise ValueError(f'q_max deve estar em (0, 1]; recebido {q_max}: com q_max > 1 '
                         'metricas com custo negativo seriam aceitas')
    Mk, wk, single = _pairs(M, omega)
    sym = np.abs(Mk - np.swapaxes(Mk, -1, -2)).max(axis=(-1, -2)) <= \
        _SYM_TOL * np.maximum(1.0, np.abs(Mk).max(axis=(-1, -2)))
    Ms = 0.5 * (Mk + np.swapaxes(Mk, -1, -2))
    spd = sym & (np.linalg.eigvalsh(Ms)[:, 0] > 0.0)
    ok = np.zeros(Mk.shape[0], dtype=bool)
    if spd.any():
        ok[spd] = _q(Ms[spd], wk[spd]) < q_max
    return _out(ok, single)


def cost_lower_bound(M, omega):
    """Limite inferior do custo: sqrt(lambda_min(M)) * (1 - q) (Secao 4.7).

    Vale C(u) >= sqrt(lambda_min(M)) * (1 - q) para toda direcao unitaria u,
    desde que q <= 1. Com q = 1 o limite e 0.

    Parametros
    ----------
    M : array (2, 2) ou (K, 2, 2)
        Matriz(es) simetrica(s) definida(s) positiva(s).
    omega : array (2,) ou (K, 2)

    Retorna
    -------
    float ou array (K,)

    Levanta ValueError se alguma M nao for simetrica definida positiva ou se
    algum par tiver q > 1: nesse caso o custo fica negativo em algumas direcoes e
    o limite nao vale. Uma folga de 1e-12 em q absorve o arredondamento de q = 1.
    """
    Mk, wk, single = _pairs(M, omega)
    lam = _spd_eigenvalues(Mk)
    q = _q(Mk, wk)
    bad = np.flatnonzero(q > 1.0 + _Q_TOL)
    if bad.size:
        raise ValueError(
            f'q > 1 em {bad.size} par(es) (indices {bad[:10].tolist()}, q = '
            f'{np.round(q[bad[:10]], 4).tolist()}): a metrica nao e bem formada, o custo e '
            'negativo em algumas direcoes e o limite sqrt(lambda_min(M)) * (1 - q) nao vale')
    return _out(np.sqrt(lam[:, 0]) * np.maximum(1.0 - q, 0.0), single)
