#!/usr/bin/env python3
"""I10.6: limiar da contramao no corredor C, L < D / (lambda kappa), com kappa = 1.

Metodo completo nos 100 pares do corredor C (E7 ampliado), armazem, lambda = 2 (E7), 4 e 8
(E7_lambda, campos do E4). Para cada par contra a seta (+x; o corredor C e mao unica -x):
- L = deslocamento ao longo do corredor = gx - sx (m);
- decisao observada: "desvio" se o plano suavizado sai do corredor C (x 3-11, y 6,5-7,9),
  senao "contramao";
- D = comprimento extra do melhor desvio = comprimento do plano de desvio - L. Se a decisao
  foi desvio, o plano de desvio e o escolhido. Se foi contramao, o par e rodado de novo, so
  para medir D, com o mesmo campo e um costmap em que uma parede de celulas letais (254) de
  uma celula de largura fecha o corredor C (y 6,3-8,1) na coluna do meio entre inicio e
  objetivo; essas execucoes ficam em experiments/results/E7_lambda/medida_D/ e nao entram em
  nenhum metrics.csv. D usa o comprimento suavizado (e, no CSV, tambem o bruto);
- decisao prevista: contramao se L < D / lambda, desvio caso contrario.

Grava experiments/results/E7_lambda/limiar_contramao.csv e docs/evidencias/I10.6/limiar.md.
Rodar com o workspace carregado (usa a smac2d_offline instalada).
"""
import csv
import math
import os
import shutil
import subprocess
import sys

import numpy as np
import yaml

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
from e6_e7_i104 import C_RECT, inside, rows  # noqa: E402
from plot_plans_i63 import REPO, load_run  # noqa: E402

RES = os.path.join(REPO, 'experiments', 'results')
OUT_D = os.path.join(RES, 'E7_lambda', 'medida_D')
DOC = os.path.join(REPO, 'docs', 'evidencias', 'I10.6')
PAIRS = os.path.join(REPO, 'experiments', 'pairs', 'corridor_c_50_ida_volta.csv')
COSTMAP = os.path.join(REPO, 'experiments', 'data', 'costmap_global_planning.yaml')
PARAMS = 'directional_cost_bringup/config/nav2_params_burger_planning.yaml'
LAMS = {2: ('E7', 'warehouse', 'directional_cost_bringup/config/field_warehouse.yaml'),
        4: ('E7_lambda', 'warehouse_lam4', 'experiments/results/E4/fields/field_warehouse_lam4.yaml'),
        8: ('E7_lambda', 'warehouse_lam8', 'experiments/results/E4/fields/field_warehouse_lam8.yaml')}
WALL_Y = (6.3, 8.1)


def smac_exe():
    exe = shutil.which('smac2d_offline')
    if exe:
        return exe
    prefix = subprocess.run(['ros2', 'pkg', 'prefix', 'directional_cost_experiments'], stdout=subprocess.PIPE,
                            text=True, check=True).stdout.strip()
    return os.path.join(prefix, 'lib', 'directional_cost_experiments', 'smac2d_offline')


def blocked_run(exe, cm_meta, grid, lam, field, p):
    """Roda o par com o corredor C fechado na coluna do meio; devolve (len_raw, len_smoothed, ok, coluna)."""
    res, (ox, oy) = cm_meta['resolution'], cm_meta['origin'][:2]
    sx, sy, gx, gy = (float(p[k]) for k in ('sx', 'sy', 'gx', 'gy'))
    col = math.floor((0.5 * (sx + gx) - ox) / res)
    if col in (math.floor((sx - ox) / res), math.floor((gx - ox) / res)):
        return None
    j0, j1 = math.floor((WALL_Y[0] - oy) / res), math.floor((WALL_Y[1] - oy) / res)
    g = grid.copy()
    g[j0:j1 + 1, col] = 254
    d = os.path.join(OUT_D, f'lam{lam}', p['name'])
    os.makedirs(d, exist_ok=True)
    g.tofile(os.path.join(d, 'costmap_bloqueado.bin'))
    meta = dict(cm_meta, data_file='costmap_bloqueado.bin',
                description=f'costmap global congelado com o corredor C fechado na coluna i = {col} '
                            f'(x = {ox + (col + 0.5) * res:.3f} m, y {WALL_Y[0]}-{WALL_Y[1]}), so para medir D (I10.6)')
    meta.pop('counts', None)
    with open(os.path.join(d, 'costmap_bloqueado.yaml'), 'w') as f:
        f.write('# GERADO por experiments/scripts/e7_limiar_i106.py: so para medir D, nao e resultado\n')
        yaml.safe_dump(meta, f, sort_keys=False)
    with open(os.path.join(d, 'par.csv'), 'w') as f:
        f.write('name,sx,sy,gx,gy\n' + ','.join(p[k] for k in ('name', 'sx', 'sy', 'gx', 'gy')) + '\n')
    cmd = [exe, '--costmap', os.path.relpath(os.path.join(d, 'costmap_bloqueado.yaml'), REPO), '--params', PARAMS,
           '--planner-id', 'GridBased', '--pairs', os.path.relpath(os.path.join(d, 'par.csv'), REPO),
           '--out', os.path.relpath(os.path.join(d, 'run'), REPO), '--directional-field', field]
    r = subprocess.run(cmd, cwd=REPO, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if r.returncode != 0:
        raise RuntimeError(f'smac2d_offline falhou: {" ".join(cmd)}\n{r.stdout}')
    s = rows(os.path.join(d, 'run', 'summary.csv'))[0]
    _, _, sm = load_run(os.path.join(d, 'run'), res, ox, oy)
    leaves = any(not inside(C_RECT, x, y) for x, y in sm.get(p['name'], []))
    return dict(ok=s['ok'] == '1', len_raw=float(s['length_raw_m']), len_sm=float(s['length_smoothed_m']),
                approach=s['goal_cost'] == 'nan', leaves=leaves, col=col)


def main():
    os.makedirs(DOC, exist_ok=True)
    exe = smac_exe()
    cm_meta = yaml.safe_load(open(COSTMAP))
    grid = np.fromfile(os.path.join(os.path.dirname(COSTMAP), cm_meta['data_file']),
                       dtype=np.uint8).reshape(cm_meta['size_y'], cm_meta['size_x'])
    res, (ox, oy) = cm_meta['resolution'], cm_meta['origin'][:2]
    pairs = [p for p in rows(PAIRS) if float(p['gx']) > float(p['sx'])]
    out = []
    for lam, (exp, fname, field) in LAMS.items():
        met = {r['pair']: r for r in rows(os.path.join(RES, exp, 'metrics.csv'))
               if r['field'] == fname and r['pair_set'] == 'corridor_c_100' and r['method'] == 'completo'}
        run = os.path.join(RES, exp, 'runs', 'corridor_c_100', fname, 'completo')
        summ, _, sm = load_run(run, res, ox, oy)
        for p in pairs:
            n = p['name']
            L = float(p['gx']) - float(p['sx'])
            r = met[n]
            obs = 'desvio' if any(not inside(C_RECT, x, y) for x, y in sm[n]) else 'contramao'
            row = dict(lam=lam, pair=n, L_m=L, observada=obs, contra_m=float(r['contra_smoothed_m']),
                       len_smoothed_m=float(r['len_smoothed_m']), dcost=float(r['dcost_smoothed']),
                       aproximacao=int(summ[n]['goal_cost'] == 'nan'))
            if obs == 'desvio':
                D, Draw, src, note = float(r['len_smoothed_m']) - L, float(r['len_raw_m']) - L, 'plano escolhido', ''
            else:
                b = blocked_run(exe, cm_meta, grid, lam, field, p)
                if b is None or not b['ok'] or not b['leaves']:
                    D = Draw = math.nan
                    src = 'sem medida'
                    note = ('parede cairia na celula do inicio ou do objetivo' if b is None else
                            'plano bloqueado falhou' if not b['ok'] else 'plano bloqueado nao saiu do C')
                else:
                    D, Draw, src = b['len_sm'] - L, b['len_raw'] - L, f'corredor fechado (i = {b["col"]})'
                    note = 'aproximacao no plano bloqueado' if b['approach'] else ''
            pred = '' if math.isnan(D) else ('contramao' if L < D / lam else 'desvio')
            row.update(D_m=D, D_raw_m=Draw, D_fonte=src, limiar_m=D / lam if not math.isnan(D) else math.nan,
                       prevista=pred, acerto='' if not pred else int(pred == obs), obs=note)
            out.append(row)
            print(lam, n, f'L {L:.2f}', obs, f'D {D:.2f}', pred, note)
    with open(os.path.join(RES, 'E7_lambda', 'limiar_contramao.csv'), 'w') as f:
        f.write('# GERADO por experiments/scripts/e7_limiar_i106.py: pares contra a seta (+x) do corredor C, metodo '
                'completo; L = gx - sx (m); D = comprimento do desvio - L (suavizado; D_raw com o bruto); limiar = D / '
                'lambda; prevista = contramao se L < limiar (kappa = 1); aproximacao = plano parou pela regra de '
                'aproximacao do Smac (P26)\n')
        w = csv.DictWriter(f, fieldnames=list(out[0]), lineterminator='\n')
        w.writeheader()
        for r in out:
            w.writerow({k: (repr(v) if isinstance(v, float) else v) for k, v in r.items()})

    md = ['# Limiar da contramao no corredor C (I10.6)', '',
          'Gerado por `experiments/scripts/e7_limiar_i106.py`. Metodo completo, armazem, 50 pares contra a seta',
          '(+x) do corredor C (E7 ampliado). L = deslocamento ao longo do corredor (gx - sx). D = comprimento do',
          'plano de desvio (suavizado) - L: o plano escolhido, se desviou; se foi pela contramao, o mesmo par com',
          'o corredor C fechado por uma parede letal na coluna do meio (so para medir D). Previsao: contramao se',
          'L < D / lambda (kappa = 1).', '',
          '| lambda | Pares | Contramao (obs.) | Desvio (obs.) | Acertos | Erros | Sem medida de D | '
          'Menor L com desvio (m) | Maior L com contramao (m) | D medio (m) | Limiar previsto D medio / lambda (m) |',
          '|---|---|---|---|---|---|---|---|---|---|---|']
    for lam in LAMS:
        g = [r for r in out if r['lam'] == lam]
        dv = [r['L_m'] for r in g if r['observada'] == 'desvio']
        ct = [r['L_m'] for r in g if r['observada'] == 'contramao']
        Ds = [r['D_m'] for r in g if not math.isnan(r['D_m'])]
        md.append(f'| {lam} | {len(g)} | {len(ct)} | {len(dv)} | {sum(r["acerto"] == 1 for r in g)} | '
                  f'{sum(r["acerto"] == 0 for r in g)} | {sum(r["prevista"] == "" for r in g)} | '
                  f'{min(dv):.2f} | {max(ct):.2f} | {np.mean(Ds):.2f} | {np.mean(Ds) / lam:.2f} |'
                  if dv else
                  f'| {lam} | {len(g)} | {len(ct)} | 0 | {sum(r["acerto"] == 1 for r in g)} | '
                  f'{sum(r["acerto"] == 0 for r in g)} | {sum(r["prevista"] == "" for r in g)} | - | {max(ct):.2f} | '
                  f'{np.mean(Ds):.2f} | {np.mean(Ds) / lam:.2f} |')
    md += ['', '## Erros de previsao', '',
           '| lambda | Par | L (m) | D (m) | D / lambda (m) | Observada | Prevista | Fonte de D | Contramao (m) | '
           'Comprimento do plano (m) | Obs. |', '|---|---|---|---|---|---|---|---|---|---|---|']
    for r in [r for r in out if r['acerto'] == 0]:
        md.append(f'| {r["lam"]} | {r["pair"]} | {r["L_m"]:.2f} | {r["D_m"]:.2f} | {r["limiar_m"]:.2f} | {r["observada"]} | '
                  f'{r["prevista"]} | {r["D_fonte"]} | {r["contra_m"]:.2f} | {r["len_smoothed_m"]:.2f} | '
                  f'{"aproximacao (P26)" if r["aproximacao"] else ""} {r["obs"]} |')
    nm = [r for r in out if r['prevista'] == '']
    if nm:
        md += ['', '## Sem medida de D', '', '| lambda | Par | L (m) | Observada | Motivo |', '|---|---|---|---|---|']
        md += [f'| {r["lam"]} | {r["pair"]} | {r["L_m"]:.2f} | {r["observada"]} | {r["obs"]} |' for r in nm]
    ap = [r for r in out if r['aproximacao']]
    if ap:
        md += ['', f'Planos contra a seta que pararam pela regra de aproximacao (P26): '
               + ', '.join(f'{r["pair"]} (lambda {r["lam"]})' for r in ap) + '.']
    md.append('')
    with open(os.path.join(DOC, 'limiar.md'), 'w') as f:
        f.write('\n'.join(md))
    print('\n'.join(md))


if __name__ == '__main__':
    main()
