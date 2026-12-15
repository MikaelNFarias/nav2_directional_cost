#!/usr/bin/env python3
"""Gera o arquivo do campo direcional (I3.3) e imprime o relatorio de validacao.

Le as regras, a especificacao do mundo (indicada nas regras) e o mapa; monta o campo
completo (corredores e rampas), valida a metrica combinada com c0 = 1 em todas as
celulas livres do mapa e grava config/field_warehouse.yaml e config/field_warehouse.bin,
que o Smac e o MPPI leem. Com --plot, salva tambem a imagem do q sobre o mapa.

Uso (da raiz do pacote directional_cost_bringup):
    python3 scripts/generate_field.py --plot ../docs/evidencias/I3/q_campo.png
"""
import argparse
import math
import os
import sys

import numpy as np

PKG_DIR = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
try:
    import directional_cost_core  # noqa: F401
except ImportError:          # workspace nao carregado: usa o pacote irmao no codigo-fonte
    sys.path.insert(0, os.path.join(os.path.dirname(PKG_DIR), 'directional_cost_core'))

from directional_cost_core.directional_field import (build_field, free_mask_from_map,  # noqa: E402
                                                     read_pgm, save_field, validate_field)
from directional_cost_core.field import Grid  # noqa: E402
from directional_cost_core.rules import load_rules  # noqa: E402


def plot_q(path, fld, q, report, map_yaml):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import yaml
    with open(map_yaml) as f:
        image = yaml.safe_load(f)['image']
    img = read_pgm(image if os.path.isabs(image) else os.path.join(os.path.dirname(map_yaml), image))
    g = fld.grid
    extent = (g.origin_x, g.origin_x + g.width * g.resolution, g.origin_y, g.origin_y + g.height * g.resolution)
    fig, ax = plt.subplots(figsize=(13, 7.6))
    ax.imshow(img, cmap='gray', vmin=0, vmax=255, extent=extent, origin='upper', interpolation='nearest')
    qm = np.ma.masked_where(np.isnan(q) | (q <= 1e-12), q)
    im = ax.imshow(qm, cmap='viridis', vmin=0, vmax=1, extent=extent, origin='lower',
                   interpolation='nearest', alpha=0.9)
    if fld.steep.any():
        ax.imshow(np.ma.masked_where(~fld.steep, fld.steep.astype(float)), cmap='autumn',
                  extent=extent, origin='lower', interpolation='nearest')
    ax.plot(*report.q_max_xy, marker='x', ms=11, mew=2.2, color='red', label=f'q maximo = {report.q_max:.3f}')
    ax.plot(*report.C_min_xy, marker='+', ms=13, mew=2.2, color='magenta',
            label=f'C_min = {report.C_min:.3f}')
    ax.legend(loc='upper left', bbox_to_anchor=(0.0, -0.07), ncol=2, frameon=False)
    ax.set_xlim(extent[0], extent[1])
    ax.set_ylim(extent[2], extent[3])
    ax.set_aspect('equal')
    ax.set_xlabel('x [m]')
    ax.set_ylabel('y [m]')
    ax.set_title(f'Razao de assimetria q da metrica combinada, c0 = {report.c0:g} nas celulas livres '
                 f'(lam = {fld.lam:g}); q = 0 sem cor\n'
                 f'q >= 0,9: {report.cells_q_ge_0_9} celulas; q >= 1: {report.cells_q_ge_1} celulas; '
                 f'steep: {int(fld.steep.sum())} celulas')
    fig.colorbar(im, ax=ax, fraction=0.025, pad=0.01, label='q')
    fig.tight_layout()
    fig.savefig(path, dpi=130)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--rules', default=os.path.join(PKG_DIR, 'config', 'rules_warehouse.yaml'))
    ap.add_argument('--map', default=os.path.join(PKG_DIR, 'maps', 'warehouse.yaml'))
    ap.add_argument('--out', default=os.path.join(PKG_DIR, 'config', 'field_warehouse.yaml'),
                    help='arquivo .yaml do campo; o .bin fica ao lado, com o mesmo nome')
    ap.add_argument('--plot', default=None, help='salva a imagem do q neste arquivo')
    args = ap.parse_args()

    rules = load_rules(args.rules)
    grid = Grid.from_map_yaml(args.map)
    sources = {'rules': os.path.basename(args.rules),
               'spec': os.path.basename(rules.spec_path) if rules.spec_path else None,
               'map': os.path.basename(args.map)}
    fld = build_field(grid, rules, sources=sources)
    free = free_mask_from_map(args.map)
    report, q, lower = validate_field(fld, free, c0=1.0)

    t = np.linalg.norm(fld.grad_h, axis=-1)
    print(f'grade {grid.width} x {grid.height}, resolucao {grid.resolution} m, origem '
          f'({grid.origin_x}, {grid.origin_y}); celulas livres no mapa: {int(free.sum())}')
    print(f'corredores: {len(rules.corridors)} (kappa > 0 em {int((fld.kappa > 0).sum())} celulas); '
          f'rampas: {len(rules.ramps)} (inclinacao em {int((t > 0).sum())} celulas, maxima '
          f'{math.degrees(math.atan(t.max())):.2f} graus); steep: {int(fld.steep.sum())} celulas')
    print(f'pesos: w = {fld.w:g}, lam = {fld.lam:g}')
    print(report.text())
    bin_path = save_field(args.out, fld)
    print(f'campo gravado em {args.out} e {bin_path}')
    if args.plot:
        plot_q(args.plot, fld, q, report, args.map)
        print(f'imagem salva em {args.plot}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
