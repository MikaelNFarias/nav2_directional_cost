"""Calculos da visualizacao do campo, sem dependencia do ROS (testaveis com numpy puro)."""
import math

import numpy as np

from directional_cost_core.directional_field import validate_field

STEEP_VALUE = -1          # celulas steep na grade de q (desconhecido no RViz)


def sample_indices(grid, spacing, offset=0.0):
    """Indices (j, i) das celulas mais proximas de uma malha regular de passo 'spacing' (m),
    deslocada de 'offset' (m) em x e y a partir de origem + spacing / 2."""
    if not spacing > 0:
        raise ValueError(f'spacing deve ser > 0; recebido {spacing}')
    r = grid.resolution
    xs = np.arange(spacing / 2 + offset, grid.width * r, spacing)
    ys = np.arange(spacing / 2 + offset, grid.height * r, spacing)
    ii = np.unique(np.clip(np.floor(xs / r).astype(int), 0, grid.width - 1))
    jj = np.unique(np.clip(np.floor(ys / r).astype(int), 0, grid.height - 1))
    J, I = np.meshgrid(jj, ii, indexing='ij')
    return J.ravel(), I.ravel()


def corridor_arrows(fld, spacing=0.25, kappa_min=0.05, max_length=0.2):
    """Setas kappa*e: lista de (x, y, dx, dy), com comprimento max_length * kappa, centradas na
    celula, nas amostras com kappa > kappa_min."""
    X, Y = fld.grid.cell_centers()
    J, I = sample_indices(fld.grid, spacing)
    k = fld.kappa[J, I]
    on = k > kappa_min
    J, I, k = J[on], I[on], k[on]
    d = fld.e[J, I] * (max_length * k)[:, None]
    return [(float(X[j, i]), float(Y[j, i]), float(dx), float(dy))
            for j, i, (dx, dy) in zip(J, I, d)]


def slope_arrows(fld, spacing=0.25, max_length=0.2, t_ref=None, t_min=1e-4):
    """Setas de grad_h (sentido da subida): lista de (x, y, dx, dy), com comprimento
    max_length * |grad_h| / t_ref (t_ref padrao: tan(phi_lim)). Amostras deslocadas de meio
    passo em relacao as setas do corredor, para nao se sobreporem."""
    if t_ref is None:
        t_ref = math.tan(math.radians(fld.ramp_params.phi_lim_deg))
    X, Y = fld.grid.cell_centers()
    J, I = sample_indices(fld.grid, spacing, offset=spacing / 2)
    g = fld.grad_h[J, I]
    t = np.linalg.norm(g, axis=-1)
    on = t > t_min
    J, I, g = J[on], I[on], g[on]
    d = g * (max_length / t_ref)
    return [(float(X[j, i]), float(Y[j, i]), float(dx), float(dy))
            for j, i, (dx, dy) in zip(J, I, d)]


def q_grid(fld, c0=1.0, q_full_scale=1.0):
    """q da metrica combinada (custo de base c0 em todas as celulas) escalado para 0-100
    (100 = q_full_scale), em int8, linha 0 = menor y. Celulas steep: STEEP_VALUE.
    Devolve (valores (H, W) int8, relatorio da validacao)."""
    report, q, _ = validate_field(fld, None, c0=c0)
    v = np.clip(np.round(100.0 * q / q_full_scale), 0, 100)
    out = np.where(np.isnan(q), STEEP_VALUE, v).astype(np.int8)
    return out, report
