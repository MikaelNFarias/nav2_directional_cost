#!/usr/bin/env python3
"""Anel: S1 -> S4 e S4 -> S1 com os tres metodos (I8.1, so observacao).

- original: Smac sem campo (referencia do I6.1);
- campo completo: Smac com o custo direcional (I6.6, field_ring);
- congelado: Smac original sobre o costmap congelado na direcao inicial do plano do I6.6
  (primeiro passo do caminho bruto: 0 graus em S1 -> S4, 180 graus em S4 -> S1).

Desenha, para cada par, os tres planos sobre o costmap congelado (fundo em tons de cinza:
m') com as setas kappa*e, e grava a tabela com o custo de cada plano no campo completo
(edge_cost, celula de destino, c0 do costmap original).

Le experiments/results/I8.1/ring_psi{000,180}/stations (smac2d_offline --frozen-heading).

Uso (da raiz do repositorio):
    python3 experiments/scripts/plot_frozen_i81.py
"""
import csv
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
from plot_plans_i63 import BRINGUP, REPO, load_run, rows  # noqa: E402
from directional_cost_core.directional_field import load_field  # noqa: E402

CASES = [('S1S4', 0), ('S4S1', 180)]
OUT = os.path.join(REPO, 'docs', 'evidencias', 'I8.1')


def main():
    fld = load_field(os.path.join(BRINGUP, 'config', 'field_ring.yaml'))
    g = fld.grid
    res, ox, oy = g.resolution, g.origin_x, g.origin_y
    extent = (ox, ox + g.width * res, oy, oy + g.height * res)
    full_dir = os.path.join(REPO, 'experiments', 'results', 'I6.6', 'ring', 'stations')
    full = load_run(full_dir, res, ox, oy)
    orig = load_run(os.path.join(REPO, 'experiments', 'reference', 'smac2d_original', 'stations'), res, ox, oy)
    full_cost = {r['pair']: r for r in rows(os.path.join(full_dir, 'directional.csv'))}
    os.makedirs(OUT, exist_ok=True)
    md = ['# I8.1: campo congelado no anel, S1 → S4 e S4 → S1', '',
          'Gerado por `experiments/scripts/plot_frozen_i81.py`. Custo no campo completo (field_ring): soma de',
          '`edge_cost` (celula de destino) com c0 = 1 + w*m/252 do costmap original, o que o Smac com campo',
          'minimiza. psi = direcao do primeiro passo do caminho bruto do plano do I6.6.', '',
          '| Par | psi | Metodo | Comprimento suavizado (m) | Custo no campo, bruto | Custo no campo, suavizado | Nos expandidos |',
          '|---|---|---|---|---|---|---|']
    fig, axes = plt.subplots(2, 1, figsize=(15, 17))
    for ax, (pair, deg) in zip(axes, CASES):
        fdir = os.path.join(REPO, 'experiments', 'results', 'I8.1', f'ring_psi{deg:03d}', 'stations')
        froz = load_run(fdir, res, ox, oy)
        fcost = {r['pair']: r for r in rows(os.path.join(fdir, 'frozen_cost.csv'))}
        cm = np.fromfile(os.path.join(fdir, 'frozen_costmap.bin'), dtype=np.uint8).reshape(g.height, g.width)
        shown = np.where(cm > 252, 0, 255 - cm.astype(int))        # ocupada preta; m' maior, mais escuro
        ax.imshow(shown, cmap='gray', vmin=0, vmax=255, extent=extent, origin='lower', interpolation='nearest')
        X, Y = g.cell_centers()
        step = 6
        sel = (slice(step // 2, None, step), slice(step // 2, None, step))
        U, V = (fld.kappa * fld.e[..., 0])[sel], (fld.kappa * fld.e[..., 1])[sel]
        on = np.hypot(U, V) > 0.02
        ax.quiver(X[sel][on], Y[sel][on], U[on], V[on], angles='xy', scale_units='xy',
                  scale=1.0 / (0.8 * step * res), width=0.0012, color='tab:olive', zorder=2)
        d = full_cost[pair]
        runs = [('original (Smac sem campo)', orig, 'tab:blue', float(d['orig_dcost_raw']),
                 float(d['orig_dcost_smoothed']), float(d['orig_len_smoothed_m'])),
                ('campo completo (I6.6)', full, 'tab:green', float(d['new_dcost_raw']),
                 float(d['new_dcost_smoothed']), float(d['new_len_smoothed_m'])),
                (f'congelado em psi = {deg} graus', froz, 'tab:red', float(fcost[pair]['dcost_raw']),
                 float(fcost[pair]['dcost_smoothed']), float(fcost[pair]['len_smoothed_m']))]
        for label, (summ, raw, sm), color, cr, cs, ln in runs:
            ax.plot(*zip(*raw[pair]), ls='--', lw=1.0, color=color, alpha=0.85, zorder=3)
            ax.plot(*zip(*sm[pair]), lw=2.3, color=color, zorder=4,
                    label=f'{label}: {ln:.2f} m; custo no campo {cr:.2f} (bruto) / {cs:.2f} (suav.)')
            md.append(f'| {pair[:2]} → {pair[2:]} | {deg}° | {label} | {ln:.2f} | {cr:.3f} | {cs:.3f} | '
                      f'{summ[pair]["expanded"]} |')
        (sx, sy), (gx, gy) = orig[2][pair][0], orig[2][pair][-1]
        ax.plot(sx, sy, 'o', ms=10, mfc='white', mec='black', zorder=7)
        ax.plot(gx, gy, '*', ms=16, mfc='gold', mec='black', zorder=7)
        ax.text(sx, sy + 0.3, pair[:2], ha='center', fontsize=12, weight='bold', zorder=8)
        ax.text(gx, gy + 0.3, pair[2:], ha='center', fontsize=12, weight='bold', zorder=8)
        ax.set_xlim(extent[0], extent[1])
        ax.set_ylim(extent[2], extent[3])
        ax.set_aspect('equal')
        ax.set_xlabel('x [m]')
        ax.set_ylabel('y [m]')
        ax.set_title(f'{pair[:2]} → {pair[2:]} no anel. Fundo: costmap congelado em psi = {deg} graus '
                     '(mais escuro = m\' maior; preto = ocupado); setas: kappa*e do field_ring\n'
                     'tracejado = caminho bruto da busca; cheio = suavizado', fontsize=11)
        ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.06), ncol=1, fontsize=10, frameon=False)
    fig.tight_layout()
    path = os.path.join(OUT, 'ring_S1S4_S4S1_tres_metodos.png')
    fig.savefig(path, dpi=115, bbox_inches='tight')
    plt.close(fig)
    with open(os.path.join(OUT, 'resumo.md'), 'w') as f:
        f.write('\n'.join(md) + '\n')
    print('\n'.join(md))
    print(path)


if __name__ == '__main__':
    main()
