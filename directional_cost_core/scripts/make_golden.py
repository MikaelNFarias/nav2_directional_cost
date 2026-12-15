#!/usr/bin/env python3
"""Gera os arquivos de referencia (golden) para conferir a biblioteca C++ com o nucleo Python.

Com semente fixa, escreve em directional_cost_cpp/test/data/:
- golden_metric.csv: 10 000 casos aleatorios da metrica combinada (c0, grad_h com
  inclinacao ate 15 graus, kappa*e com kappa em [0, 1], lam, direcao unitaria u) com o
  custo C(u), q e o limite inferior do custo (nan quando q > 1);
- golden_edges.csv: 10 000 arestas aleatorias sobre o field_warehouse (ponto de destino
  dentro dos corredores, dentro das rampas ou em qualquer lugar do salao e um pouco fora
  da grade; c0 de 1 a 3) com edge_cost calculado em Python a partir do campo lido do .bin
  (load_field: os mesmos valores float32 que o C++ le). Metade sao passos do Smac 2D
  (do centro de uma celula ao centro de uma das 8 vizinhas); a outra metade, trechos de
  direcao e comprimento (0,05 a 0,5 m) quaisquer.

Os numeros sao gravados com repr (o menor texto que volta exatamente ao mesmo double).

Uso (da raiz do repositorio):
    python3 directional_cost_core/scripts/make_golden.py
"""
import argparse
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.dirname(HERE))           # directional_cost_core do codigo-fonte

from directional_cost_core.combined import combined_metric  # noqa: E402
from directional_cost_core.cost import randers_cost  # noqa: E402
from directional_cost_core.directional_field import edge_cost, load_field  # noqa: E402
from directional_cost_core.metric import asymmetry_ratio, cost_lower_bound  # noqa: E402
from directional_cost_core.ramp import RampParams  # noqa: E402
from directional_cost_core.ramp_profile import load_ramp_profiles  # noqa: E402
from directional_cost_core.rules import load_rules  # noqa: E402

SEED = 20261223
N = 10000


def fmt(v):
    return repr(float(v))


def metric_cases(rng, n):
    rows, n_q_gt_1 = [], 0
    params = RampParams()
    for _ in range(n):
        c0 = rng.uniform(0.5, 3.0)
        r = rng.random()
        if r < 0.2:
            g = np.zeros(2)
        else:
            t = math.tan(math.radians(rng.uniform(0.0, 15.0)))
            h = rng.uniform(-math.pi, math.pi)
            g = t * np.array([math.cos(h), math.sin(h)])
        r = rng.random()
        kappa = 0.0 if r < 0.2 else (1.0 if r < 0.3 else rng.uniform(0.0, 1.0))
        th = rng.uniform(-math.pi, math.pi)
        e = np.array([math.cos(th), math.sin(th)])
        lam = math.exp(rng.uniform(math.log(0.1), math.log(20.0)))
        a = rng.uniform(-math.pi, math.pi)
        u = np.array([math.cos(a), math.sin(a)])
        ke = kappa * e                                   # o que o C++ recebe (kappa*e)
        M, omega = combined_metric(c0, g, kappa, e if kappa > 0 else np.zeros(2), lam, params)
        cost = randers_cost(M, omega, u)
        q = asymmetry_ratio(M, omega)
        if q <= 1.0:
            lb = cost_lower_bound(M, omega)
        else:
            lb, n_q_gt_1 = float('nan'), n_q_gt_1 + 1
        rows.append([c0, g[0], g[1], ke[0], ke[1], lam, u[0], u[1], cost, q, lb])
    return rows, n_q_gt_1


def rect_sampler(rng, x, y):
    return lambda: (rng.uniform(*x), rng.uniform(*y))


def edge_cases(rng, n, fld, rules):
    g = fld.grid
    corridors = []
    for c in rules.corridors:
        tx, ty = c.tangent
        half = c.width / 2
        xs = (c.p0[0], c.p1[0], c.p0[0] - ty * half, c.p0[0] + ty * half)
        ys = (c.p0[1], c.p1[1], c.p0[1] + tx * half, c.p0[1] - tx * half)
        corridors.append(rect_sampler(rng, (min(xs), max(xs)), (min(ys), max(ys))))
    ramps = []
    for p in load_ramp_profiles(rules.spec_path, [r.name for r in rules.ramps]):
        if p.axis == 'x':
            ramps.append(rect_sampler(rng, (p.a, p.b), (p.w0, p.w1)))
        else:
            ramps.append(rect_sampler(rng, (p.w0, p.w1), (p.a, p.b)))
    anywhere = rect_sampler(rng, (g.origin_x - 0.5, g.origin_x + g.width * g.resolution + 0.5),
                            (g.origin_y - 0.5, g.origin_y + g.height * g.resolution + 0.5))
    rows = []
    counts = {'corredor': 0, 'rampa': 0, 'qualquer lugar': 0, 'passo do Smac': 0}
    steps = [(di, dj) for di in (-1, 0, 1) for dj in (-1, 0, 1) if (di, dj) != (0, 0)]
    for _ in range(n):
        r = rng.random()
        if r < 0.4:
            mx, my = corridors[rng.integers(len(corridors))]()
            counts['corredor'] += 1
        elif r < 0.7:
            mx, my = ramps[rng.integers(len(ramps))]()
            counts['rampa'] += 1
        else:
            mx, my = anywhere()
            counts['qualquer lugar'] += 1
        if rng.random() < 0.5:
            # passo do Smac 2D: destino no centro da celula sorteada, origem no centro de
            # uma das 8 vizinhas (como Node2D::getCoords -> mapToWorld)
            i = math.floor((mx - g.origin_x) / g.resolution)
            j = math.floor((my - g.origin_y) / g.resolution)
            di, dj = steps[rng.integers(len(steps))]
            x1, y1 = g.origin_x + (i + 0.5) * g.resolution, g.origin_y + (j + 0.5) * g.resolution
            x0, y0 = x1 - di * g.resolution, y1 - dj * g.resolution
            counts['passo do Smac'] += 1
        else:
            length = rng.uniform(0.05, 0.5)
            a = rng.uniform(-math.pi, math.pi)
            x1, y1 = mx, my
            x0, y0 = mx - length * math.cos(a), my - length * math.sin(a)
        c0 = rng.uniform(1.0, 3.0)
        rows.append([c0, x0, y0, x1, y1, edge_cost(fld, c0, x0, y0, x1, y1)])
    return rows, counts


def classify(fld, rows):
    """Quantas arestas tem o destino fora da grade, em rampa, em corredor (sem rampa) e no resto."""
    g = fld.grid
    out = {'fora da grade': 0, 'rampa': 0, 'corredor': 0, 'sem campo': 0}
    for _, x0, y0, x1, y1, _ in rows:
        i = math.floor((x1 - g.origin_x) / g.resolution)
        j = math.floor((y1 - g.origin_y) / g.resolution)
        if not (0 <= i < g.width and 0 <= j < g.height):
            out['fora da grade'] += 1
        elif np.any(fld.grad_h[j, i] != 0):
            out['rampa'] += 1
        elif fld.kappa[j, i] > 0:
            out['corredor'] += 1
        else:
            out['sem campo'] += 1
    return out


def write_csv(path, header_lines, columns, rows):
    with open(path, 'w') as f:
        for h in header_lines:
            f.write('# ' + h + '\n')
        f.write(','.join(columns) + '\n')
        for r in rows:
            f.write(','.join(fmt(v) for v in r) + '\n')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--field', default=os.path.join(REPO, 'directional_cost_bringup', 'config',
                                                    'field_warehouse.yaml'))
    ap.add_argument('--rules', default=os.path.join(REPO, 'directional_cost_bringup', 'config',
                                                    'rules_warehouse.yaml'))
    ap.add_argument('--out-dir', default=os.path.join(REPO, 'directional_cost_cpp', 'test', 'data'))
    ap.add_argument('--seed', type=int, default=SEED)
    ap.add_argument('-n', type=int, default=N)
    args = ap.parse_args()
    os.makedirs(args.out_dir, exist_ok=True)

    rng = np.random.default_rng(args.seed)
    mrows, n_q_gt_1 = metric_cases(rng, args.n)
    write_csv(os.path.join(args.out_dir, 'golden_metric.csv'),
              [f'GERADO por directional_cost_core/scripts/make_golden.py, semente {args.seed}.',
               'Metrica combinada (parametros padrao da rampa); u unitario; lower_bound = nan se q > 1.'],
              ['c0', 'gx', 'gy', 'kex', 'key', 'lam', 'ux', 'uy', 'cost', 'q', 'lower_bound'], mrows)

    fld = load_field(args.field)
    rules = load_rules(args.rules)
    erows, counts = edge_cases(rng, args.n, fld, rules)
    write_csv(os.path.join(args.out_dir, 'golden_edges.csv'),
              [f'GERADO por directional_cost_core/scripts/make_golden.py, semente {args.seed}.',
               f'edge_cost (celula de destino) sobre {os.path.basename(args.field)} (valores float32 lidos do .bin).'],
              ['c0', 'x0', 'y0', 'x1', 'y1', 'cost'], erows)

    qs = np.array([r[9] for r in mrows])
    print(f'golden_metric.csv: {len(mrows)} casos; q de {qs.min():.4f} a {qs.max():.4f}; '
          f'q > 1 em {n_q_gt_1}')
    print(f'golden_edges.csv: {len(erows)} arestas; sorteio do destino: {counts}')
    print(f'  destino por tipo de celula: {classify(fld, erows)}')
    print(f'arquivos em {args.out_dir}')


if __name__ == '__main__':
    main()
