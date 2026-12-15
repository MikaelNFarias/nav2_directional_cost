"""Custo de base e metrica do corredor na forma normalizada (Secao 4.4 do TCC).

Custo de base, a partir do valor m do mapa de custo do Nav2:

    c0 = 1 + w * m / 252,      m em [0, 252] (espaco livre), w >= 0.

Valores m >= 253 sao obstaculo (253 inscrito, 254 letal) ou desconhecido (255):
nao tem custo de travessia, e base_cost recusa esses valores.

Corredor na forma normalizada, com intensidade kappa em [0, 1], peso global
lambda > 0 e sentido preferido e (vetor unitario). Com a = lambda * kappa / 2:

    C(u) = c0 * [1 + a * (1 - <e, u>)],

que e o custo de Randers C(u) = sqrt(u^T M u) + <omega, u> (Secao 4.2) com

    M = c0^2 * (1 + a)^2 * I,      omega = -c0 * a * e.

Consequencias:
- a favor (u = e):           C = c0;
- transversal (<e, u> = 0):  C = c0 * (1 + a);
- contra (u = -e):           C = c0 * (1 + 2a) = c0 * (1 + lambda * kappa);
- q = a / (1 + a) < 1 para todo lambda * kappa >= 0: a metrica e sempre bem formada,
  e o custo minimo e o custo a favor, c0.
"""
import numpy as np

__all__ = ['base_cost', 'corridor_metric', 'COSTMAP_FREE_MAX']

COSTMAP_FREE_MAX = 252     # maior valor do mapa de custo do Nav2 que ainda e espaco livre
_UNIT_TOL = 1e-6


def base_cost(m, w):
    """Custo de base c0 = 1 + w * m / 252 a partir do mapa de custo do Nav2 (Secao 4.4).

    Parametros
    ----------
    m : numero ou array
        Valor(es) do mapa de custo, de 0 a 252 (espaco livre).
    w : float >= 0
        Peso do mapa de custo. w = 0 da c0 = 1 em todo o espaco livre.

    Retorna
    -------
    float ou array com a forma de m.

    Levanta ValueError se algum m for 253 ou mais (obstaculo ou desconhecido: nao
    tem custo de travessia), se algum m for negativo ou se w for negativo.

    Exemplo
    -------
    >>> base_cost([0, 126, 252], 2.0)
    array([1., 2., 3.])
    """
    w = float(w)
    if w < 0.0:
        raise ValueError(f'w deve ser >= 0; recebido {w}')
    m_arr = np.asarray(m, dtype=float)
    bad = np.flatnonzero(m_arr.ravel() > COSTMAP_FREE_MAX)
    if bad.size:
        raise ValueError(
            f'{bad.size} valor(es) do mapa de custo >= 253 (posicoes {bad[:10].tolist()} na '
            f'ordem achatada, valores {m_arr.ravel()[bad[:10]].tolist()}): obstaculo ou '
            'desconhecido nao tem custo de travessia')
    if (m_arr < 0).any():
        raise ValueError('valores do mapa de custo devem ser >= 0')
    c0 = 1.0 + w * m_arr / COSTMAP_FREE_MAX
    return float(c0) if c0.ndim == 0 else c0


def corridor_metric(c0, lam, kappa, e):
    """Metrica de Randers (M, omega) do corredor na forma normalizada (Secao 4.4).

    Com a = lam * kappa / 2: M = c0^2 (1 + a)^2 I e omega = -c0 a e, o que da
    C(u) = c0 [1 + a (1 - <e, u>)].

    Parametros
    ----------
    c0 : float ou array (K,)
        Custo de base de cada celula (> 0), ver base_cost.
    lam : float > 0
        Peso global da assimetria.
    kappa : float ou array (K,)
        Intensidade do corredor em cada celula, em [0, 1]. kappa = 0 e custo
        isotropico c0.
    e : array (2,) ou (K, 2)
        Sentido preferido (unitario). Onde kappa = 0 ele nao e usado e pode ser
        qualquer vetor, inclusive (0, 0).

    Retorna
    -------
    (M, omega)
        Uma celula: M (2, 2) e omega (2,). K celulas: M (K, 2, 2) e omega (K, 2).
        Escalares e um e unico sao repetidos para as K celulas.

    Exemplo
    -------
    >>> M, omega = corridor_metric(1.0, 2.0, 0.5, [1.0, 0.0])
    >>> M
    array([[2.25, 0.  ],
           [0.  , 2.25]])
    >>> omega
    array([-0.5, -0. ])
    """
    lam = float(lam)
    if not lam > 0.0:
        raise ValueError(f'lambda deve ser > 0; recebido {lam}')
    c0 = np.asarray(c0, dtype=float)
    kappa = np.asarray(kappa, dtype=float)
    e = np.asarray(e, dtype=float)
    if c0.ndim > 1 or kappa.ndim > 1:
        raise ValueError(f'c0 e kappa devem ser escalares ou ter forma (K,); recebido '
                         f'{c0.shape} e {kappa.shape}')
    if e.shape[-1:] != (2,) or e.ndim not in (1, 2):
        raise ValueError(f'e deve ter forma (2,) ou (K, 2); recebido {e.shape}')
    single = c0.ndim == 0 and kappa.ndim == 0 and e.ndim == 1
    try:
        k = np.broadcast_shapes(c0.shape, kappa.shape, e.shape[:-1])
    except ValueError:
        raise ValueError(f'numero de celulas diferente: c0 {c0.shape}, kappa {kappa.shape}, '
                         f'e {e.shape}') from None
    k = k if k else (1,)
    c0 = np.broadcast_to(c0, k)
    kappa = np.broadcast_to(kappa, k)
    e = np.broadcast_to(e, k + (2,))
    if (c0 <= 0).any():
        raise ValueError('c0 deve ser > 0 em todas as celulas')
    if ((kappa < 0) | (kappa > 1)).any():
        raise ValueError('kappa deve estar em [0, 1] em todas as celulas')
    norm = np.linalg.norm(e, axis=-1)
    bad = np.flatnonzero((kappa > 0) & (np.abs(norm - 1.0) > _UNIT_TOL))
    if bad.size:
        raise ValueError(f'e deve ser unitario onde kappa > 0; celulas {bad[:10].tolist()} '
                         f'tem |e| = {np.round(norm[bad[:10]], 6).tolist()}')

    a = 0.5 * lam * kappa
    M = (c0 * (1.0 + a)) ** 2
    M = M[:, None, None] * np.eye(2)
    omega = -(c0 * a)[:, None] * e
    if single:
        return M[0], omega[0]
    return M, omega
