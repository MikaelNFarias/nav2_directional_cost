#!/usr/bin/env python3
"""Confere o E2 nos pares entre estacoes com o que ja estava gravado (I10.1).

Le <dir>/metrics.csv e <dir>/runs/stations (saida do run_experiment) e compara:
- original com a referencia do I6.1 (experiments/reference/smac2d_original/stations) e
  com as colunas orig_* de experiments/results/I6.6/<campo>/stations/directional.csv;
- completo com experiments/results/I6.6/<campo>/stations (summary.csv, paths.csv,
  smoothed.csv e as colunas new_* de directional.csv);
- congelado no anel com psi = 0 e 180 graus (sensibilidade, e o rumo principal quando
  ele e 0 ou 180) com experiments/results/I8.1/ring_psi{000,180}/stations (summary.csv,
  paths.csv, smoothed.csv e frozen_cost.csv);
- os costmaps congelados da sensibilidade com directional_cost_cpp/test/data/golden_frozen.bin
  (os mesmos rumos k * 45 graus).
Caminhos e nos expandidos tem de ser identicos; comprimentos a TOL (absoluta) e custos
(calculados aqui em Python, la em C++) a COST_RTOL (relativa): no anel o Python satura
kappa em 1 na leitura (P16) e o C++ usa kappa*e como gravado (120 celulas com
kappa = 1 + 3e-8), o que muda a soma em ate ~4e-10 relativo (P23 do diario).

Uso: python3 experiments/scripts/check_e2_i101.py [experiments/results/E2] [--report arquivo]
"""
import argparse
import csv
import os
import sys

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
TOL = 1e-9
COST_RTOL = 1e-9
FIELDS = ('warehouse', 'ring')


def rows(path):
    with open(path) as f:
        return list(csv.DictReader(line for line in f if not line.startswith('#')))


def body(path):
    with open(path) as f:
        return [line for line in f if not line.startswith('#')]


def plans_by_pair(path):
    out = {}
    for line in body(path)[1:]:
        out.setdefault(line.split(',', 1)[0], []).append(line)
    return out


class Check:
    def __init__(self):
        self.lines, self.fail, self.n, self.max_diff, self.max_rel = [], [], 0, 0.0, 0.0

    def eq(self, what, a, b):
        self.n += 1
        if a != b:
            self.fail.append(f'{what}: {a!r} x {b!r}')

    def close(self, what, a, b):
        self.n += 1
        d = abs(float(a) - float(b))
        self.max_diff = max(self.max_diff, d)
        if not d <= TOL:
            self.fail.append(f'{what}: {a} x {b} (diferenca {d:.3g})')

    def close_rel(self, what, a, b):
        self.n += 1
        d = abs(float(a) - float(b))
        r = d / max(abs(float(b)), 1e-300)
        self.max_rel = max(self.max_rel, r)
        if not r <= COST_RTOL:
            self.fail.append(f'{what}: {a} x {b} (diferenca relativa {r:.3g})')


def check_run(c, label, mrows, run_dir, prev_dir, prev_cost, cols):
    """mrows: linhas do metrics.csv; run_dir: saida desta execucao para esses pares;
    prev_dir: execucao antiga; prev_cost: {par: linha} do CSV de custo antigo; cols: mapa
    coluna do metrics -> coluna do CSV antigo."""
    prev = {r['pair']: r for r in rows(os.path.join(prev_dir, 'summary.csv'))}
    new_p = plans_by_pair(os.path.join(run_dir, 'paths.csv'))
    old_p = plans_by_pair(os.path.join(prev_dir, 'paths.csv'))
    new_s = plans_by_pair(os.path.join(run_dir, 'smoothed.csv'))
    old_s = plans_by_pair(os.path.join(prev_dir, 'smoothed.csv'))
    for r in mrows:
        p, s = r['pair'], prev[r['pair']]
        for k in ('ok', 'n_cells', 'expanded'):
            c.eq(f'{label} {p} {k}', r[k], s[k])
        c.eq(f'{label} {p} caminho bruto', new_p.get(p), old_p.get(p))
        c.eq(f'{label} {p} plano suavizado', new_s.get(p), old_s.get(p))
        c.close(f'{label} {p} len_raw_m', r['len_raw_m'], s['length_raw_m'])
        c.close(f'{label} {p} len_smoothed_m', r['len_smoothed_m'], s['length_smoothed_m'])
        for mine, theirs in cols.items():
            c.close_rel(f'{label} {p} {mine}', r[mine], prev_cost[p][theirs])
    c.lines.append(f'{label}: {len(mrows)} planos')


def check(out_dir):
    c = Check()
    m = rows(os.path.join(out_dir, 'metrics.csv'))
    m = [r for r in m if r['pair_set'] == 'stations']
    runs = os.path.join(out_dir, 'runs', 'stations')
    ref = os.path.join(REPO, 'experiments', 'reference', 'smac2d_original', 'stations')
    for f in FIELDS:
        i66 = os.path.join(REPO, 'experiments', 'results', 'I6.6', f, 'stations')
        d66 = {r['pair']: r for r in rows(os.path.join(i66, 'directional.csv'))}
        sel = [r for r in m if r['field'] == f and r['method'] == 'original']
        check_run(c, f'{f} original x referencia I6.1 / I6.6 orig_*', sel, os.path.join(runs, 'original'), ref, d66,
                  {'dcost_raw': 'orig_dcost_raw', 'dcost_smoothed': 'orig_dcost_smoothed'})
        sel = [r for r in m if r['field'] == f and r['method'] == 'completo']
        check_run(c, f'{f} completo x I6.6', sel, os.path.join(runs, f, 'completo'), i66, d66,
                  {'dcost_raw': 'new_dcost_raw', 'dcost_smoothed': 'new_dcost_smoothed'})
    for psi in (0, 180):
        i81 = os.path.join(REPO, 'experiments', 'results', 'I8.1', f'ring_psi{psi:03d}', 'stations')
        fc = {r['pair']: r for r in rows(os.path.join(i81, 'frozen_cost.csv'))}
        cols = {'dcost_raw': 'dcost_raw', 'dcost_smoothed': 'dcost_smoothed'}
        sel = [r for r in m if r['field'] == 'ring' and r['method'] == 'congelado'
               and r['psi_source'] == 'sensibilidade' and r['psi_deg'] == str(psi)]
        check_run(c, f'ring congelado psi {psi} (sensibilidade) x I8.1', sel,
                  os.path.join(runs, 'ring', 'congelado', f'sens_psi{psi:03d}'), i81, fc, cols)
        sel = [r for r in m if r['field'] == 'ring' and r['method'] == 'congelado'
               and r['psi_source'] == 'primeiro_passo_completo' and r['psi_deg'] == str(psi)]
        check_run(c, f'ring congelado psi {psi} (rumo principal) x I8.1', sel,
                  os.path.join(runs, 'ring', 'congelado', f'principal_psi{psi:03d}'), i81, fc, cols)
    # costmaps congelados x golden (mesmos rumos)
    gdir = os.path.join(REPO, 'directional_cost_cpp', 'test', 'data')
    gold = np.fromfile(os.path.join(gdir, 'golden_frozen.bin'), dtype=np.uint8).reshape(-1, 160 * 300)
    gk = {(r['field'], int(r['k'])): n for n, r in enumerate(rows(os.path.join(gdir, 'golden_frozen.csv')))}
    ng = 0
    for f in FIELDS:
        for psi in (0, 90, 180, 270):
            fz = np.fromfile(os.path.join(runs, f, 'congelado', f'sens_psi{psi:03d}', 'frozen_costmap.bin'),
                             dtype=np.uint8)
            c.eq(f'{f} costmap congelado psi {psi} x golden_frozen', bool((fz == gold[gk[(f, psi // 45)]]).all()),
                 True)
            ng += 1
    c.lines.append(f'costmaps congelados x golden_frozen.bin: {ng}')
    return c


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dir', nargs='?', default=os.path.join(REPO, 'experiments', 'results', 'E2'))
    ap.add_argument('--report')
    a = ap.parse_args()
    c = check(a.dir)
    txt = '\n'.join(c.lines + [f'{c.n} comparacoes, {len(c.fail)} acima da tolerancia; maior diferenca '
                               f'em comprimento {c.max_diff:.3g} (tolerancia {TOL:g}); maior diferenca '
                               f'relativa no custo direcional {c.max_rel:.3g} (tolerancia {COST_RTOL:g})']
                    + c.fail) + '\n'
    print(txt, end='')
    if a.report:
        with open(a.report, 'w') as f:
            f.write(txt)
    return 1 if c.fail else 0


if __name__ == '__main__':
    sys.exit(main())
