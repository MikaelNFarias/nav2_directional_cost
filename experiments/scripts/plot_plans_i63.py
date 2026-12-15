#!/usr/bin/env python3
"""Figuras e tabela resumo dos primeiros planos com campo direcional (I6.3).

Para cada campo (warehouse, ring) e cada um dos 12 pares entre estacoes, desenha sobre o
mapa o plano do Smac original (referencia do I6.1) e o plano com o campo, brutos e
suavizados, com as setas kappa*e do campo (e as de grad h, nas rampas) ao fundo. Escreve
tambem a tabela resumo (comprimento, custo direcional, nos expandidos e tempo, original x
com campo) em Markdown e CSV.

Le experiments/results/I6.3/<campo>/{stations,random_200}/ (smac2d_offline --reference) e
experiments/reference/smac2d_original/.

Uso (da raiz do repositorio):
    python3 experiments/scripts/plot_plans_i63.py
"""
import argparse
import csv
import os
import statistics as st
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import yaml  # noqa: E402

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
BRINGUP = os.path.join(REPO, 'directional_cost_bringup')
try:
    import directional_cost_core  # noqa: F401
except ImportError:
    sys.path.insert(0, os.path.join(REPO, 'directional_cost_core'))
from directional_cost_core.directional_field import load_field, read_pgm  # noqa: E402

FIELDS = {'warehouse': 'armazem (field_warehouse)', 'ring': 'anel (field_ring)'}


def rows(path):
    with open(path) as f:
        return list(csv.DictReader(line for line in f if not line.startswith('#')))


def by_pair(path, xcol, ycol):
    out = {}
    for r in rows(path):
        out.setdefault(r['pair'], []).append((float(r[xcol]), float(r[ycol])))
    return out


def load_run(d, res, ox, oy):
    summ = {r['pair']: r for r in rows(os.path.join(d, 'summary.csv'))}
    cells = by_pair(os.path.join(d, 'paths.csv'), 'i', 'j')
    raw = {p: [(ox + (i + 0.5) * res, oy + (j + 0.5) * res) for i, j in c] for p, c in cells.items()}
    sm = by_pair(os.path.join(d, 'smoothed.csv'), 'x', 'y')
    return summ, raw, sm


def draw_field(ax, fld, img, extent, step=6):
    g = fld.grid
    ax.imshow(img, cmap='gray', vmin=0, vmax=255, extent=extent, origin='upper', interpolation='nearest')
    km = np.ma.masked_where(fld.kappa <= 0, fld.kappa)
    ax.imshow(km, cmap='Greens', vmin=0, vmax=1.6, alpha=0.45, extent=extent, origin='lower',
              interpolation='nearest')
    X, Y = g.cell_centers()
    sel = (slice(step // 2, None, step), slice(step // 2, None, step))
    U, V = (fld.kappa * fld.e[..., 0])[sel], (fld.kappa * fld.e[..., 1])[sel]
    on = np.hypot(U, V) > 0.02
    sc = 1.0 / (0.8 * step * g.resolution)
    ax.quiver(X[sel][on], Y[sel][on], U[on], V[on], angles='xy', scale_units='xy', scale=sc,
              width=0.0012, color='0.25', zorder=2)
    G = fld.grad_h[sel]
    gm = np.hypot(G[..., 0], G[..., 1])
    on = gm > 1e-3
    if on.any():
        gmax = gm.max()
        ax.quiver(X[sel][on], Y[sel][on], G[..., 0][on] / gmax, G[..., 1][on] / gmax, angles='xy',
                  scale_units='xy', scale=sc, width=0.0012, color='tab:purple', zorder=2)


def f(r, k):
    return float(r[k])


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--results', default=os.path.join(REPO, 'experiments', 'results', 'I6.3'))
    ap.add_argument('--reference', default=os.path.join(REPO, 'experiments', 'reference', 'smac2d_original'))
    ap.add_argument('--out', default=os.path.join(REPO, 'docs', 'evidencias', 'I6.3'))
    ap.add_argument('--map', default=os.path.join(BRINGUP, 'maps', 'warehouse.yaml'))
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    with open(args.map) as fh:
        image = yaml.safe_load(fh)['image']
    img = read_pgm(image if os.path.isabs(image) else os.path.join(os.path.dirname(args.map), image))

    table = []
    md = ['# I6.3: planos com campo direcional, original x com campo', '',
          'Gerado por `experiments/scripts/plot_plans_i63.py`. Custo direcional em metros: soma de',
          '`edge_cost` (celula de destino) com c0 = 1 + w*m/252, o que o Smac minimiza, avaliada',
          'no caminho bruto da busca e no plano suavizado. "orig" = Smac original (referencia do',
          'I6.1) avaliado no mesmo campo; "campo" = Smac com o campo ligado. Tempo = plano completo',
          '(busca + suavizacao); varia de uma execucao para outra.', '']
    for name, label in FIELDS.items():
        fld = load_field(os.path.join(BRINGUP, 'config', f'field_{name}.yaml'))
        g = fld.grid
        res, ox, oy = g.resolution, g.origin_x, g.origin_y
        extent = (ox, ox + g.width * res, oy, oy + g.height * res)
        md += [f'## {label}', '',
               '| par | comprimento suav. (m) orig / campo | custo dir. bruto orig / campo | '
               'custo dir. suav. orig / campo | nos expandidos orig / campo | tempo (ms) orig / campo |',
               '|---|---|---|---|---|---|']
        notes = []
        for s in ('stations', 'random_200'):
            new_s, new_raw, new_sm = load_run(os.path.join(args.results, name, s), res, ox, oy)
            ref_s, ref_raw, ref_sm = load_run(os.path.join(args.reference, s), res, ox, oy)
            dirc = {r['pair']: r for r in rows(os.path.join(args.results, name, s, 'directional.csv'))}
            recs = []
            for p, d in dirc.items():
                rec = dict(field=name, set=s, pair=p,
                           orig_len_smoothed_m=f(d, 'orig_len_smoothed_m'), new_len_smoothed_m=f(d, 'new_len_smoothed_m'),
                           orig_dcost_raw=f(d, 'orig_dcost_raw'), new_dcost_raw=f(d, 'new_dcost_raw'),
                           orig_dcost_smoothed=f(d, 'orig_dcost_smoothed'), new_dcost_smoothed=f(d, 'new_dcost_smoothed'),
                           orig_expanded=int(ref_s[p]['expanded']), new_expanded=int(new_s[p]['expanded']),
                           orig_total_ms=f(ref_s[p], 'total_ms'), new_total_ms=f(new_s[p], 'total_ms'),
                           same_raw_path=int(d['same_raw_path']))
                recs.append(rec)
                table.append(rec)
            if s == 'stations':
                for r in recs:
                    md.append(f"| {r['pair'][:2]}→{r['pair'][2:]} | {r['orig_len_smoothed_m']:.2f} / "
                              f"{r['new_len_smoothed_m']:.2f} | {r['orig_dcost_raw']:.2f} / {r['new_dcost_raw']:.2f} | "
                              f"{r['orig_dcost_smoothed']:.2f} / {r['new_dcost_smoothed']:.2f} | "
                              f"{r['orig_expanded']} / {r['new_expanded']} | "
                              f"{r['orig_total_ms']:.1f} / {r['new_total_ms']:.1f} |")
            k = 'media dos 12 pares' if s == 'stations' else 'media dos 200 pares aleatorios'
            m = {c: st.mean(r[c] for r in recs) for c in recs[0] if c not in ('field', 'set', 'pair')}
            md.append(f"| **{k}** | {m['orig_len_smoothed_m']:.2f} / {m['new_len_smoothed_m']:.2f} | "
                      f"{m['orig_dcost_raw']:.2f} / {m['new_dcost_raw']:.2f} | "
                      f"{m['orig_dcost_smoothed']:.2f} / {m['new_dcost_smoothed']:.2f} | "
                      f"{m['orig_expanded']:.0f} / {m['new_expanded']:.0f} | "
                      f"{m['orig_total_ms']:.2f} / {m['new_total_ms']:.2f} |")
            nsame = sum(r['same_raw_path'] for r in recs)
            nworse = sum(r['new_dcost_smoothed'] > r['orig_dcost_smoothed'] + 1e-9 for r in recs)
            notes.append(f'- {k}: caminho bruto igual ao original em {nsame}; plano suavizado com campo '
                         f'mais caro que o original suavizado em {nworse} (P15).')
            if s == 'random_200':
                md += [''] + notes + ['']
            if s != 'stations':
                continue
            for r in recs:
                p = r['pair']
                fig, ax = plt.subplots(figsize=(15, 8.6))
                draw_field(ax, fld, img, extent)
                ax.plot(*zip(*ref_raw[p]), ls='--', lw=1.0, color='tab:blue', alpha=0.8, zorder=3,
                        label='original, bruto')
                ax.plot(*zip(*ref_sm[p]), lw=2.4, color='tab:blue', zorder=4, label='original, suavizado')
                ax.plot(*zip(*new_raw[p]), ls='--', lw=1.0, color='tab:red', alpha=0.8, zorder=5,
                        label='com campo, bruto')
                ax.plot(*zip(*new_sm[p]), lw=2.4, color='tab:red', zorder=6, label='com campo, suavizado')
                (sx, sy), (gx, gy) = new_sm[p][0], new_sm[p][-1]
                ax.plot(sx, sy, 'o', ms=10, mfc='white', mec='black', zorder=7)
                ax.plot(gx, gy, '*', ms=16, mfc='gold', mec='black', zorder=7)
                ax.text(sx, sy + 0.3, p[:2], ha='center', fontsize=12, weight='bold', zorder=8)
                ax.text(gx, gy + 0.3, p[2:], ha='center', fontsize=12, weight='bold', zorder=8)
                ax.set_xlim(extent[0], extent[1])
                ax.set_ylim(extent[2], extent[3])
                ax.set_aspect('equal')
                ax.set_xlabel('x [m]')
                ax.set_ylabel('y [m]')
                ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.07), ncol=4, fontsize=10, frameon=False)
                ax.set_title(
                    f"{p[:2]} → {p[2:]}, campo do {label}. Setas cinza: kappa*e; roxas: grad h (rampas)\n"
                    f"original: {r['orig_len_smoothed_m']:.2f} m, custo dir. {r['orig_dcost_raw']:.2f} (bruto) / "
                    f"{r['orig_dcost_smoothed']:.2f} (suav.), {r['orig_expanded']} nos    |    "
                    f"com campo: {r['new_len_smoothed_m']:.2f} m, custo dir. {r['new_dcost_raw']:.2f} / "
                    f"{r['new_dcost_smoothed']:.2f}, {r['new_expanded']} nos", fontsize=11)
                fig.tight_layout()
                fig.savefig(os.path.join(args.out, f'{name}_{p[:2]}_{p[2:]}.png'), dpi=130, bbox_inches='tight')
                plt.close(fig)
        md.append('')
    with open(os.path.join(args.out, 'resumo.md'), 'w') as fh:
        fh.write('\n'.join(md) + '\n')
    with open(os.path.join(args.out, 'resumo.csv'), 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(table[0]))
        w.writeheader()
        w.writerows(table)
    print('\n'.join(md))
    return 0


if __name__ == '__main__':
    sys.exit(main())
