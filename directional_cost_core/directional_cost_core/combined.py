"""Metrica combinada de corredor e rampa na mesma celula (Secao 4.6 do TCC).

Por celula, com c_b = c0 + eps * C_rr (resistencia ao rolamento, aplicada em
todas as celulas: e uma constante que nao muda caminhos), a = lam * kappa / 2 e
delta, n e os parametros da rampa como em ramp.py:

    M     = (1 + a)^2 * c_b^2 * I + rho_f * grad_h grad_h^T + rho_l * n n^T
    omega = (eps - delta) * grad_h - a * c_b * e

Ou seja, a soma do corredor na forma normalizada com custo de base c_b
(corridor_metric(c_b, lam, kappa, e)) com a parte da rampa que vai alem do termo
isotropico c_b^2 I (ramp_metric(c0, grad_h) - c_b^2 I). Casos particulares:

- grad_h = 0:   corridor_metric(c_b, lam, kappa, e);
- kappa = 0:    ramp_metric(c0, grad_h, params);
- os dois nulos: M = c_b^2 I e omega = 0.
"""
import numpy as np

from directional_cost_core.corridor import corridor_metric
from directional_cost_core.ramp import RampParams, ramp_metric

__all__ = ['combined_metric']


def combined_metric(c0, grad_h, kappa, e, lam, params=RampParams()):
    """Metrica de Randers (M, omega) de uma celula com corredor e rampa (Secao 4.6).

    Parametros
    ----------
    c0 : float ou array (K,)
        Custo de base de cada celula (> 0), ver base_cost.
    grad_h : array (2,) ou (K, 2)
        Gradiente da altura do piso.
    kappa : float ou array (K,)
        Intensidade do corredor, em [0, 1].
    e : array (2,) ou (K, 2)
        Sentido preferido do corredor (unitario onde kappa > 0).
    lam : float > 0
        Peso global da assimetria do corredor.
    params : RampParams
        Parametros da rampa (padrao: valores estipulados para o Burger).

    Retorna
    -------
    (M, omega)
        Uma celula: M (2, 2) e omega (2,). K celulas: M (K, 2, 2) e omega (K, 2).
        Entradas de uma celula so sao repetidas para as K celulas.
    """
    c0 = np.asarray(c0, dtype=float)
    grad_h = np.asarray(grad_h, dtype=float)
    kappa = np.asarray(kappa, dtype=float)
    e = np.asarray(e, dtype=float)
    for name, arr, nd in (('c0', c0, 0), ('kappa', kappa, 0), ('grad_h', grad_h, 1), ('e', e, 1)):
        if arr.ndim > nd + 1 or (nd == 1 and (arr.ndim == 0 or arr.shape[-1] != 2)):
            raise ValueError(f'{name} tem forma invalida: {arr.shape}')
    single = c0.ndim == 0 and kappa.ndim == 0 and grad_h.ndim == 1 and e.ndim == 1
    try:
        k = np.broadcast_shapes(c0.shape, kappa.shape, grad_h.shape[:-1], e.shape[:-1])
    except ValueError:
        raise ValueError(f'numero de celulas diferente: c0 {c0.shape}, grad_h {grad_h.shape}, '
                         f'kappa {kappa.shape}, e {e.shape}') from None
    k = k if k else (1,)
    c0 = np.broadcast_to(c0, k)
    grad_h = np.broadcast_to(grad_h, k + (2,))
    kappa = np.broadcast_to(kappa, k)
    e = np.broadcast_to(e, k + (2,))

    cb = c0 + params.eps * params.C_rr
    M_ramp, omega_ramp = ramp_metric(c0, grad_h, params)              # c_b^2 I + termos da rampa
    M_corr, omega_corr = corridor_metric(cb, lam, kappa, e)           # (1 + a)^2 c_b^2 I, -a c_b e
    M = M_corr + M_ramp - (cb ** 2)[:, None, None] * np.eye(2)
    omega = omega_corr + omega_ramp
    if single:
        return M[0], omega[0]
    return M, omega
