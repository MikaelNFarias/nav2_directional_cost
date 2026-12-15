#!/usr/bin/env python3
"""Imagem de conferencia do campo dos corredores (I3.1).

Le o arquivo de regras e o mapa do armazem, confere as regras com a especificacao
do mundo (warehouse_spec.yaml), calcula kappa e e com directional_cost_core e
desenha as setas kappa * e sobre o mapa.

Uso (da raiz do pacote directional_cost_bringup):
    python3 scripts/plot_corridor_field.py \
        --rules config/rules_warehouse.yaml --map maps/warehouse.yaml \
        --out ../docs/evidencias/I3/campo_corredores.png
"""
import argparse
import math
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import yaml  # noqa: E402

from directional_cost_core.field import Grid, corridor_field  # noqa: E402
from directional_cost_core.rules import load_rules  # noqa: E402

TRAFFIC = {'one_way': 'mao_unica', 'two_way': 'mao_dupla'}
TOL = 1e-6


def read_pgm(path):
    with open(path, 'rb') as f:
        data = f.read()
    tokens, pos = [], 0
    while len(tokens) < 4:
        end = data.index(b'\n', pos)
        tokens += data[pos:end].split(b'#', 1)[0].split()
        pos = end + 1
    if tokens[0] != b'P5':
        raise ValueError(f'{path}: so PGM binario (P5) e suportado')
    w, h = int(tokens[1]), int(tokens[2])
    return np.frombuffer(data[pos:pos + w * h], dtype=np.uint8).reshape(h, w)


def check_against_spec(rules):
    """Confere corredores e rampas das regras com a especificacao. Devolve a lista de problemas."""
    with open(rules.spec_path) as f:
        spec = yaml.safe_load(f)
    problems = []
    spec_corr = {c['name']: c for c in spec.get('corridors', [])}
    for c in rules.corridors:
        s = spec_corr.get(c.name)
        if s is None:
            problems.append(f'corredor {c.name}: nao existe na especificacao')
            continue
        tx, ty = c.tangent
        half = c.width / 2
        xs = (c.p0[0], c.p1[0], c.p0[0] - ty * half, c.p0[0] + ty * half)
        ys = (c.p0[1], c.p1[1], c.p0[1] + tx * half, c.p0[1] - tx * half)
        rect = ((min(xs), max(xs)), (min(ys), max(ys)))
        if not (np.allclose(rect[0], s['x'], atol=TOL) and np.allclose(rect[1], s['y'], atol=TOL)):
            problems.append(f'corredor {c.name}: retangulo {rect} difere da especificacao '
                            f'x {s["x"]}, y {s["y"]}')
        if TRAFFIC.get(s.get('traffic')) != c.type:
            problems.append(f'corredor {c.name}: tipo {c.type} difere de traffic {s.get("traffic")}')
        if c.type == 'mao_unica':
            h = math.radians(s['heading_deg'])
            if not np.allclose((tx, ty), (math.cos(h), math.sin(h)), atol=TOL):
                problems.append(f'corredor {c.name}: sentido {(tx, ty)} difere de heading_deg {s["heading_deg"]}')
        elif 'centerline_y' in s and not (abs(ty) < TOL and abs(c.p0[1] - s['centerline_y']) < TOL):
            problems.append(f'corredor {c.name}: linha central difere de centerline_y {s["centerline_y"]}')
    spec_ramps = {r['name'] for r in spec.get('ramps', [])}
    for r in rules.ramps:
        if r.name not in spec_ramps:
            problems.append(f'rampa {r.name}: nao existe na especificacao')
    return problems


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--rules', default='config/rules_warehouse.yaml')
    ap.add_argument('--map', default='maps/warehouse.yaml')
    ap.add_argument('--out', default='../docs/evidencias/I3/campo_corredores.png')
    ap.add_argument('--step', type=int, default=4, help='uma seta a cada STEP celulas')
    args = ap.parse_args()

    rules = load_rules(args.rules)
    problems = check_against_spec(rules)
    for p in problems:
        print('PROBLEMA:', p)
    print(f'regras conferidas com {rules.spec_path}: {len(problems)} problema(s)')

    grid = Grid.from_map_yaml(args.map)
    with open(args.map) as f:
        meta = yaml.safe_load(f)
    img = read_pgm(meta['image'] if meta['image'].startswith('/')
                   else args.map.rsplit('/', 1)[0] + '/' + meta['image'])
    kappa, e = corridor_field(grid, rules.corridors, rules.beta, rules.beta_c)
    print(f'grade {grid.width} x {grid.height}, resolucao {grid.resolution} m; '
          f'celulas com kappa > 0: {(kappa > 0).sum()}; kappa = 1: {(kappa >= 1 - 1e-12).sum()}')

    x0, y0, r = grid.origin_x, grid.origin_y, grid.resolution
    extent = (x0, x0 + grid.width * r, y0, y0 + grid.height * r)
    fig, ax = plt.subplots(figsize=(13, 7.6))
    ax.imshow(img, cmap='gray', vmin=0, vmax=255, extent=extent, origin='upper', interpolation='nearest')
    km = np.ma.masked_where(kappa <= 0, kappa)
    im = ax.imshow(km, cmap='viridis', vmin=0, vmax=1, alpha=0.55, extent=extent, origin='lower',
                   interpolation='nearest')
    X, Y = grid.cell_centers()
    s = args.step
    sel = (slice(s // 2, None, s), slice(s // 2, None, s))
    U, V = (kappa * e[..., 0])[sel], (kappa * e[..., 1])[sel]
    on = np.hypot(U, V) > 0.02
    ax.quiver(X[sel][on], Y[sel][on], U[on], V[on], angles='xy', scale_units='xy',
              scale=1.0 / (0.85 * s * r), width=0.0022, color='black')
    for c in rules.corridors:
        ax.plot(*zip(c.p0, c.p1), ls=':', lw=0.8, color='white')
        my = (c.p0[1] + c.p1[1]) / 2
        ax.text(min(c.p0[0], c.p1[0]) - 0.15, my, c.name, ha='right', va='center', fontsize=12, weight='bold',
                color='tab:red')
    ax.set_xlim(extent[0], extent[1])
    ax.set_ylim(extent[2], extent[3])
    ax.set_aspect('equal')
    ax.set_xlabel('x [m]')
    ax.set_ylabel('y [m]')
    ax.set_title(f'Campo dos corredores: setas kappa*e (uma a cada {s * r:.2f} m), cor = kappa; '
                 f'beta = {rules.beta} m, beta_c = {rules.beta_c} m')
    fig.colorbar(im, ax=ax, fraction=0.025, pad=0.01, label='kappa')
    fig.tight_layout()
    fig.savefig(args.out, dpi=130)
    print(f'imagem salva em {args.out}')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
