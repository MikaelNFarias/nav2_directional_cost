# Análise do MPPI do Humble para o crítico direcional (I7.0)

Análise feita sem alterar código. Fontes:

- **Binário instalado:** `ros-humble-nav2-mppi-controller` 1.1.20, em
  `/opt/ros/humble/lib/libmppi_controller.so` e `libmppi_critics.so`.
- **Cabeçalhos:** `/opt/ros/humble/include/nav2_mppi_controller/`. Os arquivos citados
  abaixo (`critic_function.hpp`, `critic_data.hpp`, `models/*.hpp`, `critics/*.hpp`) estão
  todos nessa pasta.
- **Código-fonte:** o pacote binário não traz os `.cpp`. Li a tag 1.1.20 do navigation2 no
  GitHub (`nav2_mppi_controller/src/`): `controller.cpp`, `optimizer.cpp`,
  `critic_manager.cpp` e os críticos `cost_critic.cpp`, `path_align_critic.cpp` e
  `prefer_forward_critic.cpp`.
- **Configuração:** a do I7.0, em `directional_cost_bringup/config/nav2_params_burger.yaml`.

## 1. O ciclo de controle

`MPPIController::computeVelocityCommands` (`controller.cpp`) roda a cada período de
controle (20 Hz aqui):

1. Se passou mais de `reset_period` desde a última chamada, zera o otimizador.
2. `path_handler_.transformPath(robot_pose)` leva o plano global para o frame do costmap
   do controlador e recorta o trecho perto do robô (`prune_distance` = 1,7 m).
3. Com o costmap travado, `optimizer_.evalControl(pose, velocidade, plano, goal_checker)`
   faz o resto (`optimizer.cpp`):
   - `prepare`: guarda pose e velocidade, converte o plano em tensores, zera `costs_` e
     `fail_flag`.
   - `optimize()`, repetido `iteration_count` vezes (= 1). Cada repetição:
     - sorteia ruído gaussiano para vx e wz (desvios `vx_std` = 0,2 e `wz_std` = 0,4) em
       torno da sequência de controle atual;
     - aplica o modelo de movimento (`DiffDrive`) e os limites; a coluna 0 recebe a
       velocidade medida;
     - integra as trajetórias passo a passo:
       θ_k = θ_0 + Σ_{j≤k} ω_j Δt;
       x_k = x_0 + Σ_{j≤k} v_j cos θ_{j−1} Δt;
       y_k = y_0 + Σ_{j≤k} v_j sin θ_{j−1} Δt;
       com Δt = `model_dt` = 0,05 s;
     - chama os críticos (`critic_manager_.evalTrajectoriesScores`);
     - atualiza a sequência de controle (seção 3).
   - Se algum crítico ligou `fail_flag`, `fallback` zera o otimizador e tenta de novo, até
     `retry_attempt_limit` vezes. Depois disso lança a exceção "Optimizer fail to compute
     path".
   - Suaviza a sequência com um filtro de Savitzky-Golay.
   - O comando enviado é o elemento 1 da sequência, e a sequência anda uma posição. Isso
     porque o período de controle (1/20 s) é igual a `model_dt`: o log mostra "Control
     sequence shifting is ON". Com período diferente, o elemento usado seria o 0.
4. Se `visualize` estiver ligado, publica as trajetórias; está desligado aqui.

## 2. Como um crítico é escrito

### Classe e registro

- **Classe base:** `mppi::critics::CriticFunction` (`critic_function.hpp`). Um crítico
  implementa:
  - `void initialize()`: lê os parâmetros com
    `parameters_handler_->getParamGetter(name_)`, ou seja, `FollowPath.<Nome>.*`;
  - `void score(CriticData & data)`: soma a sua parcela em `data.costs`.
- **Membros herdados:**
  - `name_`, `parent_name_` e `parent_` (o nó do controller_server);
  - `logger_`;
  - `enabled_` (parâmetro `enabled`, lido pela base);
  - `costmap_ros_` e `costmap_`: o **costmap local** do controller_server, que é o costmap
    passado ao controlador.
- **Como o plugin é achado:** `CriticManager::loadCritics` (`critic_manager.cpp`) cria um
  `pluginlib::ClassLoader<CriticFunction>("nav2_mppi_controller",
  "mppi::critics::CriticFunction")`. Para cada nome em `FollowPath.critics`, instancia
  `"mppi::critics::" + nome`.
- **Consequência para o crítico direcional:** basta que o plugin seja registrado com o
  nome de busca `mppi::critics::DirectionalCritic`. A classe C++ pode ficar no nosso pacote,
  em `mppi::critics` ou em outro namespace, usando o atributo `name` do XML do pluginlib.
  O pacote exporta o XML para a base do `nav2_mppi_controller` com
  `pluginlib_export_plugin_description_file(nav2_mppi_controller critics_directional.xml)`
  e `PLUGINLIB_EXPORT_CLASS(..., mppi::critics::CriticFunction)`.
- **Nada do Nav2 precisa mudar.**
- **Dependências de compilação:** `nav2_mppi_controller` (cabeçalhos instalados), xtensor
  0.23.10 e xsimd 7.6.0, que já estão instalados (`libxtensor-dev`, `libxsimd-dev`).

### Dados disponíveis em `CriticData` (`critic_data.hpp`)

| Campo | Tipo | Conteúdo |
|---|---|---|
| `trajectories.x`, `.y`, `.yaws` | `xt::xtensor<float, 2>`, [batch_size × time_steps] = [2000 × 56] | poses previstas de cada trajetória, no frame do costmap local (`odom`) |
| `state.vx`, `.wz` (e `.vy`) | [2000 × 56] | velocidades de cada amostra, depois dos limites; coluna 0 = velocidade medida |
| `state.cvx`, `.cwz` | [2000 × 56] | controles sorteados (antes do modelo) |
| `state.pose`, `state.speed` | `PoseStamped`, `Twist` | pose do robô no frame do costmap e velocidade medida |
| `path.x`, `.y`, `.yaws` | `xt::xtensor<float, 1>` | plano global transformado e recortado |
| `costs` | `xt::xtensor<float, 1>` [2000] | custo acumulado de cada trajetória; o crítico soma nele |
| `model_dt` | `float` | 0,05 s |
| `fail_flag` | `bool` | liga = todas as trajetórias inviáveis (só o CostCritic/ObstaclesCritic liga) |
| `goal_checker`, `motion_model` | | para críticos que dependem do objetivo ou do modelo |
| `furthest_reached_path_point`, `path_pts_valid` | opcionais | calculados e compartilhados pelos críticos de caminho |

As yaws vêm prontas, então a direção de cada passo é u = (cos θ, sin θ). A velocidade de
cada passo está em `state.vx`, e o comprimento do passo é v·Δt.

### Frame do costmap local e frame do campo

As trajetórias estão no frame `odom` (`global_frame` do costmap local), e o campo
direcional está no frame `map`. O crítico precisa da transformação `odom → map`: uma
consulta ao TF por ciclo, aplicada a todos os pontos (uma rotação e uma translação).

No Gazebo deste trabalho, `odom` coincide com a origem do mundo, mas `map → odom` não é a
identidade. O AMCL publica a correção de localização. O erro dele chegou a 0,56 m no
corredor A numa navegação com sucesso da referência (S1→S3 rep 1; ver também P32). Logo,
a transformação não pode ser omitida.

## 3. Como os custos se somam e como entram os pesos

1. **Ordem dos críticos:** `evalTrajectoriesScores` chama os críticos na ordem de
   `FollowPath.critics`. Antes de cada um, se `fail_flag` estiver ligado, para.
2. **Parcela de cada crítico:** cada um soma em `costs` a parcela `(peso · C_i)^potência`
   por trajetória i. O peso fica dentro da potência; com `cost_power` = 1, é `peso · C_i`.
   - **CostCritic:** C_i = (soma, sobre todos os 56 pontos, do custo 0–253 da célula, ou
     `critical_cost` perto de obstáculo) / 56. O peso é normalizado: `cost_weight` / 254 =
     3,81/254 ≈ 0,015 por unidade de custo do costmap. Trajetórias em colisão recebem
     `collision_cost` = 10⁶. O fail_flag liga se todas colidem.
   - **PathAlignCritic:** C_i = média, sobre os pontos tomados de 3 em 3
     (`trajectory_point_step`), da distância ao ponto do plano de mesmo comprimento de arco.
     Peso 14, sem normalização.
   - **PreferForwardCritic:** C_i = Σ_t max(−v, 0)·Δt (distância andada de ré). Peso 5. Aqui
     `vx_min` = 0, então é sempre 0.
   - Os outros (Goal, GoalAngle, PathFollow, PathAngle, Constraint) seguem o mesmo padrão,
     cada um com o seu peso da configuração.
3. **Termo de controle:** depois dos críticos, o otimizador soma a cada trajetória
   γ/σ_v²·Σ_t u_v,t·ε_v,i,t + γ/σ_ω²·Σ_t u_ω,t·ε_ω,i,t, com γ = 0,015 e ε = ruído da amostra.
4. **Pesos das amostras:** são um softmax com temperatura T = 0,3:
   w_i = exp(−(c_i − min c)/T) / Σ_k exp(−(c_k − min c)/T).
   A nova sequência de controle é a média ponderada dos controles sorteados.
5. **Consequência:** só importam as **diferenças** de custo entre trajetórias, comparadas
   com T. Uma diferença de 0,3 entre duas trajetórias divide o peso da pior por e. Uma
   diferença de 3 divide por e¹⁰ ≈ 22 mil, o que praticamente a elimina. Custos iguais para
   todas as trajetórias não mudam nada. Por isso a escala do crítico direcional (o peso)
   tem de ser escolhida em relação a T e aos pesos dos outros críticos, principalmente
   PathAlign (14) e PathFollow (5), que puxam para o plano.

## 4. Onde o crítico direcional entraria

**Na lista de críticos, depois do CostCritic.** Ele soma uma parcela por trajetória, por
exemplo:

C_dir,i = peso · Σ_t [C(x_t, u_t) − c0(x_t)] · v_t Δt,   com u_t = (cos θ_t, sin θ_t).

- C é a métrica do campo, a mesma de `edge_cost`. Só o excesso direcional sobre o custo
  isotrópico c0 entra, para não contar duas vezes o que o CostCritic já cobra (o costmap).
- **Por ponto:** índice da célula a partir de (x, y) em `map`; leitura de κ, e, ∇h e da
  penalidade da linha central; produto escalar com u; multiplicação pelo passo v·Δt.
- **Depois do CostCritic** porque, se todas as trajetórias colidirem, ele liga
  `fail_flag` e o laço para antes dos críticos seguintes. Não faz sentido gastar tempo com
  elas.
- **Papel esperado:** se o plano global já vem do Smac com o campo, PathAlign e
  PathFollow já levam o robô pelo lado certo. O crítico direcional atua localmente: em
  manobras, ao contornar obstáculos que não estão no mapa e ao voltar para o plano,
  escolhendo o lado e o sentido entre trajetórias próximas.
- **Referência para comparar:** com o Smac original e só o MPPI, a contramão do trajeto
  executado mede o que o controlador sozinho faz. É a referência do I7.0.

## 5. Tempo por ciclo

- **Configuração:** `batch_size` = 2000 trajetórias × `time_steps` = 56 pontos = 112 000
  poses por ciclo. O período de controle é 50 ms (20 Hz).
- **Custo por pose:** cálculo do índice da célula, 4 a 6 leituras de float do campo (300 ×
  160 células, cerca de 1 MB, cabe no cache L2/L3), um cos e um sin (ou reaproveitar as
  yaws), alguns produtos e máximos, e uma multiplicação pela velocidade.
- **Medida aproximada:** o laço escalar equivalente, em C++ com `-O2`, sobre 112 000 poses
  levou **cerca de 2 ms** por ciclo (melhor de 200 repetições), num Intel Core i7-12650H com
  o Gazebo e o Nav2 rodando ao mesmo tempo. O programa está em
  `docs/evidencias/I7.0/bench_critico.cpp`.
  - A transformação `odom → map` acrescenta 112 000 rotações (menos de 0,5 ms).
  - Total: 2 a 3 ms, ou 4 a 6% do período.
- **O MPPI atual:** o `/cmd_vel` saiu a 20,0 Hz em todas as navegações com sucesso da
  referência isolada (`docs/evidencias/I7.0/referencia_gazebo.md`).
  - Nas falhas do corredor C, a taxa média caiu para 15,5–18 Hz. Nesses casos o controlador
    fica parado durante as recuperações e as recusas do planejador, e o `/cmd_vel` não é
    publicado.
  - O aviso "Control loop missed its desired rate of 20 Hz" apareceu 1 vez em cada uma de
    4 das 12 execuções isoladas, todas no corredor C (S2S4_1, S4S2_1, S2S4_3, S4S2_3), e
    nenhuma vez no S1↔S3.
  - Na rodada encadeada houve 1 aviso, durante a falha (P32).
  - O MPPI atual cabe no período com folga pequena: um aviso isolado por execução, todos no
    trecho da lombada. A medida acima mostra que o crítico consome 4 a 6% do período, mas
    não diz quanto do período o MPPI atual já ocupa.
- **Conclusão:** o crítico direcional não deve comprometer os 20 Hz. Se for preciso
  economizar, dá para avaliar só um ponto a cada k (como o PathAlign faz com
  `trajectory_point_step`) ou vetorizar com xtensor.
