# Diário de bordo

Registro dos problemas encontrados nos experimentos, no mesmo formato para todos:
data, o que aconteceu, números, causa provável, o que foi feito, evidências e
situação. Entradas novas vão no fim. As evidências ficam em `docs/evidencias/`.

Etapas citadas: **I9** é o primeiro armazém gerado da especificação (quinas vivas,
sem guarda-corpos, inflação 0,55 / 3,0). **I9b** são os ajustes feitos a partir dos
resultados do I9 (guarda-corpos, concordância, inflação 0,45 / 8,0, modo
planejamento).

Medições, salvo indicação contrária: TurtleBot3 Burger no Gazebo Classic 11,
Nav2 1.1.20, `SmacPlanner2D`, pose verdadeira lida de `/gazebo/get_entity_state`.
O teste de teleop dirige com `/cmd_vel` em linha reta, com correção de rumo, sem
o Nav2. Conta como **ponto fantasma** do LiDAR todo retorno a mais de 0,15 m de
qualquer obstáculo do mapa. Conta como **célula fantasma** toda célula letal
(valor 100) do costmap a mais de 0,3 m de obstáculos do mapa.

---

## P1. AMCL se perde nos corredores com obstáculos cheios no mapa

- **Data:** 2026-12-15 (I9)
- **O que aconteceu:** atravessando os corredores longos (8 m), a estimativa do
  AMCL foi parar dentro da estante 1, em y = 1,945, com o robô no corredor A. A
  odometria estava igual à pose verdadeira, então o erro era só da localização.
- **Números:** erro final de 1,43 m e erro de orientação de até 19,5° com estantes
  e paredes cheias no mapa. Com o mapa por contorno, no mesmo percurso de controle
  (corredor A, sentido −x, a partir de S3), o erro máximo foi 0,318 m (inclui o
  atraso de atualização do `/amcl_pose`), o final foi 0,198 m / 0,3°, e não houve
  célula fantasma.
- **Causa provável:** com o modelo `likelihood_field`, uma partícula dentro de um
  obstáculo cheio ainda encontra células ocupadas perto de cada ponto do scan e
  recebe peso alto. O mapa cheio não se parece com o que o LiDAR vê: ele só enxerga
  a face dos obstáculos, como num mapa feito por SLAM.
- **O que foi feito:** opção `map.obstacle_style: outline` na especificação e no
  gerador. Paredes, estantes, paletes e guarda-corpos aparecem no mapa só por um
  contorno de 0,10 m, com o interior desconhecido (205). A opção `filled` continua
  disponível.
- **Evidências:** `docs/evidencias/I9/costmap_corredorA_controle.json` (controle
  com o contorno). A corrida com o mapa cheio não foi guardada: dela só há os
  números acima.
- **Situação:** resolvido. Ainda sobra um erro ao longo do corredor (ver P8).

## P2. Balanço de pitch nas quinas das rampas

- **Data:** 2026-12-15 (I9), medido de novo no I9b
- **O que aconteceu:** o Burger passa na lombada e na rampa nos dois sentidos, sem
  travar nem tombar. Depois de cada quina, porém, ele balança em pitch por 1 a 2 s,
  muito além da inclinação da rampa. Reduzir a velocidade de 0,2 para 0,1 m/s não
  resolveu.
- **Números (I9):** pitch de até 30,1° na descida de 10° da lombada (0,2 m/s) e
  30,8° a 0,1 m/s. Na rampa de 6°, até 15,7° (0,2 m/s) e 22,9° (0,1 m/s).
- **Causa provável:** dinâmica do modelo do Burger no Gazebo. O chassi tem cerca de
  1 cm de vão livre e o caster fica atrás. Uma mudança brusca de inclinação faz o
  robô pivotar entre as rodas e o caster e quicar.
- **O que foi feito (I9b):** cada quina virou uma concordância parabólica (curva
  vertical), em que a inclinação varia linearmente ao longo de `transition_length`
  (0,5 m), discretizada em `transition_segments` (10) placas retas. A maior quebra
  entre placas vizinhas ficou em 1,0° na lombada e 0,6° na rampa. A inclinação
  máxima de cada lado não mudou (10°/5° e 6°/6°). A altura e as pontas também não
  mudaram. O plano reto encolheu: de 1,49 para 0,49 m na lombada e de 1,30 para
  0,30 m na rampa.
- **Resultado (I9b), mesmo script de teleop:**

  | Vel. (m/s) | Trecho | Pitch mín/máx I9 (°) | Pitch mín/máx I9b (°) | \|pitch\| máx | Amostras com LiDAR vendo chão | Máx. pontos fantasma |
  |---|---|---|---|---|---|---|
  | 0,2 | lombada −x (sobe 5°, desce 10°) | −9,1 / 30,1 | −6,1 / 15,3 | 30,1 → 15,3 | 258/522 → 208/465 | 78 → 52 |
  | 0,2 | lombada +x (sobe 10°, desce 5°) | −15,9 / 10,2 | −11,7 / 6,2 | 15,9 → 11,7 | 294/494 → 158/465 | 46 → 34 |
  | 0,2 | rampa +y | −10,5 / 15,7 | −7,2 / 7,6 | 15,7 → 7,6 | 242/482 → 134/452 | 110 → 90 |
  | 0,2 | rampa −y | −10,5 / 15,6 | −7,2 / 6,9 | 15,6 → 7,2 | 233/480 → 133/451 | 104 → 86 |
  | 0,1 | lombada −x | −9,1 / 30,8 | −6,1 / 12,8 | 30,8 → 12,8 | 446/999 → 318/928 | 80 → 40 |
  | 0,1 | lombada +x | −15,9 / 14,2 | −12,4 / 5,6 | 15,9 → 12,4 | 561/973 → 305/927 | 53 → 36 |
  | 0,1 | rampa +y | −10,5 / 22,8 | −7,1 / 7,1 | 22,8 → 7,1 | 318/947 → 233/897 | 131 → 84 |
  | 0,1 | rampa −y | −10,5 / 22,9 | −7,2 / 7,2 | 22,9 → 7,2 | 319/951 → 220/897 | 131 → 86 |

  Todas as travessias chegaram ao fim, antes e depois.
- **Evidências:** `docs/evidencias/I9/teleop_0.2.json`, `teleop_0.1.json` e
  `teleop_perfis_pitch_lidar.png` (antes); `docs/evidencias/I9b/teleop_0.2.json` e
  `teleop_0.1.json` (depois); o perfil antes/depois está em
  `docs/evidencias/I9b/mapa_planos_perfis.png`.
- **Situação:** muito atenuado. Na rampa de 6°, o pitch medido (7,6°) ficou perto
  da inclinação. Na descida de 10° da lombada ainda há 5° de excesso (15,3°), e a
  subida de 10° chega a 11,7–12,4°. Uma concordância mais longa ou um ângulo menor
  na especificação atenuariam mais.

## P3. Obstáculos fantasma do LiDAR com o robô inclinado

- **Data:** 2026-12-15 (I9), medido de novo no I9b
- **O que aconteceu:** o LiDAR fica a cerca de 0,17 m de altura e não vê as rampas
  de 0,10 m com o robô no plano. Com o robô inclinado (na rampa ou balançando), o
  plano do scan corta o chão, e esses retornos viram células letais nos costmaps,
  inclusive em trechos livres dos corredores. Parte delas continua depois de o
  robô parar: os feixes ao longo do corredor não batem em nada dentro do alcance,
  e o raytracing não limpa essas células.
- **Números, costmap (Nav2 ativo, sem objetivo, 0,2 m/s):**

  | Trecho | Pior momento, local / global | Parado 8 s depois, local / global |
  |---|---|---|
  | Lombada −x a partir de S4, I9 | 68 / 16 | 14 / 32 |
  | Lombada −x a partir de S4, I9b | 39 / 21 | 20 / 24 |
  | Rampa +y em x = 13,0, I9 (duas corridas) | 107 / 131 e 167 / 60 | 11 / 36 e 40 / 12 |
  | Rampa +y em x = 12,6, I9b | 0 / 87 | 0 / 5 |
  | Rampa +y em x = 12,6, I9b, **modo planejamento** | 0 / 0 | 0 / 0 |

- **Causa provável:** geometria. Com o robô inclinado θ, o scan atinge o chão a
  0,17 / tan θ. Qualquer inclinação acima de cerca de 2,8° já põe o chão dentro do
  alcance de 3,5 m do LiDAR. A concordância só tira o excesso de pitch (P2); a
  própria inclinação da rampa continua bastando. Com o pitch menor do I9b, os
  retornos caem a cerca de 1,6 m ou mais, fora da janela de 3 × 3 m do costmap
  local. Por isso o local ficou em 0 na rampa e o global não.
- **O que foi feito (I9b):** concordância (P2) e modo planejamento
  (`planning_mode:=true`, arquivo `nav2_params_burger_planning.yaml`), em que o
  costmap global usa só a camada estática e a de inflação. Nesse modo o plano
  não depende do que o LiDAR viu. No modo normal, o problema continua.
- **Evidências:** `docs/evidencias/I9/rviz_costmap_lombada.png`,
  `rviz_costmap_rampa.png`, `costmap_lombada.json` e `costmap_rampa.json` (antes);
  `docs/evidencias/I9b/costmap_lombada.json`, `costmap_rampa_centro_normal.json` e
  `costmap_rampa_centro_planejamento.json` (depois).
- **Situação:** aberto no modo normal e contornado no modo planejamento. Opções
  ainda não testadas: limitar o alcance de marcação (`obstacle_max_range`) do
  obstacle/voxel layer, `inf_is_valid: true` para limpar com leituras sem
  retorno, ou filtrar o scan pela inclinação do robô.

## P4. Degrau lateral da rampa leste e falha S1 → S3

- **Data:** 2026-12-15 (I9)
- **O que aconteceu:** a rampa leste só tem inclinação nas pontas norte e sul; nas
  laterais é um degrau de até 0,10 m. No mapa ela é espaço livre, e o LiDAR não vê
  o degrau. O plano de S1 até S3 cortou o canto da rampa, e o robô ficou apoiado de
  lado sobre ela.
- **Números:** S1 → S3 terminou em FAILED, com 23 recuperações, parado a 3,82 m de
  S3, em (11,76, 4,16), com z = 0,049 m e cerca de 25° de rolagem. O plano tinha 9
  poses sobre a rampa. Pelo log, o planejador acusou "Starting point in lethal
  space" 7 vezes e o DWB acusou "No valid trajectories" 16 vezes. S3 → S1 deu
  certo (61 s), porque o plano contornou a rampa.
- **Causa provável:** o mapa e o costmap não representam o degrau lateral. A rampa
  é livre por especificação, e o sensor não alcança 10 cm.
- **O que foi feito (I9b):** guarda-corpos de 0,30 m de altura e 0,05 m de
  espessura nas duas laterais da rampa leste e da lombada, por fora da largura, em
  todo o comprimento. Eles entram no mundo e no mapa (contorno), e o acesso fica só
  pelas pontas. Parâmetros: `guardrails.height`, `guardrails.thickness` e
  `guardrails: true` em cada rampa.
- **Resultado (I9b):** S1 → S3 e S3 → S1 com sucesso, sem recuperações, em 53,9 s e
  53,5 s, com erros finais de 0,083 m e 0,145 m. Nenhum plano passa sobre a rampa.
- **Evidências:** `docs/evidencias/I9/nav_S1-S3_falha.json` e `nav_S3-S1.json`
  (antes); `docs/evidencias/I9b/nav_S1-S3-S1.json` (depois).
- **Situação:** resolvido. Na lombada, os guarda-corpos coincidem com a face da
  estante 2 e com a parede norte, que já fechavam as laterais (ver P7).

## P5. Nav2 escolhe o corredor B por causa da inflação

- **Data:** 2026-12-15 (I9)
- **O que aconteceu:** sem custo direcional, o esperado era o caminho mais curto,
  pelo corredor A. O SmacPlanner2D escolheu o B nos dois sentidos.
- **Números:** plano pelo B com 14,1 m, contra 12,2 m pelo A. Com
  `cost_travel_multiplier` em 0,0 (mudado em execução, não no arquivo), o plano
  passou pelo A (12,19 m, y médio de 0,93).
- **Causa provável:** com `inflation_radius` 0,55 e `cost_scaling_factor` 3,0, o
  corredor A (1 m de largura) fica todo dentro da inflação. No centro, o custo é
  77. Com `cost_travel_multiplier` 2,0, atravessar 8 m com esse custo sai mais caro
  que os 1,9 m a mais pelo B, que tem centro de custo zero.
- **O que foi feito (I9b):** inflação de 0,45 m e fator 8,0 nos dois costmaps. O
  Nav2 infla até ceil(raio / resolução) células, e a célula central do corredor fica
  a 0,50 m (10 células) do obstáculo, então o raio precisa ser ≤ 0,45. Custo em
  função da distância ao obstáculo: 175 a 0,15 m, 117 a 0,20 m, 35 a 0,35 m, 15 a
  0,45 m e 0 no centro. Na passagem leste da rampa (0,65 m), o mínimo é 35.
  `cost_travel_multiplier: 2.0` continua explícito no arquivo.
- **Resultado (I9b):** pelo ComputePathToPose, S1 → S3 tem 12,25 m e S3 → S1 tem
  12,18 m, os dois pelo corredor A, em y entre 0,575 e 0,653 (centro de custo zero).
  O resultado é o mesmo no modo normal e no modo planejamento. Na navegação real,
  os dois sentidos foram pelo A.
- **Evidências:** `docs/evidencias/I9b/plan_planning_mode_*_S1S3.json`,
  `*_S3S1.json` e `mapa_planos_perfis.png`.
- **Situação:** resolvido. A faixa de custo zero no corredor A tem só 0,10 m (2
  células); qualquer aumento de raio volta a encarecer o corredor.

## P6. Medição de células fantasma na rampa depende da linha percorrida

- **Data:** 2026-12-15 (I9b)
- **O que aconteceu:** repetindo o teste de costmap na rampa com a mesma linha do I9
  (x = 13,0), o costmap local deu 0 células fantasma.
- **Causa:** o critério de célula fantasma (mais de 0,3 m de obstáculo do mapa)
  passou a excluir a faixa perto do guarda-corpo (x = 13,2), que fica a 0,2 m dessa
  linha. Na linha central (x = 12,6), o local também deu 0, mas pela causa física
  descrita em P3: os retornos caem fora da janela local.
- **O que foi feito:** o teste da rampa no I9b usa x = 12,6. Por isso, a comparação
  da rampa com o I9 (feito em x = 13,0, sem guarda-corpos) não é de mesma base.
- **Evidências:** `docs/evidencias/I9b/costmap_rampa_centro_normal.json`.
- **Situação:** registrado como limitação do método.

## P7. Guarda-corpos da lombada são redundantes

- **Data:** 2026-12-15 (I9b)
- **O que aconteceu:** a lombada ocupa toda a largura do corredor C (y 5,9–6,9).
  Os guarda-corpos dela, por fora da largura, ficam sobre a face da estante 2 (y
  5,85–5,9) e dentro da parede norte (y 6,9–6,95).
- **Consequência:** não mudam nem o mundo nem o mapa de forma perceptível. As
  laterais da lombada já eram fechadas.
- **O que foi feito:** nada. Ficaram para a especificação continuar coerente se a
  lombada for estreitada.
- **Situação:** só informativo.

## P8. Erro residual do AMCL ao longo dos corredores

- **Data:** 2026-12-15 (I9 e I9b)
- **O que aconteceu:** mesmo com o mapa por contorno, o AMCL acumula erro na direção
  do corredor durante as travessias longas e nas rampas.
- **Números:** corredor A plano: máximo de 0,318 m. Lombada: máximo de 0,457 m no
  I9 e 0,501 m no I9b. Rampa: 0,41 m no I9 e 0,52 m / 11,1° no I9b.
- **Causa provável:** nos corredores de 8 m, o LiDAR (alcance de 3,5 m) vê duas
  paredes paralelas e quase nada que fixe a posição ao longo delas. Nas rampas,
  some ainda o scan inclinado.
- **O que foi feito:** nada ainda. Nas navegações S1 ↔ S3 do I9b, o erro final ficou
  abaixo de 0,15 m.
- **Situação:** aberto. Opções: ajustar o AMCL (`laser_max_range`, ruídos
  `alpha`), pôr referências nos corredores (pilares, paletes), ou usar a pose
  verdadeira nos experimentos que só medem o planejador.
