#!/usr/bin/env python3
"""Pede ao Nav2 em execucao (ComputePathToPose, planner GridBased) os planos entre as
estacoes S1-S4 (12 pares ordenados, inicio explicito) e grava os caminhos em JSON, para
conferir a ferramenta offline (I6.1).

Uso (simulacao no modo planejamento rodando, workspace carregado):
    python3 experiments/scripts/live_station_plans.py \
        --out experiments/reference/smac2d_original/nav2_live_station_plans.json
"""
import argparse
import json
import math
import os
import sys

import rclpy
import yaml
from geometry_msgs.msg import PoseStamped
from nav2_simple_commander.robot_navigator import BasicNavigator

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))


def pose(s):
    p = PoseStamped()
    p.header.frame_id = 'map'
    p.pose.position.x, p.pose.position.y = float(s['x']), float(s['y'])
    yaw = math.radians(s['yaw_deg'])
    p.pose.orientation.z, p.pose.orientation.w = math.sin(yaw / 2), math.cos(yaw / 2)
    return p


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--spec', default=os.path.join(REPO, 'directional_cost_bringup', 'config', 'warehouse_spec.yaml'))
    ap.add_argument('--out', required=True)
    args = ap.parse_args()
    with open(args.spec) as f:
        st = {s['name']: s for s in yaml.safe_load(f)['stations']}
    rclpy.init()
    nav = BasicNavigator()
    nav.waitUntilNav2Active()
    out = []
    for a in sorted(st):
        for b in sorted(st):
            if a == b:
                continue
            path = nav.getPath(pose(st[a]), pose(st[b]), planner_id='GridBased', use_start=True)
            pts = [[q.pose.position.x, q.pose.position.y] for q in path.poses] if path else []
            L = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
            print(f'{a} -> {b}: {len(pts)} poses, {L:.3f} m')
            out.append({'pair': f'{a}{b}', 'start': [st[a]['x'], st[a]['y']], 'goal': [st[b]['x'], st[b]['y']],
                        'poses': pts})
    rclpy.shutdown()
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, 'w') as f:
        json.dump(out, f)
    return 0


if __name__ == '__main__':
    sys.exit(main())
