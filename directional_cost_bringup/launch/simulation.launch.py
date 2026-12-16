"""Gazebo Classic (armazem) + Nav2 com SmacPlanner2D + RViz para o TurtleBot3 Burger.

O mundo, o mapa e as estacoes sao gerados por scripts/generate_world.py a partir de
config/warehouse_spec.yaml. O robo nasce na estacao "start_station" (padrao S1) e a
pose inicial do AMCL e a mesma.
"""

import os
import tempfile

import yaml
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (DeclareLaunchArgument, IncludeLaunchDescription,
                            OpaqueFunction, SetEnvironmentVariable)
from launch.conditions import IfCondition, UnlessCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

TURTLEBOT3_MODEL = 'burger'


def load_station(stations_file, name):
    with open(stations_file) as f:
        stations = {s['name']: s for s in yaml.safe_load(f)['stations']}
    if name not in stations:
        raise RuntimeError(
            f'estacao "{name}" nao existe em {stations_file}; opcoes: {sorted(stations)}')
    return stations[name]


# Sondas (I7.1): uma antes de tudo e uma depois de cada critico do MPPI.
def with_probes(critics, follow, probe_file):
    out = ['CostProbe0']
    follow['CostProbe0'] = {'enabled': True, 'label': 'inicio', 'file': probe_file}
    for k, c in enumerate(critics, start=1):
        out += [c, f'CostProbe{k}']
        follow[f'CostProbe{k}'] = {'enabled': True, 'label': c}
    if len(critics) > 9:
        raise RuntimeError('mppi_probe_file: ha so 10 sondas (CostProbe0..9)')
    return out


def params_with_initial_pose(params_file, station, directional_field=None, field_file=None,
                             mppi_directional=False, mppi_probe_file=''):
    """Copia o arquivo de parametros com a pose inicial do AMCL igual a estacao.

    directional_field: se dado, liga o custo direcional do planejador GridBased
    (directional_cost.enabled = true) com esse arquivo de campo.
    field_file: arquivo do campo dado ao DirectionalCritic do MPPI (se ele estiver na
    configuracao); mppi_directional liga o critico; mppi_probe_file poe as sondas
    CostProbe entre os criticos, gravando nesse CSV (so para medir).
    """
    with open(params_file) as f:
        params = yaml.safe_load(f)
    if directional_field:
        grid = params['planner_server']['ros__parameters']['GridBased']
        grid['directional_cost'] = {'enabled': True, 'field_file': directional_field}
    follow = params.get('controller_server', {}).get('ros__parameters', {}).get('FollowPath', {})
    if 'DirectionalCritic' in follow:
        follow['DirectionalCritic']['field_file'] = field_file or ''
        if mppi_directional:
            follow['DirectionalCritic']['enabled'] = True
    elif mppi_directional:
        raise RuntimeError('mppi_directional:=true, mas o FollowPath nao tem DirectionalCritic')
    if mppi_probe_file:
        follow['critics'] = with_probes(follow['critics'], follow, mppi_probe_file)
    amcl = params.setdefault('amcl', {}).setdefault('ros__parameters', {})
    amcl['set_initial_pose'] = True
    amcl['initial_pose'] = {'x': float(station['x']), 'y': float(station['y']),
                            'z': 0.0, 'yaw': float(station['yaw'])}
    out = tempfile.NamedTemporaryFile(
        'w', prefix='nav2_params_', suffix='.yaml', delete=False)
    yaml.safe_dump(params, out, sort_keys=False)
    out.close()
    return out.name


def robot_and_nav2(context):
    nav2_bringup_dir = get_package_share_directory('nav2_bringup')
    tb3_gazebo_dir = get_package_share_directory('turtlebot3_gazebo')

    station = load_station(LaunchConfiguration('stations_file').perform(context),
                           LaunchConfiguration('start_station').perform(context))
    use_sim_time = LaunchConfiguration('use_sim_time')

    spawn = Node(
        package='gazebo_ros', executable='spawn_entity.py', output='screen',
        arguments=[
            '-entity', TURTLEBOT3_MODEL,
            '-file', os.path.join(tb3_gazebo_dir, 'models',
                                  'turtlebot3_' + TURTLEBOT3_MODEL, 'model.sdf'),
            '-x', str(station['x']), '-y', str(station['y']), '-z', '0.01',
            '-Y', str(station['yaw']),
        ])

    robot_state_publisher = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(tb3_gazebo_dir, 'launch', 'robot_state_publisher.launch.py')),
        launch_arguments={'use_sim_time': use_sim_time}.items())

    params_file = LaunchConfiguration('params_file').perform(context)
    if not params_file:
        planning = LaunchConfiguration('planning_mode').perform(context).lower() == 'true'
        params_file = os.path.join(
            get_package_share_directory('directional_cost_bringup'), 'config',
            'nav2_params_burger_planning.yaml' if planning else 'nav2_params_burger.yaml')
    directional = LaunchConfiguration('directional_cost').perform(context).lower() == 'true'
    field_file = os.path.abspath(LaunchConfiguration('field_file').perform(context))
    mppi_directional = LaunchConfiguration('mppi_directional').perform(context).lower() == 'true'
    probe_file = LaunchConfiguration('mppi_probe_file').perform(context)
    params_file = params_with_initial_pose(
        params_file, station, field_file if directional else None, field_file,
        mppi_directional, os.path.abspath(probe_file) if probe_file else '')

    nav2 = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(nav2_bringup_dir, 'launch', 'bringup_launch.py')),
        launch_arguments={
            'map': LaunchConfiguration('map'),
            'use_sim_time': use_sim_time,
            'params_file': params_file,
            'autostart': 'true',
        }.items(),
        condition=IfCondition(LaunchConfiguration('use_nav2')))

    rviz = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(nav2_bringup_dir, 'launch', 'rviz_launch.py')),
        launch_arguments={'rviz_config': LaunchConfiguration('rviz_config')}.items(),
        condition=IfCondition(LaunchConfiguration('use_rviz')))

    field_visualizer = Node(
        package='directional_cost_ros', executable='field_visualizer', name='field_visualizer',
        output='screen',
        parameters=[{'field_file': LaunchConfiguration('field_file'), 'use_sim_time': use_sim_time}],
        condition=IfCondition(LaunchConfiguration('show_field')))

    return [robot_state_publisher, spawn, nav2, rviz, field_visualizer]


def generate_launch_description():
    # Os launch files do turtlebot3 leem TURTLEBOT3_MODEL de os.environ ao serem carregados.
    os.environ['TURTLEBOT3_MODEL'] = TURTLEBOT3_MODEL

    bringup_dir = get_package_share_directory('directional_cost_bringup')
    gazebo_ros_dir = get_package_share_directory('gazebo_ros')

    declare_args = [
        DeclareLaunchArgument('use_sim_time', default_value='true'),
        DeclareLaunchArgument(
            'world', default_value=os.path.join(bringup_dir, 'worlds', 'warehouse.world'),
            description='Mundo do Gazebo'),
        DeclareLaunchArgument(
            'map', default_value=os.path.join(bringup_dir, 'maps', 'warehouse.yaml'),
            description='Mapa usado pelo map_server'),
        DeclareLaunchArgument(
            'stations_file',
            default_value=os.path.join(bringup_dir, 'config', 'stations.yaml'),
            description='Estacoes geradas a partir da especificacao'),
        DeclareLaunchArgument(
            'start_station', default_value='S1',
            description='Estacao onde o robo nasce (e pose inicial do AMCL)'),
        DeclareLaunchArgument(
            'planning_mode', default_value='false',
            description='true: costmap global so com static_layer e inflation_layer '
                        '(config/nav2_params_burger_planning.yaml)'),
        DeclareLaunchArgument(
            'params_file', default_value='',
            description='Arquivo de parametros do Nav2; vazio = nav2_params_burger.yaml, '
                        'ou a variante de planejamento se planning_mode:=true'),
        DeclareLaunchArgument('headless', default_value='false',
                              description='true: nao abre a interface do Gazebo'),
        DeclareLaunchArgument('use_rviz', default_value='true'),
        DeclareLaunchArgument(
            'rviz_config', default_value=os.path.join(bringup_dir, 'rviz', 'warehouse.rviz'),
            description='Configuracao do RViz (vista de cima do armazem)'),
        DeclareLaunchArgument('use_nav2', default_value='true',
                              description='false: so Gazebo e robo (para teleop)'),
        DeclareLaunchArgument(
            'directional_cost', default_value='false',
            description='true: liga o custo direcional do Smac 2D (GridBased) com o field_file'),
        DeclareLaunchArgument(
            'mppi_directional', default_value='false',
            description='true: liga o DirectionalCritic do MPPI (FollowPath) com o field_file'),
        DeclareLaunchArgument(
            'mppi_probe_file', default_value='',
            description='CSV: poe as sondas CostProbe entre os criticos do MPPI (so para medir)'),
        DeclareLaunchArgument(
            'show_field', default_value='false',
            description='true: sobe o field_visualizer (setas do campo e q no RViz)'),
        DeclareLaunchArgument(
            'field_file',
            default_value=os.path.join(bringup_dir, 'config', 'field_warehouse.yaml'),
            description='Arquivo do campo direcional (gerado por scripts/generate_field.py)'),
    ]

    gzserver = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(gazebo_ros_dir, 'launch', 'gzserver.launch.py')),
        launch_arguments={'world': LaunchConfiguration('world')}.items())

    gzclient = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(gazebo_ros_dir, 'launch', 'gzclient.launch.py')),
        condition=UnlessCondition(LaunchConfiguration('headless')))

    return LaunchDescription([
        SetEnvironmentVariable('TURTLEBOT3_MODEL', TURTLEBOT3_MODEL),
        *declare_args,
        gzserver,
        gzclient,
        OpaqueFunction(function=robot_and_nav2),
    ])
