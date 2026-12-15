#!/usr/bin/env python3
"""E4 (I10.3): gera os campos do armazem e do anel com lambda em LAMBDAS.

Para cada campo e lambda, copia as regras do repositorio (rules_<campo>.yaml) trocando so
weights.lam, grava em experiments/results/E4/fields/rules_<campo>_lam<tag>.yaml (com spec
apontando para a especificacao do repositorio) e roda o gerador de sempre
(directional_cost_bringup/scripts/generate_field.py), que valida a metrica (q < 1). Se o
gerador recusar um campo, a recusa fica no log e o campo nao entra no E4 (sem contornar).

Grava field_<campo>_lam<tag>.{yaml,bin}, gerador_<campo>_lam<tag>.txt e
experiments/config/E4.yaml (so com os campos gerados) e, para lambda = 2, confere que o
campo e igual ao do repositorio.
"""
import os
import re
import subprocess
import sys

import yaml

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
CFG = os.path.join(REPO, 'directional_cost_bringup', 'config')
OUT = os.path.join(REPO, 'experiments', 'results', 'E4', 'fields')
LAMBDAS = (0.5, 1.0, 2.0, 4.0, 8.0)
FIELDS = ('warehouse', 'ring')


def tag(lam):
    return f'{lam:g}'.replace('.', 'p')


def main():
    os.makedirs(OUT, exist_ok=True)
    made, refused = [], []
    for f in FIELDS:
        text = open(os.path.join(CFG, f'rules_{f}.yaml')).read()
        spec = yaml.safe_load(text).get('spec')
        for lam in LAMBDAS:
            t = tag(lam)
            new, n = re.subn(r'(?m)^(  lam:\s*)[0-9.eE+-]+', lambda m: m.group(1) + repr(lam), text)
            assert n == 1, f'rules_{f}.yaml: esperava uma linha "  lam:"'
            if spec:
                new, n = re.subn(r'(?m)^spec:.*$', 'spec: ' + os.path.relpath(os.path.join(CFG, spec), OUT), new)
                assert n == 1
            rules = os.path.join(OUT, f'rules_{f}_lam{t}.yaml')
            with open(rules, 'w') as fo:
                fo.write(f'# GERADO por experiments/scripts/e4_fields_i103.py: copia de rules_{f}.yaml com '
                         f'weights.lam = {lam!r} (E4)\n' + new)
            out = os.path.join(OUT, f'field_{f}_lam{t}.yaml')
            r = subprocess.run([sys.executable, os.path.join(REPO, 'directional_cost_bringup', 'scripts',
                                                             'generate_field.py'),
                                '--rules', rules, '--out', out], cwd=REPO, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, text=True)
            with open(os.path.join(OUT, f'gerador_{f}_lam{t}.txt'), 'w') as fo:
                fo.write(f'$ generate_field.py --rules {os.path.relpath(rules, REPO)} --out '
                         f'{os.path.relpath(out, REPO)}\n(saida {r.returncode})\n' + r.stdout)
            if r.returncode == 0:
                made.append((f, lam, os.path.relpath(out, REPO)))
                v = yaml.safe_load(open(out))['validation']
                print(f'{f} lam {lam:g}: q_max {v["q_max"]:.4f}, C_min {v["C_min"]:.4f}')
            else:
                refused.append((f, lam))
                print(f'{f} lam {lam:g}: RECUSADO pelo gerador (saida {r.returncode}); ver gerador_{f}_lam{t}.txt')
    for f in FIELDS:
        a = open(os.path.join(OUT, f'field_{f}_lam2.bin'), 'rb').read()
        b = open(os.path.join(CFG, f'field_{f}.bin'), 'rb').read()
        print(f'{f} lam 2: .bin igual ao do repositorio: {a == b}')
    with open(os.path.join(REPO, 'experiments', 'config', 'E4.yaml'), 'w') as fo:
        fo.write('# GERADO por experiments/scripts/e4_fields_i103.py. Experimento E4 (sensibilidade a lambda):\n'
                 '# metodo completo nos campos com lambda em ' + ', '.join(f'{x:g}' for x in LAMBDAS)
                 + ' (o original roda junto, como base do comprimento extra).\n'
                 + (f'# Campos recusados pelo gerador: {refused}\n' if refused else '')
                 + 'experiment: E4\ncostmap: experiments/data/costmap_global_planning.yaml\n'
                 'params: directional_cost_bringup/config/nav2_params_burger_planning.yaml\nplanner_id: GridBased\n'
                 'fields:\n' + ''.join(f'  {f}_lam{tag(lam)}: {p}\n' for f, lam, p in made)
                 + 'pair_sets:\n  stations: experiments/pairs/stations.csv\n'
                 '  random_400: experiments/pairs/random_200_ida_volta.csv\nmethods: [original, completo]\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
