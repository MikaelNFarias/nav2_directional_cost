#!/usr/bin/env python3
"""Gera os arquivos de pares inicio/objetivo dos experimentos de planejamento (I6.1).

- stations.csv: os 12 pares ordenados entre as estacoes S1-S4 (warehouse_spec.yaml),
  nas coordenadas das estacoes;
- random_200.csv: 200 pares aleatorios (semente fixa) entre celulas LIVRES do costmap
  congelado (custo 0), no centro da celula, com inicio e objetivo distintos e a pelo
  menos 1 m um do outro;
- random_200_ida_volta.csv (I10.2): os mesmos 200 pares e os seus inversos (Rnnni, inicio e
  objetivo trocados), 400 pares.

Uso (da raiz do repositorio):
    python3 experiments/scripts/make_pairs.py
"""
import argparse
import math
import os
import sys

import numpy as np
import yaml

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
SEED = 20261215
N = 200
MIN_DIST = 1.0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--spec', default=os.path.join(REPO, 'directional_cost_bringup', 'config', 'warehouse_spec.yaml'))
    ap.add_argument('--costmap', default=os.path.join(REPO, 'experiments', 'data', 'costmap_global_planning.yaml'))
    ap.add_argument('--out-dir', default=os.path.join(REPO, 'experiments', 'pairs'))
    ap.add_argument('--seed', type=int, default=SEED)
    ap.add_argument('-n', type=int, default=N)
    args = ap.parse_args()
    os.makedirs(args.out_dir, exist_ok=True)

    with open(args.spec) as f:
        st = {s['name']: s for s in yaml.safe_load(f)['stations']}
    with open(os.path.join(args.out_dir, 'stations.csv'), 'w') as f:
        f.write('# GERADO por experiments/scripts/make_pairs.py: 12 pares ordenados entre as estacoes '
                f'({os.path.basename(args.spec)}), em metros\nname,sx,sy,gx,gy\n')
        for a in sorted(st):
            for b in sorted(st):
                if a != b:
                    f.write(f'{a}{b},{st[a]["x"]!r},{st[a]["y"]!r},{st[b]["x"]!r},{st[b]["y"]!r}\n')

    with open(args.costmap) as f:
        cm = yaml.safe_load(f)
    W, H, res = cm['size_x'], cm['size_y'], cm['resolution']
    ox, oy = cm['origin']
    grid = np.fromfile(os.path.join(os.path.dirname(args.costmap), cm['data_file']), dtype=np.uint8).reshape(H, W)
    free = np.flatnonzero(grid.ravel() == 0)
    rng = np.random.default_rng(args.seed)
    rows = []
    while len(rows) < args.n:
        a, b = rng.choice(free, 2, replace=False)
        (ja, ia), (jb, ib) = divmod(int(a), W), divmod(int(b), W)
        sx, sy = ox + (ia + 0.5) * res, oy + (ja + 0.5) * res
        gx, gy = ox + (ib + 0.5) * res, oy + (jb + 0.5) * res
        if math.hypot(gx - sx, gy - sy) < MIN_DIST:
            continue
        rows.append((f'R{len(rows):03d}', sx, sy, gx, gy))
    with open(os.path.join(args.out_dir, f'random_{args.n}.csv'), 'w') as f:
        f.write(f'# GERADO por experiments/scripts/make_pairs.py: {args.n} pares aleatorios entre celulas livres '
                f'(custo 0) de {os.path.basename(args.costmap)}, semente {args.seed}, distancia >= {MIN_DIST} m;'
                ' centro da celula, em metros\nname,sx,sy,gx,gy\n')
        for r in rows:
            f.write(f'{r[0]},{r[1]!r},{r[2]!r},{r[3]!r},{r[4]!r}\n')
    # I10.2: os mesmos pares e os seus inversos (inicio e objetivo trocados), Rnnn e Rnnni
    with open(os.path.join(args.out_dir, f'random_{args.n}_ida_volta.csv'), 'w') as f:
        f.write(f'# GERADO por experiments/scripts/make_pairs.py: os {args.n} pares de random_{args.n}.csv '
                f'(semente {args.seed}) e os seus inversos (Rnnni: inicio e objetivo trocados), '
                f'{2 * args.n} pares, em metros\nname,sx,sy,gx,gy\n')
        for r in rows:
            f.write(f'{r[0]},{r[1]!r},{r[2]!r},{r[3]!r},{r[4]!r}\n')
        for r in rows:
            f.write(f'{r[0]}i,{r[3]!r},{r[4]!r},{r[1]!r},{r[2]!r}\n')
    print(f'{len(st) * (len(st) - 1)} pares de estacoes e {len(rows)} aleatorios (de {free.size} celulas livres) '
          f'em {args.out_dir}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
