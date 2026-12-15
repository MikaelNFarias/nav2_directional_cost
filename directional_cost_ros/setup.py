from setuptools import find_packages, setup

package_name = 'directional_cost_ros'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Mikael das Neves Farias',
    maintainer_email='mikael.n.farias@gmail.com',
    description='Nos ROS 2 do custo direcional: visualizacao do campo no RViz.',
    license='Apache-2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'field_visualizer = directional_cost_ros.field_visualizer:main',
        ],
    },
)
