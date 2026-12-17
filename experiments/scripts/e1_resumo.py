#!/usr/bin/env python3
"""E1 (verificacao da Secao 4.3 no Smac): compara o Smac com cada campo de teste ao original.

Le experiments/results/E1/ (run_experiment com experiments/config/E1.yaml) e grava
experiments/results/E1/comparacao.csv (um par por linha), e1_energia.csv (campo (a), par a
par) e docs/evidencias/E1/resumo.md.

- Referencia: Smac original. Primeiro confere que o original desta rodada (E1) e igual,
  celula a celula, a referencia do I6.1 (experiments/reference/smac2d_original: 12 pares
  e os 200 aleatorios de random_200) e ao original do E2 (os 400 pares de ida e volta);
  os 400 so existem a partir do E2.
- Por campo e conjunto: pares com caminho bruto identico (mesma sequencia de celulas) e
  Hausdorff (metrics.hausdorff) entre o caminho bruto com campo e o original: medio e
  maximo sobre os pares com plano nos dois.
- Campo (a), rampa so energia (M = c0^2 I, omega = eps grad h): para cada par,
  dC = C_a(P_a) - C_0(P_0), onde C_a e a soma de edge_cost no campo (a) (o custo que o Smac
  minimiza, metrics.directional_cost com c0 do costmap) e C_0 = soma de comprimento * c0
  (o custo do Smac original), comparado com eps [h(B) - h(A)], h no centro da primeira e da
  ultima celula do caminho, pelo perfil das rampas (ramp_profile.height). Tambem: o mesmo
  no caminho original, C_a(P_0) - C_0(P_0) - eps [h(B) - h(A)] (erro da soma discreta de
  eps grad h . passo, celula de destino), para separar discretizacao de mudanca de caminho.

Uso (da raiz do repositorio, workspace carregado):
    python3 experiments/scripts/e1_resumo.py
"""
import csv
import math
import os
import sys

import numpy as np
import yaml

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, 'directional_cost_core'))
sys.path.insert(0, os.path.join(REPO, 'directional_cost_experiments'))
from directional_cost_core.directional_field import load_field  # noqa: E402
from directional_cost_core.ramp_profile import load_ramp_profiles  # noqa: E402
from directional_cost_experiments import metrics as M  # noqa: E402

E1 = os.path.join(REPO, 'experiments', 'results', 'E1')
OUT_MD = os.path.join(REPO, 'docs', 'evidencias', 'E1')
SETS = ('stations', 'random_400')
TOL_IGUAL = 1e-6      # |dC - eps dh| abaixo disto conta como igual (custos em metros-equivalentes)


def rows(path):
    with open(path) as f:
        return list(csv.DictReader(line for line in f if not line.startswith('#')))


def cells(d):
    out = {}
    for r in rows(os.path.join(d, 'paths.csv')):
        out.setdefault(r['pair'], []).append((int(r['i']), int(r['j'])))
    return out


def ok(d):
    return {r['pair']: r['ok'] == '1' for r in rows(os.path.join(d, 'summary.csv'))}


def br(v, nd=3):
    return '—' if v is None or (isinstance(v, float) and math.isnan(v)) else f'{v:.{nd}f}'.replace('.', ',')


def main():
    cfg = yaml.safe_load(open(os.path.join(REPO, 'experiments', 'config', 'E1.yaml')))
    cm = M.load_costmap(os.path.join(REPO, cfg['costmap']))
    res, ox, oy = cm.resolution, cm.origin_x, cm.origin_y
    xy = lambda c: (ox + (c[0] + 0.5) * res, oy + (c[1] + 0.5) * res)  # noqa: E731
    fields = {n: load_field(os.path.join(REPO, p)) for n, p in cfg['fields'].items()}
    desc = {r['campo']: r for r in rows(os.path.join(E1, 'fields', 'campos.csv'))}
    md = ['# E1: verificação da Seção 4.3 no Smac', '',
          'Gerado por `experiments/scripts/e1_resumo.py` a partir de `experiments/results/E1` '
          '(`experiments/scripts/e1_campos.py` e `run_experiment experiments/config/E1.yaml`). Modo '
          'planejamento, costmap global congelado, Smac 2D (smac2d_offline), λ = 2, w = 2. Caminho bruto = '
          'sequência de células da busca.', '']

    # --- 1. o original desta rodada e a referencia
    md += ['## Referência: Smac original', '', '| Conjunto | Comparado com | Pares | Idênticos |', '|---|---|---|---|']
    orig = {s: cells(os.path.join(E1, 'runs', s, 'original')) for s in SETS}
    checks = [('stations', 'I6.1 (`reference/smac2d_original/stations`)',
               os.path.join(REPO, 'experiments', 'reference', 'smac2d_original', 'stations')),
              ('random_400', 'I6.1 (`reference/smac2d_original/random_200`, 200 pares)',
               os.path.join(REPO, 'experiments', 'reference', 'smac2d_original', 'random_200')),
              ('stations', 'E2 (`results/E2/runs/stations/original`)',
               os.path.join(REPO, 'experiments', 'results', 'E2', 'runs', 'stations', 'original')),
              ('random_400', 'E2 (`results/E2/runs/random_400/original`)',
               os.path.join(REPO, 'experiments', 'results', 'E2', 'runs', 'random_400', 'original'))]
    ref_ok = True
    for s, label, d in checks:
        ref = cells(d)
        same = sum(orig[s].get(p) == c for p, c in ref.items())
        ref_ok &= same == len(ref)
        md.append(f'| {s} | {label} | {len(ref)} | {same} |')
    md += ['', 'O original do E1 ' + ('é idêntico às duas referências em todos os pares; daqui em diante '
                                      '"original" é ele.' if ref_ok else 'NÃO é idêntico às referências (ver diário).'), '']

    # --- 2. comparacao por campo
    comp = []
    for f in fields:
        for s in SETS:
            dd = os.path.join(E1, 'runs', s, f, 'completo')
            new, okn, oko = cells(dd), ok(dd), ok(os.path.join(E1, 'runs', s, 'original'))
            for p in oko:
                both = okn.get(p) and oko[p]
                h = M.hausdorff([xy(c) for c in new[p]], [xy(c) for c in orig[s][p]]) if both else math.nan
                comp.append(dict(campo=f, conjunto=s, par=p, ok_original=int(oko[p]), ok_campo=int(bool(okn.get(p))),
                                 identico=int(bool(both) and new[p] == orig[s][p]), hausdorff_bruto_m=h))
    with open(os.path.join(E1, 'comparacao.csv'), 'w') as fo:
        fo.write('# GERADO por experiments/scripts/e1_resumo.py: caminho bruto com cada campo x original (E1)\n')
        w = csv.DictWriter(fo, fieldnames=list(comp[0]), lineterminator='\n')
        w.writeheader()
        for r in comp:
            w.writerow({k: (repr(v) if isinstance(v, float) else v) for k, v in r.items()})

    md += ['## Resumo por campo', '',
           'Pares idênticos = caminho bruto com campo igual, célula a célula, ao original. Hausdorff entre o '
           'caminho bruto com campo e o original, sobre os pares com plano nos dois.', '',
           '| Campo | q máximo | C_min | Estações: idênticos | Estações: Hausdorff médio / máximo (m) | '
           'Aleatórios: idênticos | Aleatórios: Hausdorff médio / máximo (m) | Sem plano (campo / original) |',
           '|---|---|---|---|---|---|---|---|']
    for f in fields:
        cols = []
        fails = []
        for s in SETS:
            g = [r for r in comp if r['campo'] == f and r['conjunto'] == s]
            hs = [r['hausdorff_bruto_m'] for r in g if not math.isnan(r['hausdorff_bruto_m'])]
            cols += [f'{sum(r["identico"] for r in g)} de {len(g)}',
                     f'{br(float(np.mean(hs)))} / {br(max(hs))}']
            fails.append(f'{sum(1 - r["ok_campo"] for r in g)} / {sum(1 - r["ok_original"] for r in g)}')
        d = desc[f]
        md.append(f'| {d["descricao"]} | {br(float(d["q_max"]))} | {br(float(d["C_min"]))} | {cols[0]} | {cols[1]} | '
                  f'{cols[2]} | {cols[3]} | estações {fails[0]}; aleatórios {fails[1]} |')
    md.append('')

    # --- 2b. os pares nao identicos: empate ou mudanca de caminho?
    def c0_cost(pts):
        return sum(math.hypot(x1 - x0, y1 - y0) * M.base_cost_c0(cm, 2.0, x1, y1)
                   for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]))

    emp = []
    for f, fld in fields.items():
        for s in SETS:
            new = cells(os.path.join(E1, 'runs', s, f, 'completo'))
            for r in comp:
                if r['campo'] != f or r['conjunto'] != s or r['identico'] or not (r['ok_campo'] and r['ok_original']):
                    continue
                pf, p0 = [xy(c) for c in new[r['par']]], [xy(c) for c in orig[s][r['par']]]
                emp.append(dict(campo=f, conjunto=s, par=r['par'], dC0=c0_cost(pf) - c0_cost(p0),
                                dCf=M.directional_cost(fld, pf, cm) - M.directional_cost(fld, p0, cm),
                                hausdorff_bruto_m=r['hausdorff_bruto_m']))
    with open(os.path.join(E1, 'nao_identicos.csv'), 'w') as fo:
        fo.write('# GERADO por experiments/scripts/e1_resumo.py: pares nao identicos; dC0 = C_0(P_campo) - C_0(P_0) '
                 '(custo do Smac original, soma de comprimento * c0); dCf = C_f(P_campo) - C_f(P_0) (custo no campo, '
                 'soma de edge_cost)\n')
        w = csv.DictWriter(fo, fieldnames=list(emp[0]), lineterminator='\n')
        w.writeheader()
        for r in emp:
            w.writerow({k: (repr(v) if isinstance(v, float) else v) for k, v in r.items()})
    T = 1e-6
    md += ['## Pares não idênticos: empate ou caminho mudou?', '',
           'Para cada par com caminho diferente do original: dC0 = C_0(P_campo) − C_0(P_0), o custo do Smac original '
           '(Σ comprimento × c0), e dCf = C_f(P_campo) − C_f(P_0), o custo no próprio campo (Σ edge_cost). '
           f'"Empate" = |dC0| < {T:g} e |dCf| < {T:g}: outro caminho de mesmo custo nas duas métricas. Hausdorff '
           'médio e máximo dos empates entre parênteses.', '',
           '| Campo | Não idênticos | Empate (Hausdorff médio / máximo, m) | dCf < 0 (mais barato no campo) | '
           'dCf = 0 e dC0 ≠ 0 | dCf > 0 (mais caro no próprio campo) |', '|---|---|---|---|---|---|']
    for f in fields:
        g = [r for r in emp if r['campo'] == f]
        tie = [r for r in g if abs(r['dC0']) < T and abs(r['dCf']) < T]
        hs = [r['hausdorff_bruto_m'] for r in tie]
        md.append(f'| {desc[f]["descricao"]} | {len(g)} | {len(tie)} '
                  f'({br(float(np.mean(hs)) if hs else math.nan)} / {br(max(hs) if hs else math.nan)}) | '
                  f'{sum(r["dCf"] < -T for r in g)} | {sum(abs(r["dCf"]) < T and abs(r["dC0"]) >= T for r in g)} | '
                  f'{sum(r["dCf"] > T for r in g)} |')
    md.append('')

    # --- 3. campo (a): diferenca de custo x eps dh
    fa = fields['rampa_energia']
    eps = fa.ramp_params.eps
    spec = os.path.join(REPO, 'directional_cost_bringup', 'config', 'warehouse_spec.yaml')
    profs = load_ramp_profiles(spec, ['bump_C', 'ramp_east'])

    def h(x, y):
        z = 0.0
        for pr in profs:
            if pr.contains(x, y):
                u = x if pr.axis == 'x' else y
                z = max(z, float(pr.height(u)))
        return z

    def c0_len(pts):
        return sum(math.hypot(x1 - x0, y1 - y0) * M.base_cost_c0(cm, fa.w, x1, y1)
                   for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]))

    en = []
    for s in SETS:
        dd = os.path.join(E1, 'runs', s, 'rampa_energia', 'completo')
        new, okn, oko = cells(dd), ok(dd), ok(os.path.join(E1, 'runs', s, 'original'))
        for p in oko:
            if not (okn.get(p) and oko[p]):
                continue
            pa, p0 = [xy(c) for c in new[p]], [xy(c) for c in orig[s][p]]
            dh = h(*p0[-1]) - h(*p0[0])
            Ca_a, C0_0, Ca_0 = M.directional_cost(fa, pa, cm), c0_len(p0), M.directional_cost(fa, p0, cm)
            en.append(dict(conjunto=s, par=p, identico=int(new[p] == orig[s][p]), h_A=h(*p0[0]), h_B=h(*p0[-1]),
                           eps_dh=eps * dh, dC=Ca_a - C0_0, erro=Ca_a - C0_0 - eps * dh,
                           erro_no_original=Ca_0 - C0_0 - eps * dh, Ca_Pa=Ca_a, Ca_P0=Ca_0, C0_P0=C0_0,
                           C0_Pa=c0_len(pa), passa_rampa=int(any(h(*q) > 0 for q in pa + p0))))
    with open(os.path.join(E1, 'e1_energia.csv'), 'w') as fo:
        fo.write('# GERADO por experiments/scripts/e1_resumo.py: campo (a), rampa so energia; dC = C_a(P_a) - C_0(P_0); '
                 f'erro = dC - eps [h(B) - h(A)], eps = {eps:g}; erro_no_original = C_a(P_0) - C_0(P_0) - eps dh; '
                 'passa_rampa = algum ponto de P_a ou P_0 com h > 0\n')
        w = csv.DictWriter(fo, fieldnames=list(en[0]), lineterminator='\n')
        w.writeheader()
        for r in en:
            w.writerow({k: (repr(v) if isinstance(v, float) else v) for k, v in r.items()})

    md += ['## Campo (a): diferença de custo e ε·[h(B) − h(A)]', '',
           f'dC = C_a(P_a) − C_0(P_0), com C_a o custo no campo (a) (soma de edge_cost, o que o Smac com campo '
           f'minimiza) e C_0 = Σ comprimento × c0 (o do Smac original); ε = {eps:g}. "Erro no original" = '
           'C_a(P_0) − C_0(P_0) − ε Δh: a soma discreta de ε ∇h · passo (célula de destino) no próprio caminho '
           f'original, comparada com ε Δh. Igual = |erro| < {TOL_IGUAL:g}.', '',
           '| Conjunto | Pares | Passam por rampa | Δh ≠ 0 | dC = ε Δh | Erro máximo | '
           'Erro no original: máximo | Erro igual ao do original | Erro ≠ 0 com início ou objetivo na rampa |', '|---|---|---|---|---|---|---|---|---|']
    for s in SETS:
        g = [r for r in en if r['conjunto'] == s]
        md.append(f'| {s} | {len(g)} | {sum(r["passa_rampa"] for r in g)} | {sum(abs(r["eps_dh"]) > 1e-12 for r in g)} | '
                  f'{sum(abs(r["erro"]) < TOL_IGUAL for r in g)} | {br(max(abs(r["erro"]) for r in g), 4)} | '
                  f'{br(max(abs(r["erro_no_original"]) for r in g), 4)} | '
                  f'{sum(abs(r["erro"] - r["erro_no_original"]) < 1e-9 for r in g)} | '
                  f'{sum(abs(r["erro"]) >= TOL_IGUAL and (r["h_A"] > 0 or r["h_B"] > 0) for r in g)} de '
                  f'{sum(abs(r["erro"]) >= TOL_IGUAL for r in g)} |')
    md.append('')
    bad = sorted([r for r in en if abs(r['erro']) >= TOL_IGUAL], key=lambda r: -abs(r['erro']))
    if bad:
        md += [f'Pares em que dC ≠ ε Δh ({len(bad)}; os 15 maiores):', '',
               '| Conjunto | Par | Idêntico | h(A) | h(B) | ε Δh | dC | Erro | Erro no original | C_0(P_a) − C_0(P_0) |',
               '|---|---|---|---|---|---|---|---|---|---|']
        for r in bad[:15]:
            md.append(f'| {r["conjunto"]} | {r["par"]} | {"sim" if r["identico"] else "não"} | {br(r["h_A"], 4)} | '
                      f'{br(r["h_B"], 4)} | {br(r["eps_dh"], 4)} | {br(r["dC"], 4)} | {br(r["erro"], 4)} | '
                      f'{br(r["erro_no_original"], 4)} | {br(r["C0_Pa"] - r["C0_P0"], 4)} |')
        md.append('')
    os.makedirs(OUT_MD, exist_ok=True)
    with open(os.path.join(OUT_MD, 'resumo.md'), 'w') as fo:
        fo.write('\n'.join(md) + '\n')
    print('\n'.join(md))


if __name__ == '__main__':
    main()
