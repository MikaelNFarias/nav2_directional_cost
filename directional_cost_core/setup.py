from setuptools import find_packages, setup

package_name = 'directional_cost_core'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['tests']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools', 'numpy', 'pyyaml'],
    zip_safe=True,
    maintainer='Mikael das Neves Farias',
    maintainer_email='mikael.n.farias@gmail.com',
    description='Nucleo do custo direcional (metrica de Randers) em Python puro.',
    license='Apache-2.0',
    tests_require=['pytest'],
)
