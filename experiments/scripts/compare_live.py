#!/usr/bin/env python3
"""Compara os planos suavizados da ferramenta offline (smoothed.csv) com os planos do Nav2
em execucao (live_station_plans.py) e com os do I9c, ponto a ponto (I6.1).

Uso: python3 experiments/scripts/compare_live.py <dir com smoothed.csv e summary.csv>
"""
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))


def read_rows(path):
    with open(path) as f:
        return list(csv.DictReader(line for line in f if not line.startswith('#')))


def main():
    d = sys.argv[1]
    off = {}
    for r in read_rows(os.path.join(d, 'smoothed.csv')):
        off.setdefault(r['pair'], []).append([float(r['x']), float(r['y'])])
    live = {p['pair']: p['poses'] for p in json.load(open(os.path.join(
        REPO, 'experiments', 'reference', 'smac2d_original', 'nav2_live_station_plans.json')))}
    bad = 0
    for pair in sorted(live):
        a, b = off.get(pair, []), live[pair]
        same = a == b
        err = max((abs(p[0] - q[0]) + abs(p[1] - q[1]) for p, q in zip(a, b)), default=float('nan'))
        bad += not same
        print(f'{pair}: offline {len(a)} poses, Nav2 {len(b)} poses, identicos: {same}'
              + ('' if same else f' (maior diferenca {err:.3g} m)'))
    for pair in ('S1S3', 'S3S1'):
        i9c = json.load(open(os.path.join(REPO, 'docs', 'evidencias', 'I9c', f'plan_planejamento_{pair}.json')))
        same = off.get(pair) == i9c
        bad += not same
        print(f'{pair} x I9c (docs/evidencias/I9c/plan_planejamento_{pair}.json): identicos: {same}')
    s = read_rows(os.path.join(d, 'summary.csv'))
    diff = [r['pair'] for r in s if r['ok'] == '1' and r['goal_cost'] != r['path_cost']]
    print(f'goal_cost == path_cost em {len(s) - len(diff)} de {len(s)} planos' + (f'; diferem: {diff}' if diff else ''))
    return 1 if bad or diff else 0


if __name__ == '__main__':
    sys.exit(main())
