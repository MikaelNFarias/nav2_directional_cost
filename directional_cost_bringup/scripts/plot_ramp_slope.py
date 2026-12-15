#!/usr/bin/env python3
"""Imagem de conferencia da inclinacao das rampas (I3.2).

Le o arquivo de regras, pega na especificacao do mundo o perfil das rampas que ele
referencia, calcula grad_h e as celulas ingremes (steep) na grade do mapa com
directional_cost_core e desenha tan(phi) = |grad_h| em cores e as setas de grad_h
sobre o mapa: o mapa inteiro e um zoom em cada rampa.

Uso (da raiz do pacote directional_cost_bringup):
    python3 scripts/plot_ramp_slope.py --out ../docs/evidencias/I3/inclinacao_rampas.png
"""
import argparse
import math
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import yaml  # noqa: E402

from directional_cost_core.field import Grid  # noqa: E402
from directional_cost_core.ramp_profile import load_ramp_profiles, ramp_slope_field  # noqa: E402
from directional_cost_core.rules import load_rules  # noqa: E402


def read_pgm(path):
    with open(path, 'rb') as f:
        data = f.read()
    tokens, pos = [], 0
    while len(tokens) < 4:
        end = data.index(b'\n', pos)
        tokens += data[pos:end].split(b'#', 1)[0].split()
        pos = end + 1
    w, h = int(tokens[1]), int(tokens[2])
    return np.frombuffer(data[pos:pos + w * h], dtype=np.uint8).reshape(h, w)


def draw(ax, img, grid, grad, steep, tan_lim, extent, step, arrow_len):
    t = np.linalg.norm(grad, axis=-1)
    ax.imshow(img, cmap='gray', vmin=0, vmax=255, extent=extent, origin='upper', interpolation='nearest')
    tm = np.ma.masked_where(t <= 0, t)
    im = ax.imshow(tm, cmap='magma_r', vmin=0, vmax=tan_lim, extent=extent, origin='lower',
                   interpolation='nearest', alpha=0.85)
    if steep.any():
        ax.imshow(np.ma.masked_where(~steep, steep.astype(float)), cmap='autumn', extent=extent,
                  origin='lower', interpolation='nearest')
    X, Y = grid.cell_centers()
    sel = (slice(step // 2, None, step), slice(step // 2, None, step))
    U, V, T = grad[..., 0][sel], grad[..., 1][sel], t[sel]
    on = T > 1e-6
    ax.quiver(X[sel][on], Y[sel][on], U[on], V[on], angles='xy', scale_units='xy',
              scale=tan_lim / arrow_len, width=0.003, color='tab:blue')
    return im


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--rules', default='config/rules_warehouse.yaml')
    ap.add_argument('--map', default='maps/warehouse.yaml')
    ap.add_argument('--out', default='../docs/evidencias/I3/inclinacao_rampas.png')
    args = ap.parse_args()

    rules = load_rules(args.rules)
    phi_lim = rules.ramp_params.phi_lim_deg
    tan_lim = math.tan(math.radians(phi_lim))
    ramps = load_ramp_profiles(rules.spec_path, [r.name for r in rules.ramps])
    grid = Grid.from_map_yaml(args.map)
    with open(args.map) as f:
        image = yaml.safe_load(f)['image']
    img = read_pgm(image if os.path.isabs(image) else os.path.join(os.path.dirname(args.map), image))

    grad, steep = ramp_slope_field(grid, ramps, phi_lim)
    t = np.linalg.norm(grad, axis=-1)
    X, Y = grid.cell_centers()
    print(f'grade {grid.width} x {grid.height}, resolucao {grid.resolution} m; phi_lim = {phi_lim} graus '
          f'(tan = {tan_lim:.4f})')
    for p in ramps:
        on = p.contains(X, Y)
        print(f'  {p.name}: {on.sum()} celulas, {(t[on] > 0).sum()} com inclinacao, '
              f'tan(phi) maxima {t[on].max():.4f} ({math.degrees(math.atan(t[on].max())):.2f} graus), '
              f'steep = {steep[on].sum()}')
    print(f'celulas com steep = True: {steep.sum()}')

    x0, y0, r = grid.origin_x, grid.origin_y, grid.resolution
    extent = (x0, x0 + grid.width * r, y0, y0 + grid.height * r)
    fig = plt.figure(figsize=(13, 11))
    gs = fig.add_gridspec(2, len(ramps), height_ratios=[1.15, 1])
    ax = fig.add_subplot(gs[0, :])
    im = draw(ax, img, grid, grad, steep, tan_lim, extent, step=4, arrow_len=0.35)
    for p in ramps:
        xs, ys = ((p.a, p.b), (p.w0, p.w1)) if p.axis == 'x' else ((p.w0, p.w1), (p.a, p.b))
        ax.plot([xs[0], xs[1], xs[1], xs[0], xs[0]], [ys[0], ys[0], ys[1], ys[1], ys[0]],
                ls='--', lw=0.8, color='tab:blue')
        ax.text(xs[1] + 0.08, ys[1] - 0.05, p.name, fontsize=10, color='tab:blue', va='top')
    ax.set_xlim(extent[0], extent[1])
    ax.set_ylim(extent[2], extent[3])
    ax.set_aspect('equal')
    ax.set_title(f'Inclinacao das rampas: cor = tan(phi) = |grad_h| (escala ate tan {phi_lim:g} graus)\n'
                 f'setas = grad_h (sentido da subida); steep = {steep.sum()} celulas')
    fig.colorbar(im, ax=ax, fraction=0.025, pad=0.01, label='tan(phi)')
    for k, p in enumerate(ramps):
        az = fig.add_subplot(gs[1, k])
        draw(az, img, grid, grad, steep, tan_lim, extent, step=2, arrow_len=0.25)
        xs, ys = ((p.a, p.b), (p.w0, p.w1)) if p.axis == 'x' else ((p.w0, p.w1), (p.a, p.b))
        az.set_xlim(xs[0] - 0.3, xs[1] + 0.3)
        az.set_ylim(ys[0] - 0.3, ys[1] + 0.3)
        az.set_aspect('equal')
        az.set_title(f'{p.name}: {math.degrees(p.th0):g} graus (inicio) / {math.degrees(p.th1):g} graus (fim), '
                     f'max |grad_h| = {t[p.contains(X, Y)].max():.3f}', fontsize=10)
        az.set_xlabel('x [m]')
        az.set_ylabel('y [m]')
    fig.tight_layout()
    fig.savefig(args.out, dpi=120)
    print(f'imagem salva em {args.out}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
