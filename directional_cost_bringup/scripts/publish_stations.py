#!/usr/bin/env python3
"""Publica as estacoes (config/stations.yaml) como marcadores para o RViz.

Topico /stations_markers (visualization_msgs/MarkerArray, transient local): para
cada estacao, um disco, uma seta com a orientacao e o nome. Uso:
  ros2 run directional_cost_bringup publish_stations.py [--ros-args -p stations_file:=...]
"""
import math
import os

import rclpy
import yaml
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile
from visualization_msgs.msg import Marker, MarkerArray

PKG_DIR = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))


def main():
    rclpy.init()
    node = Node('publish_stations')
    default = os.path.join(PKG_DIR, 'config', 'stations.yaml')
    try:
        from ament_index_python.packages import get_package_share_directory
        default = os.path.join(get_package_share_directory('directional_cost_bringup'),
                               'config', 'stations.yaml')
    except Exception:
        pass
    path = node.declare_parameter('stations_file', default).value
    stations = yaml.safe_load(open(path))['stations']
    qos = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
    pub = node.create_publisher(MarkerArray, '/stations_markers', qos)
    out = MarkerArray()
    for i, s in enumerate(stations):
        x, y, yaw = float(s['x']), float(s['y']), float(s['yaw'])
        disc = Marker(ns='estacoes', id=3 * i, type=Marker.CYLINDER, action=Marker.ADD)
        disc.pose.position.x, disc.pose.position.y, disc.pose.position.z = x, y, 0.02
        disc.pose.orientation.w = 1.0
        disc.scale.x = disc.scale.y = 0.30
        disc.scale.z = 0.02
        disc.color.r, disc.color.a = 0.85, 1.0
        arrow = Marker(ns='estacoes', id=3 * i + 1, type=Marker.ARROW, action=Marker.ADD)
        arrow.pose.position.x, arrow.pose.position.y, arrow.pose.position.z = x, y, 0.04
        arrow.pose.orientation.z, arrow.pose.orientation.w = math.sin(yaw / 2), math.cos(yaw / 2)
        arrow.scale.x, arrow.scale.y, arrow.scale.z = 0.35, 0.06, 0.06
        arrow.color.r, arrow.color.g, arrow.color.b, arrow.color.a = 0.5, 0.0, 0.0, 1.0
        text = Marker(ns='estacoes', id=3 * i + 2, type=Marker.TEXT_VIEW_FACING, action=Marker.ADD)
        text.pose.position.x, text.pose.position.y, text.pose.position.z = x, y + 0.38, 0.1
        text.pose.orientation.w = 1.0
        text.scale.z = 0.35
        text.color.a = 1.0          # preto
        text.text = s['name']
        for m in (disc, arrow, text):
            m.header.frame_id = 'map'
            out.markers.append(m)
    pub.publish(out)
    node.get_logger().info(f'{len(stations)} estacoes publicadas em /stations_markers')
    rclpy.spin(node)


if __name__ == '__main__':
    main()
