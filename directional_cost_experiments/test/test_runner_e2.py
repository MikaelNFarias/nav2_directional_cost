"""Executor (I10.1): a configuracao do E2 so com os 12 pares entre estacoes, nos dois
campos. Confere com o que ja estava gravado no I6.1, I6.6 e I8.1
(experiments/scripts/check_e2_i101.py) e roda duas vezes: o metrics.csv tem de sair
identico, exceto as colunas de tempo."""
import csv
import importlib.util
import os

import pytest

from directional_cost_experiments import runner

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
CONFIG = os.path.join(REPO, 'experiments', 'config', 'E2.yaml')


def exe():
    return os.environ.get('SMAC2D_OFFLINE') or runner.default_exe()


def without_time(path):
    with open(path) as f:
        lines = f.read().splitlines()
    head = [ln for ln in lines if ln.startswith('#')]
    rows = list(csv.DictReader(ln for ln in lines if not ln.startswith('#')))
    return head, [{k: v for k, v in r.items() if k not in runner.TIME_COLUMNS} for r in rows]


@pytest.fixture(scope='module')
def two_runs(tmp_path_factory):
    cfg = runner.load_config(CONFIG)
    outs = []
    for k in range(2):
        out = str(tmp_path_factory.mktemp(f'e2_{k}'))
        runner.Runner(cfg, REPO, out, exe(), log=lambda *a: None).run(['stations'])
        outs.append(out)
    return outs


def test_linhas_e_colunas(two_runs):
    _, rows = without_time(os.path.join(two_runs[0], 'metrics.csv'))
    # por campo: 12 original + 12 completo + 12 congelado (rumo principal) + 4 x 12 sensibilidade
    assert len(rows) == 2 * 12 * (3 + 4)
    for r in rows:
        assert r['ok'] == '1'
        if r['method'] == 'congelado':
            assert int(r['psi_deg']) % 45 == 0
            assert r['psi_source'] in (runner.PSI_PRINCIPAL, runner.PSI_SENS)
        else:
            assert r['psi_deg'] == '' and r['psi_source'] == ''
        assert r['reverse_pair'] == r['pair'][2:] + r['pair'][:2]
        assert float(r['hausdorff_raw_m']) >= 0.0


def test_duas_execucoes_identicas(two_runs):
    a, b = (without_time(os.path.join(d, 'metrics.csv')) for d in two_runs)
    assert a == b


def test_bate_com_i66_e_i81(two_runs):
    spec = importlib.util.spec_from_file_location(
        'check_e2_i101', os.path.join(REPO, 'experiments', 'scripts', 'check_e2_i101.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    c = mod.check(two_runs[0])
    print('\n'.join(c.lines), f'\n{c.n} comparacoes; maior diferenca em comprimento {c.max_diff:.3g}, '
          f'relativa no custo {c.max_rel:.3g}')
    assert c.fail == []
