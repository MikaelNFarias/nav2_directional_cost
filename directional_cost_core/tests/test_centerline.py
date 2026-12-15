"""Penalidade da linha central dos corredores de mao dupla (I6.5)."""
import dataclasses
import math
import os

import numpy as np
import pytest

from directional_cost_core.centerline import centerline_penalty_field, centerline_weight, penalized_base_cost
from directional_cost_core.combined import combined_metric
from directional_cost_core.cost import randers_cost
from directional_cost_core.directional_field import (build_field, edge_cost, free_mask_from_map,
                                                     load_field, validate_field)
from directional_cost_core.field import Grid
from directional_cost_core.metric import asymmetry_ratio
from directional_cost_core.rules import CorridorRule, load_rules, parse_rules

B = os.path.join(os.path.dirname(__file__), '..', '..', 'directional_cost_bringup')
GRID = Grid(0.0, 0.0, 0.05, 160, 60)
DUPLA = CorridorRule(name='D', type='mao_dupla', p0=(1.0, 1.025), p1=(7.0, 1.025), width=2.0)
UNICA = CorridorRule(name='U', type='mao_unica', p0=(1.0, 2.5), p1=(7.0, 2.5), width=0.8)


def _rules(gamma, corridors=(DUPLA, UNICA)):
    r = parse_rules({'version': 1, 'weights': {'w': 2.0, 'lam': 2.0}})
    return dataclasses.replace(r, corridors=list(corridors), centerline_gamma=gamma)


def test_peso_b():
    assert centerline_weight(0.0, 0.3) == 1.0
    assert centerline_weight(0.15, 0.3) == pytest.approx(0.5)
    assert centerline_weight(0.3, 0.3) == 0.0 and centerline_weight(-0.5, 0.3) == 0.0


def test_regras_padrao_e_invalidas():
    r = parse_rules({'version': 1})
    assert (r.centerline_gamma, r.centerline_w) == (0.5, 0.3)
    r = parse_rules({'version': 1, 'centerline_penalty': {'gamma': 0.2, 'w': 0.4}})
    assert (r.centerline_gamma, r.centerline_w) == (0.2, 0.4)
    with pytest.raises(ValueError):
        parse_rules({'version': 1, 'centerline_penalty': {'gamma': -1}})
    with pytest.raises(ValueError):
        parse_rules({'version': 1, 'centerline_penalty': {'w': 0}})


def test_b_so_na_mao_dupla():
    b = centerline_penalty_field(GRID, [DUPLA, UNICA], 0.3)
    assert b[20, 60] == 1.0                                  # celula sobre a linha central y = 1.025
    assert (b[40:, :] == 0).all()                            # mao unica: sem penalidade


def test_a_em_cima_da_linha_central_custa_1_mais_gamma():
    gamma, c0 = 0.5, 1.7
    # formula: com kappa = 1, a favor custa c0' = (1 + gamma) c0
    M, w = combined_metric(penalized_base_cost(c0, gamma, 1.0), np.zeros(2), 1.0, np.array([1.0, 0.0]), 2.0)
    assert randers_cost(M, w, np.array([1.0, 0.0])) == pytest.approx((1 + gamma) * c0, rel=1e-12)
    # no campo: na linha central kappa = 0 e qualquer direcao custa (1 + gamma) c0
    f = build_field(GRID, _rules(gamma))
    x, y = 3.025, 1.025
    assert edge_cost(f, c0, x - 0.05, y, x, y) == pytest.approx(0.05 * (1 + gamma) * c0, rel=1e-12)
    assert edge_cost(f, c0, x + 0.05, y, x, y) == pytest.approx(0.05 * (1 + gamma) * c0, rel=1e-12)


def test_b_longe_da_linha_central_nada_muda_e_gamma_0_e_identico():
    f0, f5 = build_field(GRID, _rules(0.0)), build_field(GRID, _rules(0.5))
    _, q0, l0 = validate_field(f0)
    _, q5, l5 = validate_field(f5)
    far = f5.b == 0
    assert far.sum() > 0 and (~far).sum() > 0
    np.testing.assert_array_equal(q0[far], q5[far])
    np.testing.assert_array_equal(l0[far], l5[far])
    # gamma = 0: identico ao campo sem b, bit a bit
    fn = dataclasses.replace(f0, b=None, gamma=0.0)
    fn.__post_init__()
    rng = np.random.default_rng(7)
    for _ in range(2000):
        x0, y0, x1, y1 = rng.uniform(0, 8), rng.uniform(0, 3), rng.uniform(0, 8), rng.uniform(0, 3)
        c0 = rng.uniform(1, 3)
        assert edge_cost(f0, c0, x0, y0, x1, y1) == edge_cost(fn, c0, x0, y0, x1, y1)
        if 0 <= math.floor(x1 / 0.05) < 160 and f5.b[math.floor(y1 / 0.05), math.floor(x1 / 0.05)] == 0:
            assert edge_cost(f5, c0, x0, y0, x1, y1) == edge_cost(f0, c0, x0, y0, x1, y1)


V1 = os.path.join(os.path.dirname(__file__), '..', '..', 'directional_cost_cpp', 'test', 'data',
                  'field_warehouse_v1.yaml')                 # field_warehouse de antes do I6.6


def test_campo_v1_lido_sem_penalidade():
    f = load_field(V1)
    assert f.gamma == 0.0 and (f.b == 0).all()


def test_campos_do_repositorio_com_penalidade():
    """I6.6: field_warehouse e field_ring na versao 2; o anel nao tem mao dupla (b = 0)."""
    w = load_field(os.path.join(B, 'config', 'field_warehouse.yaml'))
    r = load_field(os.path.join(B, 'config', 'field_ring.yaml'))
    assert (w.gamma, w.centerline_w, r.gamma) == (0.5, 0.3, 0.5)
    assert int((w.b > 0).sum()) == 2032 and (r.b == 0).all()
    old = load_field(V1)
    np.testing.assert_array_equal(w.channels()[..., :5], old.channels()[..., :5])
    assert w.validation['C_min'] == old.validation['C_min']


def test_c_cmin_nao_muda_e_d_q_nao_aumenta_no_armazem():
    r = load_rules(os.path.join(B, 'config', 'rules_warehouse.yaml'))
    grid = Grid.from_map_yaml(os.path.join(B, 'maps', 'warehouse.yaml'))
    free = free_mask_from_map(os.path.join(B, 'maps', 'warehouse.yaml'))
    rep0, q0, _ = validate_field(build_field(grid, dataclasses.replace(r, centerline_gamma=0.0)), free)
    f5 = build_field(grid, dataclasses.replace(r, centerline_gamma=0.5))
    rep5, q5, _ = validate_field(f5, free)
    assert (f5.b > 0).sum() > 1000
    assert rep5.C_min == rep0.C_min == load_field(V1).validation['C_min']
    ok = ~np.isnan(q0)
    assert (q5[ok] <= q0[ok] + 1e-12).all()


def test_d_q_nao_aumenta_sem_rampa():
    rng = np.random.default_rng(3)
    for _ in range(2000):
        c0, k, th, f = rng.uniform(1, 3), rng.uniform(0, 1), rng.uniform(-3, 3), 1 + 0.5 * rng.uniform()
        e = np.array([math.cos(th), math.sin(th)])
        assert asymmetry_ratio(*combined_metric(c0 * f, np.zeros(2), k, e, 2.0)) <= \
            asymmetry_ratio(*combined_metric(c0, np.zeros(2), k, e, 2.0)) + 1e-12
