#!/usr/bin/env python3
"""Resumo do E2 (I10.2), a partir de experiments/results/E2/metrics.csv.

Usa so o congelado no rumo principal (psi_source = primeiro_passo_completo); a
sensibilidade a psi dos pares entre estacoes esta no I10.1 (docs/evidencias/I10.1).

1. Por campo, conjunto de pares e metodo, para o caminho bruto e o suavizado: soma,
   mediana e percentis 25/75 de contramao, integral de b, custo direcional e
   comprimento; nos expandidos e tempo total (do Smac, um por plano).
2. Comparacao pareada completo x congelado e completo x original: em quantos pares o
   completo ganha (menor), empata (|diferenca| <= TIE, relativo ao maior valor, ou ambos
   abaixo de TIE_ABS) ou perde, em custo e em contramao; teste de Wilcoxon pareado
   (scipy.stats.wilcoxon, bilateral, zero_method = 'wilcox': os empates exatos saem).
3. Ida e volta: Hausdorff entre o plano A -> B e o B -> A (cada par nao ordenado uma vez).
4. Conferencia: os 200 primeiros pares de random_400 (os de random_200) contra a
   referencia do I6.1 (original) e o I6.6 (completo): caminhos e nos iguais.

Grava docs/evidencias/I10.2/e2_resumo.md.
"""
import csv
import os
import warnings

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
E2 = os.path.join(REPO, 'experiments', 'results', 'E2')
OUT = os.path.join(REPO, 'docs', 'evidencias', 'I10.2')
FIELDS = (('warehouse', 'Armazem'), ('ring', 'Anel'))
SETS = (('stations', '12 pares entre estacoes'), ('random_400', '400 pares aleatorios (200 e inversos)'))
METHODS = ('original', 'congelado', 'completo')
TIE = 1e-9
TIE_ABS = 1e-9
QUANT = (('contra', 'Contramao (m)'), ('b_int', 'Integral de b (m)'), ('dcost', 'Custo direcional'),
         ('len', 'Comprimento (m)'))
try:
    from scipy.stats import wilcoxon
except ImportError:          # nao instalar nada: sem scipy, sem o teste
    wilcoxon = None


def rows(path):
    with open(path) as f:
        return list(csv.DictReader(line for line in f if not line.startswith('#')))


def col(kind, q):
    return f'{q}_{kind}_m' if q in ('contra', 'b_int', 'len') else f'dcost_{kind}'


def stats(v):
    v = np.asarray(v, dtype=float)
    p25, med, p75 = np.percentile(v, [25, 50, 75])
    return v.sum(), med, p25, p75


def fnum(x, d=2):
    return f'{x:.{d}f}'


def main():
    allr = rows(os.path.join(E2, 'metrics.csv'))
    R = [r for r in allr if r['method'] != 'congelado' or r['psi_source'] == 'primeiro_passo_completo']
    get = {(r['field'], r['pair_set'], r['pair'], r['method']): r for r in R}
    md = ['# E2 completo: resumo (I10.2)', '',
          'Gerado por `experiments/scripts/summary_e2_i102.py` a partir de `experiments/results/E2/metrics.csv`.',
          'Congelado no rumo principal (direcao do primeiro passo do plano completo). Metricas no campo',
          'completo, celula de destino (ver README, "Executor de experimentos e metricas"). Celulas:',
          'soma | mediana [P25, P75]. Tempo: total_ms do Smac (busca + suavizacao), varia entre execucoes.', '']
    # 1. resumo
    md += ['## 1. Resumo por campo e metodo', '']
    for f, fname in FIELDS:
        for s, sname in SETS:
            md += [f'### {fname}, {sname}', '',
                   '| Metodo | Caminho | ' + ' | '.join(t for _, t in QUANT) + ' | Nos expandidos | Tempo (ms) |',
                   '|---|---|' + '---|' * (len(QUANT) + 2)]
            for m in METHODS:
                sel = [r for r in R if r['field'] == f and r['pair_set'] == s and r['method'] == m]
                for kind, kname in (('raw', 'bruto'), ('smoothed', 'suavizado')):
                    cells = []
                    for q, _ in QUANT:
                        su, med, p25, p75 = stats([float(r[col(kind, q)]) for r in sel])
                        cells.append(f'{fnum(su, 1)} \\| {fnum(med)} [{fnum(p25)}, {fnum(p75)}]')
                    if kind == 'raw':
                        for k, d in (('expanded', 0), ('total_ms', 2)):
                            su, med, p25, p75 = stats([float(r[k]) for r in sel])
                            cells.append(f'{fnum(su, d)} \\| {fnum(med, d)} [{fnum(p25, d)}, {fnum(p75, d)}]')
                    else:
                        cells += ['', '']
                    md.append(f'| {m if kind == "raw" else ""} | {kname} | ' + ' | '.join(cells) + ' |')
            md.append('')
    # 2. pareada
    md += ['## 2. Comparacao pareada', '',
           f'Por par: o completo ganha (valor menor), empata (diferenca <= {TIE:g} relativo, ou os dois <= '
           f'{TIE_ABS:g}) ou perde. Wilcoxon pareado bilateral (scipy '
           + ('disponivel' if wilcoxon else 'NAO instalado: teste omitido') + '); n = pares sem empate. Com n pequeno '
           '(estacoes, n <= 12) o scipy usa a aproximacao normal com empates e avisa que a amostra e pequena: '
           'esses p sao so indicativos.', '',
           '| Campo | Pares | Comparacao | Caminho | Custo: ganha / empata / perde | Wilcoxon custo (n, p) | '
           'Contramao: ganha / empata / perde | Wilcoxon contramao (n, p) |',
           '|---|---|---|---|---|---|---|---|']
    for f, fname in FIELDS:
        for s, sname in SETS:
            pairs = [r['pair'] for r in R if r['field'] == f and r['pair_set'] == s and r['method'] == 'completo']
            for other in ('congelado', 'original'):
                for kind, kname in (('raw', 'bruto'), ('smoothed', 'suavizado')):
                    cells = []
                    for q in ('dcost', 'contra'):
                        a = np.array([float(get[(f, s, p, 'completo')][col(kind, q)]) for p in pairs])
                        b = np.array([float(get[(f, s, p, other)][col(kind, q)]) for p in pairs])
                        tie = (np.abs(a - b) <= TIE * np.maximum(np.abs(a), np.abs(b))) | (
                            (np.abs(a) <= TIE_ABS) & (np.abs(b) <= TIE_ABS))
                        win, loss = int(((a < b) & ~tie).sum()), int(((a > b) & ~tie).sum())
                        cells.append(f'{win} / {int(tie.sum())} / {loss}')
                        d = a - b
                        d = np.where(tie, 0.0, d)
                        n = int((d != 0).sum())
                        if wilcoxon is None:
                            cells.append('-')
                        elif n == 0:
                            cells.append('n = 0')
                        else:
                            with warnings.catch_warnings():     # n pequeno: aproximacao normal
                                warnings.simplefilter('ignore')
                                p = wilcoxon(d, zero_method='wilcox', alternative='two-sided').pvalue
                            cells.append(f'{n}, {p:.2g}')
                    md.append(f'| {fname} | {s} | completo x {other} | {kname} | ' + ' | '.join(cells) + ' |')
    md.append('')
    # 3. ida e volta
    md += ['## 3. Ida e volta: Hausdorff entre A -> B e B -> A', '',
           'Cada par nao ordenado uma vez (6 de estacoes, 200 aleatorios). "< 1 celula": Hausdorff < 0,05 m.', '',
           '| Campo | Pares | Metodo | Caminho | Mediana [P25, P75] (m) | Maximo (m) | < 1 celula |',
           '|---|---|---|---|---|---|---|']
    for f, fname in FIELDS:
        for s, _ in SETS:
            for m in METHODS:
                sel = [r for r in R if r['field'] == f and r['pair_set'] == s and r['method'] == m
                       and r['reverse_pair'] and r['pair'] < r['reverse_pair']]
                for kind, kname in (('raw', 'bruto'), ('smoothed', 'suavizado')):
                    v = np.array([float(r[f'hausdorff_{kind}_m']) for r in sel])
                    _, med, p25, p75 = stats(v)
                    md.append(f'| {fname} | {s} ({len(v)}) | {m} | {kname} | {fnum(med)} [{fnum(p25)}, {fnum(p75)}] | '
                              f'{fnum(v.max())} | {int((v < 0.05).sum())} |')
    md.append('')
    # 4. conferencia com o I6.1 e o I6.6
    md += ['## 4. Conferencia dos 200 pares de random_200', '']
    run = os.path.join(E2, 'runs', 'random_400')
    for f, _ in FIELDS:
        for m, ref in (('original', os.path.join(REPO, 'experiments', 'reference', 'smac2d_original', 'random_200')),
                       ('completo', os.path.join(REPO, 'experiments', 'results', 'I6.6', f, 'random_200'))):
            d = os.path.join(run, 'original' if m == 'original' else os.path.join(f, 'completo'))
            new = {}
            for line in open(os.path.join(d, 'paths.csv')):
                if not line.startswith('#'):
                    new.setdefault(line.split(',', 1)[0], []).append(line)
            old = {}
            for line in open(os.path.join(ref, 'paths.csv')):
                if not line.startswith('#'):
                    old.setdefault(line.split(',', 1)[0], []).append(line)
            so = {r['pair']: r['expanded'] for r in rows(os.path.join(ref, 'summary.csv'))}
            sn = {r['pair']: r['expanded'] for r in rows(os.path.join(d, 'summary.csv'))}
            names = [p for p in so]
            same = sum(new[p] == old[p] and sn[p] == so[p] for p in names)
            md.append(f'- {f}, {m}: {same} de {len(names)} pares com caminho e nos iguais a '
                      f'`{os.path.relpath(ref, REPO)}`')
    md.append('')
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, 'e2_resumo.md'), 'w') as fo:
        fo.write('\n'.join(md))
    print('\n'.join(md))


if __name__ == '__main__':
    main()
