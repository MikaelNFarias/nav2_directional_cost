#!/usr/bin/env python3
"""I7.1: resumo das navegacoes com o DirectionalCritic (gazebo_critic_i71.sh).

Le, em experiments/results/mppi_critic_i71/<desligado|ligado|ligado_sondas>/:
- metricas.csv (gazebo_ref_metrics_i70.py --dir ...), comparadas com as execucoes do mesmo par
  na referencia do I7.0 (experiments/results/ref_gazebo_i70/isolada/metricas.csv);
- logs/sim_<execucao>.log: avisos "Control loop missed its desired rate" e o tempo do score
  que o critico registra a cada 200 ciclos ligados;
- ligado_sondas/sondas_<par>.csv: por critico e por ciclo, o incremento do custo sobre as 2000
  trajetorias amostradas (media, desvio, p05, p95), o tempo do critico (dt_ms) e a pose do
  robo no ciclo. Os ciclos sao separados em dentro e fora do corredor A (warehouse_spec.yaml).
Grava docs/evidencias/I7.1/navegacoes.md.
"""
import csv
import os
import re

import numpy as np
import yaml

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
BASE = os.path.join(REPO, 'experiments', 'results', 'mppi_critic_i71')
REF = os.path.join(REPO, 'experiments', 'results', 'ref_gazebo_i70', 'isolada', 'metricas.csv')
RUNS = ['desligado', 'ligado', 'ligado_sondas']
TIMING = re.compile(r'DirectionalCritic: score ([\d.]+) ms medio, ([\d.]+) ms max em (\d+) ciclos')


def rows(path):
    with open(path) as f:
        return list(csv.DictReader(line for line in f if not line.startswith('#')))


def corridor_a():
    spec = yaml.safe_load(open(os.path.join(REPO, 'directional_cost_bringup', 'config', 'warehouse_spec.yaml')))
    c = next(c for c in spec['corridors'] if c['name'] == 'A')
    return tuple(c['x']), tuple(c['y'])


def behaviour_row(label, estado, m, missed='-', score='-'):
    return (f'| {label} | {m["par"]} | {estado} | {m["resultado"]} | {float(m["tempo_s"]):.1f} | '
            f'{float(m["distancia_m"]):.2f} | {float(m["afastamento_max_m"]):.3f} | '
            f'{float(m["contramao_trajeto_m"]):.2f} | {float(m["erro_final_m"]):.3f} | '
            f'{float(m["erro_amcl_max_m"]):.3f} | {float(m["cmd_vel_hz"]):.1f} | '
            f'{float(m["cmd_vel_maior_intervalo_s"]):.3f} | {missed} | {score} |')


def probe_table(s, title):
    crit = list(dict.fromkeys(r['critico'] for r in s))
    out = ['', f'### {title}', '', f'Ciclos: {len(set(r["ciclo"] for r in s))}.', '',
           '| Critico | Media tipica | Media max. | Desvio tipico | Desvio max. | Faixa p05-p95 tipica | '
           'Faixa p05-p95 max. | Ciclos com desvio > 0 | Tempo (ms, mediana / max) |',
           '|---|---|---|---|---|---|---|---|---|']
    for c in crit:
        g = [r for r in s if r['critico'] == c]
        mean = np.array([float(r['media']) for r in g])
        sd = np.array([float(r['desvio']) for r in g])
        rng = np.array([float(r['p95']) - float(r['p05']) for r in g])
        dt = np.array([float(r['dt_ms']) for r in g])
        out.append(f'| {c} | {np.median(mean):.4g} | {mean.max():.4g} | {np.median(sd):.4g} | {sd.max():.4g} | '
                   f'{np.median(rng):.4g} | {rng.max():.4g} | {100 * np.mean(sd > 0):.0f}% | '
                   f'{np.median(dt):.3f} / {dt.max():.3f} |')
    tot = {}
    for r in s:
        tot[r['ciclo']] = tot.get(r['ciclo'], 0.0) + float(r['dt_ms'])
    tv = np.array(list(tot.values()))
    out += ['', f'Tempo de todos os criticos por ciclo (soma entre as sondas): mediana {np.median(tv):.2f} ms, '
            f'p95 {np.percentile(tv, 95):.2f} ms, max {tv.max():.2f} ms.']
    return out


def main():
    md = ['# Navegacoes com o DirectionalCritic (I7.1)', '',
          'Gerado por `experiments/scripts/gazebo_critic_i71_resumo.py`. Uma navegacao por lancamento',
          '(`gazebo_critic_i71.sh`), Smac original (campo do planejador desligado), MPPI da referencia do I7.0',
          'com o DirectionalCritic depois do CostCritic. Pose verdadeira (`/gazebo/model_states`).', '',
          '## Comportamento e tempo do ciclo', '',
          '| Execucao | Par | Critico | Resultado | Tempo (s) | Distancia (m) | Afastamento max. (m) | Contramao (m) | '
          'Erro final (m) | Erro AMCL max. (m) | /cmd_vel (Hz) | Maior intervalo do /cmd_vel (s) | '
          'Avisos "Control loop missed" | Score do critico (ms, medio / max) |',
          '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for r in rows(REF):
        if r['par'] in ('S1->S3', 'S3->S1'):
            md.append(behaviour_row(f'referencia I7.0 rep {r["rep"]}', 'ausente', r))
    for name in RUNS:
        d = os.path.join(BASE, name)
        for m in rows(os.path.join(d, 'metricas.csv')):
            log = open(os.path.join(d, 'logs', f'sim_{m["run"]}.log'), errors='replace').read()
            missed = log.count('Control loop missed its desired rate')
            t = [(float(a), float(b), int(n)) for a, b, n in TIMING.findall(log)]
            score = '-'
            if t:
                mean = sum(a * n for a, _, n in t) / sum(n for *_, n in t)
                score = f'{mean:.2f} / {max(b for _, b, _ in t):.2f} ({sum(n for *_, n in t)} ciclos)'
            estado = 'ligado, peso 1' if name.startswith('ligado') else 'desligado'
            if name == 'ligado_sondas':
                estado += ', com sondas'
            md.append(behaviour_row(name, estado, m, missed, score))
    (x0, x1), (y0, y1) = corridor_a()
    md += ['', '## Magnitude de cada critico por ciclo (execucoes ligado_sondas)', '',
           'Por ciclo, o incremento que cada critico somou ao custo das 2000 trajetorias amostradas: media,',
           'desvio (o que pesa no softmax de temperatura 0,3, que usa custo menos o minimo) e faixa p05-p95.',
           'Tipico = mediana sobre os ciclos; max. = maior ciclo. Tempo: relogio entre as sondas.',
           f'Corredor A: x {x0}-{x1}, y {y0}-{y1}, mao unica para leste (S1->S3 a favor, S3->S1 contra). A pose',
           'do ciclo e `data.state.pose` (frame odom = pose do mundo no Gazebo). DirectionalCritic com peso 1 e',
           'potencia 1.']
    for pair in ('S1S3', 'S3S1'):
        sp = os.path.join(BASE, 'ligado_sondas', f'sondas_{pair}.csv')
        if not os.path.exists(sp):
            continue
        s = rows(sp)
        inside = [r for r in s if x0 <= float(r['x']) <= x1 and y0 <= float(r['y']) <= y1]
        outside = [r for r in s if not (x0 <= float(r['x']) <= x1 and y0 <= float(r['y']) <= y1)]
        md += probe_table(inside, f'{pair[:2]}->{pair[2:]}, dentro do corredor A')
        md += probe_table(outside, f'{pair[:2]}->{pair[2:]}, fora do corredor A')
    md.append('')
    os.makedirs(os.path.join(REPO, 'docs', 'evidencias', 'I7.1'), exist_ok=True)
    with open(os.path.join(REPO, 'docs', 'evidencias', 'I7.1', 'navegacoes.md'), 'w') as f:
        f.write('\n'.join(md))
    print('\n'.join(md))


if __name__ == '__main__':
    main()
