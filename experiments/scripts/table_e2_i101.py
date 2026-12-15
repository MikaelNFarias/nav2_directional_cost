#!/usr/bin/env python3
"""Tabela dos 12 pares entre estacoes do E2 (I10.1): comprimento na contramao, integral
de b e custo direcional no campo completo, por metodo, nos dois campos (plano suavizado),
e o resumo da sensibilidade do congelado ao rumo. Le experiments/results/E2/metrics.csv e
grava docs/evidencias/I10.1/tabela_estacoes.md."""
import csv
import os

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
M = os.path.join(REPO, 'experiments', 'results', 'E2', 'metrics.csv')
OUT = os.path.join(REPO, 'docs', 'evidencias', 'I10.1', 'tabela_estacoes.md')


def main():
    rows = [r for r in csv.DictReader(ln for ln in open(M) if not ln.startswith('#')) if r['pair_set'] == 'stations']
    md = ['# E2, pares entre estacoes: original, congelado e completo', '',
          'Gerado por `experiments/scripts/table_e2_i101.py` a partir de `experiments/results/E2/metrics.csv`.',
          'Plano suavizado; metricas no campo completo (celula de destino). Contramao: passos em',
          'celulas com kappa > 0,5 e <e, u> < 0 (m). Integral de b: soma de comprimento * b (m). Custo:',
          'soma de edge_cost com c0 do costmap original. Congelado: rumo principal (psi = direcao do',
          'primeiro passo do plano completo). Ordem em cada celula: original / congelado / completo.', '']
    for f in ('warehouse', 'ring'):
        sel = [r for r in rows if r['field'] == f]
        pairs = list(dict.fromkeys(r['pair'] for r in sel))
        get = {(r['pair'], r['method'], r['psi_source']): r for r in sel}
        md += [f'## {"Armazem" if f == "warehouse" else "Anel"}', '',
               '| Par | psi (graus) | Contramao (m) | Integral de b (m) | Custo direcional | Hausdorff ao inverso (m) |',
               '|---|---|---|---|---|---|']
        tot = {m: [0.0, 0.0, 0.0] for m in ('original', 'congelado', 'completo')}
        for p in pairs:
            rs = [get[(p, 'original', '')], get[(p, 'congelado', 'primeiro_passo_completo')], get[(p, 'completo', '')]]
            for r in rs:
                t = tot[r['method']]
                t[0] += float(r['contra_smoothed_m'])
                t[1] += float(r['b_int_smoothed_m'])
                t[2] += float(r['dcost_smoothed'])
            cell = lambda k, d: ' / '.join(f'{float(r[k]):.{d}f}' for r in rs)  # noqa: E731
            md.append(f'| {p[:2]} → {p[2:]} | {rs[1]["psi_deg"]} | {cell("contra_smoothed_m", 2)} | '
                      f'{cell("b_int_smoothed_m", 2)} | {cell("dcost_smoothed", 2)} | {cell("hausdorff_smoothed_m", 2)} |')
        md.append('| **soma** | | ' + ' | '.join(' / '.join(f'{tot[m][k]:.2f}' for m in ('original', 'congelado', 'completo'))
                                                  for k in range(3)) + ' | |')
        md += ['', f'Sensibilidade do congelado ao rumo ({f}): soma nos 12 pares', '',
               '| psi | Contramao (m) | Integral de b (m) | Custo direcional |', '|---|---|---|---|']
        for src, psi in [('primeiro_passo_completo', None)] + [('sensibilidade', str(d)) for d in (0, 90, 180, 270)]:
            rr = [r for r in sel if r['method'] == 'congelado' and r['psi_source'] == src
                  and (psi is None or r['psi_deg'] == psi)]
            md.append(f'| {"principal" if psi is None else psi + "°"} | '
                      + ' | '.join(f'{sum(float(r[k]) for r in rr):.2f}'
                                   for k in ('contra_smoothed_m', 'b_int_smoothed_m', 'dcost_smoothed')) + ' |')
        md.append('')
    open(OUT, 'w').write('\n'.join(md))
    print('\n'.join(md))


if __name__ == '__main__':
    main()
