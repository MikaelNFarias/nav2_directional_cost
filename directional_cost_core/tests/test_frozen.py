"""Costmap congelado (I8.1): m' = 252 (C(u_psi) - 1) / w."""
import math
import os

import numpy as np
import pytest
import yaml

from directional_cost_core.directional_field import load_field
from directional_cost_core.frozen import frozen_costmap, frozen_value

REPO = os.path.join(os.path.dirname(__file__), '..', '..')


def _costmap():
    y = os.path.join(REPO, 'experiments', 'data', 'costmap_global_planning.yaml')
    meta = yaml.safe_load(open(y))
    return np.fromfile(os.path.join(os.path.dirname(y), meta['data_file']),
                       dtype=np.uint8).reshape(meta['size_y'], meta['size_x'])


def _field(name):
    return load_field(os.path.join(REPO, 'directional_cost_bringup', 'config', f'field_{name}.yaml'))


def test_c_igual_c0_da_m():
    m = np.arange(253)
    for w in (0.5, 1.0, 2.0, 3.7):
        mp, _ = frozen_value(1.0 + w * m / 252.0, w)
        np.testing.assert_array_equal(mp, m)


def test_saturacao_e_arredondamento():
    mp, _ = frozen_value([0.7, 1.0 - 1e-12, 3.0, 10.0, 1 + 2 * 10.49 / 252, 1 + 2 * 10.51 / 252], 2.0)
    assert list(mp) == [0, 0, 252, 252, 10, 11]


def test_campo_vazio_nao_muda_nada():
    fld = load_field(os.path.join(REPO, 'experiments', 'data', 'field_empty.yaml'))
    costs = _costmap()
    for psi in (0.0, 0.3, math.pi / 2, 2.0, math.pi, -2.5):
        out, rep = frozen_costmap(fld, costs, psi)
        np.testing.assert_array_equal(out, costs)
        assert (rep.cells_changed, rep.below_1, rep.above_252) == (0, 0, 0)
        assert rep.cells_free == int((costs <= 252).sum())


def test_corredor_e_celulas_ocupadas():
    fld, costs = _field('warehouse'), _costmap()
    assert costs[16, 100] == 0                       # corredor A (+x), kappa = 1
    a, _ = frozen_costmap(fld, costs, 0.0)
    b, _ = frozen_costmap(fld, costs, math.pi)
    s, _ = frozen_costmap(fld, costs, math.pi / 2)
    assert (a[16, 100], b[16, 100], s[16, 100]) == (0, 252, 126)
    occ = costs > 252
    np.testing.assert_array_equal(a[occ], costs[occ])
    np.testing.assert_array_equal(b[occ], costs[occ])
    with pytest.raises(ValueError):
        frozen_costmap(fld, costs[:10, :10], 0.0)
    with pytest.raises(ValueError):
        frozen_costmap(fld, costs, 0.0, w=0.0)
