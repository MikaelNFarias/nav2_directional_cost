#!/usr/bin/env python3
"""I7.0: metricas da referencia no Gazebo, a partir dos rosbags de gazebo_ref_i70.py.

Pose verdadeira: /gazebo/model_states (estado do modelo "burger" no Gazebo, 20 Hz), gravado a
partir de S3S1_2. ModelStates nao tem cabecalho: o tempo de recepcao no bag e convertido para
tempo de simulacao interpolando os pares (recepcao, carimbo) do /odom. Nas execucoes anteriores
o bag nao tem o model_states e a pose verdadeira e o /odom: no TurtleBot3 do Gazebo ele vem do
plugin de tracao com a pose do mundo (odometry_source padrao = world; frame odom na origem do
mundo = mapa). A coluna fonte_pose diz qual foi usada; nas execucoes com as duas, a coluna
dif_odom_verdade_max_m mede a diferenca entre elas (confere a premissa das anteriores).

Por navegacao medida (runs.csv, medida = 1), tudo com a pose verdadeira:
- sucesso e tempo (tempo de simulacao entre o envio do objetivo e o fim da tarefa);
- distancia percorrida (soma dos deslocamentos entre esses instantes);
- maior afastamento do plano: maior distancia da pose ao plano global (/plan) vigente naquele
  instante (o ultimo publicado antes; o BT replaneja); e em relacao ao primeiro plano;
- contramao do trajeto executado: a mesma metrica dos experimentos
  (directional_cost_experiments.metrics.contra_length: comprimento em celulas com
  kappa > 0,5 e <e, u> < 0, celula de destino de cada passo) no campo do armazem
  (field_warehouse.yaml); e a contramao do primeiro plano, para comparar;
- erro final: distancia da pose final ao fim do primeiro plano (o objetivo).
Medida separada, so de localizacao: erro do AMCL = distancia entre /amcl_pose e a pose
verdadeira no mesmo instante (maior e medio).

Grava <dir>/metricas.csv e docs/evidencias/<evid>/<md> (padrao I7.0/referencia_gazebo.md).
Rodar com o workspace carregado (usa rosbag2_py).
"""
import argparse
import bisect
import csv
import math
import os
import sys

import numpy as np
import rosbag2_py
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, 'directional_cost_core'))
sys.path.insert(0, os.path.join(REPO, 'directional_cost_experiments'))
from directional_cost_core.directional_field import load_field  # noqa: E402
from directional_cost_experiments import metrics as M  # noqa: E402

MIN_STEP = 0.01   # m: amostra do /odom para o trajeto (descarta passos menores)


def read_bag(path):
    """Topicos do bag. Poses: (t_sim, (x, y)); /odom tambem guarda o tempo de recepcao.
    /gazebo/model_states: (t_sim, (x, y), z, inclinacao em graus) do modelo burger."""
    r = rosbag2_py.SequentialReader()
    r.open(rosbag2_py.StorageOptions(uri=path, storage_id='sqlite3'),
           rosbag2_py.ConverterOptions('cdr', 'cdr'))
    types = {t.name: t.type for t in r.get_all_topics_and_types()}
    out = {'/odom': [], '/plan': [], '/amcl_pose': [], '/cmd_vel': [], 'odom_tr': [], 'odom_zp': [],
           'truth_raw': [], 'topics': set(types)}
    while r.has_next():
        topic, data, tr = r.read_next()
        if topic == '/cmd_vel':
            out[topic].append(tr * 1e-9)   # tempo de gravacao (relogio), Twist nao tem cabecalho
            continue
        if topic not in ('/odom', '/plan', '/amcl_pose', '/gazebo/model_states'):
            continue
        msg = deserialize_message(data, get_message(types[topic]))
        if topic == '/gazebo/model_states':
            if 'burger' in msg.name:
                pz = msg.pose[msg.name.index('burger')]
                out['truth_raw'].append((tr * 1e-9, (pz.position.x, pz.position.y), pz.position.z,
                                         pitch_deg(pz.orientation)))
            continue
        t = msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9
        if topic == '/plan':
            out[topic].append((t, [(p.pose.position.x, p.pose.position.y) for p in msg.poses]))
        else:
            p = msg.pose.pose
            out[topic].append((t, (p.position.x, p.position.y)))
            if topic == '/odom':
                out['odom_tr'].append(tr * 1e-9)
                out['odom_zp'].append((p.position.z, pitch_deg(p.orientation)))
    return out


def pitch_deg(q):
    return math.degrees(math.asin(max(-1.0, min(1.0, 2 * (q.w * q.y - q.z * q.x)))))


def wall_to_sim(b, tw):
    """Converte tempo de relogio (recepcao no bag, ou carimbo de log) em tempo de simulacao,
    interpolando os pares (recepcao, carimbo) do /odom."""
    return np.interp(tw, b['odom_tr'], [t for t, _ in b['/odom']])


def truth(b):
    """(fonte, [(t_sim, (x, y), z, inclinacao)]): model_states se houver, senao /odom."""
    if b['truth_raw']:
        ts = wall_to_sim(b, [w for w, *_ in b['truth_raw']])
        return 'model_states', [(float(t), p, z, pt) for t, (_, p, z, pt) in zip(ts, b['truth_raw'])]
    return 'odom', [(t, p, z, pt) for (t, p), (z, pt) in zip(b['/odom'], b['odom_zp'])]


def pose_at(seq, t):
    """Pose (x, y) de seq [(t, (x, y), ...)] mais proxima do instante t."""
    ts = [s[0] for s in seq]
    k = bisect.bisect_left(ts, t)
    if k == len(ts) or (k > 0 and t - ts[k - 1] < ts[k] - t):
        k -= 1
    return seq[k]


def seg_dist(p, pts):
    a = np.asarray(pts[:-1])
    b = np.asarray(pts[1:])
    d = b - a
    L2 = np.maximum((d ** 2).sum(1), 1e-12)
    s = np.clip(((np.asarray(p) - a) * d).sum(1) / L2, 0, 1)
    q = a + s[:, None] * d
    return float(np.sqrt(((q - p) ** 2).sum(1)).min())


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--dir', default=os.path.join(REPO, 'experiments', 'results', 'ref_gazebo_i70', 'isolada'))
    ap.add_argument('--md', default='referencia_gazebo.md', help='nome do resumo em docs/evidencias/<evid>/')
    ap.add_argument('--evid', default='I7.0', help='pasta em docs/evidencias/ (padrao I7.0)')
    ap.add_argument('--titulo', default='isolada: um lancamento do Gazebo por navegacao, robo nascido na estacao de inicio')
    args = ap.parse_args()
    fld = load_field(os.path.join(REPO, 'directional_cost_bringup', 'config', 'field_warehouse.yaml'))
    cm = M.load_costmap(os.path.join(REPO, 'experiments', 'data', 'costmap_global_planning.yaml'))
    runs = [r for r in csv.DictReader(l for l in open(os.path.join(args.dir, 'runs.csv')) if not l.startswith('#'))]
    out = []
    for r in runs:
        if r['medida'] != '1':
            continue
        b = read_bag(os.path.join(args.dir, 'bags', r['run']))
        t0, t1 = float(r['t_inicio']), float(r['t_fim'])
        fonte, tru = truth(b)
        pose = [(t, p) for t, p, *_ in tru if t0 <= t <= t1]
        traj = [pose[0][1]]
        for _, p in pose[1:]:
            if math.dist(p, traj[-1]) >= MIN_STEP:
                traj.append(p)
        if traj[-1] != pose[-1][1]:
            traj.append(pose[-1][1])
        dist = sum(math.dist(pose[k][1], pose[k + 1][1]) for k in range(len(pose) - 1))
        plans = [(t, pts) for t, pts in b['/plan'] if len(pts) > 1]
        pt = [t for t, _ in plans]
        dev, dev_first = 0.0, 0.0
        for t, p in pose:
            k = bisect.bisect_right(pt, t) - 1
            if k >= 0:
                dev = max(dev, seg_dist(p, plans[k][1]))
            if plans:
                dev_first = max(dev_first, seg_dist(p, plans[0][1]))
        errs = [math.dist(p, pose_at(tru, t)[1]) for t, p in b['/amcl_pose'] if t0 <= t <= t1]
        dif_odom = math.nan
        if fonte == 'model_states':
            dif_odom = max(math.dist(p, pose_at(tru, t)[1]) for t, p in b['/odom'] if t0 <= t <= t1)
        cv = b['/cmd_vel']
        cmd_hz = (len(cv) - 1) / (cv[-1] - cv[0]) if len(cv) > 1 else math.nan
        gaps = max((cv[k + 1] - cv[k] for k in range(len(cv) - 1)), default=math.nan)
        goal_err = math.dist(pose[-1][1], plans[0][1][-1]) if plans else math.nan
        out.append(dict(run=r['run'], par=f'{r["start"]}->{r["goal"]}', rep=r['rep'], resultado=r['resultado'],
                        fonte_pose=fonte, tempo_s=float(r['duracao_sim_s']), distancia_m=dist,
                        afastamento_max_m=dev, afastamento_max_1o_plano_m=dev_first,
                        contramao_trajeto_m=M.contra_length(fld, traj),
                        contramao_1o_plano_m=M.contra_length(fld, plans[0][1]) if plans else math.nan,
                        custo_trajeto=M.directional_cost(fld, traj, cm),
                        comprimento_1o_plano_m=M.length(plans[0][1]) if plans else math.nan,
                        planos=len(plans), erro_final_m=goal_err,
                        erro_amcl_max_m=max(errs, default=math.nan),
                        erro_amcl_medio_m=float(np.mean(errs)) if errs else math.nan,
                        dif_odom_verdade_max_m=dif_odom,
                        cmd_vel_hz=cmd_hz, cmd_vel_maior_intervalo_s=gaps))
    with open(os.path.join(args.dir, 'metricas.csv'), 'w') as f:
        conf = ('referencia no Gazebo (I7.0), Smac original, campo desligado, MPPI' if args.evid == 'I7.0'
                else f'{args.evid}, {args.titulo}')
        f.write(f'# GERADO por experiments/scripts/gazebo_ref_metrics_i70.py: {conf}; trajeto = pose verdadeira (fonte_pose: /gazebo/model_states, ou '
                '/odom do Gazebo nos bags sem model_states); contramao e custo no campo do armazem (metrica dos '
                'experimentos); erro AMCL = /amcl_pose contra a pose verdadeira\n')
        w = csv.DictWriter(f, fieldnames=list(out[0]), lineterminator='\n')
        w.writeheader()
        for r in out:
            w.writerow({k: (repr(v) if isinstance(v, float) else v) for k, v in r.items()})

    def f3(v):
        return '-' if isinstance(v, float) and math.isnan(v) else f'{v:.3f}'
    titulo = 'Referencia no Gazebo (I7.0)' if args.evid == 'I7.0' else f'Navegacoes no Gazebo ({args.evid})'
    md = [f'# {titulo}', '',
          'Gerado por `experiments/scripts/gazebo_ref_metrics_i70.py` a partir dos rosbags de',
          ('`experiments/results/ref_gazebo_i70/<execucoes>/bags/`. Modo de navegacao completa, Smac 2D original (campo'
           if args.evid == 'I7.0' else '`<execucoes>/bags/`. Modo de navegacao completa; configuracao do planejador e do'),
          ('desligado), controlador MPPI sem critico novo. Tempo de simulacao.' if args.evid == 'I7.0'
           else 'MPPI na linha "Execucoes" abaixo. Tempo de simulacao.'), '',
          'Trajeto = pose verdadeira do robo. Fonte `model_states`: estado do modelo no Gazebo',
          '(`/gazebo/model_states`, gravado a partir de S3S1_2). Fonte `odom`: bags anteriores, sem o model_states;',
          'usa o `/odom` do plugin de tracao do Gazebo, que da a pose do mundo (a coluna "/odom - verdade" confere',
          'isso nas execucoes que tem as duas). Afastamento: maior distancia ao plano global vigente. Contramao:',
          'metrica dos experimentos no campo do armazem. Erro AMCL: `/amcl_pose` contra a pose verdadeira (medida so',
          'de localizacao).', '', f'Execucoes: `{os.path.relpath(args.dir, REPO)}` ({args.titulo}).', '',
          '| Par | Rep. | Resultado | Fonte da pose | Tempo (s) | Distancia (m) | Afastamento max. (m) | '
          'Contramao do trajeto (m) | Contramao do 1o plano (m) | Planos | Erro final (m) | '
          'Erro AMCL max. / medio (m) | /odom - verdade max. (m) | /cmd_vel (Hz) |',
          '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for r in out:
        md.append(f'| {r["par"]} | {r["rep"]} | {r["resultado"]} | {r["fonte_pose"]} | {r["tempo_s"]:.1f} | '
                  f'{r["distancia_m"]:.2f} | {r["afastamento_max_m"]:.3f} | {r["contramao_trajeto_m"]:.2f} | '
                  f'{r["contramao_1o_plano_m"]:.2f} | {r["planos"]} | {r["erro_final_m"]:.3f} | '
                  f'{r["erro_amcl_max_m"]:.3f} / {r["erro_amcl_medio_m"]:.3f} | {f3(r["dif_odom_verdade_max_m"])} | '
                  f'{r["cmd_vel_hz"]:.1f} |')
    md += ['', '## Por par', '', 'Medias sobre as execucoes com sucesso (tempo, distancia, afastamento, contramao);',
           'o erro AMCL e a media dos maximos de todas as execucoes do par.', '',
           '| Par | Sucessos | Tempo (s) | Distancia (m) | Afastamento max. (m) | Contramao do trajeto (m) | '
           'Erro AMCL max. (m) |', '|---|---|---|---|---|---|---|']
    for par in dict.fromkeys(r['par'] for r in out):
        g = [r for r in out if r['par'] == par]
        ok = [r for r in g if r['resultado'] == 'sucesso']

        def mean(k, rs):
            return f'{np.mean([r[k] for r in rs]):.{3 if "afast" in k or "erro" in k else (1 if k == "tempo_s" else 2)}f}' if rs else '-'
        md.append(f'| {par} | {len(ok)} de {len(g)} | {mean("tempo_s", ok)} | {mean("distancia_m", ok)} | '
                  f'{mean("afastamento_max_m", ok)} | {mean("contramao_trajeto_m", ok)} | {mean("erro_amcl_max_m", g)} |')
    md.append('')
    os.makedirs(os.path.join(REPO, 'docs', 'evidencias', args.evid), exist_ok=True)
    with open(os.path.join(REPO, 'docs', 'evidencias', args.evid, args.md), 'w') as f:
        f.write('\n'.join(md))
    print('\n'.join(md))


if __name__ == '__main__':
    main()
