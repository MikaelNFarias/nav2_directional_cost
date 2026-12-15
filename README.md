# nav2_directional_cost

Trabalho de conclusão de curso: estudo de um custo direcional no planejador
global do Nav2 (ROS 2 Humble), a partir de uma cópia local do
`nav2_smac_planner`. O robô de testes é o TurtleBot3 Burger no Gazebo Classic.

## Pacotes

| Pacote | Descrição |
|---|---|
| `nav2_smac_planner` | Cópia do planejador Smac do Nav2, que será modificada neste trabalho. |
| `directional_cost_bringup` | Parâmetros do Nav2 para o Burger e launch da simulação (Gazebo + Nav2 + RViz). |

## Origem do `nav2_smac_planner`

- Repositório: <https://github.com/ros-navigation/navigation2>
- Ramo: `humble`
- Commit: `3c3db59d6969d8ecee8e68468693d006397f4a0c` (2026-06-03)
- Versão do pacote: `1.1.20`
- Licença: Apache-2.0. O texto completo está em
  `nav2_smac_planner/LICENSE-Apache-2.0`, e o aviso de licença do repositório
  original em `nav2_smac_planner/LICENSE`.

## Dependências (apt)

```bash
sudo apt install ros-humble-navigation2 ros-humble-nav2-bringup \
  ros-humble-turtlebot3 ros-humble-turtlebot3-simulations ros-humble-turtlebot3-gazebo
```

## Compilação

O repositório fica em `src/` de um workspace colcon:

```bash
cd ~/tcc_ws   # raiz do workspace
source /opt/ros/humble/setup.bash
colcon build --symlink-install
source install/setup.bash
```

Para confirmar que o ROS usa a cópia do workspace, e não a de `/opt/ros/humble`:

```bash
ros2 pkg prefix nav2_smac_planner
```

## Simulação

```bash
export TURTLEBOT3_MODEL=burger
ros2 launch directional_cost_bringup simulation.launch.py
```

No RViz, use **2D Pose Estimate** para dar a pose inicial e **Nav2 Goal** para
enviar um objetivo.
