#!/usr/bin/env python3
"""E3 (I10.2): corredor B do armazem (mao dupla), a partir das execucoes do E2.

Corredor B das regras (rules_warehouse.yaml): retangulo x 3-11, y 3-5, linha central
y = 4,0; quem vai para +x anda ao sul, quem vai para -x ao norte. So o campo do armazem
(field_warehouse); pares entre estacoes e os 400 aleatorios; congelado no rumo principal.

Para cada plano (bruto e suavizado), com cada trecho contado pelo seu ponto medio, como
no I6.6 (corridor_b_i66.py):
- passa pelo B: algum trecho com ponto medio dentro do retangulo;
- comprimento dentro do B, e a parte na mao certa: do lado da linha central que
  corresponde ao sentido do plano no corredor (+x: sul, -x: norte, pelo deslocamento em
  x dentro do B); trecho exatamente sobre a linha nao conta como mao certa;
- integral de b dentro do B (b da celula de destino);
- contramao dentro do B: trechos com kappa > 0,5 e <e, u> < 0 na celula de destino
  (mesma definicao de metrics.py).

Quatro figuras: os pares de estacoes S3 -> S1 e S2 -> S4 (os do I6.6) e os dois pares
aleatorios, entre os que passam pelo B em algum metodo, com a maior distancia de
Hausdorff entre o plano suavizado congelado e o completo.

Grava experiments/results/E2/e3_corredor_b.csv e docs/evidencias/I10.2/e3_*.
"""
import csv
import math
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
from directional_cost_core.rules import load_rules  # noqa: E402
from directional_cost_experiments.metrics import CONTRA_KAPPA, hausdorff  # noqa: E402

E2 = os.path.join(REPO, 'experiments', 'results', 'E2')
OUT = os.path.join(REPO, 'docs', 'evidencias', 'I10.2')
SETS = ('stations', 'random_400')
METHODS = (('original', 'tab:blue'), ('congelado', 'tab:red'), ('completo', 'tab:green'))
STATION_FIGS = ('S3S1', 'S2S4')


def rows(path):
    with open(path) as f:
        return list(csv.DictReader(line for line in f if not line.startswith('#')))


def corridor_b():
    rules = load_rules(os.path.join(BRINGUP, 'config', 'rules_warehouse.yaml'))
    cb = next(c for c in rules.corridors if c.name == 'B')
    assert cb.type == 'mao_dupla' and cb.p0[1] == cb.p1[1], 'corredor B deveria ser horizontal e de mao dupla'
    half = cb.width / 2
    return dict(x=(min(cb.p0[0], cb.p1[0]), max(cb.p0[0], cb.p1[0])), y=(cb.p0[1] - half, cb.p0[1] + half),
                yc=cb.p0[1])


def measure(pts, B, fld):
    (x0, x1), (y0, y1), yc = B['x'], B['y'], B['yc']
    g = fld.grid
    o = dict(in_b=0.0, south=0.0, north=0.0, dx=0.0, b_int=0.0, contra=0.0)
    for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
        mx, my, L = 0.5 * (ax + bx), 0.5 * (ay + by), math.hypot(bx - ax, by - ay)
        if not (x0 <= mx <= x1 and y0 <= my <= y1) or L <= 0.0:
            continue
        o['in_b'] += L
        o['dx'] += bx - ax
        if my < yc:
            o['south'] += L
        elif my > yc:
            o['north'] += L
        i, j = math.floor((bx - g.origin_x) / g.resolution), math.floor((by - g.origin_y) / g.resolution)
        if 0 <= i < g.width and 0 <= j < g.height:
            o['b_int'] += L * float(fld.b[j, i])
            e = fld.e[j, i]
            if fld.kappa[j, i] > CONTRA_KAPPA and e[0] * (bx - ax) + e[1] * (by - ay) < 0.0:
                o['contra'] += L
    o['sense'] = '+x' if o['dx'] > 0 else ('-x' if o['dx'] < 0 else '')
    o['right'] = o['south'] if o['sense'] == '+x' else (o['north'] if o['sense'] == '-x' else 0.0)
    return o


def run_dirs(s):
    """{metodo: [diretorios de execucao]} no campo do armazem."""
    base = os.path.join(E2, 'runs', s)
    fz = os.path.join(base, 'warehouse', 'congelado')
    return {'original': [os.path.join(base, 'original')],
            'completo': [os.path.join(base, 'warehouse', 'completo')],
            'congelado': [os.path.join(fz, d) for d in sorted(os.listdir(fz)) if d.startswith('principal_')]}


def load_plans(dirs, res, ox, oy):
    raw, sm = {}, {}
    for d in dirs:
        _, r, s = load_run(d, res, ox, oy)
        raw.update(r)
        sm.update(s)
    return raw, sm


def main():
    fld = load_field(os.path.join(BRINGUP, 'config', 'field_warehouse.yaml'))
    g = fld.grid
    res, ox, oy = g.resolution, g.origin_x, g.origin_y
    B = corridor_b()
    out_rows, plans = [], {}
    for s in SETS:
        names = [p['name'] for p in rows(os.path.join(REPO, 'experiments', 'pairs',
                                                     'stations.csv' if s == 'stations' else 'random_200_ida_volta.csv'))]
        for m, _ in METHODS:
            raw, sm = load_plans(run_dirs(s)[m], res, ox, oy)
            for p in names:
                plans[(s, p, m)] = (raw[p], sm[p])
                r = dict(pair_set=s, pair=p, method=m)
                for kind, pts in (('raw', raw[p]), ('smoothed', sm[p])):
                    o = measure(pts, B, fld)
                    for k in ('in_b', 'right', 'b_int', 'contra'):
                        r[f'{k}_{kind}_m'] = o[k]
                    r[f'sense_{kind}'] = o['sense']
                out_rows.append(r)
    cols = ['pair_set', 'pair', 'method'] + [f'{k}_{kind}' for kind in ('raw', 'smoothed')
                                             for k in ('in_b', 'right', 'b_int', 'contra', 'sense')]
    cols = [c if c.startswith('sense') or c in ('pair_set', 'pair', 'method') else c + '_m' for c in cols]
    with open(os.path.join(E2, 'e3_corredor_b.csv'), 'w') as f:
        f.write('# GERADO por experiments/scripts/e3_i102.py: corredor B do armazem (x 3-11, y 3-5, linha '
                'central y = 4), campo field_warehouse, metodos do E2 (congelado no rumo principal); trechos '
                'contados pelo ponto medio; in_b = comprimento dentro do B, right = parte na mao certa '
                '(sentido pelo deslocamento em x no B), b_int e contra dentro do B (m)\n')
        w = csv.DictWriter(f, fieldnames=cols, lineterminator='\n')
        w.writeheader()
        for r in out_rows:
            w.writerow({c: (repr(r[c]) if isinstance(r[c], float) else r[c]) for c in cols})

    md = ['# E3: corredor B do armazem (mao dupla), I10.2', '',
          'Gerado por `experiments/scripts/e3_i102.py` a partir das execucoes do E2 (campo do armazem,',
          'congelado no rumo principal). So os planos que passam pelo B (algum trecho com ponto medio no',
          'retangulo x 3-11, y 3-5). Mao certa: lado da linha central (y = 4) do sentido do plano no B',
          '(+x: sul, -x: norte). Integral de b e contramao so dentro do B. Fracao agregada = soma do',
          'comprimento na mao certa / soma do comprimento no B; por plano: mediana [P25, P75].', '',
          '| Pares | Metodo | Caminho | Planos no B | Comprimento no B (m) | Mao certa, agregada | '
          'Mao certa por plano | Integral de b no B (m) | Contramao no B (m) |',
          '|---|---|---|---|---|---|---|---|---|']
    for s in SETS:
        for m, _ in METHODS:
            for kind, kname in (('raw', 'bruto'), ('smoothed', 'suavizado')):
                sel = [r for r in out_rows if r['pair_set'] == s and r['method'] == m and r[f'in_b_{kind}_m'] > 0]
                inb = sum(r[f'in_b_{kind}_m'] for r in sel)
                right = sum(r[f'right_{kind}_m'] for r in sel)
                fr = np.array([r[f'right_{kind}_m'] / r[f'in_b_{kind}_m'] for r in sel])
                p25, med, p75 = np.percentile(fr, [25, 50, 75])
                md.append(f'| {s} | {m} | {kname} | {len(sel)} | {inb:.2f} | {right / inb:.3f} | '
                          f'{med:.3f} [{p25:.3f}, {p75:.3f}] | '
                          f'{sum(r[f"b_int_{kind}_m"] for r in sel):.2f} | '
                          f'{sum(r[f"contra_{kind}_m"] for r in sel):.2f} |')
    # pares aleatorios para as figuras: maior Hausdorff congelado x completo (suavizado)
    names_r = sorted({r['pair'] for r in out_rows if r['pair_set'] == 'random_400' and r['in_b_smoothed_m'] > 0})
    hd = sorted(((hausdorff(plans[('random_400', p, 'congelado')][1], plans[('random_400', p, 'completo')][1]), p)
                 for p in names_r), reverse=True)
    figs = [('stations', p) for p in STATION_FIGS] + [('random_400', p) for _, p in hd[:2]]
    md += ['', f'Figuras: {", ".join(p for _, p in figs)}. Os dois aleatorios sao os de maior Hausdorff entre o '
           f'plano suavizado congelado e o completo, entre os {len(names_r)} que passam pelo B '
           f'em algum metodo: ' + ', '.join(f'{p} ({h:.2f} m)' for h, p in hd[:2]) + '.', '']
    with open(os.path.join(OUT, 'e3_corredor_b.md'), 'w') as f:
        f.write('\n'.join(md))
    print('\n'.join(md))

    map_yaml = os.path.join(BRINGUP, 'maps', 'warehouse.yaml')
    image = yaml.safe_load(open(map_yaml))['image']
    img = read_pgm(image if os.path.isabs(image) else os.path.join(os.path.dirname(map_yaml), image))
    extent = (ox, ox + g.width * res, oy, oy + g.height * res)
    mrow = {(r['pair_set'], r['pair'], r['method']): r for r in out_rows}
    for s, p in figs:
        fig, axes = plt.subplots(2, 1, figsize=(15, 14), gridspec_kw={'height_ratios': [1.0, 0.75]})
        for k, ax in enumerate(axes):
            draw_field(ax, fld, img, extent, step=6 if k == 0 else 3)
            bm = np.ma.masked_where(fld.b <= 0, fld.b)
            ax.imshow(bm, cmap='Oranges', vmin=0, vmax=1.3, alpha=0.55, extent=extent, origin='lower',
                      interpolation='nearest', zorder=1)
            for m, color in METHODS:
                raw, sm = plans[(s, p, m)]
                r = mrow[(s, p, m)]
                ax.plot(*zip(*raw), ls='--', lw=1.0, color=color, alpha=0.85, zorder=3)
                frac = (f'{r["right_smoothed_m"] / r["in_b_smoothed_m"]:.2f} na mao certa'
                        if r['in_b_smoothed_m'] > 0 else 'nao passa pelo B')
                ax.plot(*zip(*sm), lw=2.2, color=color, zorder=4,
                        label=f'{m}: {r["in_b_smoothed_m"]:.2f} m no B, {frac}, contramao no B '
                              f'{r["contra_smoothed_m"]:.2f} m (suavizado)')
            (sx, sy), (gx, gy) = plans[(s, p, 'original')][1][0], plans[(s, p, 'original')][1][-1]
            ax.plot(sx, sy, 'o', ms=10, mfc='white', mec='black', zorder=7)
            ax.plot(gx, gy, '*', ms=16, mfc='gold', mec='black', zorder=7)
            ax.plot([B['x'][0], B['x'][1]], [B['yc'], B['yc']], color='black', lw=0.6, ls=':', zorder=2)
            ax.add_patch(plt.Rectangle((B['x'][0], B['y'][0]), B['x'][1] - B['x'][0], B['y'][1] - B['y'][0],
                                       fill=False, ec='black', lw=0.8, ls='--', zorder=2))
            ax.set_aspect('equal')
            ax.set_xlabel('x [m]')
            ax.set_ylabel('y [m]')
            if k == 0:
                ax.set_xlim(extent[0], extent[1])
                ax.set_ylim(extent[2], extent[3])
                ax.set_title(f'{p} ({s}) no armazem: original, congelado (rumo principal) e completo. '
                             'Setas: kappa*e; laranja: b > 0; tracejado preto: corredor B\n'
                             'tracejado colorido = caminho bruto; cheio = suavizado', fontsize=11)
                ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.06), ncol=1, fontsize=10, frameon=False)
            else:
                ax.set_xlim(B['x'][0] - 0.5, B['x'][1] + 0.5)
                ax.set_ylim(B['y'][0] - 0.1, B['y'][1] + 0.1)
                ax.set_title('corredor B ampliado (mao de +x ao sul, de -x ao norte)', fontsize=11)
        fig.tight_layout()
        path = os.path.join(OUT, f'e3_{p}.png')
        fig.savefig(path, dpi=110, bbox_inches='tight')
        plt.close(fig)
        print(path)


if __name__ == '__main__':
    main()
