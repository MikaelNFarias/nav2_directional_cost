"""Campo congelado (estilo Jeong et al.): costmap isotropico para uma direcao fixa (I8.1).

O planejador original (Smac sem custo direcional) usa c0 = 1 + w m / 252 por celula, o
mesmo em qualquer direcao. Congelar o campo numa direcao fixa psi (u_psi = (cos psi,
sin psi)) e escolher, em cada celula livre, o valor m' do costmap que faz o custo do
original igual ao custo direcional naquela direcao:

    1 + w m' / 252 = C(u_psi)   =>   m' = 252 (C(u_psi) - 1) / w,

com C a metrica combinada da celula avaliada com o c0' da propria celula
(c0' = c0 (1 + gamma b), c0 = 1 + w m / 252, o m original). m' e arredondado
(floor(x + 0.5)) e saturado em [0, 252]. Celulas nao livres (m > 252: inscrita 253,
letal 254, desconhecida 255) ficam como estao.

- Sem campo na celula (kappa = 0, sem rampa, b = 0): C = c0 e m' = m.
- C < 1 (descida de rampa, por exemplo) da m' < 0: satura em 0; contado em below_1.
- m' > 252 satura em 252; contado em above_252.
A contagem usa uma folga de SAT_TOL (1e-9 em m'), para C = 3 c0 exato (contra o
corredor com kappa = 1 e m = 0, que da m' = 252) nao virar saturacao por arredondamento.

Mesma conta de directional_cost_cpp/frozen.hpp (freeze_costmap).
"""
import math
from dataclasses import asdict, dataclass

import numpy as np

from directional_cost_core.combined import combined_metric

__all__ = ['FrozenReport', 'frozen_costmap', 'frozen_value']

FREE_MAX = 252
SAT_TOL = 1e-9


@dataclass(frozen=True)
class FrozenReport:
    psi: float              # rad
    w: float
    cells_free: int         # m <= 252 (convertidas)
    cells_changed: int      # m' != m
    below_1: int            # C < 1: m' < 0, saturadas em 0
    above_252: int          # m' > 252, saturadas em 252

    def as_dict(self):
        return asdict(self)


def frozen_value(C, w):
    """m' = 252 (C - 1) / w arredondado e saturado em [0, 252] (C escalar ou array)."""
    x = FREE_MAX * (np.asarray(C, dtype=float) - 1.0) / w
    return np.clip(np.floor(x + 0.5), 0, FREE_MAX).astype(np.uint8), x


def frozen_costmap(fld, costs, psi, w=None):
    """Costmap congelado na direcao psi (rad).

    fld: DirectionalField na mesma grade do costmap; costs: array (H, W) uint8 com linha
    0 = menor y (como o costmap do Nav2); w: peso do costmap (padrao: fld.w, que deve ser
    o cost_travel_multiplier do Smac). Retorna (costs', FrozenReport).
    """
    costs = np.asarray(costs)
    if costs.shape != fld.kappa.shape:
        raise ValueError(f'costmap {costs.shape} e campo {fld.kappa.shape} com grades diferentes')
    w = float(fld.w if w is None else w)
    if not w > 0.0:
        raise ValueError(f'w deve ser > 0 (o congelado usa m\' = 252 (C - 1) / w); recebido {w}')
    out = costs.astype(np.uint8).copy()
    free = costs <= FREE_MAX
    idx = np.nonzero(free)
    m = costs[idx].astype(float)
    c0 = fld.base_cost(1.0 + w * m / 252.0, idx)          # c0' da celula
    M, om = combined_metric(c0, fld.grad_h[idx], fld.kappa[idx], fld.e[idx], fld.lam, fld.ramp_params)
    ux, uy = math.cos(psi), math.sin(psi)
    # mesma ordem das contas de Sym2::quad e randers_cost do C++
    quad = M[:, 0, 0] * ux * ux + 2.0 * M[:, 0, 1] * ux * uy + M[:, 1, 1] * uy * uy
    C = np.sqrt(np.maximum(quad, 0.0)) + (om[:, 0] * ux + om[:, 1] * uy)
    mp, x = frozen_value(C, w)
    out[idx] = mp
    rep = FrozenReport(psi=float(psi), w=w, cells_free=int(free.sum()),
                       cells_changed=int((mp != costs[idx]).sum()),
                       below_1=int((x < -SAT_TOL).sum()), above_252=int((x > FREE_MAX + SAT_TOL).sum()))
    return out, rep
