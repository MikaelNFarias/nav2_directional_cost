"""No field_visualizer: carrega o arquivo do campo direcional e o publica para o RViz.

Topicos (QoS reliable + transient_local, profundidade 1: o RViz recebe a ultima
mensagem mesmo se abrir depois):
- /directional_field/arrows (visualization_msgs/MarkerArray): setas kappa*e dos
  corredores (namespace "corredores") e setas de grad_h nas rampas (namespace "rampas"),
  em outra cor;
- /directional_field/q (nav_msgs/OccupancyGrid): razao de assimetria q da metrica
  combinada com c0 = 1, escalada para 0-100 (100 = q_full_scale); celulas steep = -1.

Parametros: field_file (.yaml do campo; vazio = config/field_warehouse.yaml do
directional_cost_bringup), frame_id, arrow_spacing, kappa_min, arrow_length, c0,
q_full_scale.
"""
import os

import rclpy
from geometry_msgs.msg import Point
from nav_msgs.msg import OccupancyGrid
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, HistoryPolicy, QoSProfile, ReliabilityPolicy
from std_msgs.msg import ColorRGBA
from visualization_msgs.msg import Marker, MarkerArray

from directional_cost_core.directional_field import load_field
from directional_cost_ros.field_visuals import corridor_arrows, q_grid, slope_arrows

CORRIDOR_COLOR = (0.05, 0.35, 0.05, 1.0)      # verde escuro
RAMP_COLOR = (1.0, 0.45, 0.0, 1.0)            # laranja


def default_field_file():
    try:
        from ament_index_python.packages import get_package_share_directory
        return os.path.join(get_package_share_directory('directional_cost_bringup'),
                            'config', 'field_warehouse.yaml')
    except Exception:  # noqa: BLE001 - pacote do bringup ausente
        return ''


def arrow_marker(ns, mid, frame_id, x, y, dx, dy, z, color, shaft):
    m = Marker()
    m.header.frame_id = frame_id
    m.ns = ns
    m.id = mid
    m.type = Marker.ARROW
    m.action = Marker.ADD
    m.pose.orientation.w = 1.0
    m.points = [Point(x=x - dx / 2, y=y - dy / 2, z=z), Point(x=x + dx / 2, y=y + dy / 2, z=z)]
    m.scale.x = shaft                 # diametro da haste
    m.scale.y = 2.5 * shaft           # diametro da ponta
    m.scale.z = 3.0 * shaft           # comprimento da ponta
    m.color = ColorRGBA(r=color[0], g=color[1], b=color[2], a=color[3])
    return m


class FieldVisualizer(Node):
    def __init__(self):
        super().__init__('field_visualizer')
        self.declare_parameter('field_file', '')
        self.declare_parameter('frame_id', 'map')
        self.declare_parameter('arrow_spacing', 0.25)
        self.declare_parameter('kappa_min', 0.05)
        self.declare_parameter('arrow_length', 0.2)
        self.declare_parameter('c0', 1.0)
        self.declare_parameter('q_full_scale', 1.0)

        path = self.get_parameter('field_file').value or default_field_file()
        if not path or not os.path.isfile(path):
            raise RuntimeError(f'arquivo do campo nao encontrado: {path!r} (parametro field_file)')
        frame = self.get_parameter('frame_id').value
        spacing = float(self.get_parameter('arrow_spacing').value)
        length = float(self.get_parameter('arrow_length').value)
        c0 = float(self.get_parameter('c0').value)
        q_scale = float(self.get_parameter('q_full_scale').value)

        fld = load_field(path)
        g = fld.grid
        qos = QoSProfile(depth=1, history=HistoryPolicy.KEEP_LAST,
                         reliability=ReliabilityPolicy.RELIABLE,
                         durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.arrows_pub = self.create_publisher(MarkerArray, '/directional_field/arrows', qos)
        self.q_pub = self.create_publisher(OccupancyGrid, '/directional_field/q', qos)

        corr = corridor_arrows(fld, spacing, float(self.get_parameter('kappa_min').value), length)
        ramp = slope_arrows(fld, spacing, length)
        arr = MarkerArray()
        clear = Marker()
        clear.header.frame_id = frame
        clear.action = Marker.DELETEALL
        arr.markers.append(clear)
        shaft = 0.025 * length / 0.2
        for k, a in enumerate(corr):
            arr.markers.append(arrow_marker('corredores', k, frame, *a, 0.02, CORRIDOR_COLOR, shaft))
        for k, a in enumerate(ramp):
            arr.markers.append(arrow_marker('rampas', k, frame, *a, 0.03, RAMP_COLOR, shaft))

        values, report = q_grid(fld, c0, q_scale)
        grid = OccupancyGrid()
        grid.header.frame_id = frame
        grid.info.resolution = g.resolution
        grid.info.width = g.width
        grid.info.height = g.height
        grid.info.origin.position.x = g.origin_x
        grid.info.origin.position.y = g.origin_y
        grid.info.origin.orientation.w = 1.0
        grid.data = values.ravel().tolist()          # linha 0 = menor y, como o costmap

        self.arrows_pub.publish(arr)
        self.q_pub.publish(grid)
        self.get_logger().info(
            f'campo {path}: {g.width} x {g.height} celulas de {g.resolution} m; '
            f'{len(corr)} setas de corredor e {len(ramp)} de rampa; q com c0 = {c0:g}: '
            f'maximo {report.q_max:.3f}, escala 0-100 = q 0-{q_scale:g}')


def main(args=None):
    rclpy.init(args=args)
    node = None
    try:
        node = FieldVisualizer()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if node is not None:
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
