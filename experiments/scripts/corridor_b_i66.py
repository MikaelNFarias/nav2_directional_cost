#!/usr/bin/env python3
"""Planos no corredor B (mao dupla) do armazem: original, I6.3 e I6.6 (I6.6).

Para cada plano dos 212 pares que passa pelo corredor B (retangulo x 3-11, y 3-5 das
regras), mede, no caminho bruto (centros das celulas) e no suavizado:
- comprimento dentro do corredor B;
- comprimento dentro da faixa da penalidade, d < w (d = distancia a linha central, o
  segmento (3, 4)-(11, 4), w = 0,3 m), a mesma definicao de centerline.py;
- lado da linha central: comprimento ao sul (y < 4, a mao de quem vai para +x) e ao
  norte (y > 4, mao de -x), e o sentido do plano no corredor (+x ou -x, pelo
  deslocamento em x dentro dele). "Mao certa" = fracao do comprimento no corredor que
  esta do lado da mao do sentido do plano.
Cada trecho do plano conta pelo seu ponto medio.

Tambem compara os planos do I6.6 com os do I6.3 (identicos ou nao) e avalia os tres
planos no campo novo (com a penalidade), com c0 = 1 + w*m/252 do costmap congelado
(o que o Smac minimiza).

Escreve experiments/results/I6.6/corredor_b.csv e docs/evidencias/I6.6/corredor_b.md.

Uso (da raiz do repositorio):
    python3 experiments/scripts/corridor_b_i66.py
"""
import csv
import math
import os
import sys

import numpy as np
import yaml

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
try:
    import directional_cost_core  # noqa: F401
except ImportError:
    sys.path.insert(0, os.path.join(REPO, 'directional_cost_core'))
from directional_cost_core.directional_field import edge_cost, load_field  # noqa: E402
from directional_cost_core.rules import load_rules  # noqa: E402

RUNS = {'original': 'experiments/reference/smac2d_original/{s}',
        'I6.3': 'experiments/results/I6.3/warehouse/{s}',
        'I6.6': 'experiments/results/I6.6/warehouse/{s}'}
SETS = ('stations', 'random_200')


def rows(path):
    with open(path) as f:
        return list(csv.DictReader(line for line in f if not line.startswith('#')))


def by_pair(path, xcol, ycol):
    out = {}
    for r in rows(path):
        out.setdefault(r['pair'], []).append((float(r[xcol]), float(r[ycol])))
    return out


def load_costmap():
    meta = yaml.safe_load(open(os.path.join(REPO, 'experiments/data/costmap_global_planning.yaml')))
    data = np.fromfile(os.path.join(REPO, 'experiments/data', meta['data_file']), dtype=np.uint8)
    return data.reshape(meta['size_y'], meta['size_x']), float(meta['resolution'])


def seg_dist(x, y, p0, p1):
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    s = min(max(((x - p0[0]) * dx + (y - p0[1]) * dy) / (dx * dx + dy * dy), 0.0), 1.0)
    return math.hypot(x - (p0[0] + s * dx), y - (p0[1] + s * dy))


def measure(pts, B, w, fld):
    (x0, x1), (y0, y1), yc = B['x'], B['y'], B['yc']
    g = fld.grid
    out = dict(in_b=0.0, band=0.0, south=0.0, north=0.0, on=0.0, dx=0.0, b_int=0.0)
    for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
        mx, my, L = 0.5 * (ax + bx), 0.5 * (ay + by), math.hypot(bx - ax, by - ay)
        i, j = math.floor((bx - g.origin_x) / g.resolution), math.floor((by - g.origin_y) / g.resolution)
        if 0 <= i < g.width and 0 <= j < g.height:
            out['b_int'] += L * float(fld.b[j, i])          # b da celula de destino, como no custo
        if seg_dist(mx, my, B['p0'], B['p1']) < w:
            out['band'] += L
        if x0 <= mx <= x1 and y0 <= my <= y1:
            out['in_b'] += L
            out['dx'] += bx - ax
            if my < yc:
                out['south'] += L
            elif my > yc:
                out['north'] += L
            else:
                out['on'] += L
    return out


def dcost(fld, cm, res, wcm, pts):
    total = 0.0
    for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
        i, j = math.floor(bx / res), math.floor(by / res)
        c0 = 1.0 + wcm * float(np.float32(cm[j, i] / 252.0)) if 0 <= i < cm.shape[1] and 0 <= j < cm.shape[0] else 1.0
        total += edge_cost(fld, c0, ax, ay, bx, by)
    return total


def main():
    rules = load_rules(os.path.join(REPO, 'directional_cost_bringup/config/rules_warehouse.yaml'))
    cb = next(c for c in rules.corridors if c.name == 'B')
    w = rules.centerline_w
    half = cb.width / 2
    B = dict(p0=cb.p0, p1=cb.p1, x=(min(cb.p0[0], cb.p1[0]), max(cb.p0[0], cb.p1[0])),
             y=(cb.p0[1] - half, cb.p0[1] + half), yc=cb.p0[1])
    fld = load_field(os.path.join(REPO, 'directional_cost_bringup/config/field_warehouse.yaml'))
    assert fld.gamma > 0, 'o field_warehouse deveria ter a penalidade (versao 2)'
    cm, res = load_costmap()

    out, changed, total, data_st = [], 0, 0, {}
    for s in SETS:
        data = {}
        for name, d in RUNS.items():
            d = os.path.join(REPO, d.format(s=s))
            cells = by_pair(os.path.join(d, 'paths.csv'), 'i', 'j')
            raw = {p: [((i + 0.5) * res, (j + 0.5) * res) for i, j in c] for p, c in cells.items()}
            data[name] = (raw, by_pair(os.path.join(d, 'smoothed.csv'), 'x', 'y'), cells)
            if s == 'stations':
                data_st[name] = raw
        for pair in data['original'][0]:
            total += 1
            same = data['I6.6'][2].get(pair) == data['I6.3'][2].get(pair)
            changed += 0 if same else 1
            row = {'set': s, 'pair': pair, 'I6.6_igual_I6.3': int(same)}
            touches = False
            for name in RUNS:
                raw, sm, _ = data[name]
                for kind, pts in (('raw', raw.get(pair, [])), ('sm', sm.get(pair, []))):
                    m = measure(pts, B, w, fld)
                    touches |= m['in_b'] > 0
                    sense = '+x' if m['dx'] > 0 else ('-x' if m['dx'] < 0 else '')
                    good = m['south'] if sense == '+x' else (m['north'] if sense == '-x' else 0.0)
                    row.update({f'{name}_{kind}_sentido': sense,
                                f'{name}_{kind}_no_B_m': round(m['in_b'], 4),
                                f'{name}_{kind}_faixa_m': round(m['band'], 4),
                                f'{name}_{kind}_int_b_m': round(m['b_int'], 4),
                                f'{name}_{kind}_sul_m': round(m['south'], 4),
                                f'{name}_{kind}_norte_m': round(m['north'], 4),
                                f'{name}_{kind}_mao_certa': round(good / m['in_b'], 4) if m['in_b'] > 0 else ''})
                row[f'{name}_dcost_raw_campo_novo'] = round(dcost(fld, cm, res, fld.w, raw.get(pair, [])), 6)
            if touches:
                out.append(row)

    os.makedirs(os.path.join(REPO, 'experiments/results/I6.6'), exist_ok=True)
    with open(os.path.join(REPO, 'experiments/results/I6.6/corredor_b.csv'), 'w') as f:
        f.write('# GERADO por experiments/scripts/corridor_b_i66.py. Planos que passam pelo corredor B '
                f'(x {B["x"][0]:g}-{B["x"][1]:g}, y {B["y"][0]:g}-{B["y"][1]:g}); faixa = d < w = {w:g} m da '
                'linha central; raw = caminho da busca, sm = suavizado; mao_certa = fracao no B do lado '
                'da mao do sentido (+x: sul, -x: norte); dcost_raw_campo_novo = custo direcional do '
                'caminho bruto no field_warehouse com penalidade, c0 = 1 + w*m/252\n')
        wr = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        wr.writeheader()
        wr.writerows(out)

    # resumo em Markdown
    def agg(name, kind, sel):
        rs = [r for r in out if sel(r) and r[f'{name}_{kind}_no_B_m'] > 0]
        band = [r[f'{name}_{kind}_faixa_m'] for r in rs]
        good = [r[f'{name}_{kind}_mao_certa'] for r in rs]
        return (len(rs), sum(band), sum(r[f'{name}_{kind}_int_b_m'] for r in rs), sum(1 for b in band if b > 0),
                np.mean(good) if good else float('nan'),
                sum(1 for g in good if g >= 0.999))
    lines = ['# Corredor B (mao dupla) no armazem: original, I6.3 e I6.6', '',
             f'Gerado por `experiments/scripts/corridor_b_i66.py`. Faixa = d < {w:g} m da linha central '
             f'y = {B["yc"]:g}. Mao certa: +x ao sul, -x ao norte. Detalhe por plano em '
             '`experiments/results/I6.6/corredor_b.csv`.', '',
             f'Planos do armazem iguais ao I6.3 (caminho bruto): {total - changed} de {total}; '
             f'diferentes: {changed}. Planos que passam pelo B: {len(out)}.', '']
    for title, sel in (('Pares entre estacoes', lambda r: r['set'] == 'stations'),
                       ('200 pares aleatorios', lambda r: r['set'] == 'random_200')):
        lines += [f'## {title}', '',
                  '| Plano | Caminho | Planos no B | Comprimento na faixa (m, soma) | Integral de b (m, soma) '
                  '| Planos com trecho na faixa | Mao certa (media) | Planos 100% na mao certa |',
                  '|---|---|---|---|---|---|---|---|']
        for name in RUNS:
            for kind, kname in (('raw', 'bruto'), ('sm', 'suavizado')):
                n, band, bint, nb, good, nfull = agg(name, kind, sel)
                lines.append(f'| {name} | {kname} | {n} | {band:.2f} | {bint:.2f} | {nb} | {good:.3f} | {nfull} |')
        lines.append('')
    st = [r for r in out if r['set'] == 'stations']
    lines += ['## Pares entre estacoes que passam pelo B (caminho bruto)', '',
              '| Par | Sentido | Faixa original / I6.3 / I6.6 (m) | Integral de b original / I6.3 / I6.6 (m) '
              '| Sul/norte original (m) | Sul/norte I6.3 (m) '
              '| Sul/norte I6.6 (m) | I6.6 = I6.3 | Custo no campo novo: original / I6.3 / I6.6 |',
              '|---|---|---|---|---|---|---|---|---|']
    for r in st:
        sn = ' | '.join(f'{r[f"{n}_raw_sul_m"]:.2f} / {r[f"{n}_raw_norte_m"]:.2f}' for n in RUNS)
        lines.append(f'| {r["pair"]} | {r["I6.6_raw_sentido"]} | '
                     + ' / '.join(f'{r[f"{n}_raw_faixa_m"]:.2f}' for n in RUNS) + ' | '
                     + ' / '.join(f'{r[f"{n}_raw_int_b_m"]:.2f}' for n in RUNS)
                     + f' | {sn} | {"sim" if r["I6.6_igual_I6.3"] else "nao"} | '
                     + ' / '.join(f'{r[f"{n}_dcost_raw_campo_novo"]:.3f}' for n in RUNS) + ' |')
    worse = [r['pair'] for r in out
             if r['I6.6_dcost_raw_campo_novo'] > min(r['I6.3_dcost_raw_campo_novo'], r['original_dcost_raw_campo_novo']) + 1e-6]
    # linha (y) em que o caminho bruto anda dentro do B, a mais usada
    lines += ['', '## Linha mais usada dentro do B (caminho bruto, pares entre estacoes)', '',
              '| Par | ' + ' | '.join(RUNS) + ' |', '|---|' + '---|' * len(RUNS)]
    for r in st:
        cols = []
        for n in RUNS:
            pts = [p for p in data_st[n].get(r['pair'], []) if B['x'][0] <= p[0] <= B['x'][1] and B['y'][0] <= p[1] <= B['y'][1]]
            if pts:
                ys, cnt = np.unique(np.round([p[1] for p in pts], 3), return_counts=True)
                y = ys[np.argmax(cnt)]
                jj = math.floor(y / res)
                cols.append(f'y = {y:.3f} ({cnt.max()} celulas; b = {fld.b[jj, 140]:.3f}, kappa = {fld.kappa[jj, 140]:.3f})')
            else:
                cols.append('-')
        lines.append(f'| {r["pair"]} | ' + ' | '.join(cols) + ' |')
    lines += ['', f'Planos do I6.6 que custam mais, no campo novo, que o do I6.3 ou o original: {len(worse)} {worse[:10]}']
    path = os.path.join(REPO, 'docs/evidencias/I6.6/corredor_b.md')
    with open(path, 'w') as f:
        f.write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
