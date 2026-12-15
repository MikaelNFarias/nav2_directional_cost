#!/usr/bin/env python3
"""E7 ampliado (I10.5): corredor C com a lombada, a partir de experiments/results/E7.

Armazem padrao (lambda = 2), tres metodos (original, congelado no rumo principal e completo).
Pares: os 100 do corredor C (50 aleatorios e inversos) e S2 <-> S4. Plano suavizado (o plano
final), cada trecho contado pela celula de destino, como no I10.4 (e6_e7_i104.py):
- sentido: a favor da seta (-x, objetivo a oeste do inicio) ou contra (+x);
- rota: "lombada" = algum trecho com destino em celula inclinada da lombada (x 6,0-9,2,
  y 6,5-7,9); "outro corredor" = algum ponto fora do corredor C (x 3-11, y 6,5-7,9);
  "no C, sem a lombada" = nenhum dos dois;
- comprimento, custo direcional e contramao (metrics.csv; metricas no campo completo para
  os tres metodos), q maximo no caminho (q da celula de destino, c0 = 1, validacao do
  gerador) e inclinacao maxima percorrida (graus).
"Lombada no meio": inicio e objetivo em lados opostos da lombada (um com x < 6,0, o outro
com x > 9,2).

Grava experiments/results/E7/e7_corredor_c.csv e docs/evidencias/I10.5/e7_resumo.md.
"""
import csv
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
from e6_e7_i104 import C_RECT, cell, inside, ramp_measure, ramps, rows  # noqa: E402
from plot_plans_i63 import BRINGUP, REPO, load_run  # noqa: E402
from directional_cost_core.directional_field import free_mask_from_map, load_field, validate_field  # noqa: E402
from directional_cost_experiments import metrics as M  # noqa: E402

E7 = os.path.join(REPO, 'experiments', 'results', 'E7')
OUT = os.path.join(REPO, 'docs', 'evidencias', 'I10.5')
FIELD = 'warehouse'
METHODS = ('original', 'congelado', 'completo')
SETS = (('stations', 'experiments/pairs/stations.csv'), ('corridor_c_100', 'experiments/pairs/corridor_c_50_ida_volta.csv'))
FAVOR, CONTRA = 'a favor (-x)', 'contra (+x)'


def run_dirs(s, method, psi):
    if method == 'original':
        return os.path.join(E7, 'runs', s, 'original')
    if method == 'completo':
        return os.path.join(E7, 'runs', s, FIELD, 'completo')
    return os.path.join(E7, 'runs', s, FIELD, 'congelado', f'principal_psi{psi:03d}')


def main():
    os.makedirs(OUT, exist_ok=True)
    cm = M.load_costmap(os.path.join(REPO, 'experiments', 'data', 'costmap_global_planning.yaml'))
    fld = load_field(os.path.join(BRINGUP, 'config', f'field_{FIELD}.yaml'))
    _, q, _ = validate_field(fld, free_mask_from_map(os.path.join(BRINGUP, 'maps', 'warehouse.yaml')), c0=1.0)
    foot, _ = ramps()
    (bx0, bx1), _ = foot['bump_C']
    met = {(r['pair_set'], r['pair'], r['method']): r for r in rows(os.path.join(E7, 'metrics.csv'))
           if r['psi_source'] in ('', 'primeiro_passo_completo')}
    cache, out = {}, []
    for s, pf in SETS:
        for p in rows(os.path.join(REPO, pf)):
            n = p['name']
            if s == 'stations' and n not in ('S2S4', 'S4S2'):
                continue
            sx, gx = float(p['sx']), float(p['gx'])
            for m in METHODS:
                r = met[(s, n, m)]
                d = run_dirs(s, m, int(round(float(r['psi_deg']))) if m == 'congelado' else 0)
                if d not in cache:
                    cache[d] = load_run(d, cm.resolution, cm.origin_x, cm.origin_y)
                pts = cache[d][2][n]
                o = ramp_measure(fld, cm, pts, foot['bump_C'], foot['bump_C'])
                leaves = any(not inside(C_RECT, x, y) for x, y in pts)
                route = 'lombada' if o['uses'] else ('outro corredor' if leaves else 'no C, sem a lombada')
                qs = [float(q[c[1], c[0]]) for c in (cell(fld, x, y) for x, y in pts[1:]) if c is not None]
                out.append(dict(pair_set=s, pair=n, method=m, psi_deg=r['psi_deg'],
                                sentido=FAVOR if gx < sx else CONTRA,
                                lombada_no_meio=int(min(sx, gx) < bx0 and max(sx, gx) > bx1), rota=route,
                                len_m=float(r['len_smoothed_m']), dcost=float(r['dcost_smoothed']),
                                contra_m=float(r['contra_smoothed_m']), q_max=max(qs), slope_max_deg=o['slope_max'],
                                slope_len_m=o['slope_len']))
    with open(os.path.join(E7, 'e7_corredor_c.csv'), 'w') as f:
        f.write('# GERADO por experiments/scripts/e7_i105.py: E7 ampliado, armazem padrao (lambda = 2), plano '
                'suavizado; rota, comprimento (m), custo direcional, contramao (m), q maximo (c0 = 1), inclinacao '
                'maxima (graus) e comprimento sobre a lombada (m)\n')
        w = csv.DictWriter(f, fieldnames=list(out[0]), lineterminator='\n')
        w.writeheader()
        for r in out:
            w.writerow({k: (repr(v) if isinstance(v, float) else v) for k, v in r.items()})

    def med(g, k):
        return f'{np.median([r[k] for r in g]):.2f}'

    md = ['# E7 ampliado: corredor C com a lombada (I10.5)', '',
          'Gerado por `experiments/scripts/e7_i105.py` a partir de `experiments/results/E7`. Armazem padrao,',
          'lambda = 2, plano suavizado. Pares: 50 aleatorios com inicio e objetivo em celulas livres (custo 0)',
          'do corredor C (semente 20261218, >= 1 m) e os 50 inversos. Corredor C: mao unica -x; lombada em',
          'x 6,0-9,2 (10 graus a oeste, 5 a leste). Rota: "lombada" = passa por celula inclinada da lombada;',
          '"outro corredor" = sai do corredor C. Comprimento, custo e contramao: mediana | soma de contramao.',
          'Custo e contramao medidos no campo completo para os tres metodos. q maximo: mediana (maximo).',
          'Inclinacao maxima: maior valor entre os planos.', '']
    cc = [r for r in out if r['pair_set'] == 'corridor_c_100']
    for title, sel in (('Os 100 pares do corredor C', cc),
                       ('So os pares com a lombada entre o inicio e o objetivo', [r for r in cc if r['lombada_no_meio']])):
        md += [f'## {title}', '',
               '| Metodo | Sentido | Planos | Pela lombada | Por outro corredor | No C, sem a lombada | '
               'Comprimento (m) | Custo | Contramao (m): mediana \\| soma | Planos com contramao | q maximo | '
               'Inclinacao maxima (graus) |', '|---|---|---|---|---|---|---|---|---|---|---|---|']
        for m in METHODS:
            for sense in (FAVOR, CONTRA):
                g = [r for r in sel if r['method'] == m and r['sentido'] == sense]
                if not g:
                    continue
                md.append(f'| {m} | {sense} | {len(g)} | {sum(r["rota"] == "lombada" for r in g)} | '
                          f'{sum(r["rota"] == "outro corredor" for r in g)} | '
                          f'{sum(r["rota"].startswith("no C") for r in g)} | {med(g, "len_m")} | {med(g, "dcost")} | '
                          f'{med(g, "contra_m")} \\| {sum(r["contra_m"] for r in g):.2f} | '
                          f'{sum(r["contra_m"] > 0 for r in g)} | {np.median([r["q_max"] for r in g]):.3f} '
                          f'({max(r["q_max"] for r in g):.3f}) | {max(r["slope_max_deg"] for r in g):.1f} |')
        md.append('')
    # pares (nao ordenados) que passam pela lombada, por metodo
    md += ['## Pares que passam pela lombada', '',
           'Pares nao ordenados (ida Cnnn e volta Cnnni): quantos tem a ida, a volta, as duas ou nenhuma pela lombada.',
           '', '| Metodo | Pares | Ida e volta pela lombada | So a favor (-x) | So contra (+x) | Nenhuma |',
           '|---|---|---|---|---|---|']
    for m in METHODS:
        by = {r['pair']: r for r in cc if r['method'] == m}
        cnt = {'both': 0, 'favor': 0, 'contra': 0, 'none': 0}
        for n in [k for k in by if not k.endswith('i')]:
            a, b = by[n], by[n + 'i']
            ua, ub = a['rota'] == 'lombada', b['rota'] == 'lombada'
            if ua and ub:
                cnt['both'] += 1
            elif ua or ub:
                cnt['favor' if (a if ua else b)['sentido'] == FAVOR else 'contra'] += 1
            else:
                cnt['none'] += 1
        md.append(f'| {m} | {len([k for k in by if not k.endswith("i")])} | {cnt["both"]} | {cnt["favor"]} | '
                  f'{cnt["contra"]} | {cnt["none"]} |')
    md += ['', '## S2 <-> S4', '', '| Par | Metodo | Sentido | Rota | Comprimento (m) | Custo | Contramao (m) | '
           'q maximo | Inclinacao maxima (graus) |', '|---|---|---|---|---|---|---|---|---|']
    for r in [r for r in out if r['pair_set'] == 'stations']:
        md.append(f'| {r["pair"]} | {r["method"]} | {r["sentido"]} | {r["rota"]} | {r["len_m"]:.2f} | {r["dcost"]:.2f} | '
                  f'{r["contra_m"]:.2f} | {r["q_max"]:.3f} | {r["slope_max_deg"]:.1f} |')
    md.append('')
    with open(os.path.join(OUT, 'e7_resumo.md'), 'w') as f:
        f.write('\n'.join(md))
    print('\n'.join(md))


if __name__ == '__main__':
    main()
