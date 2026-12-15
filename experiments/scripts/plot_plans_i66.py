#!/usr/bin/env python3
"""Figuras S3 -> S1 e S2 -> S4 do armazem: original, I6.3 e I6.6 sobrepostos (I6.6).

Cada figura tem o mapa inteiro (em cima) e o corredor B ampliado (embaixo), com as setas
kappa*e do field_warehouse (versao 2) e a faixa da penalidade da linha central (b > 0)
em laranja. Brutos tracejados, suavizados cheios.

Uso (da raiz do repositorio):
    python3 experiments/scripts/plot_plans_i66.py
"""
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import yaml  # noqa: E402

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
from plot_plans_i63 import BRINGUP, REPO, draw_field, load_run  # noqa: E402
from directional_cost_core.directional_field import load_field, read_pgm  # noqa: E402

RUNS = [('original (Smac sem campo)', 'experiments/reference/smac2d_original/stations', 'tab:blue'),
        ('I6.3 (campo sem penalidade)', 'experiments/results/I6.3/warehouse/stations', 'tab:red'),
        ('I6.6 (campo com penalidade)', 'experiments/results/I6.6/warehouse/stations', 'tab:green')]
PAIRS = ('S3S1', 'S2S4')
OUT = os.path.join(REPO, 'docs', 'evidencias', 'I6.6')


def main():
    map_yaml = os.path.join(BRINGUP, 'maps', 'warehouse.yaml')
    image = yaml.safe_load(open(map_yaml))['image']
    img = read_pgm(image if os.path.isabs(image) else os.path.join(os.path.dirname(map_yaml), image))
    fld = load_field(os.path.join(BRINGUP, 'config', 'field_warehouse.yaml'))
    g = fld.grid
    res, ox, oy = g.resolution, g.origin_x, g.origin_y
    extent = (ox, ox + g.width * res, oy, oy + g.height * res)
    runs = [(label, load_run(os.path.join(REPO, d), res, ox, oy), color) for label, d, color in RUNS]
    os.makedirs(OUT, exist_ok=True)
    for p in PAIRS:
        fig, axes = plt.subplots(2, 1, figsize=(15, 14), gridspec_kw={'height_ratios': [1.0, 0.75]})
        for k, ax in enumerate(axes):
            draw_field(ax, fld, img, extent, step=6 if k == 0 else 3)
            bm = np.ma.masked_where(fld.b <= 0, fld.b)
            ax.imshow(bm, cmap='Oranges', vmin=0, vmax=1.3, alpha=0.55, extent=extent, origin='lower',
                      interpolation='nearest', zorder=1)
            for label, (summ, raw, sm), color in runs:
                ax.plot(*zip(*raw[p]), ls='--', lw=1.0, color=color, alpha=0.85, zorder=3)
                ax.plot(*zip(*sm[p]), lw=2.2, color=color, zorder=4,
                        label=f'{label}: {float(summ[p]["length_smoothed_m"]):.2f} m suavizado')
            (sx, sy), (gx, gy) = runs[0][1][2][p][0], runs[0][1][2][p][-1]
            ax.plot(sx, sy, 'o', ms=10, mfc='white', mec='black', zorder=7)
            ax.plot(gx, gy, '*', ms=16, mfc='gold', mec='black', zorder=7)
            ax.plot([3.0, 11.0], [4.0, 4.0], color='black', lw=0.6, ls=':', zorder=2)
            ax.set_aspect('equal')
            ax.set_xlabel('x [m]')
            ax.set_ylabel('y [m]')
            if k == 0:
                ax.set_xlim(extent[0], extent[1])
                ax.set_ylim(extent[2], extent[3])
                ax.text(sx, sy + 0.3, p[:2], ha='center', fontsize=12, weight='bold', zorder=8)
                ax.text(gx, gy + 0.3, p[2:], ha='center', fontsize=12, weight='bold', zorder=8)
                ax.set_title(f'{p[:2]} → {p[2:]} no armazem (field_warehouse v2, gamma = {fld.gamma:g}, '
                             f'w = {fld.centerline_w:g} m). Setas: kappa*e; laranja: b > 0 (linha central '
                             'do corredor B, y = 4,0)\ntracejado = caminho bruto da busca; cheio = suavizado',
                             fontsize=11)
                ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.06), ncol=3, fontsize=10, frameon=False)
            else:
                ax.set_xlim(2.5, 11.5)
                ax.set_ylim(2.9, 5.1)
                ax.set_title('corredor B ampliado (mao de +x ao sul, de -x ao norte)', fontsize=11)
        fig.tight_layout()
        path = os.path.join(OUT, f'warehouse_{p[:2]}_{p[2:]}.png')
        fig.savefig(path, dpi=120, bbox_inches='tight')
        plt.close(fig)
        print(path)


if __name__ == '__main__':
    main()
