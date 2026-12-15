#!/usr/bin/env python3
"""Reanalise do E2 (I10.3), sem rodar planos de novo: contramao por metodo em dois grupos
de pares, a partir de experiments/results/E2/metrics.csv:
- todos: todos os pares do conjunto;
- fora: so os pares com inicio E objetivo em celulas com kappa <= 0,5 no campo da linha
  (o mesmo limiar da contramao, metrics.CONTRA_KAPPA); nesses pares nenhum plano precisa
  andar contra a seta para sair do inicio ou chegar ao objetivo.
Congelado no rumo principal. Grava docs/evidencias/I10.3/e2_contramao_grupos.md.
"""
import csv
import math
import os
import sys

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
try:
    import directional_cost_core  # noqa: F401
except ImportError:
    sys.path.insert(0, os.path.join(REPO, 'directional_cost_core'))
from directional_cost_core.directional_field import load_field  # noqa: E402

CONTRA_KAPPA = 0.5
FIELDS = (('warehouse', 'Armazem'), ('ring', 'Anel'))
SETS = (('stations', 'experiments/pairs/stations.csv'), ('random_400', 'experiments/pairs/random_200_ida_volta.csv'))
METHODS = ('original', 'congelado', 'completo')


def rows(path):
    with open(path) as f:
        return list(csv.DictReader(line for line in f if not line.startswith('#')))


def main():
    R = [r for r in rows(os.path.join(REPO, 'experiments', 'results', 'E2', 'metrics.csv'))
         if r['method'] != 'congelado' or r['psi_source'] == 'primeiro_passo_completo']
    md = ['# E2: contramao por tipo de par (I10.3)', '',
          'Gerado por `experiments/scripts/e2_contra_grupos_i103.py` a partir de `experiments/results/E2/metrics.csv`',
          '(sem rodar planos). Grupo "fora": inicio e objetivo em celulas com kappa <= 0,5 no campo da linha.',
          'Congelado no rumo principal. Celulas: soma (m) | pares com contramao > 0 | maximo (m).', '',
          '| Campo | Pares | Grupo (n) | Caminho | Original | Congelado | Completo |',
          '|---|---|---|---|---|---|---|']
    for f, fname in FIELDS:
        fld = load_field(os.path.join(REPO, 'directional_cost_bringup', 'config', f'field_{f}.yaml'))
        g = fld.grid

        def kap(x, y):
            i, j = math.floor((x - g.origin_x) / g.resolution), math.floor((y - g.origin_y) / g.resolution)
            return fld.kappa[j, i]
        for s, pf in SETS:
            pairs = rows(os.path.join(REPO, pf))
            out = {p['name'] for p in pairs
                   if kap(float(p['sx']), float(p['sy'])) <= CONTRA_KAPPA
                   and kap(float(p['gx']), float(p['gy'])) <= CONTRA_KAPPA}
            for gname, sel in (('todos', {p['name'] for p in pairs}), ('fora', out)):
                for kind, kname in (('raw', 'bruto'), ('smoothed', 'suavizado')):
                    cells = []
                    for m in METHODS:
                        v = np.array([float(r[f'contra_{kind}_m']) for r in R if r['field'] == f
                                      and r['pair_set'] == s and r['method'] == m and r['pair'] in sel])
                        cells.append(f'{v.sum():.2f} \\| {int((v > 0).sum())} \\| {v.max() if v.size else 0:.2f}')
                    md.append(f'| {fname} | {s} | {gname} ({len(sel)}) | {kname} | ' + ' | '.join(cells) + ' |')
    md.append('')
    os.makedirs(os.path.join(REPO, 'docs', 'evidencias', 'I10.3'), exist_ok=True)
    with open(os.path.join(REPO, 'docs', 'evidencias', 'I10.3', 'e2_contramao_grupos.md'), 'w') as fo:
        fo.write('\n'.join(md))
    print('\n'.join(md))


if __name__ == '__main__':
    main()
