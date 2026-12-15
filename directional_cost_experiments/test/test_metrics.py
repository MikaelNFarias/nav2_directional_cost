"""Metricas (I10.1) em caminhos sinteticos de resultado conhecido.

Campo sintetico 40 x 20 celulas de 0,05 m: corredor com kappa = 1 e e = +x nas linhas
j = 4..15, linha central (b = 1) na linha j = 10, gamma = 0,5; costmap livre (m = 0).
Com lambda = 2 e kappa = 1: a favor custa c0, contra 3 c0, de lado 2 c0 (metrica do
corredor)."""
import math

import numpy as np
import pytest

from directional_cost_core.directional_field import DirectionalField
from directional_cost_core.field import Grid
from directional_cost_core.ramp import RampParams
from directional_cost_experiments import metrics as M

RES = 0.05
W, H = 40, 20


def field(gamma=0.5):
    kappa = np.zeros((H, W))
    e = np.zeros((H, W, 2))
    kappa[4:16] = 1.0
    e[4:16, :, 0] = 1.0
    b = np.zeros((H, W))
    b[10] = 1.0
    return DirectionalField(grid=Grid(0.0, 0.0, RES, W, H), kappa=kappa, e=e, grad_h=np.zeros((H, W, 2)),
                            steep=np.zeros((H, W), bool), w=2.0, lam=2.0, ramp_params=RampParams(),
                            b=b, gamma=gamma)


def costmap(m=0):
    return M.Costmap(np.full((H, W), m, dtype=np.uint8), RES, 0.0, 0.0)


def row(j, i0=1, i1=21):
    """Centros das celulas (i, j), i de i0 a i1 (passos de 0,05 m, 1 m ao todo)."""
    y = (j + 0.5) * RES
    return [((i + 0.5) * RES, y) for i in range(i0, i1 + 1)]


def test_reta_a_favor():
    f, p = field(), row(6)
    m = M.plan_metrics(f, costmap(), p)
    assert m['length_m'] == pytest.approx(1.0, abs=1e-12)
    assert m['dcost'] == pytest.approx(1.0, abs=1e-9)
    assert m['contra_m'] == 0.0
    assert m['b_int_m'] == 0.0


def test_reta_contra():
    f, p = field(), row(6)[::-1]
    m = M.plan_metrics(f, costmap(), p)
    assert m['dcost'] == pytest.approx(3.0, abs=1e-9)
    assert m['contra_m'] == pytest.approx(1.0, abs=1e-12)
    assert m['b_int_m'] == 0.0


def test_reta_sobre_a_linha_central():
    f = field()
    m = M.plan_metrics(f, costmap(), row(10))
    assert m['b_int_m'] == pytest.approx(1.0, abs=1e-12)
    assert m['dcost'] == pytest.approx(1.5, abs=1e-9)          # c0' = c0 (1 + 0,5 * 1)
    assert m['contra_m'] == 0.0
    m = M.plan_metrics(f, costmap(), row(10)[::-1])
    assert m['b_int_m'] == pytest.approx(1.0, abs=1e-12)
    assert m['dcost'] == pytest.approx(4.5, abs=1e-9)          # 3 c0'
    assert m['contra_m'] == pytest.approx(1.0, abs=1e-12)
    # sem penalidade (gamma = 0), b ainda e medido mas nao entra no custo
    assert M.plan_metrics(field(gamma=0.0), costmap(), row(10))['dcost'] == pytest.approx(1.0, abs=1e-9)


def test_de_lado_e_fora_do_corredor():
    f = field()
    up = [(0.525, (j + 0.5) * RES) for j in range(5, 10)]          # 4 passos para +y no corredor
    m = M.plan_metrics(f, costmap(), up)
    assert m['dcost'] == pytest.approx(0.2 * 2.0, abs=1e-9)
    assert m['contra_m'] == 0.0
    out = row(1)[::-1]                                             # contra, mas fora do corredor
    m = M.plan_metrics(f, costmap(), out)
    assert m['dcost'] == pytest.approx(1.0, abs=1e-9)
    assert m['contra_m'] == 0.0


def test_contramao_exige_kappa_acima_de_meio():
    f = field()
    f.kappa[6] = 0.5
    assert M.contra_length(f, row(6)[::-1]) == 0.0
    f.kappa[6] = 0.51
    assert M.contra_length(f, row(6)[::-1]) == pytest.approx(1.0, abs=1e-12)


def test_c0_do_costmap():
    f = field()
    # m = 126: c0 = 1 + 2 * 0,5 = 2
    assert M.plan_metrics(f, costmap(126), row(6))['dcost'] == pytest.approx(2.0, abs=1e-6)
    assert M.directional_cost(f, row(6), None) == pytest.approx(1.0, abs=1e-9)
    with pytest.raises(ValueError):
        M.directional_cost(f, [(0.5, 0.3), (-0.1, 0.3)], costmap())


def test_celula_de_destino():
    """Passo que cruza da linha j = 3 (sem corredor) para j = 4 (corredor), contra: conta
    pela celula de destino; o passo de volta nao conta."""
    f = field()
    a, b = (0.525, 3.5 * RES), (0.475, 4.5 * RES)
    assert M.contra_length(f, [a, b]) == pytest.approx(math.hypot(0.05, 0.05), abs=1e-12)
    assert M.contra_length(f, [b, a]) == 0.0


def test_hausdorff():
    a = row(6)
    assert M.hausdorff(a, a[::-1]) == pytest.approx(0.0, abs=1e-12)
    assert M.hausdorff(a, row(10)) == pytest.approx(0.2, abs=1e-12)
    # mesma reta com mais pontos: 0
    assert M.hausdorff([(0.0, 0.0), (1.0, 0.0)], [(0.0, 0.0), (0.3, 0.0), (1.0, 0.0)]) == pytest.approx(0.0, abs=1e-12)
    # L contra a diagonal: o canto (1, 0) esta a sqrt(0,5) da diagonal
    sq = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0)]
    diag = [(0.0, 0.0), (1.0, 1.0)]
    assert M.hausdorff(sq, diag) == pytest.approx(math.sqrt(0.5), abs=1e-12)
    # desvio retangular de 0,1 m
    p = [(0.0, 0.0), (2.0, 0.0)]
    q = [(0.0, 0.0), (0.0, 0.1), (2.0, 0.1), (2.0, 0.0)]
    assert M.hausdorff(p, q) == pytest.approx(0.1, abs=1e-12)
    # o maximo no meio de um segmento: o ponto (1, 0) de p esta a 0,5 m de r, cujos
    # vertices estao todos sobre p
    r = [(0.0, 0.0), (0.5, 0.0), (0.5, 1.0), (1.5, 1.0), (1.5, 0.0), (2.0, 0.0)]
    assert M.hausdorff(p, r) == pytest.approx(1.0, abs=1e-12)
    assert M.hausdorff([(0.0, 0.0), (0.5, 0.0), (1.5, 0.0), (2.0, 0.0)], [(0.0, 0.0), (0.5, 0.0), (1.0, 0.6),
                       (1.5, 0.0), (2.0, 0.0)]) == pytest.approx(0.6, abs=1e-12)
    # direcionada maior no interior: de (1, 0) ate r2 (que contorna por cima a 0,5 m)
    r2 = [(0.0, 0.0), (0.5, 0.0), (0.5, 0.5), (1.5, 0.5), (1.5, 0.0), (2.0, 0.0)]
    assert M.hausdorff(p, r2) == pytest.approx(0.5, abs=1e-12)
    assert M.hausdorff([(0.0, 0.0), (2.0, 0.0)], [(0.0, 0.0), (0.4, 0.0), (1.0, 0.3), (1.6, 0.0),
                       (2.0, 0.0)]) == pytest.approx(0.3, abs=1e-12)
