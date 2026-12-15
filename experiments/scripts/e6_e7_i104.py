#!/usr/bin/env python3
"""E6 e E7 (I10.4), a partir de experiments/results/E6 (metodo completo, lambda = 2).

Rampas (warehouse_spec.yaml): ramp_east (x 12,35-13,55, y 2,4-5,6, 6 graus nas duas pontas,
guarda-corpos laterais; passagens de 1,3 m dos dois lados) e bump_C (lombada no corredor C,
x 6,0-9,2, y 6,5-7,9: 10 graus a oeste, 5 a leste, guarda-corpos nas paredes do corredor).
Cada trecho do plano conta pela celula de destino (como o custo); "passa" e "usa" usam o
plano suavizado (o plano final) e, no CSV, tambem o bruto.

E6, por campo (padrao e "so energia": delta_max = rho_f = rho_l = 0) e conjunto de pares:
- passa pela rampa leste: algum trecho com destino na faixa leste x 11,0-15,0, y 2,4-5,6
  (a rampa e as duas passagens laterais); passa pela lombada: destino no retangulo da lombada;
- usa: algum trecho com destino numa celula da rampa (dentro do retangulo dela) com
  inclinacao > 0;
- comprimento sobre inclinacao (trechos com destino em celula com |grad h| > 0 da rampa),
  inclinacao maxima percorrida (graus), custo direcional do plano (metrics.csv);
- ida e volta (pares com inverso em que algum dos dois passa pela rampa): os dois usam,
  nenhum usa ou so um; quando os dois usam: Hausdorff entre as partes dos caminhos brutos
  sobre a rampa e o custo dessas partes na ida e na volta (a Secao 4.5 preve o mesmo
  trajeto com custos diferentes numa rampa de inclinacao constante).

E7, armazem padrao: os pares S2 <-> S4 e os aleatorios com inicio e objetivo no corredor C
(x 3-11, y 6,5-7,9): sentido (+x, contra a seta; -x, a favor), se a lombada fica entre o
inicio e o objetivo, rota (pela lombada, ou desvio: sai do corredor C), comprimento, custo,
contramao e q maximo ao longo do caminho (q da celula de destino, c0 = 1, a validacao do
gerador). Figuras S4 -> S2 e S2 -> S4.

Grava experiments/results/E6/e6_rampas.csv, e7_corredor_c.csv e docs/evidencias/I10.4/.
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
from directional_cost_core.directional_field import edge_cost, free_mask_from_map, load_field, read_pgm  # noqa: E402,E501
from directional_cost_core.directional_field import validate_field  # noqa: E402
from directional_cost_experiments import metrics as M  # noqa: E402

E6 = os.path.join(REPO, 'experiments', 'results', 'E6')
OUT = os.path.join(REPO, 'docs', 'evidencias', 'I10.4')
SETS = (('stations', 'experiments/pairs/stations.csv'), ('random_400', 'experiments/pairs/random_200_ida_volta.csv'))
CFG = yaml.safe_load(open(os.path.join(REPO, 'experiments', 'config', 'E6.yaml')))
FIELDS = list(CFG['fields'])
C_RECT = ((3.0, 11.0), (6.5, 7.9))


def rows(path):
    with open(path) as f:
        return list(csv.DictReader(line for line in f if not line.startswith('#')))


def ramps():
    spec = yaml.safe_load(open(os.path.join(BRINGUP, 'config', 'warehouse_spec.yaml')))
    out = {}
    for r in spec['ramps']:
        a, c = r['along'], r['across']
        rect = (tuple(a), tuple(c)) if r['axis'] == 'x' else (tuple(c), tuple(a))
        out[r['name']] = rect
    zone = {'ramp_east': ((11.0, 15.0), out['ramp_east'][1]), 'bump_C': out['bump_C']}
    return out, zone


def inside(rect, x, y):
    (x0, x1), (y0, y1) = rect
    return x0 <= x <= x1 and y0 <= y <= y1


def cell(fld, x, y):
    g = fld.grid
    i, j = math.floor((x - g.origin_x) / g.resolution), math.floor((y - g.origin_y) / g.resolution)
    return (i, j) if 0 <= i < g.width and 0 <= j < g.height else None


def ramp_measure(fld, cm, pts, foot, zone):
    """passa, usa, comprimento sobre inclinacao, inclinacao maxima (graus), pontos da parte
    sobre a rampa e o custo dessa parte."""
    o = dict(passes=False, uses=False, slope_len=0.0, slope_max=0.0, part=[], part_cost=0.0)
    for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
        L = math.hypot(bx - ax, by - ay)
        if L <= 0.0:
            continue
        if inside(zone, bx, by):
            o['passes'] = True
        if not inside(foot, bx, by):
            continue
        ij = cell(fld, bx, by)
        t = float(np.hypot(*fld.grad_h[ij[1], ij[0]])) if ij else 0.0
        if t > 0.0:
            o['uses'] = True
            o['slope_len'] += L
            o['slope_max'] = max(o['slope_max'], math.degrees(math.atan(t)))
            if not o['part'] or o['part'][-1] != (ax, ay):
                o['part'].append((ax, ay))
            o['part'].append((bx, by))
            o['part_cost'] += edge_cost(fld, M.base_cost_c0(cm, fld.w, bx, by), ax, ay, bx, by)
    return o


def e6(cm, foot, zone):
    met = {(r['field'], r['pair_set'], r['pair']): r for r in rows(os.path.join(E6, 'metrics.csv'))}
    data, csv_rows = {}, []
    for fname in FIELDS:
        fld = load_field(os.path.join(REPO, CFG['fields'][fname]))
        for s, pf in SETS:
            pairs = rows(os.path.join(REPO, pf))
            _, raw, sm = load_run(os.path.join(E6, 'runs', s, fname, 'completo'), cm.resolution, cm.origin_x,
                                  cm.origin_y)
            for p in pairs:
                n = p['name']
                for rname in ('ramp_east', 'bump_C'):
                    o = {k: ramp_measure(fld, cm, pts, foot[rname], zone[rname])
                         for k, pts in (('raw', raw[n]), ('smoothed', sm[n]))}
                    data[(fname, s, n, rname)] = o
                    r = met[(fname, s, n)]
                    csv_rows.append(dict(field=fname, pair_set=s, pair=n, ramp=rname,
                                         **{f'{k}_{kind}': (repr(v) if isinstance(v, float) else int(v))
                                            for kind in ('raw', 'smoothed')
                                            for k, v in o[kind].items() if k in ('passes', 'uses', 'slope_len',
                                                                                  'slope_max', 'part_cost')},
                                         dcost_raw=r['dcost_raw'], dcost_smoothed=r['dcost_smoothed'],
                                         len_smoothed_m=r['len_smoothed_m'], reverse_pair=r['reverse_pair'],
                                         hausdorff_smoothed_m=r['hausdorff_smoothed_m']))
    with open(os.path.join(E6, 'e6_rampas.csv'), 'w') as f:
        f.write('# GERADO por experiments/scripts/e6_e7_i104.py: planos do completo do E6 na rampa leste e na '
                'lombada; passes/uses (0/1), slope_len (m), slope_max (graus), part_cost = custo dos trechos sobre a '
                'rampa; raw = caminho bruto, smoothed = plano suavizado; dcost e hausdorff do metrics.csv\n')
        w = csv.DictWriter(f, fieldnames=list(csv_rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(csv_rows)

    md = ['# E6: rampa, so energia x energia + risco (I10.4)', '',
          'Gerado por `experiments/scripts/e6_e7_i104.py` a partir de `experiments/results/E6` (completo, lambda = 2).',
          '"so energia": delta_max = rho_f = rho_l = 0 (eps = 4). Plano suavizado. Passa: algum trecho com destino na',
          'faixa da rampa leste (x 11-15, y 2,4-5,6: rampa e passagens laterais) ou no retangulo da lombada; usa: algum',
          'trecho com destino numa celula inclinada da rampa. Inclinacao maxima: maior atan|grad h| percorrido, graus',
          '(maximo | mediana entre os planos que usam). Custo: soma do custo direcional dos planos que passam.', '']
    md += ['## Campos', '', '| Campo | q maximo | C_min | onde (q maximo / C_min) |', '|---|---|---|---|']
    for fname in FIELDS:
        v = yaml.safe_load(open(os.path.join(REPO, CFG['fields'][fname])))['validation']
        cxy = v.get('C_min_xy')
        md.append(f'| {fname} | {v["q_max"]:.4f} | {v["C_min"]:.4f} | ({v["q_max_xy"][0]:.3f}, {v["q_max_xy"][1]:.3f}) / '
                  + (f'({cxy[0]:.3f}, {cxy[1]:.3f}) |' if cxy else '- |'))
    md += ['', '## Planos que passam pela rampa leste ou pela lombada', '',
           '| Campo | Pares | Rampa | Passam | Usam | Comprimento sobre inclinacao (m) | Inclinacao maxima (graus) | '
           'Custo dos que passam |', '|---|---|---|---|---|---|---|---|']
    for s, _ in SETS:
        for rname in ('ramp_east', 'bump_C'):
            for fname in FIELDS:
                sel = [(k, o) for k, o in data.items() if k[0] == fname and k[1] == s and k[3] == rname
                       and o['smoothed']['passes']]
                use = [o['smoothed'] for _, o in sel if o['smoothed']['uses']]
                cost = sum(float(met[(fname, s, k[2])]['dcost_smoothed']) for k, _ in sel)
                sm = [o['slope_max'] for o in use]
                md.append(f'| {fname} | {s} | {rname} | {len(sel)} | {len(use)} | {sum(o["slope_len"] for o in use):.2f} | '
                          + (f'{max(sm):.2f} \\| {np.median(sm):.2f}' if sm else '-') + f' | {cost:.2f} |')
    md += ['', '## Ida e volta na rampa', '',
           'Pares com inverso em que a ida ou a volta passa pela rampa (cada par nao ordenado uma vez). Quando os',
           'dois usam a rampa: Hausdorff entre as partes dos caminhos BRUTOS sobre a rampa (0 = mesmas celulas) e',
           'custo dessas partes (soma de edge_cost) na ida e na volta. Hausdorff do plano inteiro (suavizado) do',
           'metrics.csv: mediana.', '',
           '| Campo | Pares | Rampa | Pares (ida ou volta passa) | Os dois usam | Nenhum usa | So um usa | '
           'Mesmas celulas na rampa (dos que usam) | Hausdorff na rampa, mediana / max (m) | '
           '\\|custo ida - custo volta\\| na rampa, mediana / max | Hausdorff do plano, mediana (m) |',
           '|---|---|---|---|---|---|---|---|---|---|---|']
    for s, _ in SETS:
        for rname in ('ramp_east', 'bump_C'):
            for fname in FIELDS:
                seen, both, none, one, same, hd, dc, hall = set(), 0, 0, 0, 0, [], [], []
                for (f, ss, n, rn), o in data.items():
                    if f != fname or ss != s or rn != rname:
                        continue
                    rv = met[(f, s, n)]['reverse_pair']
                    if not rv or (rv, n) in seen:
                        continue
                    seen.add((n, rv))
                    b = data[(f, s, rv, rn)]
                    if not (o['smoothed']['passes'] or b['smoothed']['passes']):
                        continue
                    hall.append(float(met[(f, s, n)]['hausdorff_smoothed_m']))
                    u1, u2 = o['smoothed']['uses'], b['smoothed']['uses']
                    if u1 and u2:
                        both += 1
                        if o['raw']['part'] and b['raw']['part']:
                            h = M.hausdorff(o['raw']['part'], b['raw']['part'])
                            hd.append(h)
                            same += h < 1e-9
                            dc.append(abs(o['raw']['part_cost'] - b['raw']['part_cost']))
                    elif u1 or u2:
                        one += 1
                    else:
                        none += 1
                n_pairs = both + none + one
                ramp_cells = (f'{np.median(hd):.2f} / {max(hd):.2f} | {np.median(dc):.3f} / {max(dc):.3f}'
                              if hd else '- | -')
                h_all = f'{np.median(hall):.2f}' if hall else '-'
                md.append(f'| {fname} | {s} | {rname} | {n_pairs} | {both} | {none} | {one} | {same} de {len(hd)} | '
                          f'{ramp_cells} | {h_all} |')
    # padrao x so energia: caminhos, custo fora das rampas, nos e planos por aproximacao (P26)
    md += ['', '## Padrao x so energia', '',
           'Caminhos brutos diferentes entre as variantes; entre os planos que nao usam celula inclinada em nenhuma',
           'das duas, quantos tem o mesmo custo (1e-9 relativo; fora das rampas os dois campos sao iguais); nos',
           'expandidos (mediana); planos que pararam perto do objetivo pela regra de aproximacao (P26).', '',
           '| Campo | Pares | Caminhos diferentes | Sem rampa nas duas: mesmo custo | Nos padrao | Nos so energia | '
           'Aprox. padrao / so energia |', '|---|---|---|---|---|---|---|']
    for base in [f for f in FIELDS if not f.endswith('_so_energia')]:
        alt = base + '_so_energia'
        if alt not in FIELDS:
            continue
        for s, _ in SETS:
            pa, pb = (paths_by_pair(os.path.join(E6, 'runs', s, f, 'completo')) for f in (base, alt))
            names = list(pa)
            diff = sum(pa[n] != pb[n] for n in names)
            off = [n for n in names if not any(data[(f, s, n, rn)]['raw']['uses'] for f in (base, alt)
                                               for rn in ('ramp_east', 'bump_C'))]
            same = sum(abs(float(met[(alt, s, n)]['dcost_raw']) - float(met[(base, s, n)]['dcost_raw']))
                       <= 1e-9 * float(met[(base, s, n)]['dcost_raw']) for n in off)
            nodes = [np.median([float(met[(f, s, n)]['expanded']) for n in names]) for f in (base, alt)]
            appr = [sum(r['goal_cost'] == 'nan' for r in rows(os.path.join(E6, 'runs', s, f, 'completo', 'summary.csv')))
                    for f in (base, alt)]
            md.append(f'| {base} | {s} | {diff} de {len(names)} | {same} de {len(off)} | {nodes[0]:.0f} | {nodes[1]:.0f} | '
                      f'{appr[0]} / {appr[1]} |')
    md.append('')
    return md


def paths_by_pair(d):
    out = {}
    for line in open(os.path.join(d, 'paths.csv')):
        if not line.startswith('#') and not line.startswith('pair,'):
            out.setdefault(line.split(',', 1)[0], []).append(line)
    return out


def e7(cm):
    fname = 'warehouse'
    fld = load_field(os.path.join(REPO, CFG['fields'][fname]))
    free = free_mask_from_map(os.path.join(BRINGUP, 'maps', 'warehouse.yaml'))
    _, q, _ = validate_field(fld, free, c0=1.0)
    foot, _ = ramps()
    met = {(r['pair_set'], r['pair']): r for r in rows(os.path.join(E6, 'metrics.csv')) if r['field'] == fname}
    sel = []
    for s, pf in SETS:
        for p in rows(os.path.join(REPO, pf)):
            sx, sy, gx, gy = (float(p[k]) for k in ('sx', 'sy', 'gx', 'gy'))
            if (s == 'stations' and p['name'] in ('S2S4', 'S4S2')) or (
                    s == 'random_400' and inside(C_RECT, sx, sy) and inside(C_RECT, gx, gy)):
                sel.append((s, p['name'], sx, gx))
    runs = {s: load_run(os.path.join(E6, 'runs', s, fname, 'completo'), cm.resolution, cm.origin_x, cm.origin_y)
            for s, _ in SETS}
    (bx0, bx1), _ = foot['bump_C']
    out = []
    for s, n, sx, gx in sel:
        _, raw, sm = runs[s]
        r = met[(s, n)]
        pts = sm[n]
        o = ramp_measure(fld, cm, pts, foot['bump_C'], foot['bump_C'])
        leaves = any(not inside(C_RECT, x, y) for x, y in pts)
        between = min(sx, gx) < bx0 and max(sx, gx) > bx1
        route = 'lombada' if o['uses'] else ('desvio (sai do C)' if leaves else 'no C, sem a lombada')
        qs = [float(q[c[1], c[0]]) for c in (cell(fld, x, y) for x, y in pts[1:]) if c is not None]
        out.append(dict(pair_set=s, pair=n, sentido='+x (contra)' if gx > sx else '-x (a favor)',
                        lombada_no_meio=between, rota=route, len_m=float(r['len_smoothed_m']),
                        dcost=float(r['dcost_smoothed']), contra_m=float(r['contra_smoothed_m']),
                        q_max=max(qs), slope_max=o['slope_max']))
    with open(os.path.join(E6, 'e7_corredor_c.csv'), 'w') as f:
        f.write('# GERADO por experiments/scripts/e6_e7_i104.py: E7, armazem padrao, completo do E6, plano suavizado; '
                'pares S2<->S4 e aleatorios com inicio e objetivo no corredor C\n')
        w = csv.DictWriter(f, fieldnames=list(out[0]), lineterminator='\n')
        w.writeheader()
        for r in out:
            w.writerow({k: (repr(v) if isinstance(v, float) else v) for k, v in r.items()})
    md = ['# E7: corredor C com a lombada (I10.4)', '',
          'Gerado por `experiments/scripts/e6_e7_i104.py`. Armazem padrao, completo (lambda = 2) do E6, plano',
          'suavizado. Corredor C: x 3-11, y 6,5-7,9, mao unica -x; lombada em x 6,0-9,2 (10 graus a oeste, 5 a',
          'leste). Rota: "lombada" = passa por celulas inclinadas da lombada; "desvio" = sai do corredor C. q maximo:',
          'maior q (c0 = 1) das celulas de destino do caminho. "Lombada no meio": inicio e objetivo em lados',
          'opostos da lombada.', '']
    for title, cond in (('Pares S2 <-> S4', lambda r: r['pair_set'] == 'stations'),
                        ('Aleatorios com inicio e objetivo no corredor C, lombada no meio',
                         lambda r: r['pair_set'] == 'random_400' and r['lombada_no_meio'])):
        md += [f'## {title}', '', '| Par | Sentido | Rota | Comprimento (m) | Custo | Contramao (m) | q maximo | '
               'Inclinacao maxima (graus) |', '|---|---|---|---|---|---|---|---|']
        for r in [r for r in out if cond(r)]:
            md.append(f'| {r["pair"]} | {r["sentido"]} | {r["rota"]} | {r["len_m"]:.2f} | {r["dcost"]:.2f} | '
                      f'{r["contra_m"]:.2f} | {r["q_max"]:.3f} | {r["slope_max"]:.1f} |')
        md.append('')
    rr = [r for r in out if r['pair_set'] == 'random_400']
    md += ['## Resumo dos aleatorios no corredor C', '', '| Lombada no meio | Sentido | Planos | Pela lombada | Desvio | '
           'No C sem a lombada | Contramao (soma, m) | q maximo (mediana) |', '|---|---|---|---|---|---|---|---|']
    for between in (True, False):
        for sense in ('-x (a favor)', '+x (contra)'):
            g = [r for r in rr if r['lombada_no_meio'] == between and r['sentido'] == sense]
            if not g:
                continue
            md.append(f'| {"sim" if between else "nao"} | {sense} | {len(g)} | {sum(r["rota"] == "lombada" for r in g)} | '
                      f'{sum(r["rota"].startswith("desvio") for r in g)} | {sum(r["rota"].startswith("no C") for r in g)} | '
                      f'{sum(r["contra_m"] for r in g):.2f} | {np.median([r["q_max"] for r in g]):.3f} |')
    md.append('')
    figures(fld, q, runs['stations'], foot)
    return md


def figures(fld, q, run, foot):
    g = fld.grid
    res, ox, oy = g.resolution, g.origin_x, g.origin_y
    extent = (ox, ox + g.width * res, oy, oy + g.height * res)
    map_yaml = os.path.join(BRINGUP, 'maps', 'warehouse.yaml')
    image = yaml.safe_load(open(map_yaml))['image']
    img = read_pgm(image if os.path.isabs(image) else os.path.join(os.path.dirname(map_yaml), image))
    orig = load_run(os.path.join(REPO, 'experiments', 'results', 'E2', 'runs', 'stations', 'original'), res, ox, oy)
    _, raw, sm = run
    for p in ('S4S2', 'S2S4'):
        fig, axes = plt.subplots(2, 1, figsize=(15, 13), gridspec_kw={'height_ratios': [1.0, 0.55]})
        for k, ax in enumerate(axes):
            draw_field(ax, fld, img, extent, step=6 if k == 0 else 3)
            qm = np.ma.masked_where(q <= 0.05, q)
            ax.imshow(qm, cmap='magma_r', vmin=0, vmax=1, alpha=0.35, extent=extent, origin='lower',
                      interpolation='nearest', zorder=1)
            ax.plot(*zip(*orig[1][p]), ls='--', lw=1.0, color='tab:blue', alpha=0.8, zorder=3)
            ax.plot(*zip(*orig[2][p]), lw=1.8, color='tab:blue', zorder=4, label='original (E2)')
            ax.plot(*zip(*raw[p]), ls='--', lw=1.0, color='tab:green', alpha=0.85, zorder=3)
            ax.plot(*zip(*sm[p]), lw=2.4, color='tab:green', zorder=4, label='completo (lambda = 2)')
            (x0, x1), (y0, y1) = foot['bump_C']
            ax.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec='tab:purple', lw=1.2, ls='--', zorder=5))
            (sx, sy), (gx, gy) = sm[p][0], sm[p][-1]
            ax.plot(sx, sy, 'o', ms=10, mfc='white', mec='black', zorder=7)
            ax.plot(gx, gy, '*', ms=16, mfc='gold', mec='black', zorder=7)
            ax.set_aspect('equal')
            ax.set_xlabel('x [m]')
            ax.set_ylabel('y [m]')
            if k == 0:
                ax.set_xlim(extent[0], extent[1])
                ax.set_ylim(extent[2], extent[3])
                ax.set_title(f'{p[:2]} -> {p[2:]} no armazem. Setas cinza: kappa*e; roxas: grad h; tons: q (c0 = 1); '
                             'retangulo roxo: lombada\ntracejado = caminho bruto; cheio = suavizado', fontsize=11)
                ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.06), ncol=2, fontsize=10, frameon=False)
            else:
                ax.set_xlim(2.5, 11.5)
                ax.set_ylim(6.3, 8.0)
                ax.set_title('corredor C ampliado (mao unica -x; lombada em x 6,0-9,2)', fontsize=11)
        fig.tight_layout()
        path = os.path.join(OUT, f'e7_{p}.png')
        fig.savefig(path, dpi=110, bbox_inches='tight')
        plt.close(fig)
        print(path)


def main():
    os.makedirs(OUT, exist_ok=True)
    cm = M.load_costmap(os.path.join(REPO, 'experiments', 'data', 'costmap_global_planning.yaml'))
    foot, zone = ramps()
    for name, md in (('e6_rampas.md', e6(cm, foot, zone)), ('e7_corredor_c.md', e7(cm))):
        with open(os.path.join(OUT, name), 'w') as f:
            f.write('\n'.join(md))
        print('\n'.join(md))


if __name__ == '__main__':
    main()
