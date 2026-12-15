#!/usr/bin/env python3
"""Resumo do E4 (sensibilidade a lambda) e do E5 (heuristica), I10.3.

E4 (experiments/results/E4/metrics.csv): por campo, lambda e conjunto de pares, metodo
completo: q maximo e C_min do campo (validation do .yaml), contramao (bruto e suavizado),
comprimento extra em relacao ao original nos mesmos pares (soma e mediana por par, em m e
em %), nos expandidos e tempo total do Smac.

E5 (experiments/results/E5/metrics.csv): completo com a heuristica x C_min (padrao) e so
com a distancia (completo_sem_escala), lambda = 2: nos, tempo e quanto o custo direcional
do caminho bruto piora sem a escala (diferenca relativa por par; pares com plano pior,
igual ou melhor, a 1e-9 relativo).

Grava docs/evidencias/I10.3/e4_lambda.md e e5_heuristica.md.
"""
import csv
import os

import numpy as np
import yaml

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
OUT = os.path.join(REPO, 'docs', 'evidencias', 'I10.3')
FIELDS = (('warehouse', 'Armazem'), ('ring', 'Anel'))
SETS = ('stations', 'random_400')
TIE = 1e-9


def rows(path):
    with open(path) as f:
        return list(csv.DictReader(line for line in f if not line.startswith('#')))


def approach(exp, s, field, method):
    """Pares cujo plano parou perto do objetivo pela regra de aproximacao do Smac
    (goal_cost = nan no summary.csv: no dentro de tolerance, depois de
    max_on_approach_iterations expansoes sem chegar ao objetivo; P26)."""
    d = os.path.join(REPO, 'experiments', 'results', exp, 'runs', s,
                     'original' if method == 'original' else os.path.join(field, method))
    return {r['pair'] for r in rows(os.path.join(d, 'summary.csv')) if r['goal_cost'] == 'nan'}


def med(v):
    return float(np.median(v))


def e4():
    cfg = yaml.safe_load(open(os.path.join(REPO, 'experiments', 'config', 'E4.yaml')))
    R = rows(os.path.join(REPO, 'experiments', 'results', 'E4', 'metrics.csv'))
    md = ['# E4: sensibilidade a lambda (I10.3)', '',
          'Gerado por `experiments/scripts/summary_e4_e5_i103.py` a partir de `experiments/results/E4/metrics.csv`.',
          'Metodo completo; campos gerados por `experiments/scripts/e4_fields_i103.py` (regras do repositorio com',
          'so weights.lam trocado). q maximo e C_min: validacao do gerador (c0 = 1). Contramao e comprimento no',
          'plano bruto | suavizado. Comprimento extra: completo - original nos mesmos pares, soma (e % da soma do',
          'original) e mediana por par, no plano suavizado. Nos e tempo (total_ms): soma | mediana. Aprox.: planos',
          'que pararam a ate 0,125 m do objetivo pela regra de aproximacao do Smac (P26).', '']
    if cfg.get('fields') is None:
        return md + ['Nenhum campo gerado.']
    for s in SETS:
        md += [f'## {s}', '', '| Campo | lambda | q maximo | C_min | Contramao (m) | Comprimento extra (m) | '
               'Comprimento extra, mediana por par (m) | Nos expandidos | Tempo (ms) | Aprox. |',
               '|---|---|---|---|---|---|---|---|---|---|']
        for f, fname in FIELDS:
            names = [n for n in cfg['fields'] if n.startswith(f + '_lam')]
            names.sort(key=lambda n: float(n.split('_lam')[1].replace('p', '.')))
            for n in names:
                v = yaml.safe_load(open(os.path.join(REPO, cfg['fields'][n])))['validation']
                lam = n.split('_lam')[1].replace('p', '.')
                c = {r['pair']: r for r in R if r['field'] == n and r['pair_set'] == s and r['method'] == 'completo'}
                o = {r['pair']: r for r in R if r['field'] == n and r['pair_set'] == s and r['method'] == 'original'}
                ps = list(c)
                contra = [sum(float(c[p][f'contra_{k}_m']) for p in ps) for k in ('raw', 'smoothed')]
                lc = np.array([float(c[p]['len_smoothed_m']) for p in ps])
                lo = np.array([float(o[p]['len_smoothed_m']) for p in ps])
                nodes = np.array([float(c[p]['expanded']) for p in ps])
                t = np.array([float(c[p]['total_ms']) for p in ps])
                md.append(f'| {fname} | {lam} | {v["q_max"]:.4f} | {v["C_min"]:.4f} | {contra[0]:.2f} \\| {contra[1]:.2f} | '
                          f'{lc.sum() - lo.sum():.2f} ({100 * (lc.sum() / lo.sum() - 1):.2f} %) | {med(lc - lo):.3f} | '
                          f'{nodes.sum():.0f} \\| {med(nodes):.0f} | {t.sum():.1f} \\| {med(t):.2f} | '
                          f'{len(approach("E4", s, n, "completo"))} |')
            o = [r for r in R if r['field'] == names[0] and r['pair_set'] == s and r['method'] == 'original']
            md.append(f'| {fname} | original | | | {sum(float(r["contra_raw_m"]) for r in o):.2f} \\| '
                      f'{sum(float(r["contra_smoothed_m"]) for r in o):.2f} | 0 | 0 | '
                      f'{sum(float(r["expanded"]) for r in o):.0f} \\| {med([float(r["expanded"]) for r in o]):.0f} | '
                      f'{sum(float(r["total_ms"]) for r in o):.1f} \\| {med([float(r["total_ms"]) for r in o]):.2f} | '
                      f'{len(approach("E4", s, names[0], "original"))} |')
        md.append('')
    return md


def e5():
    R = rows(os.path.join(REPO, 'experiments', 'results', 'E5', 'metrics.csv'))
    md = ['# E5: heuristica com e sem a escala C_min (I10.3)', '',
          'Gerado por `experiments/scripts/summary_e4_e5_i103.py` a partir de `experiments/results/E5/metrics.csv`.',
          'Completo com lambda = 2. "com": heuristica x C_min (padrao, admissivel); "sem": so a distancia',
          '(directional_cost.scale_heuristic = false). Nos e tempo: soma | mediana. Piora: (custo sem - custo com) /',
          'custo com, custo direcional do caminho bruto (o que a busca minimiza) e do suavizado; pares pior / igual /',
          f'melhor a {TIE:g} relativo. Aprox. com / sem: planos que pararam a ate 0,125 m do objetivo pela regra',
          'de aproximacao do Smac (P26); "melhor" sem a escala so acontece nesses planos, que nao chegam ao',
          'objetivo e por isso custam menos.', '',
          '| Campo | Pares | Nos com | Nos sem | Tempo com (ms) | Tempo sem (ms) | Aprox. com / sem | Caminho | '
          'Piora media | Piora maxima | Pior / igual / melhor |', '|---|---|---|---|---|---|---|---|---|---|---|']
    for f, fname in FIELDS:
        for s in SETS:
            a = {r['pair']: r for r in R if r['field'] == f and r['pair_set'] == s and r['method'] == 'completo'}
            b = {r['pair']: r for r in R if r['field'] == f and r['pair_set'] == s
                 and r['method'] == 'completo_sem_escala'}
            ps = list(a)
            na, nb = (np.array([float(x[p]['expanded']) for p in ps]) for x in (a, b))
            ta, tb = (np.array([float(x[p]['total_ms']) for p in ps]) for x in (a, b))
            for k, kname in (('raw', 'bruto'), ('smoothed', 'suavizado')):
                ca, cb = (np.array([float(x[p][f'dcost_{k}']) for p in ps]) for x in (a, b))
                rel = (cb - ca) / ca
                worse, better = int((rel > TIE).sum()), int((rel < -TIE).sum())
                head = (f'| {fname} | {s} ({len(ps)}) | {na.sum():.0f} \\| {med(na):.0f} | {nb.sum():.0f} \\| {med(nb):.0f} | '
                        f'{ta.sum():.1f} \\| {med(ta):.2f} | {tb.sum():.1f} \\| {med(tb):.2f} | '
                        f'{len(approach("E5", s, f, "completo"))} / {len(approach("E5", s, f, "completo_sem_escala"))} |') \
                    if k == 'raw' else '| | | | | | | |'
                md.append(f'{head} {kname} | {100 * rel.mean():.3f} % | {100 * rel.max():.3f} % | '
                          f'{worse} / {len(ps) - worse - better} / {better} |')
    md.append('')
    return md


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, md in (('e4_lambda.md', e4()), ('e5_heuristica.md', e5())):
        with open(os.path.join(OUT, name), 'w') as fo:
            fo.write('\n'.join(md))
        print('\n'.join(md))


if __name__ == '__main__':
    main()
