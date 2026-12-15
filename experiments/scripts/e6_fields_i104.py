#!/usr/bin/env python3
"""E6 (I10.4): gera as variantes "so energia" do field_warehouse e do field_ring.

Copia as regras do repositorio (rules_<campo>.yaml) trocando so ramp_params.delta_max,
rho_f e rho_l para 0 (eps, phi_lim e o resto iguais; lambda = 2), grava em
experiments/results/E6/fields/rules_<campo>_so_energia.yaml e roda o gerador de sempre
(directional_cost_bringup/scripts/generate_field.py), que valida a metrica (q < 1). Se o
gerador recusar, a recusa fica no log e o campo nao entra no E6 (sem contornar).
Grava field_<campo>_so_energia.{yaml,bin}, gerador_<campo>_so_energia.txt e
experiments/config/E6.yaml.
"""
import os
import re
import subprocess
import sys

import yaml

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
CFG = os.path.join(REPO, 'directional_cost_bringup', 'config')
OUT = os.path.join(REPO, 'experiments', 'results', 'E6', 'fields')
FIELDS = ('warehouse', 'ring')
ZERO = ('delta_max', 'rho_f', 'rho_l')


def main():
    os.makedirs(OUT, exist_ok=True)
    made = []
    for f in FIELDS:
        text = open(os.path.join(CFG, f'rules_{f}.yaml')).read()
        spec = yaml.safe_load(text).get('spec')
        new = text
        for k in ZERO:
            new, n = re.subn(rf'(?m)^(  {k}:\s*)[0-9.eE+-]+', lambda m: m.group(1) + '0.0', new)
            assert n == 1, f'rules_{f}.yaml: esperava uma linha "  {k}:"'
        new, n = re.subn(r'(?m)^spec:.*$', 'spec: ' + os.path.relpath(os.path.join(CFG, spec), OUT), new)
        assert n == 1
        rules = os.path.join(OUT, f'rules_{f}_so_energia.yaml')
        with open(rules, 'w') as fo:
            fo.write(f'# GERADO por experiments/scripts/e6_fields_i104.py: copia de rules_{f}.yaml com '
                     'ramp_params.delta_max = rho_f = rho_l = 0 ("so energia", E6)\n' + new)
        out = os.path.join(OUT, f'field_{f}_so_energia.yaml')
        r = subprocess.run([sys.executable, os.path.join(REPO, 'directional_cost_bringup', 'scripts',
                                                         'generate_field.py'), '--rules', rules, '--out', out],
                           cwd=REPO, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        with open(os.path.join(OUT, f'gerador_{f}_so_energia.txt'), 'w') as fo:
            fo.write(f'$ generate_field.py --rules {os.path.relpath(rules, REPO)} --out {os.path.relpath(out, REPO)}\n'
                     f'(saida {r.returncode})\n' + r.stdout)
        for name, path in ((f, os.path.join(CFG, f'field_{f}.yaml')), (f + '_so_energia', out)):
            if os.path.exists(path) and (path != out or r.returncode == 0):
                v = yaml.safe_load(open(path))['validation']
                print(f'{name}: q_max {v["q_max"]:.4f} em (x, y) = {v["q_max_xy"]}, C_min {v["C_min"]:.4f}')
        if r.returncode == 0:
            made.append((f + '_so_energia', os.path.relpath(out, REPO)))
        else:
            print(f'{f} so energia: RECUSADO pelo gerador (saida {r.returncode})')
    with open(os.path.join(REPO, 'experiments', 'config', 'E6.yaml'), 'w') as fo:
        fo.write('# GERADO por experiments/scripts/e6_fields_i104.py. Experimento E6 (rampa: so energia x energia\n'
                 '# + risco): metodo completo, lambda = 2, campos padrao do repositorio e as variantes "so energia"\n'
                 '# (delta_max = rho_f = rho_l = 0). Mesmos pares do E2.\n'
                 'experiment: E6\ncostmap: experiments/data/costmap_global_planning.yaml\n'
                 'params: directional_cost_bringup/config/nav2_params_burger_planning.yaml\nplanner_id: GridBased\n'
                 'fields:\n  warehouse: directional_cost_bringup/config/field_warehouse.yaml\n'
                 '  ring: directional_cost_bringup/config/field_ring.yaml\n'
                 + ''.join(f'  {n}: {p}\n' for n, p in made)
                 + 'pair_sets:\n  stations: experiments/pairs/stations.csv\n'
                 '  random_400: experiments/pairs/random_200_ida_volta.csv\nmethods: [completo]\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
