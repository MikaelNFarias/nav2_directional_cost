from glob import glob
import os

from setuptools import setup

package_name = 'directional_cost_bringup'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml') + glob('config/*.bin')),
        (os.path.join('share', package_name, 'worlds'), glob('worlds/*.world')),
        (os.path.join('share', package_name, 'maps'), glob('maps/*')),
        (os.path.join('share', package_name, 'rviz'), glob('rviz/*.rviz')),
        (os.path.join('lib', package_name), ['scripts/generate_world.py', 'scripts/make_planning_params.py',
                                                 'scripts/publish_stations.py', 'scripts/generate_field.py',
                                                 'scripts/plot_corridor_field.py', 'scripts/plot_ramp_slope.py',
                                                 'scripts/plot_ring_field.py']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Mikael das Neves Farias',
    maintainer_email='mikael.n.farias@gmail.com',
    description='Launch e parametros do Nav2 (SmacPlanner2D) para o TurtleBot3 Burger.',
    license='Apache-2.0',
    tests_require=['pytest'],
    entry_points={'console_scripts': []},
)
