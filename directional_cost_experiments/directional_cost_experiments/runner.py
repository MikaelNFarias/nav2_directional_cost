"""Executor dos experimentos do modo planejamento (I10.1).

Um arquivo de configuracao por experimento (experiments/config/<experimento>.yaml) diz
os campos, os conjuntos de pares e os metodos. O executor roda tudo pela smac2d_offline
e grava, em experiments/results/<experimento>/:

- runs/<conjunto>/...: as saidas da smac2d_offline de cada execucao (summary.csv,
  paths.csv, smoothed.csv e, no congelado, frozen_costmap.{yaml,bin} e frozen_cost.csv);
- metrics.csv: uma linha por (campo, conjunto, par, metodo, psi), com as metricas de
  metrics.py para o caminho bruto e o suavizado.

Metodos:
- original: Smac sem custo direcional (--no-directional); nao depende do campo, roda uma
  vez por conjunto de pares e e medido em cada campo;
- completo: Smac com o custo direcional do campo (--directional-field);
- completo_sem_escala (I10.3, E5): como o completo, mas com a heuristica so com a
  distancia (--no-scale-heuristic, directional_cost.scale_heuristic = false);
- congelado: Smac original sobre o costmap congelado (--frozen-heading). Rumo principal
  (psi_source = primeiro_passo_completo): a direcao do primeiro passo do caminho bruto do
  plano completo do mesmo par (multiplo de 45 graus); sensibilidade (psi_source =
  sensibilidade): os rumos fixos de frozen.sensitivity_deg, nos conjuntos de
  frozen.sensitivity_pair_sets.

As colunas expanded, search_ms e total_ms vem do Smac (summary.csv); os tempos variam
de uma execucao para outra, o resto do CSV nao.

Uso (da raiz do repositorio, com o workspace carregado):
    ros2 run directional_cost_experiments run_experiment experiments/config/E2.yaml \
        [--pair-sets stations] [--out <dir>]
"""
import argparse
import csv
import math
import os
import subprocess
import sys

import yaml

from directional_cost_core.directional_field import load_field
from directional_cost_experiments import metrics as M

METHODS = ('original', 'completo', 'congelado', 'completo_sem_escala')
PSI_PRINCIPAL = 'primeiro_passo_completo'
PSI_SENS = 'sensibilidade'
TIME_COLUMNS = ('search_ms', 'total_ms')
COLUMNS = ('experiment', 'field', 'pair_set', 'pair', 'method', 'psi_deg', 'psi_source', 'ok',
           'n_cells', 'len_raw_m', 'len_smoothed_m', 'dcost_raw', 'dcost_smoothed',
           'contra_raw_m', 'contra_smoothed_m', 'b_int_raw_m', 'b_int_smoothed_m',
           'reverse_pair', 'hausdorff_raw_m', 'hausdorff_smoothed_m',
           'frozen_sat_0', 'frozen_sat_252', 'expanded', 'search_ms', 'total_ms')


def rows(path):
    with open(path) as f:
        return list(csv.DictReader(line for line in f if not line.startswith('#')))


def fmt(v):
    if v is None or v == '':
        return ''
    if isinstance(v, float):
        return '' if math.isnan(v) else repr(v)
    return str(v)


def find_repo(start):
    d = os.path.abspath(start)
    while d != os.path.dirname(d):
        if os.path.isdir(os.path.join(d, 'experiments')) and os.path.isdir(
                os.path.join(d, 'directional_cost_bringup')):
            return d
        d = os.path.dirname(d)
    raise RuntimeError(f'raiz do repositorio nao encontrada acima de {start}')


def default_exe():
    from ament_index_python.packages import get_package_prefix
    return os.path.join(get_package_prefix('directional_cost_experiments'), 'lib',
                        'directional_cost_experiments', 'smac2d_offline')


def load_config(path):
    cfg = yaml.safe_load(open(path))
    for k in ('experiment', 'costmap', 'params', 'fields', 'pair_sets', 'methods'):
        if k not in cfg:
            raise ValueError(f'{path}: falta a chave {k}')
    bad = [m for m in cfg['methods'] if m not in METHODS]
    if bad:
        raise ValueError(f'{path}: metodos desconhecidos {bad}; conhecidos: {METHODS}')
    fz = cfg.setdefault('frozen', {})
    fz.setdefault('heading', PSI_PRINCIPAL)
    if fz['heading'] != PSI_PRINCIPAL:
        raise ValueError(f'{path}: frozen.heading so aceita {PSI_PRINCIPAL}')
    fz.setdefault('sensitivity_deg', [])
    fz.setdefault('sensitivity_pair_sets', [])
    cfg.setdefault('planner_id', 'GridBased')
    return cfg


class Runner:
    def __init__(self, cfg, repo, out_dir, exe, log=print):
        self.cfg, self.repo, self.out, self.exe, self.log = cfg, repo, out_dir, exe, log

    def rel(self, path):
        return os.path.relpath(path, self.repo)

    def smac(self, pairs_csv, out_dir, extra):
        cmd = [self.exe, '--costmap', self.cfg['costmap'], '--params', self.cfg['params'],
               '--planner-id', self.cfg['planner_id'], '--pairs', self.rel(pairs_csv),
               '--out', self.rel(out_dir)] + extra
        r = subprocess.run(cmd, cwd=self.repo, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        if r.returncode != 0:
            raise RuntimeError(f'smac2d_offline falhou ({r.returncode}): {" ".join(cmd)}\n{r.stdout}')
        return out_dir

    def run_set(self, set_name):
        cfg = self.cfg
        pairs_csv = os.path.join(self.repo, cfg['pair_sets'][set_name])
        pairs = rows(pairs_csv)
        base = os.path.join(self.out, 'runs', set_name)
        methods = cfg['methods']
        runs = {}           # (field, method, psi_source, psi_deg) -> {pair: dir}
        if 'original' in methods:
            d = self.smac(pairs_csv, os.path.join(base, 'original'), ['--no-directional'])
            for fname in cfg['fields']:
                runs[(fname, 'original', '', None)] = {p['name']: d for p in pairs}
        for fname, fyaml in cfg['fields'].items():
            need_full = 'completo' in methods or 'congelado' in methods
            if need_full:
                d = self.smac(pairs_csv, os.path.join(base, fname, 'completo'), ['--directional-field', fyaml])
                if 'completo' in methods:
                    runs[(fname, 'completo', '', None)] = {p['name']: d for p in pairs}
            if 'completo_sem_escala' in methods:       # E5 (I10.3): heuristica so com a distancia
                d = self.smac(pairs_csv, os.path.join(base, fname, 'completo_sem_escala'),
                              ['--directional-field', fyaml, '--no-scale-heuristic'])
                runs[(fname, 'completo_sem_escala', '', None)] = {p['name']: d for p in pairs}
            if 'congelado' not in methods:
                continue
            # rumo principal: primeiro passo do caminho bruto do plano completo
            cells = {}
            for r in rows(os.path.join(base, fname, 'completo', 'paths.csv')):
                cells.setdefault(r['pair'], []).append((int(r['i']), int(r['j'])))
            by_psi = {}
            for p in pairs:
                c = cells.get(p['name'], [])
                if len(c) < 2:
                    raise RuntimeError(f'{fname}/{set_name}/{p["name"]}: plano completo sem passos; '
                                       'rumo do congelado indefinido')
                psi = round(math.degrees(math.atan2(c[1][1] - c[0][1], c[1][0] - c[0][0]))) % 360
                by_psi.setdefault(psi, []).append(p)
            for psi, ps in sorted(by_psi.items()):
                d = os.path.join(base, fname, 'congelado', f'principal_psi{psi:03d}')
                os.makedirs(d, exist_ok=True)
                sub = os.path.join(d, 'pairs.csv')
                with open(sub, 'w') as f:
                    f.write(f'# GERADO por run_experiment: pares de {cfg["pair_sets"][set_name]} cujo plano '
                            f'completo ({fname}) comeca na direcao {psi} graus\n')
                    w = csv.DictWriter(f, fieldnames=list(pairs[0].keys()), lineterminator='\n')
                    w.writeheader()
                    w.writerows(ps)
                self.smac(sub, d, ['--directional-field', fyaml, '--frozen-heading', str(psi)])
                runs.setdefault((fname, 'congelado', PSI_PRINCIPAL, None), {}).update(
                    {p['name']: (d, psi) for p in ps})
            if set_name in cfg['frozen']['sensitivity_pair_sets']:
                for psi in cfg['frozen']['sensitivity_deg']:
                    psi = int(psi)
                    d = self.smac(pairs_csv, os.path.join(base, fname, 'congelado', f'sens_psi{psi:03d}'),
                                  ['--directional-field', fyaml, '--frozen-heading', str(psi)])
                    runs[(fname, 'congelado', PSI_SENS, psi)] = {p['name']: (d, psi) for p in pairs}
        return pairs, runs

    def measure(self, set_name, pairs, runs, fields, costmap):
        out = []
        rev = {}
        key = {(p['sx'], p['sy'], p['gx'], p['gy']): p['name'] for p in pairs}
        for p in pairs:
            rev[p['name']] = key.get((p['gx'], p['gy'], p['sx'], p['sy']))
        cache = {}

        def load(d):
            if d not in cache:
                summ = {r['pair']: r for r in rows(os.path.join(d, 'summary.csv'))}
                raw, sm = {}, {}
                res, ox, oy = costmap.resolution, costmap.origin_x, costmap.origin_y
                for r in rows(os.path.join(d, 'paths.csv')):
                    raw.setdefault(r['pair'], []).append((ox + (int(r['i']) + 0.5) * res,
                                                          oy + (int(r['j']) + 0.5) * res))
                for r in rows(os.path.join(d, 'smoothed.csv')):
                    sm.setdefault(r['pair'], []).append((float(r['x']), float(r['y'])))
                fz = None
                fy = os.path.join(d, 'frozen_costmap.yaml')
                if os.path.exists(fy):
                    fz = yaml.safe_load(open(fy))['frozen']
                cache[d] = (summ, raw, sm, fz)
            return cache[d]

        for (fname, method, src, psi_fixed), by_pair in runs.items():
            fld = fields[fname]
            plans = {}
            for p in pairs:
                name = p['name']
                entry = by_pair[name]
                d, psi = entry if isinstance(entry, tuple) else (entry, None)
                summ, raw, sm, fz = load(d)
                s = summ[name]
                plans[name] = (raw.get(name, []), sm.get(name, []))
                row = dict(experiment=self.cfg['experiment'], field=fname, pair_set=set_name, pair=name,
                           method=method, psi_deg='' if psi is None else psi, psi_source=src, ok=s['ok'],
                           n_cells=s['n_cells'], expanded=s['expanded'], search_ms=s['search_ms'],
                           total_ms=s['total_ms'], reverse_pair=rev[name] or '',
                           frozen_sat_0=fz['saturated_0_C_below_1'] if fz else '',
                           frozen_sat_252=fz['saturated_252'] if fz else '')
                if s['ok'] == '1':
                    for kind, pts in (('raw', plans[name][0]), ('smoothed', plans[name][1])):
                        m = M.plan_metrics(fld, costmap, pts)
                        row[f'len_{kind}_m'] = m['length_m']
                        row[f'dcost_{kind}'] = m['dcost']
                        row[f'contra_{kind}_m'] = m['contra_m']
                        row[f'b_int_{kind}_m'] = m['b_int_m']
                out.append(row)
            for row in out[-len(pairs):]:
                r = row['reverse_pair']
                if r and row['ok'] == '1' and by_pair and plans[r][0]:
                    row['hausdorff_raw_m'] = M.hausdorff(plans[row['pair']][0], plans[r][0])
                    row['hausdorff_smoothed_m'] = M.hausdorff(plans[row['pair']][1], plans[r][1])
        return out

    def run(self, pair_sets):
        cfg = self.cfg
        fields = {n: load_field(os.path.join(self.repo, f)) for n, f in cfg['fields'].items()}
        costmap = M.load_costmap(os.path.join(self.repo, cfg['costmap']))
        for n, f in fields.items():
            if abs(f.w - _cost_travel_multiplier(os.path.join(self.repo, cfg['params']), cfg['planner_id'])) > 1e-12:
                raise ValueError(f'campo {n}: w = {f.w} diferente do cost_travel_multiplier do Smac')
        all_rows = []
        for set_name in pair_sets:
            self.log(f'{cfg["experiment"]}: conjunto {set_name}')
            pairs, runs = self.run_set(set_name)
            all_rows += self.measure(set_name, pairs, runs, fields, costmap)
        order = {m: k for k, m in enumerate(METHODS)}
        fidx = {n: k for k, n in enumerate(cfg['fields'])}
        sidx = {n: k for k, n in enumerate(pair_sets)}
        pidx = {}
        for set_name in pair_sets:
            for k, p in enumerate(rows(os.path.join(self.repo, cfg['pair_sets'][set_name]))):
                pidx[(set_name, p['name'])] = k
        all_rows.sort(key=lambda r: (sidx[r['pair_set']], fidx[r['field']], pidx[(r['pair_set'], r['pair'])],
                                     order[r['method']], r['psi_source'] != PSI_PRINCIPAL,
                                     -1 if r['psi_deg'] == '' else r['psi_deg']))
        path = os.path.join(self.out, 'metrics.csv')
        with open(path, 'w') as f:
            f.write(f'# GERADO por directional_cost_experiments run_experiment: experimento {cfg["experiment"]}, '
                    f'conjuntos {", ".join(pair_sets)}; costmap {cfg["costmap"]}, parametros {cfg["params"]} '
                    f'({cfg["planner_id"]}); campos ' + ', '.join(f'{n} = {p}' for n, p in cfg['fields'].items())
                    + '\n')
            f.write('# metricas no campo completo de cada linha, celula de destino de cada passo '
                    '(directional_cost_experiments/metrics.py): len = comprimento (m); dcost = soma de '
                    'edge_cost com c0 = 1 + w*m/252 do costmap original; contra = comprimento em celulas '
                    'com kappa > 0,5 e <e, u> < 0 (m); b_int = soma de comprimento * b (m); hausdorff = '
                    'distancia de Hausdorff ao plano do par inverso (reverse_pair), mesmo campo, metodo '
                    'e psi_source (m); raw = caminho da busca, smoothed = plano suavizado\n')
            f.write('# congelado: psi_deg = rumo usado (graus, 0 = +x); psi_source = '
                    f'{PSI_PRINCIPAL} (primeiro passo do caminho bruto do plano completo) ou {PSI_SENS}; '
                    'frozen_sat_0 / frozen_sat_252 = celulas saturadas no costmap congelado; expanded, '
                    'search_ms, total_ms = do Smac (os tempos variam de uma execucao para outra)\n')
            w = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator='\n')
            w.writeheader()
            for r in all_rows:
                w.writerow({c: fmt(r.get(c, '')) for c in COLUMNS})
        self.log(f'{len(all_rows)} linhas em {self.rel(path)}')
        return path


def _cost_travel_multiplier(params_yaml, planner_id):
    p = yaml.safe_load(open(params_yaml))
    return float(p['planner_server']['ros__parameters'][planner_id]['cost_travel_multiplier'])


def main(argv=None):
    ap = argparse.ArgumentParser(description='Executor dos experimentos do modo planejamento (I10.1).')
    ap.add_argument('config', help='experiments/config/<experimento>.yaml')
    ap.add_argument('--pair-sets', nargs='+', help='so estes conjuntos de pares (padrao: todos da configuracao)')
    ap.add_argument('--out', help='diretorio de saida (padrao: experiments/results/<experimento>)')
    ap.add_argument('--repo', help='raiz do repositorio (padrao: acima do arquivo de configuracao)')
    ap.add_argument('--exe', help='smac2d_offline (padrao: a do pacote instalado)')
    a = ap.parse_args(argv)
    cfg = load_config(a.config)
    repo = os.path.abspath(a.repo) if a.repo else find_repo(os.path.dirname(os.path.abspath(a.config)))
    sets = a.pair_sets or list(cfg['pair_sets'])
    unknown = [s for s in sets if s not in cfg['pair_sets']]
    if unknown:
        ap.error(f'conjuntos desconhecidos: {unknown}')
    out = os.path.abspath(a.out) if a.out else os.path.join(repo, 'experiments', 'results', cfg['experiment'])
    Runner(cfg, repo, out, a.exe or default_exe()).run(sets)
    return 0


if __name__ == '__main__':
    sys.exit(main())
