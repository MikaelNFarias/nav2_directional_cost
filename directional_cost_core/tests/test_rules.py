"""Testes da leitura do arquivo de regras."""
import pytest
import yaml

from directional_cost_core.ramp import RampParams
from directional_cost_core.rules import load_rules, parse_rules

EXEMPLO = """
version: 1
spec: ../mundo/spec.yaml
weights: {w: 1.5, lam: 2.0}
ramp_params: {eps: 3.0}
transitions: {beta: 0.25, beta_c: 0.4}
corridors:
  - {name: A, type: mao_unica, points: [[0, 0], [5, 0]], width: 1.2}
  - {name: B, type: mao_dupla, points: [[0, 3], [5, 3]], width: 2.0, kappa0: 0.8}
ramps:
  - {name: rampa_1}
"""


def test_le_exemplo(tmp_path):
    d = tmp_path / 'regras'
    d.mkdir()
    (d / 'r.yaml').write_text(EXEMPLO)
    r = load_rules(str(d / 'r.yaml'))
    assert (r.w, r.lam, r.beta, r.beta_c) == (1.5, 2.0, 0.25, 0.4)
    assert r.ramp_params == RampParams(eps=3.0)
    assert [c.name for c in r.corridors] == ['A', 'B']
    assert r.corridors[0].type == 'mao_unica' and r.corridors[0].kappa0 == 1.0
    assert r.corridors[1].kappa0 == 0.8 and r.corridors[1].tangent == (1.0, 0.0)
    assert [x.name for x in r.ramps] == ['rampa_1']
    assert r.spec_path == str(tmp_path / 'mundo' / 'spec.yaml')


@pytest.mark.parametrize('mudanca, msg', [
    ({'version': 2}, 'versao'),
    ({'weights': {'w': -1.0, 'lam': 1.0}}, 'weights.w'),
    ({'weights': {'w': 1.0, 'lam': 0.0}}, 'weights.lam'),
    ({'transitions': {'beta': 0.0, 'beta_c': 0.3}}, 'beta'),
    ({'corridors': [{'name': 'A', 'type': 'mao_unica', 'points': [[0, 0], [1, 0], [2, 0]], 'width': 1}]}, '2 pontos'),
    ({'corridors': [{'name': 'A', 'type': 'x', 'points': [[0, 0], [1, 0]], 'width': 1}]}, 'type'),
    ({'corridors': [{'name': 'A', 'type': 'mao_unica', 'points': [[0, 0], [1, 0]], 'width': 1}] * 2}, 'repetidos'),
    ({'ramp_params': {'phi_lim_deg': 95.0}}, 'phi_lim'),
    ({'ramp_params': {'C_rr': 0.02}}, 'C_rr saiu do modelo'),   # c_b = c0 (I6.0)
])
def test_erros(mudanca, msg):
    data = yaml.safe_load(EXEMPLO)
    data.update(mudanca)
    with pytest.raises(ValueError, match=msg):
        parse_rules(data)
