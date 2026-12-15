"""Testes dos calculos da visualizacao (sem ROS)."""
import math

import numpy as np
import pytest

from directional_cost_core.directional_field import DirectionalField, validate_field
from directional_cost_core.field import Grid
from directional_cost_core.ramp import RampParams
from directional_cost_ros.field_visuals import (STEEP_VALUE, corridor_arrows, q_grid, sample_indices,
                                                slope_arrows)

GRID = Grid(1.0, -2.0, 0.05, 40, 20)          # 2 m x 1 m


def make_field():
    H, W = GRID.height, GRID.width
    kappa = np.zeros((H, W))
    e = np.zeros((H, W, 2))
    kappa[:10, :] = 0.8                         # metade de baixo: corredor para +x
    e[:10, :] = [1.0, 0.0]
    kappa[10:, :20] = 0.03                      # abaixo de kappa_min: sem seta
    e[10:, :20] = [0.0, 1.0]
    grad = np.zeros((H, W, 2))
    grad[10:, 20:] = [0.0, -math.tan(math.radians(5.0))]     # rampa subindo para -y
    steep = np.zeros((H, W), dtype=bool)
    steep[-1, -1] = True
    return DirectionalField(GRID, kappa, e, grad, steep, w=2.0, lam=2.0, ramp_params=RampParams())


def test_amostragem_a_cada_0_25_m():
    J, I = sample_indices(GRID, 0.25)
    assert len(np.unique(I)) == 8 and len(np.unique(J)) == 4
    X, Y = GRID.cell_centers()
    np.testing.assert_allclose(np.unique(X[J, I]), 1.125 + 0.25 * np.arange(8))   # centros exatos
    J2, I2 = sample_indices(GRID, 0.25, offset=0.125)
    assert not set(zip(J, I)) & set(zip(J2, I2))           # malhas intercaladas
    with pytest.raises(ValueError):
        sample_indices(GRID, 0.0)


def test_setas_do_corredor():
    fld = make_field()
    arrows = corridor_arrows(fld, 0.25, 0.05, 0.2)
    assert len(arrows) == 8 * 2                            # so a metade de baixo (kappa = 0.8)
    for x, y, dx, dy in arrows:
        assert y < -2.0 + 0.5
        assert (dx, dy) == pytest.approx((0.2 * 0.8, 0.0))     # comprimento proporcional a kappa


def test_setas_da_rampa_em_outra_malha():
    fld = make_field()
    arrows = slope_arrows(fld, 0.25, 0.2)
    t_ref = math.tan(math.radians(15.0))
    assert len(arrows) > 0
    for x, y, dx, dy in arrows:
        assert x > 2.0 and y > -1.5
        assert dx == 0.0 and dy == pytest.approx(-0.2 * math.tan(math.radians(5.0)) / t_ref)


def test_q_grid():
    fld = make_field()
    values, report = q_grid(fld, 1.0, 1.0)
    _, q, _ = validate_field(fld, None, 1.0)
    assert values.dtype == np.int8 and values.shape == (GRID.height, GRID.width)
    assert values[-1, -1] == STEEP_VALUE
    ok = ~np.isnan(q)
    np.testing.assert_array_equal(values[ok], np.round(100 * q[ok]).astype(np.int8))
    assert values.max() == round(100 * report.q_max)
    v2, _ = q_grid(fld, 1.0, 0.5)                          # escala: 100 = q 0.5
    np.testing.assert_array_equal(v2[ok], np.clip(np.round(200 * q[ok]), 0, 100).astype(np.int8))
