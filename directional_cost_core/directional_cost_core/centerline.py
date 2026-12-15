"""Penalidade da linha central dos corredores de mao dupla (I6.5, decisao do achado P17).

Nos corredores de mao dupla, andar sobre a linha central (onde as duas maos se
encontram e kappa vai a zero) fica mais caro, para o plano escolher uma das maos:

    c0' = c0 * (1 + gamma * b(d)),  b(d) = cos^2(pi d / (2 w)) para |d| < w, 0 fora,

com d a distancia ate a linha central (o segmento de p0 a p1) de cada regra de mao
dupla. Com mais de uma regra, vale o maior b. c0' substitui c0 em todas as formulas
(corredor, rampa e combinacao): e o custo de base que entra em combined_metric.

- b(0) = 1: em cima da linha central, c0' = (1 + gamma) c0;
- b(d) = 0 para d >= w: longe da linha central nada muda;
- gamma = 0, ou nenhuma regra de mao dupla: c0' = c0 * 1 = c0, exatamente.

Como d e a distancia ao segmento, a faixa penalizada passa w alem das pontas do
corredor, em meio circulo (b e continuo em toda a grade).
"""
import math

import numpy as np

__all__ = ['DEFAULT_GAMMA', 'DEFAULT_W', 'centerline_weight', 'centerline_penalty_field',
           'penalized_base_cost']

DEFAULT_GAMMA = 0.5
DEFAULT_W = 0.3


def centerline_weight(d, w):
    """b(d) = cos^2(pi d / (2 w)) para |d| < w e 0 fora."""
    if not w > 0.0:
        raise ValueError(f'w deve ser > 0; recebido {w}')
    d = np.abs(np.asarray(d, dtype=float))
    return np.where(d < w, np.cos(math.pi * d / (2.0 * w)) ** 2, 0.0)


def _segment_distance(X, Y, p0, p1):
    ax, ay = p0
    dx, dy = p1[0] - ax, p1[1] - ay
    L2 = dx * dx + dy * dy
    s = np.clip(((X - ax) * dx + (Y - ay) * dy) / L2, 0.0, 1.0)
    return np.hypot(X - (ax + s * dx), Y - (ay + s * dy))


def centerline_penalty_field(grid, corridors, w=DEFAULT_W):
    """b (H, W) em [0, 1]: maior b(d) entre as regras de mao dupla (0 sem nenhuma)."""
    X, Y = grid.cell_centers()
    b = np.zeros(X.shape)
    for rule in corridors:
        if rule.type == 'mao_dupla':
            b = np.maximum(b, centerline_weight(_segment_distance(X, Y, rule.p0, rule.p1), w))
    return b


def penalized_base_cost(c0, gamma, b):
    """c0' = c0 * (1 + gamma * b). Mesma conta de penalized_base_cost em
    directional_cost_cpp/metric.hpp."""
    return np.asarray(c0, dtype=float) * (1.0 + gamma * np.asarray(b, dtype=float))
