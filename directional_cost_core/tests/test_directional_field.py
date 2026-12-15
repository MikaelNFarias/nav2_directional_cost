"""Testes do campo completo, da validacao e do arquivo do campo (Secao 4.6)."""
import math

import numpy as np
import pytest
import yaml

from directional_cost_core.combined import combined_metric
from directional_cost_core.directional_field import (CHANNELS, build_field, edge_cost,
                                                     free_mask_from_map, load_field, save_field,
                                                     validate_field)
from directional_cost_core.field import Grid, corridor_field
from directional_cost_core.metric import asymmetry_ratio, cost_lower_bound
from directional_cost_core.ramp import RampParams
from directional_cost_core.ramp_profile import RampProfile, ramp_slope_field
from directional_cost_core.rules import load_rules

GRID = Grid(-1.0, 0.5, 0.05, 120, 60)            # 6 m x 3 m, origem fora do zero
SPEC = {'ramps': [dict(name='r1', axis='x', along=[1.5, 4.5], across=[1.3, 2.4], height=0.10,
                       slope_start_deg=8.0, slope_end_deg=5.0, transition_length=0.4),
                  dict(name='ingreme', axis='y', along=[0.6, 1.4], across=[4.55, 4.95], height=0.10,
                       slope_start_deg=20.0, slope_end_deg=20.0, transition_length=0.1)]}
RULES = """
version: 1
spec: spec.yaml
weights: {w: 2.0, lam: 2.0}
transitions: {beta: 0.3, beta_c: 0.3}
corridors:
  - {name: U, type: mao_unica, points: [[-0.5, 1.85], [4.8, 1.85]], width: 1.2}
  - {name: D, type: mao_dupla, points: [[4.8, 3.0], [-0.5, 3.0]], width: 0.9}
ramps:
  - {name: r1}
  - {name: ingreme}
"""


@pytest.fixture
def files(tmp_path):
    (tmp_path / 'spec.yaml').write_text(yaml.safe_dump(SPEC))
    (tmp_path / 'rules.yaml').write_text(RULES)
    return tmp_path


@pytest.fixture
def fld(files):
    rules = load_rules(str(files / 'rules.yaml'))
    return build_field(GRID, rules, sources={'rules': 'rules.yaml', 'spec': 'spec.yaml'})


def test_campo_combina_corredores_e_rampas(files, fld):
    rules = load_rules(str(files / 'rules.yaml'))
    kappa, e = corridor_field(GRID, rules.corridors, 0.3, 0.3)
    grad, steep = ramp_slope_field(GRID, [RampProfile.from_spec(r) for r in SPEC['ramps']], 15.0)
    np.testing.assert_array_equal(fld.kappa, kappa)
    np.testing.assert_array_equal(fld.e, e)
    np.testing.assert_array_equal(fld.grad_h, grad)
    np.testing.assert_array_equal(fld.steep, steep)
    assert steep.sum() > 0                                   # a rampa de 20 graus tem celulas steep
    both = (fld.kappa > 0) & (np.linalg.norm(fld.grad_h, axis=-1) > 0)
    assert both.sum() > 100                                  # corredor U passa sobre a rampa r1
    assert (fld.w, fld.lam) == (2.0, 2.0)


def test_validacao_bate_com_combined_metric_celula_a_celula(fld):
    report, q, lower = validate_field(fld)
    free = ~fld.steep
    assert report.cells_validated == free.sum()
    assert np.isnan(q[fld.steep]).all() and not np.isnan(q[free]).any()
    rng = np.random.default_rng(20261220)
    cells = np.argwhere(free)
    for j, i in cells[rng.choice(len(cells), 200, replace=False)]:
        M, w = combined_metric(1.0, fld.grad_h[j, i], fld.kappa[j, i], fld.e[j, i], 2.0, RampParams())
        assert q[j, i] == pytest.approx(asymmetry_ratio(M, w), abs=1e-12)
        assert lower[j, i] == pytest.approx(cost_lower_bound(M, w), abs=1e-12)


def test_relatorio(fld):
    report, q, lower = validate_field(fld)
    X, Y = GRID.cell_centers()
    assert report.q_max == pytest.approx(np.nanmax(q))
    j, i = report.q_max_cell
    assert q[j, i] == report.q_max and report.q_max_xy == (pytest.approx(X[j, i]), pytest.approx(Y[j, i]))
    assert report.C_min == pytest.approx(np.nanmin(lower))
    j, i = report.C_min_cell
    assert lower[j, i] == report.C_min
    assert report.cells_q_ge_0_9 == int(np.sum(q[~np.isnan(q)] >= 0.9))
    assert report.cells_q_ge_1 == int(np.sum(q[~np.isnan(q)] >= 1.0))
    # fora de corredores e rampas: q = 0 e limite = c_b = c0 + eps C_rr
    plain = (fld.kappa == 0) & (np.linalg.norm(fld.grad_h, axis=-1) == 0)
    np.testing.assert_allclose(q[plain], 0.0, atol=1e-15)
    np.testing.assert_allclose(lower[plain], 1.0 + 4.0 * 0.02)
    assert 'q maximo' in report.text() and fld.validation['q_max'] == report.q_max


def test_validacao_so_nas_celulas_livres(fld):
    free = np.zeros(fld.kappa.shape, dtype=bool)
    free[10:20, 30:40] = True
    report, q, _ = validate_field(fld, free)
    assert report.cells_validated == 100
    assert np.isnan(q[~free]).all()
    with pytest.raises(ValueError):
        validate_field(fld, np.zeros((3, 3), dtype=bool))


def test_q_maior_que_1_e_reportado_sem_erro(fld):
    fld.lam = 1000.0                                          # forca q perto de 1 no corredor
    fld.ramp_params = RampParams(eps=200.0)                   # e q > 1 na rampa
    report, q, lower = validate_field(fld)
    assert report.cells_q_ge_1 > 0 and report.cells_q_ge_0_9 >= report.cells_q_ge_1
    assert np.isnan(lower[q >= 1.0]).all()


def test_ida_e_volta(tmp_path, fld):
    validate_field(fld)
    path = tmp_path / 'campo.yaml'
    bin_path = save_field(str(path), fld)
    assert bin_path == str(tmp_path / 'campo.bin')
    back = load_field(str(path))
    assert back.grid == GRID
    np.testing.assert_allclose(back.kappa, fld.kappa, atol=1e-6)
    on = fld.kappa > 1e-6
    np.testing.assert_allclose(back.e[on], fld.e[on], atol=1e-6)
    np.testing.assert_allclose(back.grad_h, fld.grad_h, atol=1e-7)
    np.testing.assert_array_equal(back.steep, fld.steep)
    np.testing.assert_array_equal(back.channels(), fld.channels())      # identico em float32
    assert (back.w, back.lam, back.ramp_params) == (fld.w, fld.lam, fld.ramp_params)
    assert back.validation == fld.validation and back.sources == fld.sources
    # gravar de novo o que foi lido da o mesmo arquivo
    save_field(str(tmp_path / 'de_novo.yaml'), back)
    assert (tmp_path / 'de_novo.bin').read_bytes() == (tmp_path / 'campo.bin').read_bytes()


def test_formato_do_binario(tmp_path, fld):
    save_field(str(tmp_path / 'c.yaml'), fld)
    raw = (tmp_path / 'c.bin').read_bytes()
    H, W, C = GRID.height, GRID.width, len(CHANNELS)
    assert len(raw) == H * W * C * 4
    data = np.frombuffer(raw, dtype='<f4').reshape(H, W, C)
    j, i = np.argwhere(fld.kappa > 0.5)[0]
    k = (j * W + i) * C
    np.testing.assert_allclose(np.frombuffer(raw[4 * k:4 * (k + 5)], dtype='<f4'), data[j, i])
    np.testing.assert_allclose(data[j, i, 0:2], fld.kappa[j, i] * fld.e[j, i], rtol=1e-6)
    np.testing.assert_array_equal(np.unique(data[..., 4]), [0.0, 1.0])
    # linha 0 = menor y: a rampa 'ingreme' (y de 0.6 a 1.4) fica nas primeiras linhas
    rows = np.nonzero(data[..., 4].any(axis=1))[0]
    assert rows.max() < (1.4 - GRID.origin_y) / GRID.resolution
    meta = yaml.safe_load((tmp_path / 'c.yaml').read_text())
    assert meta['channels'] == list(CHANNELS) and meta['byte_order'] == 'little'
    assert meta['origin'] == [-1.0, 0.5] and (meta['width'], meta['height']) == (W, H)


def test_arquivo_invalido(tmp_path, fld):
    save_field(str(tmp_path / 'c.yaml'), fld)
    (tmp_path / 'c.bin').write_bytes((tmp_path / 'c.bin').read_bytes()[:-4])
    with pytest.raises(ValueError, match='esperado'):
        load_field(str(tmp_path / 'c.yaml'))
    meta = yaml.safe_load((tmp_path / 'c.yaml').read_text())
    meta['format_version'] = 99
    (tmp_path / 'c.yaml').write_text(yaml.safe_dump(meta))
    with pytest.raises(ValueError, match='versao'):
        load_field(str(tmp_path / 'c.yaml'))


def test_mascara_livre_do_mapa(tmp_path):
    # 3 colunas x 2 linhas; linha de cima da imagem = maior y
    (tmp_path / 'm.pgm').write_bytes(b'P5\n3 2\n255\n' + bytes([254, 0, 205, 254, 254, 0]))
    (tmp_path / 'm.yaml').write_text('image: m.pgm\nresolution: 0.05\norigin: [0, 0, 0]\n'
                                     'negate: 0\noccupied_thresh: 0.65\nfree_thresh: 0.196\n')
    free = free_mask_from_map(str(tmp_path / 'm.yaml'))
    np.testing.assert_array_equal(free, [[True, True, False], [True, False, False]])


def test_sem_rampas_nas_regras(tmp_path):
    (tmp_path / 'r.yaml').write_text('version: 1\nweights: {w: 1.0, lam: 2.0}\ncorridors:\n'
                                     '  - {name: U, type: mao_unica, points: [[0, 1], [4, 1]], width: 1}\n')
    fld = build_field(GRID, load_rules(str(tmp_path / 'r.yaml')))
    np.testing.assert_array_equal(fld.grad_h, 0.0)
    report, _, _ = validate_field(fld)
    # so corredor: forma normalizada, q = a / (1 + a) = 0.5 e limite = c_b
    assert report.q_max == pytest.approx(0.5)
    assert report.C_min == pytest.approx(1.08)
    assert math.isfinite(report.C_min)


def test_edge_cost(fld):
    cb = 1.0 + 4.0 * 0.02
    # corredor U (+x, kappa = 1 no miolo, y = 1.85), fora da rampa r1 (x de 1.5 a 4.5)
    assert edge_cost(fld, 1.0, 0.5, 1.85, 0.9, 1.85) == pytest.approx(0.4 * cb)
    assert edge_cost(fld, 1.0, 0.9, 1.85, 0.5, 1.85) == pytest.approx(0.4 * cb * 3)
    # fora da grade: so c_b
    assert edge_cost(fld, 2.0, -5.0, -5.0, -5.0, -4.5) == pytest.approx(0.5 * 2.08)
    assert edge_cost(fld, 1.0, 1.0, 1.0, 1.0, 1.0) == 0.0
    # igual ao custo da metrica do ponto medio
    x0, y0, x1, y1 = 2.0, 1.6, 2.3, 2.0
    j, i = int((1.8 - 0.5) / 0.05), int((2.15 + 1.0) / 0.05)
    M, w = combined_metric(1.3, fld.grad_h[j, i], fld.kappa[j, i], fld.e[j, i], 2.0, RampParams())
    from directional_cost_core.cost import randers_cost
    assert edge_cost(fld, 1.3, x0, y0, x1, y1) == pytest.approx(randers_cost(M, w, [0.3, 0.4]), abs=1e-14)
