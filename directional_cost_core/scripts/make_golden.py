#!/usr/bin/env python3
"""Gera os arquivos de referencia (golden) para conferir a biblioteca C++ com o nucleo Python.

Com semente fixa, escreve em directional_cost_cpp/test/data/:
- golden_metric.csv: 10 000 casos aleatorios da metrica combinada (c0, grad_h com
  inclinacao ate 15 graus, kappa*e com kappa em [0, 1], lam, direcao unitaria u, e a
  penalidade da linha central gamma e b, com c0' = c0 (1 + gamma b) no lugar de c0) com o
  custo C(u), q e o limite inferior do custo (nan quando q > 1);
- golden_edges.csv: 10 000 arestas aleatorias sobre o field_warehouse (ponto de destino
  dentro dos corredores, dentro das rampas ou em qualquer lugar do salao e um pouco fora
  da grade; c0 de 1 a 3) com edge_cost calculado em Python a partir do campo lido do .bin
  (load_field: os mesmos valores float32 que o C++ le). Metade sao passos do Smac 2D
  (do centro de uma celula ao centro de uma das 8 vizinhas); a outra metade, trechos de
  direcao e comprimento (0,05 a 0,5 m) quaisquer.
- field_warehouse_v2.{yaml,bin}: o campo do armazem gerado com a penalidade da linha
  central (formato versao 2, gamma = 0,5, w = 0,3 m), so para o golden;
- golden_edges_v2.csv: 10 000 arestas sobre esse campo, 40 % com destino a menos de
  0,35 m da linha central do corredor de mao dupla B (b > 0).
- golden_frozen.{csv,bin} (I8.1): o costmap congelado (frozen.frozen_costmap) do costmap
  global de experiments/data sobre o field_warehouse e o field_ring do repositorio, para
  10 direcoes psi: os 20 mapas em .bin e as contagens no .csv.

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

from directional_cost_core.centerline import penalized_base_cost  # noqa: E402
from directional_cost_core.combined import combined_metric  # noqa: E402
from directional_cost_core.cost import randers_cost  # noqa: E402
from directional_cost_core.directional_field import (build_field, edge_cost,  # noqa: E402
                                                     free_mask_from_map, load_field, save_field,
                                                     validate_field)
from directional_cost_core.field import Grid  # noqa: E402
from directional_cost_core.frozen import frozen_costmap  # noqa: E402
import yaml  # noqa: E402
from directional_cost_core.metric import asymmetry_ratio, cost_lower_bound  # noqa: E402
from directional_cost_core.ramp import RampParams  # noqa: E402
from directional_cost_core.ramp_profile import load_ramp_profiles  # noqa: E402
from directional_cost_core.rules import load_rules  # noqa: E402

SEED = 20261223
N = 10000
FROZEN_PSI = [k * math.pi / 4 for k in range(8)] + [0.3, -2.0]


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
        r = rng.random()
        gamma = 0.0 if r < 0.2 else rng.uniform(0.0, 1.0)
        r = rng.random()
        b = 0.0 if r < 0.4 else (1.0 if r < 0.5 else rng.uniform(0.0, 1.0))
        ke = kappa * e                                   # o que o C++ recebe (kappa*e)
        c0p = float(penalized_base_cost(c0, gamma, b))
        M, omega = combined_metric(c0p, g, kappa, e if kappa > 0 else np.zeros(2), lam, params)
        cost = randers_cost(M, omega, u)
        q = asymmetry_ratio(M, omega)
        if q <= 1.0:
            lb = cost_lower_bound(M, omega)
        else:
            lb, n_q_gt_1 = float('nan'), n_q_gt_1 + 1
        rows.append([c0, g[0], g[1], ke[0], ke[1], lam, gamma, b, u[0], u[1], cost, q, lb])
    return rows, n_q_gt_1


def rect_sampler(rng, x, y):
    return lambda: (rng.uniform(*x), rng.uniform(*y))


def edge_cases(rng, n, fld, rules, centerline_frac=0.0):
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
    counts = {'linha central': 0, 'corredor': 0, 'rampa': 0, 'qualquer lugar': 0, 'passo do Smac': 0}
    dupla = [c for c in rules.corridors if c.type == 'mao_dupla']
    steps = [(di, dj) for di in (-1, 0, 1) for dj in (-1, 0, 1) if (di, dj) != (0, 0)]
    for _ in range(n):
        if dupla and rng.random() < centerline_frac:
            c = dupla[rng.integers(len(dupla))]
            s, off = rng.uniform(-0.05, 1.05), rng.uniform(-0.35, 0.35)
            tx, ty = c.tangent
            mx = c.p0[0] + s * (c.p1[0] - c.p0[0]) - ty * off
            my = c.p0[1] + s * (c.p1[1] - c.p0[1]) + tx * off
            counts['linha central'] += 1
            r = 1.0
        else:
            r = rng.random()
        if r == 1.0:
            pass
        elif r < 0.4:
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
    out = {'fora da grade': 0, 'b > 0': 0, 'rampa': 0, 'corredor': 0, 'sem campo': 0}
    for _, x0, y0, x1, y1, _ in rows:
        i = math.floor((x1 - g.origin_x) / g.resolution)
        j = math.floor((y1 - g.origin_y) / g.resolution)
        if not (0 <= i < g.width and 0 <= j < g.height):
            out['fora da grade'] += 1
        elif fld.gamma > 0 and fld.b[j, i] > 0:
            out['b > 0'] += 1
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
    # versao 1 congelada (o field_warehouse do repositorio passou para a versao 2 no I6.6)
    ap.add_argument('--field', default=os.path.join(REPO, 'directional_cost_cpp', 'test', 'data',
                                                    'field_warehouse_v1.yaml'))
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
              ['c0', 'gx', 'gy', 'kex', 'key', 'lam', 'gamma', 'b', 'ux', 'uy', 'cost', 'q', 'lower_bound'],
              mrows)

    fld = load_field(args.field)
    rules = load_rules(args.rules)
    erows, counts = edge_cases(rng, args.n, fld, rules)
    write_csv(os.path.join(args.out_dir, 'golden_edges.csv'),
              [f'GERADO por directional_cost_core/scripts/make_golden.py, semente {args.seed}.',
               f'edge_cost (celula de destino) sobre {os.path.basename(args.field)} (valores float32 lidos do .bin).'],
              ['c0', 'x0', 'y0', 'x1', 'y1', 'cost'], erows)

    # campo com a penalidade da linha central (versao 2), so para o golden
    map_yaml = os.path.join(REPO, 'directional_cost_bringup', 'maps', 'warehouse.yaml')
    f2 = build_field(Grid.from_map_yaml(map_yaml), rules,
                     sources={'rules': os.path.basename(args.rules), 'map': 'warehouse.yaml'})
    validate_field(f2, free_mask_from_map(map_yaml), c0=1.0)
    v2_yaml = os.path.join(args.out_dir, 'field_warehouse_v2.yaml')
    save_field(v2_yaml, f2)
    f2 = load_field(v2_yaml)                       # os mesmos float32 que o C++ le
    e2rows, counts2 = edge_cases(rng, args.n, f2, rules, centerline_frac=0.4)
    write_csv(os.path.join(args.out_dir, 'golden_edges_v2.csv'),
              [f'GERADO por directional_cost_core/scripts/make_golden.py, semente {args.seed}.',
               f'edge_cost (celula de destino) sobre field_warehouse_v2.yaml (gamma = {f2.gamma:g}, '
               f'w = {f2.centerline_w:g}; valores float32 lidos do .bin).'],
              ['c0', 'x0', 'y0', 'x1', 'y1', 'cost'], e2rows)

    # costmap congelado (I8.1)
    cm_yaml = os.path.join(REPO, 'experiments', 'data', 'costmap_global_planning.yaml')
    cm_meta = yaml.safe_load(open(cm_yaml))
    costs = np.fromfile(os.path.join(os.path.dirname(cm_yaml), cm_meta['data_file']),
                        dtype=np.uint8).reshape(cm_meta['size_y'], cm_meta['size_x'])
    frows, fhdr, maps = [], [], []
    for name in ('warehouse', 'ring'):
        ff = load_field(os.path.join(REPO, 'directional_cost_bringup', 'config', f'field_{name}.yaml'))
        for k, psi in enumerate(FROZEN_PSI):
            out, rep = frozen_costmap(ff, costs, psi)
            maps.append(out)
            frows.append([name, k, psi, rep.cells_free, rep.cells_changed, rep.below_1, rep.above_252])
    np.concatenate(maps).astype(np.uint8).tofile(os.path.join(args.out_dir, 'golden_frozen.bin'))
    with open(os.path.join(args.out_dir, 'golden_frozen.csv'), 'w') as f:
        f.write('# GERADO por directional_cost_core/scripts/make_golden.py (I8.1).\n'
                '# costmap congelado de experiments/data/costmap_global_planning sobre field_<campo>.yaml do '
                'repositorio; os mapas (uint8, size_y x size_x, nesta ordem) estao em golden_frozen.bin.\n')
        f.write('field,k,psi,cells_free,cells_changed,below_1,above_252\n')
        for r in frows:
            f.write(','.join(repr(v) if isinstance(v, float) else str(v) for v in r) + '\n')

    qs = np.array([r[11] for r in mrows])
    nb = sum(1 for r in mrows if r[6] > 0 and r[7] > 0)
    print(f'golden_metric.csv: {len(mrows)} casos; q de {qs.min():.4f} a {qs.max():.4f}; '
          f'q > 1 em {n_q_gt_1}; gamma b > 0 em {nb}')
    print(f'golden_edges.csv: {len(erows)} arestas; sorteio do destino: {counts}')
    print(f'  destino por tipo de celula: {classify(fld, erows)}')
    print(f'golden_edges_v2.csv: {len(e2rows)} arestas; sorteio do destino: {counts2}')
    print(f'  destino por tipo de celula: {classify(f2, e2rows)}')
    print(f'golden_frozen: {len(maps)} costmaps congelados (campo, k, psi, livres, mudadas, C < 1, m\' > 252):')
    for r in frows:
        print('  ', r)
    print(f'arquivos em {args.out_dir}')


if __name__ == '__main__':
    main()
