#!/usr/bin/env python3
"""I7.0: referencia no Gazebo (Smac original, campo desligado, MPPI sem critico novo).

Com a simulacao no modo de navegacao completa rodando (robo nascido em S1), navega em
sequencia, com NavigateToPose (BasicNavigator):
    S1->S3, S3->S1 (3 vezes cada, alternando), S1->S2 (so traslado), S2->S4, S4->S2 (3 vezes
    cada, alternando)
("encadeada"; foi a primeira tentativa, ver P32 do diario), ou, com --pair e --rep, uma so
navegacao, com o robo nascido na estacao de inicio ("isolada": um lancamento por execucao,
usado na referencia; gazebo_ref_isolada_i70.sh). Grava um rosbag por navegacao (ros2 bag record) com /odom, /amcl_pose, /plan, /cmd_vel, /tf
e /tf_static, e /gazebo/model_states (pose verdadeira). Grava <out>/runs.csv com o resultado e os tempos (tempo de simulacao) de cada
navegacao. As metricas saem dos rosbags (gazebo_ref_metrics_i70.py).

Uso (workspace carregado):
    ros2 launch directional_cost_bringup simulation.launch.py headless:=true use_rviz:=false
    python3 experiments/scripts/gazebo_ref_i70.py --out experiments/results/ref_gazebo_i70
"""
import argparse
import csv
import math
import os
import signal
import subprocess
import sys
import time

import rclpy
import yaml
from geometry_msgs.msg import PoseStamped
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult
from rclpy.parameter import Parameter
from rclpy.time import Time

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
# /gazebo/model_states (pose verdadeira, 20 Hz) entrou depois de S1S3_2: as execucoes anteriores
# nao tem a pose verdadeira no bag (diario P34). /scan e os costmaps (local 2 Hz, global 1 Hz,
# sempre completos) entraram a partir de S3S1_2, para localizar obstaculos fantasmas nas falhas.
TOPICS = ['/odom', '/amcl_pose', '/plan', '/cmd_vel', '/tf', '/tf_static', '/gazebo/model_states',
          '/scan', '/local_costmap/costmap', '/global_costmap/costmap']
TIMEOUT_S = 600.0   # tempo de relogio por navegacao


def pose(nav, s):
    p = PoseStamped()
    p.header.frame_id = 'map'
    p.header.stamp = nav.get_clock().now().to_msg()
    p.pose.position.x, p.pose.position.y = float(s['x']), float(s['y'])
    yaw = math.radians(s['yaw_deg'])
    p.pose.orientation.z, p.pose.orientation.w = math.sin(yaw / 2), math.cos(yaw / 2)
    return p


def sequence(reps):
    seq = []
    for k in range(reps):
        seq += [('S1', 'S3', k + 1, True), ('S3', 'S1', k + 1, True)]
    seq.append(('S1', 'S2', 0, False))
    for k in range(reps):
        seq += [('S2', 'S4', k + 1, True), ('S4', 'S2', k + 1, True)]
    return seq


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--out', required=True)
    ap.add_argument('--reps', type=int, default=3)
    ap.add_argument('--pair', help='so esta navegacao, ex. S2S4 (robo ja na estacao de inicio)')
    ap.add_argument('--rep', type=int, default=1)
    ap.add_argument('--spec', default=os.path.join(REPO, 'directional_cost_bringup', 'config', 'warehouse_spec.yaml'))
    args = ap.parse_args()
    st = {s['name']: s for s in yaml.safe_load(open(args.spec))['stations']}
    bags = os.path.join(args.out, 'bags')
    os.makedirs(bags, exist_ok=True)
    rclpy.init()
    nav = BasicNavigator()
    nav.set_parameters([Parameter('use_sim_time', Parameter.Type.BOOL, True)])
    if args.pair:
        # E8 (diario P38): se o /amcl_pose nao chega a tempo, o waitUntilNav2Active publica
        # nav.initial_pose em /initialpose, que por padrao e (0, 0, 0) e leva o AMCL para fora do
        # mapa. Aqui ele passa a ser a estacao de inicio (a mesma do set_initial_pose do AMCL).
        nav.initial_pose = pose(nav, st[args.pair[:2]])
        nav.initial_pose.header.stamp = Time().to_msg()
    nav.waitUntilNav2Active()
    runs_csv = os.path.join(args.out, 'runs.csv')
    rows = []
    if args.pair and os.path.exists(runs_csv):
        rows = [r for r in csv.DictReader(line for line in open(runs_csv) if not line.startswith('#'))]
    seq = [(args.pair[:2], args.pair[2:], args.rep, True)] if args.pair else sequence(args.reps)
    for i, (a, b, rep, measured) in enumerate(seq):
        run = (f'{a}{b}_{rep}' if args.pair else f'{i:02d}_{a}{b}' + (f'_{rep}' if measured else '_traslado'))
        bag = subprocess.Popen(['ros2', 'bag', 'record', '-o', os.path.join(bags, run)] + TOPICS,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        time.sleep(3.0)
        t0, w0 = nav.get_clock().now().nanoseconds * 1e-9, time.time()
        nav.goToPose(pose(nav, st[b]))
        timed_out = False
        while not nav.isTaskComplete():
            if time.time() - w0 > TIMEOUT_S:
                nav.cancelTask()
                timed_out = True
                break
            time.sleep(0.1)
        res = nav.getResult()
        t1, w1 = nav.get_clock().now().nanoseconds * 1e-9, time.time()
        time.sleep(1.0)
        os.killpg(bag.pid, signal.SIGINT)
        bag.wait(timeout=30)
        result = 'timeout' if timed_out else {TaskResult.SUCCEEDED: 'sucesso', TaskResult.CANCELED: 'cancelado',
                                              TaskResult.FAILED: 'falha'}.get(res, str(res))
        rows.append(dict(run=run, start=a, goal=b, rep=rep, medida=int(measured), resultado=result,
                         t_inicio=f'{t0:.3f}', t_fim=f'{t1:.3f}', duracao_sim_s=f'{t1 - t0:.3f}',
                         duracao_relogio_s=f'{w1 - w0:.1f}'))
        print(f'{run}: {result}, {t1 - t0:.1f} s (simulacao), {w1 - w0:.1f} s (relogio)', flush=True)
        with open(runs_csv, 'w') as f:
            f.write('# GERADO por experiments/scripts/gazebo_ref_i70.py: navegacoes da referencia no Gazebo (I7.0); '
                    'tempos de simulacao (s) entre o envio do objetivo e o fim da tarefa\n')
            w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
            w.writeheader()
            w.writerows(rows)
    rclpy.shutdown()
    return 0


if __name__ == '__main__':
    sys.exit(main())
