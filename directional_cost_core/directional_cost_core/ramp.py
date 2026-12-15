"""Metrica da rampa: energia e risco de tombamento na forma de Randers (Secao 4.5 do TCC).

Por celula, com grad_h = (dh/dx, dh/dy) o gradiente da altura do piso:

- t = tan(phi) = |grad_h|, em que phi e a inclinacao;
- n = grad_h girado de 90 graus (mesmo modulo), ao longo da curva de nivel;
- risco de descida:   delta = delta_max * (t / tan(phi_lim))^2;
- custo de base:      c_b = c0. A resistencia ao rolamento ja esta no c0: a energia
  de rolamento por metro horizontal e a mesma em qualquer inclinacao, entao nao ha
  termo eps * C_rr separado;
- M     = c_b^2 * I + rho_f * grad_h grad_h^T + rho_l * n n^T;
- omega = (eps - delta) * grad_h.

O custo e o de Randers C(u) = sqrt(u^T M u) + <omega, u> (Secao 4.2). Subindo
(u = grad_h / t), a parte impar soma (eps - delta) t: o termo eps e a energia
para vencer a gravidade, e delta e o risco de descer, que cresce com t^2. Por
isso subir custa mais que descer em rampas suaves e menos em rampas ingremes; o
cruzamento e em t = tan(phi_lim) * sqrt(eps / delta_max) (cerca de 10,7 graus com
os valores padrao). Os termos rho_f e rho_l encarecem andar em rampa, e mais de
lado (risco de tombar para o lado) do que de frente.

A razao de assimetria e q = |eps - delta| t / sqrt(c_b^2 + rho_f t^2).

Celulas com phi > phi_lim devem virar obstaculo (I3); aqui elas sao calculadas
normalmente, sem erro.
"""
import math
from dataclasses import dataclass

import numpy as np

__all__ = ['RampParams', 'slope_tangent', 'descent_risk', 'ramp_metric']


@dataclass(frozen=True)
class RampParams:
    """Parametros da metrica da rampa (Secao 4.5).

    Valores padrao ESTIPULADOS para o TurtleBot3 Burger, nao medidos: servem para
    os experimentos de simulacao e devem ser revistos se houver medicoes.

    Atributos
    ---------
    phi_lim_deg : inclinacao limite, em graus; acima dela a celula vira obstaculo.
    eps : peso da energia (parte que encarece subir).
    delta_max : risco de descida quando phi = phi_lim.
    rho_f : peso do risco de andar de frente na rampa (ao longo do gradiente).
    rho_l : peso do risco de andar de lado (ao longo da curva de nivel).
    """

    phi_lim_deg: float = 15.0
    eps: float = 4.0
    delta_max: float = 8.0
    rho_f: float = 10.0
    rho_l: float = 20.0

    def __post_init__(self):
        if not 0.0 < self.phi_lim_deg < 90.0:
            raise ValueError(f'phi_lim_deg deve estar em (0, 90); recebido {self.phi_lim_deg}')
        for name in ('eps', 'delta_max', 'rho_f', 'rho_l'):
            if getattr(self, name) < 0.0:
                raise ValueError(f'{name} deve ser >= 0; recebido {getattr(self, name)}')

    @property
    def tan_phi_lim(self):
        return math.tan(math.radians(self.phi_lim_deg))

    @property
    def crossover_tangent(self):
        """t em que subir e descer custam igual (delta = eps): tan(phi_lim) sqrt(eps / delta_max)."""
        if self.delta_max == 0.0:
            return math.inf
        return self.tan_phi_lim * math.sqrt(self.eps / self.delta_max)


def _gradients(grad_h):
    g = np.asarray(grad_h, dtype=float)
    if g.shape[-1:] != (2,) or g.ndim not in (1, 2):
        raise ValueError(f'grad_h deve ter forma (2,) ou (K, 2); recebido {g.shape}')
    return g


def slope_tangent(grad_h):
    """t = tan(phi) = |grad_h| (Secao 4.5).

    Parametros
    ----------
    grad_h : array (2,) ou (K, 2)
        Gradiente da altura do piso, (dh/dx, dh/dy).

    Retorna
    -------
    float ou array (K,)

    Exemplo
    -------
    >>> slope_tangent([0.03, 0.04])        # rampa de 5 %
    0.05
    """
    t = np.linalg.norm(_gradients(grad_h), axis=-1)
    return float(t) if t.ndim == 0 else t


def descent_risk(t, delta_max, phi_lim_deg):
    """Risco de descida delta = delta_max * (t / tan(phi_lim))^2 (Secao 4.5).

    Parametros
    ----------
    t : float ou array
        Tangente da inclinacao, t = tan(phi) >= 0.
    delta_max : float
        Risco quando phi = phi_lim.
    phi_lim_deg : float
        Inclinacao limite, em graus.

    Retorna
    -------
    float ou array com a forma de t.

    Exemplo
    -------
    >>> round(descent_risk(math.tan(math.radians(15.0)), 8.0, 15.0), 12)
    8.0
    """
    t = np.asarray(t, dtype=float)
    if (t < 0).any():
        raise ValueError('t = tan(phi) deve ser >= 0')
    d = delta_max * (t / math.tan(math.radians(phi_lim_deg))) ** 2
    return float(d) if d.ndim == 0 else d


def ramp_metric(c0, grad_h, params=RampParams()):
    """Metrica de Randers (M, omega) da rampa (Secao 4.5).

    M = c_b^2 I + rho_f g g^T + rho_l n n^T e omega = (eps - delta) g, com g = grad_h,
    n = g girado de 90 graus, c_b = c0 e delta = descent_risk(|g|, ...).

    Parametros
    ----------
    c0 : float ou array (K,)
        Custo de base de cada celula (> 0), ver base_cost.
    grad_h : array (2,) ou (K, 2)
        Gradiente da altura do piso em cada celula.
    params : RampParams
        Parametros (padrao: valores estipulados para o Burger).

    Retorna
    -------
    (M, omega)
        Uma celula: M (2, 2) e omega (2,). K celulas: M (K, 2, 2) e omega (K, 2).
        Um c0 escalar ou um grad_h unico e repetido para as K celulas. Celulas com
        phi > phi_lim sao calculadas sem erro (o I3 as transforma em obstaculo).
    """
    c0 = np.asarray(c0, dtype=float)
    g = _gradients(grad_h)
    if c0.ndim > 1:
        raise ValueError(f'c0 deve ser escalar ou ter forma (K,); recebido {c0.shape}')
    single = c0.ndim == 0 and g.ndim == 1
    try:
        k = np.broadcast_shapes(c0.shape, g.shape[:-1])
    except ValueError:
        raise ValueError(f'numero de celulas diferente: c0 {c0.shape}, grad_h {g.shape}') from None
    k = k if k else (1,)
    c0 = np.broadcast_to(c0, k)
    g = np.broadcast_to(g, k + (2,))
    if (c0 <= 0).any():
        raise ValueError('c0 deve ser > 0 em todas as celulas')

    t = np.linalg.norm(g, axis=-1)
    delta = descent_risk(t, params.delta_max, params.phi_lim_deg)
    cb = c0
    n = np.stack((-g[:, 1], g[:, 0]), axis=-1)
    M = (cb ** 2)[:, None, None] * np.eye(2) \
        + params.rho_f * g[:, :, None] * g[:, None, :] \
        + params.rho_l * n[:, :, None] * n[:, None, :]
    omega = (params.eps - delta)[:, None] * g
    if single:
        return M[0], omega[0]
    return M, omega
