# nav2_directional_cost

Trabalho de conclusão de curso: estudo de um custo direcional no planejador
global do Nav2 (ROS 2 Humble), a partir de uma cópia local do
`nav2_smac_planner`. O robô de testes é o TurtleBot3 Burger no Gazebo Classic.

## Pacotes

| Pacote | Descrição |
|---|---|
| `nav2_smac_planner` | Cópia do planejador Smac do Nav2 com o custo direcional no SmacPlanner2D (I6.2), desligado por padrão; ver "Custo direcional no Smac 2D". |
| `directional_cost_core` | Custo direcional de Randers, C(u) = sqrt(uᵀMu) + ⟨ω, u⟩ (Seção 4.2), razão de assimetria q, boa formação e limite inferior do custo (Seção 4.7), custo de base a partir do mapa de custo e métrica do corredor na forma normalizada (Seção 4.4) e métrica da rampa, com energia e risco de tombamento (Seção 4.5), métrica combinada de corredor e rampa na mesma célula (Seção 4.6), leitura do arquivo de regras, campo dos corredores, κ e e por célula (Seção 4.6, passos 1 a 3), perfil das rampas da especificação com a inclinação ∇h e as células íngremes na grade (Seções 4.5 e 4.6), e campo completo com validação da métrica e gravação e leitura do arquivo do campo (Seção 4.6), em Python puro com numpy; importável sem o ROS. |
| `directional_cost_cpp` | Biblioteca C++17 só de cabeçalhos, equivalente ao núcleo em Python: leitura do arquivo do campo (`field.hpp`, cinco canais por célula ou por ponto, campo zero fora da grade), métrica combinada, custo de Randers, q e limite inferior (`metric.hpp`), e `edge_cost`, o custo de um trecho avaliado na célula de destino, a mesma de onde o Smac lê o costmap (Seção 4.1). Usa só yaml-cpp, sem ROS, e não aloca memória nas funções de custo. |
| `directional_cost_ros` | Nós ROS 2 do custo direcional. Por enquanto, o `field_visualizer`, que lê o arquivo do campo e publica as setas κ·e e ∇h (`/directional_field/arrows`) e o q com c0 = 1 (`/directional_field/q`) para o RViz. |
| `directional_cost_bringup` | Especificação e gerador do armazém, parâmetros do Nav2 para o Burger e launch da simulação (Gazebo + Nav2 + RViz). |
| `directional_cost_experiments` | Ferramentas dos experimentos: o `smac2d_offline`, que roda a busca do SmacPlanner2D (a mesma `libnav2_smac_planner_2d.so` do plugin) sobre um costmap gravado, fora da pilha do Nav2; o módulo de métricas dos planos (`metrics.py`) e o executor de experimentos (`run_experiment`), em Python. |

## Testes do núcleo do custo

Pelo colcon:

```bash
colcon build --symlink-install --packages-select directional_cost_core
colcon test --packages-select directional_cost_core
colcon test-result --verbose --test-result-base build/directional_cost_core
```

Ou sem o ROS, de dentro de `directional_cost_core/`:

```bash
PYTHONPATH=. python3 -m pytest tests/
```

## Testes da biblioteca C++

```bash
colcon build --symlink-install --packages-select directional_cost_cpp
colcon test --packages-select directional_cost_cpp
colcon test-result --verbose --test-result-base build/directional_cost_cpp
```

O teste `Golden` compara o C++ com o núcleo Python em 30 000 casos (desde o I6.5):
10 000 casos aleatórios da métrica combinada, com a penalidade da linha central
(γ·b > 0 em 4 775); 10 000 arestas sobre o `field_warehouse` da versão 1, sem
penalidade (congelado em `test/data/field_warehouse_v1` no I6.6, quando o do
repositório passou para a versão 2); e 10 000 arestas sobre `test/data/field_warehouse_v2` (o armazém gerado
com γ = 0,5, só para o teste), 3 717 delas com b > 0 na célula de destino. O maior
erro é 1,5e-14. As referências ficam em `directional_cost_cpp/test/data/` e são
geradas com semente fixa.
Depois de mudar o núcleo ou o campo, gere de novo:

```bash
python3 directional_cost_core/scripts/make_golden.py
```

Para usar em outro pacote: `find_package(directional_cost_cpp REQUIRED)` e
`target_link_libraries(alvo directional_cost_cpp::directional_cost_cpp)`.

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

## Armazém dos experimentos

Toda a geometria vem de uma especificação única,
`directional_cost_bringup/config/warehouse_spec.yaml`, em metros, com origem
(0, 0) no canto inferior esquerdo, x para leste e y para norte:

- salão de 15 x 8 m, duas estantes (x 3–11), dois paletes e quatro estações nos
  cantos (S1 e S2 a oeste, S3 e S4 a leste);
- corredores A (1,4 m, mão única +x), B (2,0 m, mão dupla) e C (1,4 m, mão
  única −x), que ficam na especificação para as regras direcionais;
- lombada no corredor C e rampa na área leste, com perfil trapezoidal (ângulos
  e altura são parâmetros) e quinas trocadas por concordâncias de inclinação
  gradual (`transition_length`, `ramp_surface.transition_segments`);
- guarda-corpos de 0,30 m nas laterais das rampas (`guardrails`), para que o
  acesso seja só pelas pontas e o LiDAR, a cerca de 0,17 m, os enxergue. Um
  guarda-corpo que cairia inteiro dentro de uma parede ou estante é omitido (caso
  da lombada, que ocupa o corredor C inteiro);
- rampa leste centrada na área leste, com passagens de 1,30 m dos dois lados.

Depois de mudar a especificação, gere de novo o mundo, o mapa e as estações:

```bash
python3 directional_cost_bringup/scripts/generate_world.py
# ou, com o workspace compilado: ros2 run directional_cost_bringup generate_world.py
```

O gerador escreve `worlds/warehouse.world` (Gazebo), `maps/warehouse.pgm` e
`maps/warehouse.yaml` (Nav2, 0,05 m por célula, origem 0, 0) e
`config/stations.yaml`. No mapa, as rampas são espaço livre. Paredes, estantes e
paletes aparecem só pelo contorno, com o interior desconhecido, como num mapa
feito por SLAM: com o interior cheio, o AMCL se perde nos corredores
(`map.obstacle_style` na especificação). Os guarda-corpos entram como obstáculo.

## Simulação

```bash
ros2 launch directional_cost_bringup simulation.launch.py
```

O robô nasce em S1 e a pose inicial do AMCL é a mesma. Argumentos úteis:

| Argumento | Padrão | Uso |
|---|---|---|
| `start_station` | `S1` | Estação onde o robô nasce (S1 a S4). |
| `use_nav2` | `true` | `false` sobe só o Gazebo e o robô, para dirigir com teleop. |
| `use_rviz` | `true` | Abre o RViz com vista de cima do armazém. |
| `planning_mode` | `false` | `true` usa os parâmetros do modo planejamento. |
| `params_file` | (vazio) | Outro arquivo de parâmetros; vazio escolhe pelo `planning_mode`. |
| `headless` | `false` | `true` não abre a interface do Gazebo. |

Para dirigir sem o Nav2:

```bash
ros2 launch directional_cost_bringup simulation.launch.py use_nav2:=false use_rviz:=false
ros2 run turtlebot3_teleop teleop_keyboard
```

No RViz, use **Nav2 Goal** para enviar um objetivo.

## Parâmetros do Nav2 e modo planejamento

| Arquivo | Costmap global | Uso |
|---|---|---|
| `config/nav2_params_burger.yaml` | `static_layer`, `obstacle_layer`, `inflation_layer` | Navegação completa (padrão). |
| `config/nav2_params_burger_planning.yaml` | `static_layer`, `inflation_layer` | Experimentos que só pedem o plano. |

No modo planejamento, o plano global depende só do mapa e da inflação. O que o
LiDAR vê não entra no plano, incluindo os obstáculos fantasma que aparecem quando o
robô se inclina nas rampas (ver `docs/diario_de_bordo.md`, P3). O costmap local e
o controlador não mudam.

```bash
ros2 launch directional_cost_bringup simulation.launch.py planning_mode:=true
```

A variante é gerada a partir do arquivo principal; depois de mudar
`nav2_params_burger.yaml`, rode:

```bash
python3 directional_cost_bringup/scripts/make_planning_params.py
```

Inflação nos dois costmaps: `inflation_radius` 0,45 m e `cost_scaling_factor`
8,0. Com os corredores do I9c, a faixa de custo zero no centro tem 0,50 m nos
corredores A e C e 1,10 m no B (0,55 m em cada mão). `cost_travel_multiplier`
(2,0) fica explícito no bloco do `GridBased`.

## Regras direcionais

`directional_cost_bringup/config/rules_warehouse.yaml` define as regras do armazém:
pesos globais (`w`, `lam`), parâmetros da rampa, larguras de transição (`beta` nas
bordas, `beta_c` na linha central) e os corredores A (mão única, +x), B (mão dupla,
linha central y = 4,0) e C (mão única, −x). As rampas só são referenciadas pelo
nome; o perfil vem de `warehouse_spec.yaml`. O formato está descrito no cabeçalho
do arquivo e é lido por `directional_cost_core.rules.load_rules`.

O campo dos corredores (κ e e em cada célula do mapa) é calculado por
`directional_cost_core.field.corridor_field`. A imagem de conferência, que também
confere as regras com a especificação, sai de:

```bash
cd directional_cost_bringup
python3 scripts/plot_corridor_field.py --out ../docs/evidencias/I3/campo_corredores.png
```

A inclinação das rampas vem do perfil em `warehouse_spec.yaml` (subidas, concordâncias
e plano), descrito por `directional_cost_core.ramp_profile.RampProfile`. O gerador do
mundo usa a mesma classe para desenhar as rampas no Gazebo, então a geometria fica
num lugar só (por isso `generate_world.py` importa o `directional_cost_core`; sem o
workspace carregado, ele usa o pacote vizinho no código-fonte).
`ramp_slope_field` devolve ∇h em cada célula, apontando para a subida, e as células
com inclinação acima de `phi_lim_deg` (`steep`), que no I3 viram obstáculo. A imagem
de conferência sai de:

```bash
cd directional_cost_bringup
python3 scripts/plot_ramp_slope.py --out ../docs/evidencias/I3/inclinacao_rampas.png
```

### Arquivo do campo

O campo completo (corredores e rampas) fica em `config/field_warehouse.yaml` e
`config/field_warehouse.bin`, que o Smac e o MPPI leem. O `.bin` tem float32
little-endian, H × W × C, com o canal variando mais rápido. Na versão 2 do formato
(desde o I6.5), C = 6 e os canais são `[κ·e_x, κ·e_y, ∂h/∂x, ∂h/∂y, steep, b]`; a
versão 1 (C = 5, sem b) continua sendo lida, com b = 0 e γ = 0. A linha 0 é a de menor
y, como nos dados do costmap. O `.yaml` traz a grade, os canais, os pesos, a penalidade
da linha central (γ, w), os parâmetros da rampa, a validação e os arquivos de origem. Use `directional_cost_core.directional_field.load_field`
para ler. Depois de mudar as regras, a especificação ou o mapa, gere de novo:

```bash
cd directional_cost_bringup
python3 scripts/generate_field.py --plot ../docs/evidencias/I3/q_campo.png
```

O script valida a métrica combinada com c0 = 1 em todas as células livres do mapa
(o pior caso). Ele imprime o q máximo e onde ocorre, quantas células têm q ≥ 0,9 e
q ≥ 1, e o C_min (o menor limite inferior do custo), e grava esses números no `.yaml`.

Desde o I6.0, c_b = c0: a resistência ao rolamento está no "1" do custo de base, e
sem corredor e sem rampa o custo é exatamente c0 em qualquer direção. O campo atual
tem q máximo de 0,6367 e C_min de 0,7361, os dois na lombada C, na célula (j, i) =
(136, 135). Imagem do q: `docs/evidencias/I6.0/q_campo.png`. Arquivos de campo e de
regras com `C_rr` (anteriores ao I6.0) são recusados com mensagem pedindo para gerar
de novo.

### Penalidade da linha central (I6.5)

Nos corredores de mão dupla, andar sobre a linha central fica mais caro (decisão do
P17): o custo de base da célula passa a ser

c0' = c0·(1 + γ·b(d)), com b(d) = cos²(πd/(2w)) para |d| < w e 0 fora,

em que d é a distância até a linha central (o segmento p0–p1) de cada regra de mão
dupla; com mais de uma, vale o maior b. c0' substitui c0 em todas as fórmulas
(corredor, rampa e combinação). γ (padrão 0,5) e w (padrão 0,3 m) ficam no bloco
`centerline_penalty` do arquivo de regras e valem para todas as regras de mão dupla.
Consequências:

- em cima da linha central (b = 1) o custo é (1 + γ)·c0; a d ≥ w nada muda;
- com γ = 0, ou sem regra de mão dupla, o custo é idêntico (bit a bit) ao de antes;
- como d é a distância ao segmento, a faixa passa w além das pontas do corredor;
- o C_min do armazém não muda (0,7361…), e portanto a heurística do Smac também não;
- q não aumenta onde só há corredor ou só rampa; onde os dois se sobrepõem, pode
  aumentar (P20). No armazém não há sobreposição.

Python (`centerline.py`, `DirectionalField.base_cost`) e C++ (`penalized_base_cost`,
`DirectionalField::metric_at_cell`) fazem a mesma conta. Desde o I6.6, o
`field_warehouse` e o `field_ring` são da versão 2, com γ = 0,5 e w = 0,3 m.

### Anel de circulação (comparação com Jeong et al.)

`config/rules_ring.yaml` é um segundo arquivo de regras para o experimento de
comparação com o campo congelado de Jeong et al. Ele usa o mesmo mundo, o mesmo mapa,
os mesmos pesos e as mesmas rampas, mas tem um anel de mão única no sentido
anti-horário em volta das estantes:

| trecho | retângulo | sentido |
|---|---|---|
| sul | y 0,1–1,5, x 1,6–14,9 | +x |
| leste | x 13,6–14,9, y 0,1–7,9 | +y |
| norte | y 6,5–7,9, x 1,6–14,9 | −x |
| oeste | x 1,6–2,9, y 0,1–7,9 | −y |

O corredor B e a área oeste (x 0,1–1,6, com os pilares) ficam sem regra. Os quatro
cantos são curvas em "L": ali os campos se somam e a seta fica na diagonal da curva.
Sul e norte começam em x = 1,6 desde o I3.4b (ver P12 no diário). O campo fica em `config/field_ring.yaml`/`.bin`:

```bash
cd directional_cost_bringup
python3 scripts/generate_field.py --rules config/rules_ring.yaml --out config/field_ring.yaml
python3 scripts/plot_ring_field.py --out ../docs/evidencias/I3/campo_anel.png
```

O `plot_ring_field.py` desenha as setas do campo gravado, com os quatro cantos
ampliados, e confere a linha central do anel: κ = 1 em todos os pontos e desvio
máximo de 45° (só nos cantos). Para ver no RViz:
`show_field:=true field_file:=<caminho de field_ring.yaml>`.

### Campo no RViz

Com `show_field:=true`, o launch sobe o `field_visualizer`, que lê o arquivo do campo
(argumento `field_file`, padrão `config/field_warehouse.yaml`). Ele publica com QoS
transient local, então o RViz recebe as mensagens mesmo se abrir depois:

- `/directional_field/arrows` (MarkerArray): setas κ·e a cada 0,25 m onde κ > 0,05,
  com comprimento proporcional a κ (namespace `corredores`, verde-escuro), e setas de
  ∇h nas rampas, apontando para a subida (namespace `rampas`, laranja), numa malha
  deslocada de meio passo;
- `/directional_field/q` (OccupancyGrid): q da métrica combinada com c0 = 1,
  escalado para 0–100 (100 = q 1); células steep = −1.

```bash
ros2 launch directional_cost_bringup simulation.launch.py show_field:=true
```

O grupo "Campo direcional" vem ligado em `warehouse.rviz` e desligado em
`warehouse_capture.rviz`, onde pode ser ligado no painel Displays.

## Planejamento offline e planos de referência

A pasta `experiments/` tem os dados e os resultados dos experimentos de planejamento,
com os scripts que os geram:

| Caminho | Conteúdo |
|---|---|
| `experiments/data/costmap_global_planning.{yaml,bin}` | Costmap global congelado do modo planejamento: valores 0–255, grade do mapa, `uint8` com índice i + j·W. |
| `experiments/pairs/stations.csv`, `random_200.csv` | Pares início/objetivo: os 12 pares ordenados entre S1 e S4, e 200 pares aleatórios entre células de custo 0 (semente 20261215, a 1 m ou mais um do outro). |
| `experiments/reference/smac2d_original/` | Planos do Smac 2D original para esses pares (`summary.csv`, `paths.csv`, `smoothed.csv`) e os 12 planos pedidos ao Nav2 em execução (`nav2_live_station_plans.json`). |

**1. Congelar o costmap.** Com a simulação no ar em modo planejamento
(`planning_mode:=true`), o script grava o costmap e confere a faixa de custo zero dos
corredores:

```bash
python3 experiments/scripts/capture_costmap.py
```

**2. Rodar a ferramenta.** O `smac2d_offline` lê o costmap e os parâmetros do
`GridBased` no mesmo arquivo de parâmetros do Nav2: `cost_travel_multiplier`,
`allow_unknown`, tolerância, limites de iterações e de tempo e o suavizador. Depois
repete os passos de `SmacPlanner2D::configure` e `createPlan`.

```bash
ros2 run directional_cost_experiments smac2d_offline \
  --costmap experiments/data/costmap_global_planning.yaml \
  --params directional_cost_bringup/config/nav2_params_burger_planning.yaml \
  --pairs experiments/pairs/stations.csv --out experiments/reference/smac2d_original/stations
```

Para cada par, a saída tem:

- o caminho da busca, célula a célula;
- o plano suavizado;
- o comprimento;
- o custo, de duas formas: o g do nó final no A* e a soma de
  `Node2D::getTraversalCost`, que são iguais;
- os nós expandidos;
- o tempo.

**3. Conferir com o Nav2.** Os outros scripts geram os pares
(`make_pairs.py`), pedem os 12 planos ao Nav2 em execução
(`live_station_plans.py`) e comparam os dois lados ponto a ponto
(`compare_live.py`).

O teste `test_smac2d_reference` (`colcon test --packages-select
directional_cost_experiments`) refaz os 212 planos e exige igualdade bit a bit com a
referência. Depois da modificação do Smac, com o custo direcional desligado, ele é o
teste de comportamento idêntico ao original.

## Custo direcional no Smac 2D

Desde o I6.2, o `SmacPlanner2D` deste workspace tem dois parâmetros novos, no bloco do
planejador (por exemplo `GridBased`):

```yaml
      directional_cost:
        enabled: false        # padrao: o Smac executa o codigo original
        field_file: ""        # .yaml do campo (generate_field.py), mesma grade do mapa
```

Com `enabled: true`:

- **Carga.** O `configure` carrega o campo com o `directional_cost_cpp` e lê o `C_min`
  do bloco `validation` do `.yaml`. Ele falha, com a mensagem no log (`FATAL`), quando:
  - o arquivo não carrega;
  - falta o `C_min`, ou ele está fora de (0, 1];
  - `downsample_costmap` está ligado.
- **Grade.** O `createPlan` confere a grade a cada plano (desde o I6.4, P15), no
  costmap que o plano usa: tamanho, origem, e resolução comparada em float32, como o
  `Costmap2D` a guarda (P13). Se a grade não bate, o plano falha com a mensagem no log
  (`ERROR`); o Smac nunca planeja sem o campo. No `configure`, o costmap global ainda
  não tem o tamanho do mapa.
- **Custo do passo.** `Node2D::getTraversalCost` devolve L·C(u), com:
  - L = 1 ou √2, como no original;
  - u, a direção do passo;
  - C, a métrica do campo na célula de destino, com custo de base
    c0 = 1 + w·m/252 (w = `cost_travel_multiplier`, m = custo do costmap no destino).

  O campo é indexado pelo mesmo índice de célula (mx, my) do Smac.
- **Heurística.** A heurística do `AStarAlgorithm<Node2D>` vira C_min·distância. A
  tolerância do objetivo continua medida na distância pura.

Com o campo desligado, o ponteiro do campo é nulo e as duas funções executam o código
original. As outras mudanças no Smac:

- `include/nav2_smac_planner/directional_cost.hpp` (novo);
- `node_2d.{hpp,cpp}`;
- `a_star.cpp`, com a especialização da heurística;
- `smac_planner_2d.{hpp,cpp}`;
- `CMakeLists.txt` e `package.xml`, com a dependência de `directional_cost_cpp`.

A ferramenta `smac2d_offline` lê os mesmos parâmetros. `--directional-field <campo.yaml>`
liga o custo com esse campo, e `--no-directional` o desliga, por cima do arquivo de
parâmetros.

Testes (`colcon test --packages-select directional_cost_experiments`):

| Teste | O que confere |
|---|---|
| `test_smac2d_reference` (a) | Com o custo desligado, os 212 planos do I6.1 saem idênticos bit a bit. |
| `test_smac2d_reference` (b) | Ligado com o campo nulo `experiments/data/field_empty` (regras `rules_empty.yaml`: κ = 0, ∇h = 0, C_min = 1), os 212 planos têm os mesmos caminhos, os mesmos nós expandidos e o custo final a 1e-9. |
| `test_smac2d_plugin` | Pelo plugin, com os parâmetros no nó: a grade errada faz o plano falhar e, depois de o costmap ganhar a grade do campo, o mesmo plugin planeja; o campo nulo dá o mesmo plano que o desligado; e o `cleanup` desliga o custo. |

Na simulação, `directional_cost:=true` liga o custo direcional do `GridBased` com o
`field_file` do launch, o mesmo do `field_visualizer`:

```bash
ros2 launch directional_cost_bringup simulation.launch.py planning_mode:=true \
  directional_cost:=true show_field:=true \
  field_file:=$(ros2 pkg prefix directional_cost_bringup)/share/directional_cost_bringup/config/field_ring.yaml
```

## Primeiros planos com campo (I6.3)

Os 212 pares do I6.1 foram rodados com o `field_warehouse` e com o `field_ring`. O
`--reference` avalia, no mesmo campo, o plano novo e o plano do Smac original:

```bash
ros2 run directional_cost_experiments smac2d_offline \
  --costmap experiments/data/costmap_global_planning.yaml \
  --params directional_cost_bringup/config/nav2_params_burger_planning.yaml \
  --pairs experiments/pairs/stations.csv \
  --directional-field directional_cost_bringup/config/field_warehouse.yaml \
  --reference experiments/reference/smac2d_original/stations \
  --out experiments/results/I6.3/warehouse/stations
python3 experiments/scripts/plot_plans_i63.py
```

- **Resultados:** ficam em `experiments/results/I6.3/{warehouse,ring}/{stations,random_200}/`.
- **`directional.csv`:** tem, para cada par, o comprimento e o custo direcional do plano
  novo e do original. O custo é a soma de `edge_cost` na célula de destino, com
  c0 = 1 + w·m/252, avaliada no caminho bruto e no plano suavizado.
- **Planos do Nav2:** `nav2_live_plans.json` guarda os planos pedidos ao Nav2 em execução
  com o campo ligado. São idênticos aos da ferramenta.
- **Figuras e tabela resumo:** estão em `docs/evidencias/I6.3/`:
  - `{warehouse,ring}_Sa_Sb.png`: os 12 pares entre estações, original e com campo,
    brutos e suavizados, com as setas do campo;
  - `resumo.md` e `resumo.csv`: a tabela resumo;
  - `rviz_*.png`: as capturas do RViz, com `rviz/warehouse_field_capture.rviz`, uma
    vista sem painéis com as setas do campo e o plano em vermelho.
- **Achados:** P15 a P19 do diário.

## Campos com penalidade da linha central (I6.6)

Os dois campos foram gerados de novo (versão 2). O relatório do gerador está em
`docs/evidencias/I6.6/gerador_*.txt`:

| Campo | q máximo | C_min | Células com b > 0 |
|---|---|---|---|
| `field_warehouse` | 0,6367 | 0,7361 | 2 032 (b máximo 0,983) |
| `field_ring` | 0,6367 | 0,7361 | 0 (sem mão dupla) |

Os 5 canais antigos ficaram idênticos byte a byte; q máximo, C_min e a heurística do
Smac não mudaram. Como a linha central do B (y = 4,0) cai na borda entre duas linhas de
células, nenhuma célula tem b = 1: as duas mais próximas (y = 3,975 e 4,025) têm b =
0,983.

Os 212 planos foram refeitos em `experiments/results/I6.6/` (mesmo comando do I6.3):

- anel: todos idênticos aos do I6.3 (caminhos, suavizados, custos e nós);
- armazém: 102 de 212 mudaram (6 dos 12 pares entre estações), todos ao passar pelo
  corredor B. Nenhum plano falhou, e o caminho bruto continua custando, no campo, no
  máximo o do original nos 212.

O efeito no corredor B (`python3 experiments/scripts/corridor_b_i66.py`; tabela em
`docs/evidencias/I6.6/corredor_b.md`, detalhe por plano em
`experiments/results/I6.6/corredor_b.csv`): a integral de b ao longo dos caminhos
brutos dos 200 pares aleatórios caiu de 409,9 m (I6.3) para 40,4 m, e os pares entre
estações saíram da linha central (y = 3,975/4,025) para y = 3,675–3,725 (mão de +x) ou
4,275–4,325 (mão de −x). As figuras S3 → S1 e S2 → S4 (original, I6.3 e I6.6) saem de
`python3 experiments/scripts/plot_plans_i66.py`. O plano S3 → S1 pedido ao Nav2 em
modo planejamento (`experiments/results/I6.6/warehouse/nav2_live_plans.json`, 295 poses)
é idêntico ao da ferramenta offline. Ver P17 e P21 no diário.

## Campo congelado no modo planejamento (I8.1)

Para comparar com o método de Jeong et al., o campo pode ser "congelado" numa direção
fixa ψ e virar um costmap comum, que o Smac original (sem custo direcional) usa. Em cada
célula livre (m ≤ 252):

m' = 252·(C(u_ψ) − 1)/w, arredondado (floor(x + 0,5)) e saturado em [0, 252],

com C a métrica combinada da célula, avaliada com o c0' da própria célula (c0 = 1 + w·m/252,
com o m original). Assim o original, que usa 1 + w·m'/252 em qualquer direção, vê em cada
célula o custo do campo na direção ψ. Células inscritas, letais e desconhecidas ficam
como estão. Onde não há campo, C = c0 e m' = m. A conversão está em Python
(`directional_cost_core.frozen.frozen_costmap`) e em C++
(`directional_cost_cpp/frozen.hpp`, `freeze_costmap`). As duas dão o mesmo costmap nos 20
casos do golden (2 campos × 10 direções, 960 000 células).

Na ferramenta offline, `--frozen-heading <graus>` congela o costmap com o campo de
`--directional-field` e roda o Smac original sobre ele:

```bash
ros2 run directional_cost_experiments smac2d_offline \
  --costmap experiments/data/costmap_global_planning.yaml \
  --params directional_cost_bringup/config/nav2_params_burger_planning.yaml \
  --pairs experiments/pairs/stations.csv \
  --directional-field directional_cost_bringup/config/field_ring.yaml \
  --frozen-heading 0 --reference experiments/reference/smac2d_original/stations \
  --out experiments/results/I8.1/ring_psi000/stations
```

Além dos arquivos de sempre, ela grava `frozen_costmap.{yaml,bin}` (o costmap congelado e
as contagens de células mudadas e saturadas) e `frozen_cost.csv` (o custo de cada plano
no campo completo, com `edge_cost` na célula de destino e o c0 do costmap original).
O w do campo tem de ser o `cost_travel_multiplier` do Smac.

Com o campo vazio, o costmap congelado é igual ao original para qualquer ψ e os planos
batem bit a bit com a referência do I6.1 (`Smac2DCongeladoCampoNulo`). A comparação dos
três métodos no anel (S1 → S4 com ψ = 0°, S4 → S1 com ψ = 180°) está em
`docs/evidencias/I8.1/` (`python3 experiments/scripts/plot_frozen_i81.py`). As células
saturadas estão no P22 do diário. A camada do ROS que leva o congelado ao Gazebo ainda
não existe.

## Executor de experimentos e métricas (I10.1)

Cada experimento do modo planejamento tem um arquivo de configuração em
`experiments/config/` (campos, conjuntos de pares, métodos e rumos do congelado). O
executor roda tudo pela `smac2d_offline` e grava `experiments/results/<experimento>/metrics.csv`,
com uma linha por (campo, conjunto, par, método, ψ), e as saídas de cada execução em
`experiments/results/<experimento>/runs/`:

```bash
ros2 run directional_cost_experiments run_experiment experiments/config/E2.yaml --pair-sets stations
```

Métodos:
- `original`: Smac sem campo;
- `completo`: Smac com o custo direcional;
- `congelado`: Smac original sobre o costmap congelado.

O rumo principal do congelado é a direção do primeiro passo do caminho bruto do plano
completo do mesmo par (`psi_source = primeiro_passo_completo`). A configuração pode
pedir também rumos fixos (`psi_source = sensibilidade`): no E2, 0°, 90°, 180° e 270°, só
nos pares entre estações. A coluna `psi_deg` diz o rumo usado.

As métricas (`directional_cost_experiments/metrics.py`) são calculadas para o caminho
bruto e para o suavizado, sempre no campo completo e pela célula de destino de cada passo:

| Métrica | Definição |
|---|---|
| comprimento | soma dos passos |
| custo direcional | soma de `edge_cost`, com c0 = 1 + w·m/252 do costmap original; as mesmas conversões de `float` da `smac2d_offline` |
| comprimento na contramão | passos em células com κ > 0,5 e ⟨e, u⟩ < 0 |
| integral de b | soma de comprimento · b |
| Hausdorff ao par inverso | distância de Hausdorff entre o plano A → B e o B → A, no mesmo campo, método e `psi_source`; polilinhas amostradas a cada 5 mm |

Os nós expandidos e os tempos vêm do Smac. Os tempos (`search_ms`, `total_ms`) variam de
uma execução para outra; o resto do CSV sai idêntico.

Testes (`colcon test --packages-select directional_cost_experiments`):
- `test_metrics`: caminhos sintéticos de resultado conhecido (reta a favor, reta contra,
  reta sobre a linha central, de lado, células de destino, Hausdorff).
- `test_runner_e2`: roda o E2 duas vezes, só nos 12 pares entre estações, e confere que
  o CSV sai igual sem as colunas de tempo. Confere também com o que já estava gravado,
  usando `experiments/scripts/check_e2_i101.py`:
  - caminhos, nós e planos suavizados idênticos à referência do I6.1, ao I6.6 e ao I8.1;
  - comprimentos iguais;
  - custo a 1e-9 relativo (P23);
  - costmaps congelados iguais ao `golden_frozen.bin`.

A tabela dos 12 pares está em `docs/evidencias/I10.1/tabela_estacoes.md`
(`python3 experiments/scripts/table_e2_i101.py`).

## E2 e E3 completos (I10.2)

O E2 (`experiments/config/E2.yaml`) roda os três métodos nos dois campos, com dois
conjuntos de pares:
- os 12 pares entre estações, com a sensibilidade de ψ;
- os 400 aleatórios de `experiments/pairs/random_200_ida_volta.csv`: os 200 do
  `random_200` e os seus inversos (`Rnnni`), gerados pelo `make_pairs.py` com a mesma
  semente.

Os resultados estão em `experiments/results/E2/`. Os 200 primeiros pares repetem os
caminhos da referência do I6.1 (original) e do I6.6 (completo).

| Script | Saída |
|---|---|
| `python3 experiments/scripts/summary_e2_i102.py` | `docs/evidencias/I10.2/e2_resumo.md`: resumo por campo e método (bruto e suavizado), comparação pareada completo × congelado e completo × original com o Wilcoxon do scipy, e ida e volta (Hausdorff) |
| `python3 experiments/scripts/e3_i102.py` | E3, corredor B do armazém: `experiments/results/E2/e3_corredor_b.csv`, `docs/evidencias/I10.2/e3_corredor_b.md` e quatro figuras `e3_*.png` |

## E4, E5 e contramão por tipo de par (I10.3)

- **E4 (sensibilidade a λ):** o método completo com λ ∈ {0,5; 1; 2; 4; 8}, nos dois
  campos, nos 12 pares entre estações e nos 400 aleatórios. O original roda junto, como
  base do comprimento extra.
  - `experiments/scripts/e4_fields_i103.py` gera os campos em
    `experiments/results/E4/fields/`: as regras do repositório, só com `weights.lam`
    trocado, passam pelo gerador de sempre, que confere q < 1. O script também escreve
    `experiments/config/E4.yaml`.
  - Com λ = 2, o campo sai igual ao do repositório, byte a byte.
- **E5 (heurística):** o Smac tem o parâmetro `directional_cost.scale_heuristic`.
  - Padrão `true`: a heurística é C_min·distância.
  - `false`: só a distância, como no original.
  - A `smac2d_offline` aceita `--no-scale-heuristic`, e o executor, o método
    `completo_sem_escala`.
  - `experiments/config/E5.yaml` roda o completo (λ = 2) nas duas versões.
- **Resumos:** `python3 experiments/scripts/summary_e4_e5_i103.py` grava
  `docs/evidencias/I10.3/e4_lambda.md` e `e5_heuristica.md`. A coluna "Aprox." conta os
  planos que pararam perto do objetivo pela regra de aproximação do Smac (P26).
- **Contramão do E2 por tipo de par:** `python3 experiments/scripts/e2_contra_grupos_i103.py`
  grava `docs/evidencias/I10.3/e2_contramao_grupos.md`, com todos os pares e só os pares
  com início e objetivo fora de células com κ > 0,5.

## E6 e E7: rampa e lombada (I10.4)

- **E6:** o método completo (λ = 2) com os campos padrão e com as variantes "só energia",
  nos pares do E2.
  - As variantes têm δ_max = ρ_f = ρ_l = 0, com ε = 4 mantido.
  - `experiments/scripts/e6_fields_i104.py` gera as variantes em
    `experiments/results/E6/fields/` e escreve `experiments/config/E6.yaml`.
- **E7:** o corredor C com a lombada, no armazém padrão, a partir das mesmas execuções.
- **Análise:** `python3 experiments/scripts/e6_e7_i104.py` grava
  `experiments/results/E6/e6_rampas.csv`, `e7_corredor_c.csv` e
  `docs/evidencias/I10.4/` (tabelas e as figuras `e7_S4S2.png` e `e7_S2S4.png`).

### Regerar as saídas brutas

No I10.4 as saídas brutas ficaram fora do Git; no I10.5 elas voltaram a ser versionadas
(decisão: subir tudo até a limpeza do I11). Para regerar as do E6 (da raiz do repositório,
com o workspace carregado):

```bash
python3 experiments/scripts/e6_fields_i104.py
```

```bash
ros2 run directional_cost_experiments run_experiment experiments/config/E6.yaml
```

O `run_experiment` regera também o `metrics.csv`, que sai idêntico, exceto as colunas
de tempo. O mesmo comando serve para E2, E4 e E5, com a configuração de cada um; o E4
precisa antes de `python3 experiments/scripts/e4_fields_i103.py`.

## E7 ampliado: pares dentro do corredor C (I10.5)

- **Pares:** `experiments/scripts/make_pairs.py` grava também
  `experiments/pairs/corridor_c_50_ida_volta.csv`.
  - São 50 pares com início e objetivo em células livres de custo 0 do corredor C
    (semente 20261218, pelo menos 1 m entre início e objetivo), mais os 50 inversos.
  - Os pares anteriores saem idênticos.
- **Execução:** `experiments/config/E7.yaml` roda os três métodos no armazém padrão,
  incluindo também as estações. O congelado usa o rumo principal, sem sensibilidade.

```bash
ros2 run directional_cost_experiments run_experiment experiments/config/E7.yaml
```

- **Resumo:** `python3 experiments/scripts/e7_i105.py` grava
  `experiments/results/E7/e7_corredor_c.csv` e `docs/evidencias/I10.5/e7_resumo.md`.

## Limiar da contramão no corredor C (I10.6)

Confere a previsão L < D/(λκ), com κ = 1, nos 50 pares contra a seta do E7 ampliado, com
λ = 2 (E7), 4 e 8 (campos do E4).

- `experiments/config/E7_lambda.yaml` roda o completo com λ = 4 e 8:

```bash
ros2 run directional_cost_experiments run_experiment experiments/config/E7_lambda.yaml
```

- `python3 experiments/scripts/e7_limiar_i106.py` (com o workspace carregado):
  - mede D, rodando com o corredor C fechado os pares que foram pela contramão, em
    `experiments/results/E7_lambda/medida_D/` (só para medir D, não é resultado);
  - grava `experiments/results/E7_lambda/limiar_contramao.csv` e
    `docs/evidencias/I10.6/limiar.md`.

## MPPI e referência no Gazebo (I7.0)

O modo de navegação completa (`nav2_params_burger.yaml`) passou do DWB para o MPPI
(`nav2_mppi_controller` do Humble, o binário instalado).

- **Fonte dos valores:** o exemplo do README do nav2_mppi_controller, ramo humble. Segundo esse
  README, os valores padrão foram ajustados para AMRs pequenos como o TurtleBot. O
  turtlebot3_navigation2 não tem configuração de MPPI.
- **Diferenças em relação ao exemplo** (comentadas no YAML):
  - `vx_max` 0,26, `vx_min` 0 e `wz_max` 1,0: os limites do DWB anterior, sem ré;
  - 20 Hz, com `model_dt` = 0,05;
  - `consider_footprint: false` no CostCritic, porque o robô é circular (diário P31).
- **Planejamento:** o `nav2_params_burger_planning.yaml` foi regenerado; só o controlador
  mudou.

Referência: Smac original, campo desligado, MPPI sem crítico novo. São 3 navegações de cada
par S1→S3, S3→S1, S2→S4 e S4→S2, uma por lançamento, com o robô nascendo na estação de
início. Comandos (da raiz do repositório, workspace carregado):

```bash
bash experiments/scripts/gazebo_ref_isolada_i70.sh
python3 experiments/scripts/gazebo_ref_metrics_i70.py
python3 experiments/scripts/gazebo_ref_falhas_i70.py
```

- **O lote** (`gazebo_ref_isolada_i70.sh`, que chama `gazebo_ref_i70.py --pair`):
  - antes de cada lançamento, confere com `ros2 node list` se sobrou algum nó de simulação
    anterior e encerra as sobras pelo PID (`logs/pre_<execução>.log`);
  - se o objetivo não for enviado em 180 s, relança, até 3 tentativas (diário P34);
  - grava um rosbag por navegação em `experiments/results/ref_gazebo_i70/isolada/bags/`.
- **As métricas** (`metricas.csv` e `docs/evidencias/I7.0/referencia_gazebo.md`):
  - usam a pose verdadeira: o `/gazebo/model_states`; nos bags anteriores à inclusão dele,
    o `/odom` do Gazebo, conferido contra o model_states;
  - o AMCL entra só como erro de localização.
- **As falhas do S2↔S4** (`falhas_s2s4.csv` e `docs/evidencias/I7.0/falhas_s2s4.md`):
  posição, parte da lombada, obstáculo fantasma e AMCL.
- **A tentativa encadeada** (um lançamento para tudo, diário P32) ficou em `encadeada/`.
- **A análise** de como escrever o crítico direcional no MPPI está em
  `docs/analise_mppi.md`.

## Crítico direcional do MPPI (I7.1)

O pacote `directional_cost_mppi_critic` é um plugin do `nav2_mppi_controller` do Humble,
derivado de `mppi::critics::CriticFunction`, que usa a biblioteca `directional_cost_cpp`. Ele
fica **desligado por padrão**.

- **A conta** (`include/directional_cost_mppi_critic/directional_score.hpp`): para cada
  trajetória amostrada, D = Σ [C(u_k; c0'_k) − c0'_k]·Δs_k.
  - u_k e Δs_k vêm do deslocamento entre pontos consecutivos, não do yaw.
  - C é avaliado na célula de destino do trecho.
  - Os pontos vão ao frame do mapa pela transformada odom→map, lida uma vez por ciclo.
  - O campo é indexado pela grade do costmap global, como no Smac.
  - c0 = 1 + w·m/252, com m do costmap local no ponto, e c0' = c0 (1 + γ b).
  - Trechos com Δs < 0,1 mm não contam.
  - O crítico soma (cost_weight·D)^cost_power ao custo da trajetória.
- **Conferência de grade:** a mesma do Smac (tamanho, resolução em float32 e origem). Como o
  controlador não tem o costmap global, o crítico assina `/global_costmap/costmap`
  (transient local).
  - Até a conferência, ele não soma nada.
  - Se a grade for diferente, a navegação é abortada (`nav2_core::PlannerException`).
- **Parâmetros** (`FollowPath.DirectionalCritic`): `enabled` (false), `field_file`,
  `cost_weight` (1,0, provisório), `cost_power` (1), `cost_travel_multiplier` (2,0, o mesmo
  do Smac), `map_frame`, `grid_topic` e `report_period`.
  - A classe base do MPPI lê `enabled` com padrão true; o crítico troca esse padrão para
    false.
- **ABI:** o MPPI instalado foi compilado com `XTENSOR_USE_XSIMD` e alinhamento de 32 bytes.
  O pacote compila com as mesmas definições (`-mavx2 -mfma`) e confere isso com
  `static_assert`.
- **Sondas:** `CostProbe0..9` são críticos que não somam nada. Elas gravam num CSV o que cada
  crítico somou e quanto tempo levou, e só entram com `mppi_probe_file:=<csv>`.

Na configuração, o crítico está na lista do `FollowPath` depois do CostCritic, com
`enabled: false`. O launch preenche o `field_file` com o arquivo do argumento `field_file`, e
`mppi_directional:=true` liga o crítico.

```bash
colcon build --packages-select directional_cost_mppi_critic
colcon test --packages-select directional_cost_mppi_critic   # testes e tempo do score
bash experiments/scripts/gazebo_critic_i71.sh   # desligado, ligado (S1->S3) e ligado com sondas (S1->S3, S3->S1)
python3 experiments/scripts/gazebo_ref_metrics_i70.py --dir experiments/results/mppi_critic_i71/<execução> --evid I7.1 --md metricas_<execução>.md
python3 experiments/scripts/gazebo_critic_i71_resumo.py      # docs/evidencias/I7.1/navegacoes.md
```

A saída dos testes, com o tempo do score, está em `docs/evidencias/I7.1/testes.txt`. As
execuções ficam em `experiments/results/mppi_critic_i71/`. O resumo
(`docs/evidencias/I7.1/navegacoes.md`) compara as navegações com a referência do I7.0 e mostra a
magnitude de cada crítico por ciclo, com os ciclos dentro e fora do corredor A separados.

## Verificação da Seção 4.3 no Smac (E1)

Cinco campos de teste no armazém, cada um com um só tipo de regra (λ = 2, w = 2; o resto como
em `rules_warehouse.yaml`):

- (a) rampa só energia: ε = 4 e δ_max = ρ_f = ρ_l = 0, sem corredores;
- (b) rampa só parte par: ρ_f = 10, ρ_l = 20 e ε = δ_max = 0, sem corredores;
- (c) sentido uniforme: uma regra de mão única, sentido +x, κ0 = 1, maior que o mapa;
- (d) mão dupla: só o corredor B, com a penalidade da linha central;
- (e) mão única: só os corredores A e C.

O Smac roda com cada campo nos 12 pares entre estações e nos 400 aleatórios do E2, e o
resultado é comparado com o Smac original.

```bash
python3 experiments/scripts/e1_campos.py          # campos, q máximo e C_min, experiments/config/E1.yaml
ros2 run directional_cost_experiments run_experiment experiments/config/E1.yaml
python3 experiments/scripts/e1_resumo.py           # comparação
```

Saídas em `experiments/results/E1/`:
- `fields/`: regras, campos e relatório do gerador;
- `runs/`;
- `metrics.csv`;
- `comparacao.csv`: um par por linha, com idêntico e Hausdorff;
- `nao_identicos.csv`: custo nas duas métricas;
- `e1_energia.csv`: dC e ε·Δh no campo (a).

O resumo fica em `docs/evidencias/E1/resumo.md`. Antes de comparar, o resumo confere que o
original desta rodada é idêntico, célula a célula, à referência do I6.1 e ao original do E2.
Achados no diário: P41 a P43.

## Navegação completa 2 × 2 (E8)

Planejador (Smac original ou com o `field_warehouse`, λ = 2) × controlador (MPPI sem o crítico ou
com o crítico direcional, peso 2,5, potência 1). São 12 pares ordenados entre S1 e S4, com 4
repetições por par e configuração: 192 navegações, cada uma num lançamento próprio do Gazebo.

- **Ordem intercalada e sorteada** com semente fixa, repetição por repetição
  (`experiments/config/E8_ordem.csv`).
- **Parâmetros** em `experiments/config/E8_nav2_params.yaml`: o `nav2_params_burger.yaml` com o
  peso do crítico em 2,5. Os dois arquivos são gerados por `e8_prepara.py`.
- **Lote retomável:** pula as execuções que já estão no `runs.csv` de cada configuração.
- **Partidas travadas** (P34): relançadas.
- **Quedas do Nav2 no meio da navegação** (P38): registradas em `quedas.csv` e relançadas.
- **Ignorado pelo git:** o bag da tentativa que caiu no P38 (`orig_critico/bags/S1S4_1_queda1`,
  935 MB). Os logs dessa tentativa estão versionados.

```bash
python3 experiments/scripts/e8_prepara.py           # parametros e ordem (ja gerados)
bash experiments/scripts/e8_lote.sh                 # ~4 h; rodar como tarefa de fundo, nao com & (P33)
python3 experiments/scripts/e8_resumo.py --recalcular   # metricas, falhas e docs/evidencias/E8/resumo.md
```

Saídas:

- `experiments/results/E8/<config>/`: bags, logs, `runs.csv`, `metricas.csv` e `falhas.csv`.
- `experiments/results/E8/resumo_por_par.csv`.
- `docs/evidencias/E8/`:
  - `resumo.md`: por configuração, por configuração e par, comparação pareada e falhas;
  - `metricas_<config>.md`;
  - `falhas_<config>.md`.

Achados registrados no diário: P38 a P40.

## Capturas para o texto

`rviz/warehouse_capture.rviz` mostra só o mapa, o costmap global, o plano
(`/plan`) e as estações, com fundo branco. As estações vêm de
`publish_stations.py`, que publica `config/stations.yaml` como marcadores em
`/stations_markers`:

```bash
ros2 launch directional_cost_bringup simulation.launch.py planning_mode:=true headless:=true \
  rviz_config:=$(ros2 pkg prefix directional_cost_bringup)/share/directional_cost_bringup/rviz/warehouse_capture.rviz
ros2 run directional_cost_bringup publish_stations.py
```

### Figuras para o texto (`docs/evidencias/figuras_texto/`)

Todas seguem o mesmo padrão:
- sem título dentro da imagem;
- legendas em português, com vírgula decimal e sem códigos internos;
- eixos "x (m)" e "y (m)";
- PNG a 300 dpi.

| Arquivo | Conteúdo | Origem dos dados |
|---|---|---|
| `campo_anel.png` | Setas do `field_ring` no RViz, no estilo da `salao_setas_campo.png` do I4 | captura (abaixo) |
| `armazem_S3S1.png`, `armazem_S2S4.png` | Sem campo e campo sem e com penalidade da linha central, com o corredor B ampliado | mesmos dados de `plot_plans_i66.py` (I6.6) |
| `anel_S1S4_S4S1.png` | Sem campo, campo completo e campo congelado (ψ = 0° e 180°) | mesmos dados de `plot_frozen_i81.py` (I8.1) |
| `e7_S4S2.png`, `e7_S2S4.png` | Sem campo e campo completo, com o q, a lombada e o corredor C ampliado | mesmos dados de `e6_e7_i104.py` (I10.4) |
| `e8_S3S1.png` | E8, S3 → S1: trajeto (pose verdadeira) e primeiro plano nas quatro configurações, 1ª repetição | bags do E8 |
| `e8_falha_lombada.png` | E8, orig_sem S4S2_2: costmap global logo antes da primeira falha de progresso, no corredor C | bags do E8 |

Na figura da falha:
- o costmap é o de t = 43,1 s, e a primeira falha de progresso foi em t = 45,0 s;
- o plano vigente é o de t = 44,1 s;
- o erro do AMCL é de 0,63 m;
- as células letais estão separadas pelo custo do mapa estático:
  - livre: são as 17 células fantasmas de `falhas.csv`;
  - só inflação;
  - letal.

As figuras de planos e do E8 saem de um script, sem rodar nada novo. Os scripts
originais e as figuras em `docs/evidencias/I6.6`, `I8.1` e `I10.4` não mudaram.

```bash
python3 experiments/scripts/figuras_texto.py [--falha orig_sem/S4S2_2]
```

Como `campo_anel.png` foi capturada:
- lançamento da simulação com
  `headless:=true planning_mode:=true show_field:=true field_file:=<field_ring.yaml>`;
- vista do RViz de cima (TopDownOrtho, escala 95, centro em (7,5; 4,0), fundo branco),
  com só o mapa e o grupo "Campo direcional", sem o q;
- captura da janela com `xwd`, recortada na área de desenho (1432 × 908).

Na configuração normal (`warehouse.rviz`), o display TF mostra os eixos dos frames,
mas não as setas. A seta `base_footprint` → `odom` aparecia como uma linha reta
da origem do mapa até o robô, porque o plugin de tração do Gazebo põe o `odom`
na origem do mundo.

## Diário de bordo

Os problemas encontrados nos experimentos ficam em `docs/diario_de_bordo.md`, com
números, causa provável, o que foi feito e as evidências (`docs/evidencias/`).
