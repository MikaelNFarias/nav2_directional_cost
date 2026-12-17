# Diário de bordo

Registro dos problemas encontrados nos experimentos, no mesmo formato para todos:
data, o que aconteceu, números, causa provável, o que foi feito, evidências e
situação. Entradas novas vão no fim. As evidências ficam em `docs/evidencias/`.

Etapas citadas: **I9** é o primeiro armazém gerado da especificação (quinas vivas,
sem guarda-corpos, inflação 0,55 / 3,0). **I9b** são os ajustes feitos a partir dos
resultados do I9 (guarda-corpos, concordância, inflação 0,45 / 8,0, modo
planejamento). **I9c** alarga o salão, os corredores e as passagens da área leste.
**I9d** centraliza a rampa leste e gera as capturas do mundo.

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
- **Situação:** resolvido no I9b, mas frágil. A faixa de custo zero no corredor A
  tinha só 0,10 m (2 células), e qualquer aumento de raio voltava a encarecer o
  corredor. No I9c os corredores foram alargados (ver P9).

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
- **Situação:** resolvido no I9d. Nas capturas do Gazebo, as faces coplanares
  com a estante e a parede apareciam como listras (z-fighting). O gerador passou a
  omitir o guarda-corpo que fica inteiro dentro de uma parede ou estante pelo menos
  tão alta, e avisa quais omitiu. A especificação continua com `guardrails: true`,
  e o mapa ficou idêntico, byte a byte.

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

## P9. Corredores e passagens alargados (mudança de dimensões)

- **Data:** 2026-12-15 (I9c)
- **Motivo:** no I9b, a faixa de custo zero no centro do corredor A (1,0 m) tinha
  0,10 m. Escolher o caminho mais curto dependia de ajuste fino da inflação: com
  raio de 0,46 m ou mais, o centro já seria inflado (P5).
- **O que mudou (só na especificação; o gerador não mudou):**

  | Item | I9 / I9b | I9c |
  |---|---|---|
  | Salão | 14 x 7 m | 15 x 8 m |
  | Corredor A (mão única +x) | y 0,1–1,1 (1,0 m) | y 0,1–1,5 (1,4 m) |
  | Estante 1 | y 1,1–2,7 | y 1,5–3,0 |
  | Corredor B (mão dupla) | y 2,7–4,3 (1,6 m), centro 3,5 | y 3,0–5,0 (2,0 m), centro 4,0 |
  | Estante 2 | y 4,3–5,9 | y 5,0–6,5 |
  | Corredor C (mão única −x) | y 5,9–6,9 (1,0 m) | y 6,5–7,9 (1,4 m) |
  | Lombada | x 6,0–9,2, y 5,9–6,9 | x 6,0–9,2, y 6,5–7,9 (mesmo perfil) |
  | Rampa leste | x 12,0–13,2, y 2,0–5,2 | x 12,4–13,6, y 2,4–5,6 (mesmo perfil) |
  | Passagens ao lado da rampa (descontados os guarda-corpos) | 0,95 m a oeste e 0,65 m a leste | 1,35 m a oeste e 1,25 m a leste |
  | S1 / S2 | (1,0, 1,5) / (1,0, 5,5) | (1,0, 0,8) / (1,0, 7,2) |
  | S3 / S4 | (13,0, 0,6) / (13,0, 6,4) | (14,0, 0,8) / (14,0, 7,2) |

  As estações ficam nos cantos, na linha dos corredores A e C, a 1,6 m ou mais da
  rampa. A orientação das estações e a posição dos paletes não mudaram. A vista
  do RViz foi recentralizada em (7,5, 4,0).
- **Números (costmap global, modo planejamento, inflação 0,45 / 8,0):** faixa de
  custo zero medida nos cortes x = 4, 7 e 10 (igual nos três):

  | Corredor | Faixa de custo zero | Largura |
  |---|---|---|
  | A | y 0,55–1,05 | 0,50 m |
  | B | y 3,45–4,55 (mão sul 3,45–4,0; mão norte 4,0–4,55) | 1,10 m (0,55 m por mão) |
  | C | y 6,95–7,45 | 0,50 m |

  Em y = 4,0, ao lado da rampa: a passagem oeste tem custo zero de x = 11,0 a 11,9
  (aberta para a boca do corredor B), e a leste de x = 14,10 a 14,45 (0,35 m).
- **Teste:** ComputePathToPose no modo planejamento. S1 → S3 e S3 → S1 têm 13,0 m
  cada, os dois pelo corredor A, retos em y = 0,775 entre as estantes, e nenhuma
  pose passa sobre a rampa.
- **Evidências:** `docs/evidencias/I9c/rviz_costmap_global_planejamento.png`,
  `plan_planejamento_S1S3.json` e `plan_planejamento_S3S1.json`.
- **Situação:** feito. Agora o raio de inflação pode chegar a 0,65 m nos corredores
  A e C antes de o centro ser inflado. As medições de pitch, fantasmas e AMCL de P2,
  P3 e P8 foram feitas na geometria anterior e não foram repetidas no I9c.

## P10. Rampa centralizada, linha da origem no RViz e cores trocadas nas capturas

- **Data:** 2026-12-15 (I9d)
- **Rampa leste:** passou de x 12,4–13,6 para x 12,35–13,55, com o mesmo
  comprimento, perfil e posição em y (2,4–5,6). Descontados os guarda-corpos, as
  passagens ficaram iguais: 1,30 m a oeste (x 11,0–12,30) e 1,30 m a leste (x
  13,60–14,90); antes eram 1,35 e 1,25 m. A faixa de custo zero (costmap global, modo
  planejamento, cortes y = 2,7 e 5,3) tem 0,40 m nas duas: x 11,45–11,85 e
  14,05–14,45. Em y = 4,0, a oeste, ela vai de 11,0 a 11,85, porque ali fica a boca
  do corredor B. Os corredores não mudaram: A e C com 0,50 m e B com 1,10 m.
- **Linha reta da origem até o robô no RViz:** aparecia nas capturas do I9.
  Confirmei com o robô em S3: o `odom` fica em (0,000, 0,000), e o
  `base_footprint`, em (14,000, 0,800). O plugin de tração do Gazebo publica a
  odometria na origem do mundo, e o display TF desenha uma seta de cada frame até o
  pai (`base_footprint` → `odom`). Era só visualização: em `rviz/warehouse.rviz`,
  o TF ficou com `Show Arrows: false` (os eixos continuam). A captura seguinte, com
  o robô no mesmo lugar, não tem mais a linha.
- **Cores trocadas nas capturas do RViz:** o conversor de capturas (xwd → PNG, fora
  do repositório) lia `visual_class` no lugar de `red_mask` e trocava vermelho e
  azul. Por isso, nas capturas do I9 e do I9c, a faixa inscrita do costmap saía
  amarela em vez de ciano, e a inflação saía rosa. Achei o erro ao configurar o
  plano em azul (0, 120, 255) e vê-lo laranja. Corrigi o conversor e troquei os
  canais R e B de `I9/rviz_costmap_lombada.png`, `I9/rviz_costmap_rampa.png` e
  `I9c/rviz_costmap_global_planejamento.png`. As capturas do Gazebo saem direto
  do tópico de imagem e não foram afetadas.
- **Iluminação do mundo:** as capturas do Gazebo saíam escuras. O mundo ganhou um
  bloco `<scene>` (luz ambiente de 0,6, fundo claro). É só visual e não muda
  geometria, atrito nem mapa.
- **Como as capturas foram feitas:** as do Gazebo usam câmeras criadas como sensores
  no mundo (1920 x 1080), sem a janela do gzclient. A vista de cima está a 30 m de
  altura, com campo de visão de 30°; é perspectiva, então as estantes mostram
  um pouco das laterais. As do RViz usam `rviz/warehouse_capture.rviz` e
  `scripts/publish_stations.py`.
- **Evidências:** `docs/evidencias/I9d/gazebo_cima_salao_inteiro_burger_S1.png`,
  `gazebo_perspectiva_lombada_corredor_C.png`,
  `gazebo_perspectiva_rampa_leste_guarda_corpos.png`,
  `rviz_cima_mapa_costmap_global_estacoes.png` e
  `rviz_cima_mapa_costmap_global_estacoes_plano_S1_S3.png`.
- **Situação:** feito. O plano S1 → S3 da captura passa pelo corredor A (261 poses).

## P11. Pontos do Smac que afetam a integração do custo direcional

- **Data:** 2026-12-15 (análise do Smac, antes do I6)
- **O que aconteceu:** a leitura do `nav2_smac_planner` (relatório em
  `docs/analise_smac.md`) mostrou quatro pontos que impedem uma integração ingênua:
  1. com c0 = 1, a métrica combinada dá C = 1,08 em terreno plano fora do campo
     (c_b = 1 + ε·C_rr), e não 1. O Smac ligado sem campo custaria 8% a mais por
     célula que o original;
  2. no Smac 2D, a heurística também é a régua da tolerância do objetivo
     (`a_star.cpp:302`, `:333`, `:384-386`). Escalá-la por C_min dentro de
     `Node2D::getHeuristicCost` encolheria a tolerância de 0,125 m para cerca de 0,10 m;
  3. em passos de 8-vizinhança, o ponto médio usado por `edge_cost` cai exatamente na
     borda entre células (passo reto) ou num canto (diagonal). O `floor` então depende
     do arredondamento;
  4. no Híbrido-A*, a expansão analítica aceita o trecho final até o objetivo (até
     3 m) sem somar custo de travessia (`analytic_expansion.cpp:213-241`). O custo
     direcional não atuaria ali.
- **Verificação:** o C_min do `field_warehouse` validado em todas as 48 000 células
  (não só nas livres) é o mesmo, 0,8142. Fora da grade, C = 1,08. A heurística
  h = 0,8142 · distância continua admissível.
- **O que foi feito:** nada no código. As propostas estão na seção 4 de
  `docs/analise_smac.md`: normalizar C pelo valor no plano, especializar
  `AStarAlgorithm<Node2D>::getHeuristicCost` e avaliar a métrica por célula de
  origem e destino.
- **Situação:** itens 1 e 3 resolvidos no I6.0:
  - **item 1:** c_b = c0. O termo ε·C_rr saiu do núcleo, da biblioteca C++ e de
    `rules_warehouse.yaml`. Regras e arquivos de campo que ainda tragam `C_rr` são
    recusados com mensagem clara.
  - **item 3:** `edge_cost` avalia a métrica na célula de destino.

  Com isso, o campo regerado tem q máximo de 0,6367 e C_min de 0,7361, os dois na
  célula (136,135); antes eram 0,6273 e 0,8142. Fora do campo, C = 1. Os itens 2 e 4
  ficam para a modificação do Smac.

## P12. Cantos oeste do anel de circulação eram junções em "T"

- **Data:** 2026-12-15 (I3.4, corrigido no I3.4b)
- **O que aconteceu:** na primeira versão do `rules_ring.yaml` (I3.4), os trechos sul
  e norte iam de x = 0,1 a 14,9, mas o trecho oeste fica em x 1,6–2,9. Assim, os
  cantos noroeste e sudoeste eram junções em "T", e não curvas em "L":
  - no norte, a faixa a oeste do trecho oeste (x 0,1–1,6, y 6,5–7,9) continuava com
    sentido −x, ou seja, apontava para a parede, num bolsão sem saída a favor do
    fluxo;
  - no sul, a mesma faixa saía da parede no sentido +x.
- **Causa:** a especificação das regras. Os trechos sul e norte foram definidos até a
  parede (x = 0,1), em vez de até a borda externa do trecho oeste (x = 1,6). O código
  do campo estava certo: ele só soma os retângulos pedidos.
- **Correção (I3.4b):** sul e norte passaram a começar em x = 1,6:
  - sul: `[[1.6, 0.8], [14.9, 0.8]]`;
  - norte: `[[14.9, 7.2], [1.6, 7.2]]`.

  Nada mais mudou. O `field_ring` e `docs/evidencias/I3/campo_anel.png` foram
  gerados de novo.
- **Verificação depois da correção:**
  - os quatro cantos ficam em "L", com κ = 1 e seta na diagonal da curva no centro:
    SE +45°, NE +135°, NW −135° e SW −45°;
  - ao longo da linha central do anel (3680 pontos), κ = 1 em todos e o desvio
    máximo da seta para o sentido da volta é de 45°, só nos cantos;
  - nenhuma célula com κ > 0 em x < 1,6 (antes eram 21 776 células com campo, agora
    são 20 096). A área oeste, com os pilares, fica sem regra;
  - q máximo e C_min não mudaram (0,6367 e 0,7361, na lombada C);
  - o teste C++ `Field.AnelDeCirculacao` passou a conferir que não há campo em
    x = 0,8 e x = 1,575.
- **Evidências:** `docs/evidencias/I3/campo_anel.png`.
- **Situação:** resolvido.

## P13. As estações caem uma célula abaixo e à esquerda no planejador

- **Data:** 2026-12-15 (I6.1)
- **O que aconteceu:** pedindo o plano de S1 (1,0, 0,8) a S3 (14,0, 0,8), o Smac começa
  na célula (19, 15), centro (0,975, 0,775), e termina na (279, 15), centro
  (13,975, 0,775). Pela conta com 0,05 exato, seriam as células (20, 16) e (280, 16).
- **Causa:** a resolução do costmap vem do mapa em float32: 0,05000000074505806, e não
  0,05. O `worldToMap` do Costmap2D trunca (x − origem)/resolução. Para coordenadas
  que são múltiplos exatos de 0,05, o resultado fica um pouco abaixo do inteiro
  (1,0/0,0500000007 = 19,9999997) e vai para a célula anterior. Isso vale para as
  quatro estações: S1 → (19, 15), S2 → (19, 143), S3 → (279, 15), S4 → (279, 143).
  Cada plano começa e termina a 2,5 cm em x e em y da estação.
- **O que foi feito:**
  - nada no Nav2, que se comporta assim também em execução: o plano do I9c tem
    exatamente essas células;
  - o costmap congelado guarda a resolução como o Costmap2D a usa
    (0,05000000074505806), para a ferramenta offline reproduzir o mesmo arredondamento;
  - os pares aleatórios usam o centro da célula, que não sofre esse efeito.
- **Verificação:** com essa resolução, os 12 planos entre estações da ferramenta
  offline são idênticos, bit a bit, aos pedidos ao Nav2 em execução, e o S1 → S3 e o
  S3 → S1 são idênticos aos do I9c.
- **Situação:** registrado. Ao comparar caminhos com as coordenadas das estações,
  usar as células acima.

## P14. Custo lido do CSV de referência parecia diferir em ~5e-7

- **Data:** 2026-12-15 (I6.2)
- **O que aconteceu:** na primeira execução do teste (b), o custo final de quase todos
  os planos aparecia diferente da referência do I6.1 em até 5e-7, acima da tolerância
  de 1e-9. Isso acontecia até no caso desligado, que é idêntico bit a bit, e com o mesmo
  texto impresso dos dois lados (por exemplo 138.769562 x 138.769562).
- **Causa:** erro no teste, não no Smac. O custo do Smac é float, e o
  `summary.csv` o guarda com `%.9g`, que basta para voltar ao float exato. O teste lia o
  texto como double (`stod`), e esse double fica a até meio dígito da 9ª casa do float
  (~5e-7 em custos de centenas).
- **O que foi feito:** o teste converte o texto da referência com `stof`, voltando ao
  float exato, antes de comparar com tolerância. A comparação bit a bit do texto
  (`%.9g`) continua no teste.
- **Verificação:** com a correção, a maior diferença é 0 nos 212 planos, nos casos (a) e
  (b). Antes dela, os planos que falhavam já tinham o mesmo texto `%.9g` nos dois lados.
- **Situação:** resolvido. Ao comparar custos dos CSVs, ler a coluna como float32.

## P15. A conferência da grade do campo roda antes de o costmap ter o tamanho do mapa (resolvido no I6.4)

- **Data:** 2026-12-15 (I6.3)
- **O que aconteceu:** na simulação, com `directional_cost.enabled: true` e o
  `field_warehouse`, o `planner_server` falhou no `configure`:
  "a grade do campo ... nao e a do costmap: campo 300 x 160 celulas ...; costmap 100 x
  100 celulas". Na ferramenta offline e no `test_smac2d_plugin`, a conferência passa.
- **Causa:** o `SmacPlanner2D::configure` (I6.2) confere a grade no costmap global como
  ele está naquele momento. Nesse ponto, o `Costmap2DROS` ainda tem o tamanho dos
  parâmetros (padrão 5 m x 5 m = 100 x 100 células). A camada estática só redimensiona
  o costmap para o mapa (300 x 160) quando o mapa chega, depois da ativação. Pelo mesmo
  motivo, nada confere a grade de novo depois desse redimensionamento: se o mapa fosse
  outro, o campo seria indexado errado sem aviso.
- **O que foi feito:** nada no Smac, como pedido no I6.3. Para a simulação desta
  etapa, o arquivo de parâmetros da execução (fora do repositório) declarou no
  `global_costmap` o tamanho e a origem do mapa (`width: 15`, `height: 8`, `origin_x: 0`,
  `origin_y: 0`). Assim o costmap já nasce com a grade do mapa, e a camada estática não
  o muda.
- **Verificação:** com esse contorno, o `planner_server` carregou o campo ("custo
  direcional LIGADO ... heuristica x 0.736107826 = C_min"). Os planos S1 → S3 e S3 → S1
  (armazém) e S1 → S4 e S4 → S1 (anel) saíram idênticos, bit a bit, aos da ferramenta
  offline.
- **Correção (I6.4):**
  - o `configure` só carrega o campo e confere o `C_min`;
  - a grade (tamanho, origem, e resolução em float32) é conferida no `createPlan`, a
    cada plano, no costmap que o plano usa, pela nova função `checkDirectionalGrid`;
  - se a grade não bate, o plano falha com a mensagem no log (`ERROR`, "failed to
    create plan, ... nao e a do costmap ...") e o Smac devolve um plano vazio. Ele nunca
    planeja sem o campo;
  - a ferramenta `smac2d_offline` faz o mesmo no `plan()`;
  - o launch ganhou `directional_cost:=true`, que liga o campo do `field_file` no
    `GridBased`, sem arquivo de parâmetros à parte.
- **Verificação (I6.4):**
  - `test_smac2d_plugin` (`GradeConferidaACadaPlano`): com o costmap de 100 x 100 no
    `configure`, o plano falha; depois de redimensionado para 300 x 160, o mesmo plugin
    planeja;
  - `test_smac2d_reference` (`GradeDiferenteEhRecusada`): grade, resolução ou origem
    diferentes recusam o plano;
  - na simulação em modo planejamento, sem contorno, com `directional_cost:=true`:
    S1 → S3, S3 → S1, S1 → S4 e S4 → S1 saíram idênticos, bit a bit, aos da ferramenta
    offline do I6.3, com o `field_warehouse` e com o `field_ring` (e aos planos do
    Nav2 gravados no I6.3, onde há). Nenhum "failed to create plan" no log.
- **Situação:** resolvido no I6.4.

## P16. No field_ring lido do arquivo, kappa passa de 1 por 3e-8 e o field_visualizer recusa o campo (resolvido no I6.4)

- **Data:** 2026-12-15 (I6.3)
- **O que aconteceu:** com `field_file:=field_ring.yaml`, o `field_visualizer` morreu ao
  iniciar com `ValueError: kappa deve estar em [0, 1] em todas as celulas`, dentro do
  cálculo do q (`validate_field` → `corridor_metric`). Com o `field_warehouse`, ele
  funciona.
- **Causa:** o arquivo guarda kappa·e em float32. O `load_field` recalcula
  kappa = |kappa·e|, e nas células em que a seta não está nos eixos (cantos do anel,
  e = (0,936, −0,352), por exemplo), o arredondamento dá kappa = 1,0000000307. São 120
  células do `field_ring`; no `field_warehouse`, nenhuma (todas as setas estão nos
  eixos). O gerador valida o campo em float64, antes de gravar, e por isso não viu.
  O Smac (C++) não confere kappa <= 1 e usa o campo normalmente.
- **O que foi feito:** nada no código. Para a captura do anel, as setas foram publicadas
  por um script temporário, fora do repositório, com as mesmas funções e cores do
  `field_visualizer` (`corridor_arrows`, `slope_arrows`, `arrow_marker`), mas sem o q.
- **Verificação:** `load_field(field_ring)` dá kappa máximo de 1,0000000306982257 em 120
  células (linhas j = 8…, colunas i = 55 e 274, entre outras). O `field_warehouse` tem
  kappa máximo de 1 exato.
- **Correção (I6.4):**
  - o `load_field` (Python), usado pelo `validate_field` e pelo `field_visualizer`,
    aceita kappa até 1 + 1e-6 (`KAPPA_READ_TOL`) e satura em 1; acima disso, recusa o
    arquivo com a célula na mensagem;
  - e continua sendo kappa·e / |kappa·e|;
  - os campos não foram regenerados (os resultados do I6.3 continuam valendo). O C++
    não mudou.
  - Efeito colateral conhecido: gravar de novo um campo lido (`save_field`) mudaria em
    até 1 ulp do float32 o kappa·e dessas 120 células.
- **Verificação (I6.4):**
  - testes novos em `test_directional_field.py`:
    - os bytes reais da célula (8, 55) do anel (|kappa·e| = 1 + 3e-8) são lidos com
      kappa = 1 e passam no `validate_field`;
    - 1 + 1e-5 é recusado;
    - o `field_ring` do repositório carrega com kappa máximo de 1 e q < 1;
  - na simulação com `show_field:=true` e o `field_ring`, o `field_visualizer` subiu e
    publicou as setas (680 de corredor).
- **Situação:** resolvido no I6.4.

## P17. Andar a favor custa c0, o mesmo que fora do campo: o campo não atrai o plano

- **Data:** 2026-12-15 (I6.3)
- **O que aconteceu:** os planos com campo evitam andar contra as setas, mas não
  procuram a faixa a favor. Três exemplos, nas figuras de `docs/evidencias/I6.3/`:
  - **Armazém, S3 → S1** (`warehouse_S3_S1.png`, `rviz_warehouse_S3_S1.png`): o
    original vai pelo corredor A, contra a mão, com custo direcional 28,40. O plano com
    campo vai pelo corredor B (16,14 m, custo 16,72), mas em toda a extensão anda na
    linha j = 80 (y = 4,025). Essa linha fica na mão certa (−x), mas colada na divisória
    das duas mãos, onde kappa = 0,02. O centro da sua mão, em y ≈ 4,3, tem kappa = 1.
  - **Anel, S1 → S4** (`ring_S1_S4.png`, `rviz_ring_S1_S4.png`): em vez de seguir a
    faixa sul até o canto e subir pela faixa leste (a favor), o plano sai da faixa sul
    em x ≈ 11 e sobe pela rampa leste, que fica fora do anel (17,51 m, custo 18,64).
  - **Anel, S4 → S1** (`ring_S4_S1.png`, `rviz_ring_S4_S1.png`): o plano não dá a volta
    pelo anel; corta pelo corredor B, que não tem regra, como o original fazia.
- **Causa:** está no modelo, não no código. Com kappa = 1, a favor dá
  C = c_b(1 + a) − a·c_b = c_b = c0: andar a favor custa exatamente o mesmo que andar
  fora do campo. O campo só cobra de quem anda contra (3·c0) ou de lado (2·c0); ele não
  oferece desconto. Por isso, para o planejador:
  - a divisória (kappa ≈ 0) e o centro da faixa custam o mesmo, e o empate vai para a
    reta mais curta;
  - subir a rampa (C ≈ 1,31·c0 a 5°, em cerca de 3,2 m) sai mais barato que o desvio de
    cerca de 2 m pela faixa leste;
  - o corredor B, sem regra, é atalho livre no anel.
- **O que foi feito:** nada (pedido do I6.3: registrar, não corrigir).
- **Verificação:** no caminho bruto, o plano com campo nunca custa mais que o original
  avaliado no mesmo campo (0 de 424 casos). O custo pelo `edge_cost` bate com o custo do
  próprio Smac × resolução (erro relativo < 1e-6). Ou seja, o Smac minimiza o que o
  modelo define.
- **Decisão e implementação (I6.5):** penalizar a linha central dos corredores de mão
  dupla, c0' = c0·(1 + γ·b(d)), com b(d) = cos²(πd/(2w)) para |d| < w (γ = 0,5,
  w = 0,3 m, no arquivo de regras). O campo ganhou o canal b (formato versão 2); Python
  e C++ leem as versões 1 e 2. Testes: em cima da linha central o custo é (1 + γ)·c0; a
  d ≥ w nada muda; com γ = 0 ou sem mão dupla, idêntico; C_min e heurística iguais;
  golden Python × C++ com 30 000 casos (10 000 da métrica com γ·b > 0 em 4 775, e 2 ×
  10 000 arestas, uma delas sobre um campo com b > 0 no destino de 3 717), erro máximo
  1,5e-14.
- **Resultado (I6.6):** campos gerados de novo com γ = 0,5 e w = 0,3 m (sem ajuste) e
  os 212 planos refeitos (`experiments/results/I6.6/`).
  - Armazém: 102 de 212 planos mudaram, todos no corredor B. A integral de b ao longo
    dos caminhos brutos caiu de 41,3 m para 2,9 m nos 12 pares entre estações e de
    409,9 m para 40,4 m nos 200 aleatórios. Os seis pares entre estações que passam pelo
    B saíram das linhas y = 3,875–4,125 (b de 0,63 a 0,98) para y = 3,675/3,725 (+x,
    mão sul) e 4,275/4,325 (−x, mão norte), todos do lado certo. Planos 100% na mão
    certa dentro do B: de 23 para 43 nos aleatórios.
  - O plano não vai até o meio da mão (y = 3,5 ou 4,5): para na primeira linha em que
    b é zero ou quase. S2 → S4 e S3 → S1 andam em y = 3,725 e 4,275, onde b = 0,017
    (dentro da faixa d < w, por isso a "faixa" ainda mede 8,5 m nesses dois); S1 → S4,
    S2 → S3, S3 → S2 e S4 → S1 andam onde b = 0. Com γ = 0,5, b = 0,017 custa 0,85%
    a mais por metro; descer mais uma linha exigiria passos de lado a mais na entrada e
    na saída do corredor.
  - Um plano anda pela linha central do lado errado: R058 (P21).
  - Anel: os 212 planos idênticos aos do I6.3.
  - Ao vivo: S3 → S1 no Nav2 em modo planejamento é idêntico ao offline (295 poses).
  - Testes: os que liam o `field_warehouse` do repositório como versão 1 (leitura em
    C++, golden das arestas sem penalidade, C_min no Python) passaram a usar uma cópia
    congelada dele (`directional_cost_cpp/test/data/field_warehouse_v1`, os mesmos bytes
    do campo de antes); `make_golden.py` reproduz as referências sem mudar valores.
  - Figuras: `docs/evidencias/I6.6/warehouse_S3_S1.png` e `warehouse_S2_S4.png`;
    tabela: `docs/evidencias/I6.6/corredor_b.md`.
- **Situação:** resolvido no armazém para os planos que atravessam o corredor B. Fica
  o caso de R058 (P21), em que a meta está dentro do corredor.

## P18. O suavizador não conhece o campo: depois de suavizado, o plano com campo às vezes custa mais que o original

- **Data:** 2026-12-15 (I6.3)
- **O que aconteceu:** no caminho bruto, o plano com campo nunca custa mais que o
  original avaliado no mesmo campo. Depois do suavizador, isso se inverte em parte dos
  pares:

  | Campo | Pares entre estações | 200 pares aleatórios |
  |---|---|---|
  | armazém | 4 de 12 | 64 de 200 (média +0,42%, máximo +1,92% no R187) |
  | anel | 1 de 12 | 51 de 200 (média +0,73%, máximo +5,01% no R032) |

- **Causa:** o suavizador do Smac (o mesmo para os dois planos) só olha a geometria e o
  costmap, não o campo. Boa parte desses pares é empate no caminho bruto: custo igual,
  caminho diferente. São 4 de 4 e 24 de 64 no armazém, e 1 de 1 e 26 de 51 no anel. A
  heurística escalada por C_min muda a ordem da fila, o desempate vai para outro
  caminho de mesmo custo, e esse outro caminho suaviza um pouco pior. Exemplo: S1 → S2,
  com o mesmo custo bruto de 6,94, mas 6,74 m suavizado contra 6,69 m. Nos outros
  pares, o ganho no bruto era pequeno (até ~4%) e a suavização o desfez.
- **O que foi feito:** nada. Os dois custos (bruto e suavizado) estão gravados em
  `experiments/results/I6.3/*/*/directional.csv`.
- **Situação:** aberto. A suavização tira em média 1,6–2,5% do custo direcional dos
  dois planos, então o efeito líquido é pequeno. Mas o plano que o Nav2 entrega não é
  exatamente o ótimo do campo.

## P19. Com o campo, a busca expande de 2 a 3 vezes mais nós

- **Data:** 2026-12-15 (I6.3)
- **O que aconteceu:** comparando o Smac com campo com o original, nos mesmos pares:

  | Campo, conjunto | Nós expandidos | Tempo médio |
  |---|---|---|
  | armazém, 12 pares entre estações | 5 310 → 13 648 | 2,99 → 8,70 ms |
  | armazém, 200 pares aleatórios | 3 751 → 8 149 | 1,70 → 4,06 ms |
  | anel, 12 pares entre estações | 5 310 → 13 962 | 2,99 → 6,43 ms |
  | anel, 200 pares aleatórios | 3 751 → 8 501 | 1,70 → 3,87 ms |

  O caso extremo é S1 → S3 no armazém: o caminho é o mesmo (corredor A, a favor), mas a
  busca passa de 261 para 10 216 nós.
- **Causa:** esperada. A heurística passa a ser 0,736 × distância (C_min do campo),
  mais fraca que a distância pura, e o A* explora muito mais antes de fechar o caminho.
  No campo nulo (I6.2, C_min = 1), os nós foram os mesmos do original. O custo de
  avaliar a métrica de Randers por passo soma cerca de +0,45 ms por plano (I6.2).
- **O que foi feito:** nada.
- **Situação:** registrado. Os tempos continuam pequenos (máximo de 14,5 ms nos pares
  entre estações), muito abaixo do `max_planning_time` de 2 s.

## P20. Com corredor e rampa na mesma célula, a penalidade da linha central pode aumentar q

- **Data:** 2026-12-15 (I6.5)
- **O que aconteceu:** o teste (d) do I6.5 pedia q com penalidade ≤ q sem penalidade.
  Em 200 000 casos aleatórios da métrica combinada (c0 de 1 a 3, inclinação até 15°,
  κ e sentidos quaisquer, λ = 2, c0' até 1,5·c0), q aumentou em 84 805, até +0,11.
- **Causa:** q não é monótono em c0 quando corredor e rampa se somam. Só corredor:
  q = a/(1 + a), que não depende de c0. Só rampa: q = |ε − δ|·t / √(c0² + ρ_f t²), que
  cai com c0. Juntos, ω = (ε − δ)∇h − a·c0·e: se a parte da rampa aponta a favor de e,
  as duas se cancelam em parte, e aumentar c0 desfaz o cancelamento, e q sobe em
  direção a a/(1 + a).
- **O que foi feito:** nada no modelo. O teste (d) ficou restrito ao que vale: células
  sem rampa (2 000 casos aleatórios) e o campo do armazém inteiro com γ = 0,5, onde
  nenhuma célula com b > 0 tem rampa e q não aumentou em nenhuma. O `validate_field`
  já calcula q e C_min com c0', então um campo gerado com sobreposição mostraria o
  efeito no relatório.
- **Situação:** registrado. Não afeta o armazém nem o anel (sem mão dupla). Precisa
  ser lembrado se uma regra de mão dupla passar por uma rampa.

## P21. Com a meta dentro da mão sul do corredor B, o plano chega andando para −x sobre a linha central

- **Data:** 2026-12-15 (I6.6)
- **O que aconteceu:** no par aleatório R058, de (13,875; 1,825) a (9,775; 3,575), a
  meta fica dentro da mão sul do corredor B (a mão de +x). O plano entra pelo leste e
  anda 1,6 m para −x na linha y = 3,975, a linha de células mais próxima da linha
  central, do lado sul (b = 0,983, κ = 0,02), e desce até a meta. No I6.3 o caminho
  era o mesmo dentro do B; a penalidade não o mudou (integral de b de 1,18 m no I6.6).
- **Causa:** nenhuma das alternativas é barata. Ir pela mão sul é ir contra (3·c0 por
  metro com κ = 1). Ir pela mão norte e voltar exige atravessar a linha central duas
  vezes, com passos de lado. Na linha central, κ ≈ 0, então o custo é c0' ≈ 1,49·c0 em
  qualquer direção: ainda é o mais barato para um trecho curto. Com γ = 0,5, a
  penalidade não basta para tirar o plano dali, e não foi ajustada.
- **O que foi feito:** nada (pedido do I6.6: não ajustar γ nem w).
- **Verificação:** `experiments/results/I6.6/corredor_b.csv` (linha R058). É o único
  plano dos 212 com 1 m ou mais no B e menos da metade do trecho na mão certa, e o
  único com integral de b acima de 1 m no I6.6.
- **Situação:** registrado. É um caso de meta dentro do corredor e no sentido
  contrário ao da mão. Pode pedir uma regra de aproximação, ou um γ maior, a decidir.

## P22. O campo congelado satura: perde o desconto abaixo de c0 e o custo acima de 1 + w

- **Data:** 2026-12-15 (I8.1)
- **O que aconteceu:** o costmap congelado só representa custos de 1 a 1 + w (m' de 0 a
  252). Sobre o costmap global de `experiments/data` (32 184 células livres):

  | Campo | ψ | Mudadas | Saturadas em 0 (C < 1) | Saturadas em 252 |
  |---|---|---|---|---|
  | armazém | 0° | 8 760 | 0 | 3 444 |
  | armazém | 45° | 14 522 | 208 | 3 158 |
  | armazém | 90° | 14 522 | 254 | 2 772 |
  | armazém | 180° | 9 846 | 258 | 3 234 |
  | armazém | 270° | 14 522 | 254 | 2 772 |
  | anel | 0° | 13 638 | 0 | 3 848 |
  | anel | 45° | 18 486 | 209 | 3 204 |
  | anel | 90° | 16 616 | 254 | 2 860 |
  | anel | 180° | 14 724 | 258 | 3 638 |
  | anel | 270° | 16 280 | 254 | 4 054 |

  As 10 direções do golden estão em `directional_cost_cpp/test/data/golden_frozen.csv`.
  Os costmaps congelados das execuções do anel estão em
  `experiments/results/I8.1/ring_psi{000,180}/stations/frozen_costmap.yaml`.
- **Causa:**
  - C < 1 só acontece descendo as rampas (ε − δ < 0 com inclinação): o original não
    tem custo abaixo de 1, então o desconto vira m' = 0.
  - C > 1 + w (= 3 com w = 2): andar contra ou de lado num corredor onde o costmap já
    tem m > 0 (a inflação perto das paredes: contra, C = 3·c0; de lado, 2·c0, que passa
    de 3 com m > 63), e subir ou andar de lado nas rampas. Nenhuma célula saturada tem
    b > 0.
- **O que foi feito:** nada; é o limite do método congelado. A conversão conta e grava
  as saturadas (`frozen_costmap.yaml`, campo `frozen`).
- **Situação:** registrado, para a comparação com Jeong et al. Com a saturação em 252,
  o congelado não distingue "contra" de "contra perto da parede", e com a saturação em
  0 não vê a vantagem de descer a rampa.

## P23. Custo direcional em Python e em C++ difere até 4e-10 relativo no anel

- **Data:** 2026-12-15 (I10.1)
- **O que aconteceu:** as métricas do executor (Python, `metrics.py`) recalculam o custo
  direcional dos planos, que a `smac2d_offline` (C++) já grava. Nos 12 pares entre
  estações, caminhos, nós e comprimentos batem exatamente. O custo é idêntico no
  armazém. No anel, 35 comparações de custo diferem, até 5,9e-9 absoluto (3,6e-10
  relativo).
- **Causa:** no anel, 120 células (nas diagonais dos cantos) têm |κ·e| = 1 + 3e-8 por
  arredondamento do float32 (P16). O Python satura κ em 1 na leitura (I6.4). O C++
  (`directional_cost_cpp`, e portanto o Smac) usa κ·e como gravado. O armazém não tem
  células assim.
- **O que foi feito:** nada no modelo. A conferência do I10.1 usa tolerância relativa de
  1e-9 no custo, e caminhos e nós continuam exigidos idênticos. O golden do I6.4/I6.5
  (por aresta, 1e-9) já cobria essa diferença.
- **Verificação:** `experiments/scripts/check_e2_i101.py`: 701 comparações, nenhuma
  acima da tolerância, maior diferença relativa no custo 3,63e-10
  (`docs/evidencias/I10.1/conferencia_I6.6_I8.1.txt`).
- **Situação:** registrado. Para eliminar a diferença, bastaria saturar |κ·e| em 1 também
  no C++; isso mudaria o Smac em 1e-8 nessas células e não foi feito sem pedido.

## P24. Depois da suavização, o completo perde em custo para o congelado e o original em parte dos pares

- **Data:** 2026-12-15 (I10.2)
- **O que aconteceu:** no E2 com 400 pares aleatórios, o completo tem o menor custo
  direcional no caminho bruto em todos os pares (0 derrotas para o congelado e para o
  original, nos dois campos). No plano suavizado, ele perde em custo:

  | Campo | Contra o congelado | Contra o original |
  |---|---|---|
  | armazém | 131 de 400 pares | 103 de 400 pares |
  | anel | 121 de 400 pares | 105 de 400 pares |

  As perdas são pequenas: mediana de 0,01 (armazém) e 0,02 (anel), máximo de 0,2. Os
  ganhos têm mediana de 0,04 a 1,4. A contramão do completo também cresce com a
  suavização: soma de 92 → 102 m no armazém e de 105 → 155 m no anel; no corredor B, de
  0,21 → 9,80 m.
- **Causa:** o suavizador do Smac usa o costmap e não conhece o campo. Ele corta cantos e
  aproxima o caminho das paredes e da linha central sem olhar a direção. A otimalidade
  do completo vale para o caminho da busca. No congelado e no original o suavizador
  também não otimiza o custo direcional, mas parte de outro caminho.
- **O que foi feito:** nada (sem ajuste). O resumo do E2 traz bruto e suavizado lado a
  lado (`docs/evidencias/I10.2/e2_resumo.md`).
- **Situação:** registrado. Para o texto: o ganho do custo direcional é do planejador
  global; o suavizador desfaz uma parte pequena dele.

## P25. Contramão do completo e o congelado sobre a linha central do corredor B

- **Data:** 2026-12-15 (I10.2)
- **O que aconteceu:**
  - **Contramão no caminho bruto do completo:** existe em 45 pares no armazém (até 4,3 m)
    e em 58 no anel (até 5,6 m). Por isso, em contramão, o completo perde para o
    congelado em 2 pares no armazém e em 17 no anel.
  - **Integral de b no corredor B (E3, 400 pares):** o congelado soma 245,6 m, contra
    79,9 m do completo e 114,6 m do original. A fração de mão certa dele é 0,80 (completo
    0,94, original 0,50).
- **Causa:**
  - **Contramão do completo:** em todos esses pares o início ou o objetivo está numa célula
    com κ > 0,5. O plano tem de andar contra a seta para sair do lugar ou chegar ao
    objetivo, ou a volta pelo sentido certo custa mais (anel). É o comportamento
    esperado do custo, não um erro.
  - **Congelado sobre a linha central:** o congelado vê uma direção só (ψ do primeiro
    passo). Na mão do sentido oposto a ψ, m' satura em 252. Perto da linha central, κ
    cai (transição) e o custo congelado fica entre os dois. Assim, a faixa da linha
    central acaba sendo o caminho mais barato quando o plano anda no sentido contrário a
    ψ dentro do B. Isso não foi conferido célula a célula; é a leitura dos mapas do I8.1.
- **O que foi feito:** nada (sem ajuste).
- **Situação:** registrado como resultado do E3. Ver
  `docs/evidencias/I10.2/e3_corredor_b.md` e as figuras `e3_*.png`.

## P26. Planos que param perto do objetivo pela regra de aproximação do Smac

- **Data:** 2026-12-15 (I10.3)
- **O que aconteceu:** no E5, a heurística sem escala dá um caminho bruto MAIS barato que
  a heurística com C_min em 2 pares: R029 no armazém (−1,9 %) e R157 no anel (−0,7 %).
  Isso não poderia acontecer com A* e heurística admissível. Nesses dois planos,
  `goal_cost` é `nan` no `summary.csv` e o caminho termina uma célula antes do objetivo
  (R029: (214, 16) em vez de (213, 16)). Procurando o mesmo sinal no resto:

  | Experimento | Planos com `goal_cost = nan` | Onde |
  |---|---|---|
  | E2 (I10.2) | 5 | todos no congelado: armazém ψ = 0°, 180° e 225°; anel ψ = 315° |
  | E4 | 39 | completo com λ = 4 (7) e λ = 8 (32) |
  | E5 | 2 | sem a escala |

  O resumo do I10.2 não separou esses 5 planos do E2.
- **Causa:** é o comportamento do Smac original (`a_star.cpp`, `createPath`). Quando a
  busca já viu um nó a menos de `tolerance` (0,125 m) do objetivo, ela conta as
  expansões seguintes. Depois de `max_on_approach_iterations` (1000) sem chegar ao
  objetivo, ela devolve o caminho até o nó mais próximo. Isso acontece quando chegar à
  célula do objetivo custa muito mais que parar ao lado: no congelado, com λ alto, ou
  sem a escala, em que a busca chega perto antes de explorar o resto. O plano fica
  `ok = 1`, mas mais curto e mais barato que um que chega ao objetivo.
- **O que foi feito:** nada no Smac nem nos parâmetros (sem ajuste). Os resumos do E4 e
  do E5 contam esses planos (coluna "Aprox.") e o E5 explica que os "melhores" sem a
  escala são exatamente esses.
- **Situação:** registrado. Afeta pouco as somas (5 de 2568 planos no E2; 39 de 8240 no
  E4; 2 de 1648 no E5). Se for preciso eliminar, as opções são aumentar
  `max_on_approach_iterations` ou zerar `tolerance` nos experimentos offline; as duas
  mudam a configuração e ficam para decisão.

## P27. A variante "só energia" quase não muda a escolha das rampas, mas enfraquece a heurística

- **Data:** 2026-12-15 (I10.4)
- **O que aconteceu:** sem o risco (δ_max = ρ_f = ρ_l = 0, ε = 4), o gerador aceitou os
  dois campos.
  - O q máximo sobe de 0,637 para 0,853. O C_min cai de 0,736 para 0,295, na descida
    de 10° da lombada (x, y = 6,525, 6,575): descer passa a ser muito barato.
  - No E6, o número de planos que usam a rampa leste e a lombada fica igual ou quase
    igual ao do padrão (armazém: 23 e 51 nos 400 pares, nas duas variantes; anel: 26 → 27
    e 57 → 57).
  - O comprimento sobre inclinação também quase não muda.
  - Mas os nós expandidos sobem de 6473 para 11105 (mediana, armazém) e de 6262 para
    10758 (anel), porque a heurística é escalada pelo C_min. Os caminhos brutos diferem
    em 316 de 400 pares no armazém e em 276 de 400 no anel.
- **Causa:** fora das rampas, os dois campos são iguais. Dos planos que não usam célula
  inclinada em nenhuma das variantes, quase todos têm o mesmo custo nas duas: 328 de 330
  no armazém e 320 de 321 no anel. São caminhos diferentes de mesmo custo, escolhidos
  pela ordem da busca, que muda com a heurística. As rampas do mundo são baixas
  (h = 0,10 m, 5° a 10°). Com ε = 4, a energia sozinha já faz a subida de 10° custar
  bem mais que a descida. O risco acrescenta pouco perto do custo de desviar por outro
  corredor.
- **O que foi feito:** nada (sem ajuste). Ver `docs/evidencias/I10.4/e6_rampas.md`.
- **Situação:** registrado. O custo de usar "só energia" é de cerca de 1,7× nos nós
  (C_min menor).

## P28. Ida e volta na rampa, e o E7 com poucos pares aleatórios

- **Data:** 2026-12-15 (I10.4)
- **O que aconteceu:**
  - **Ida e volta na rampa leste (inclinação constante de 6°):** nos 400 pares, nos
    pares em que a ida e a volta usam a rampa (11 no armazém, 9 no anel), nenhum usa
    exatamente as mesmas células. A distância de Hausdorff entre as partes sobre a rampa
    tem mediana de 0,07 m (uma ou duas células), com máximo de 2,7 m (outra posição na
    rampa). O custo das partes sobre a rampa difere entre ida e volta (mediana de 0,18 a
    0,26). A previsão da Seção 4.5 ("mesmo trajeto, custos diferentes") vale
    aproximadamente, a uma ou duas células, mas não exatamente.
  - **Ida e volta na lombada:** é assimétrica, como esperado.
    - No sentido −x (a favor da seta), o plano passa pela lombada. No sentido +x, ele sai
      do corredor C. Por exemplo, S2 → S4 desvia pelo B (16,36 m, custo 17,12) e S4 → S2
      passa pela lombada (13,00 m, custo 13,18).
    - Ainda assim, em 18 pares em cada campo a ida e a volta usam a lombada. Em todos eles
      o início ou o objetivo está sobre a própria lombada (x 6,0-9,2 no corredor C).
  - **E7:** só 2 dos 400 pares aleatórios têm início e objetivo no corredor C, e em
    nenhum dos dois a lombada fica entre eles. Os pares aleatórios saem de células com
    custo 0 no costmap, e o corredor C (1,4 m, com inflação) tem poucas. O E7 fica, na
    prática, com S2 ↔ S4.
- **Causa:**
  - **Células diferentes na rampa:** o custo da rampa depende da direção (subida e
    descida). Os caminhos bruto de ida e de volta são ótimos em problemas diferentes;
    a busca escolhe entre células vizinhas de custo quase igual.
  - **Poucos aleatórios no C:** é efeito do sorteio de pares (`make_pairs.py`), não do
    planejador.
- **O que foi feito:** nada (sem ajuste e sem sortear pares novos).
- **Situação:** registrado. Se o E7 precisar de mais casos, sortear pares dentro do
  corredor C é uma decisão de desenho do experimento.

## P29. E7 ampliado: no corredor C, a contramão é o normal para trechos curtos

- **Data:** 2026-12-15 (I10.5)
- **O que aconteceu:** 100 pares dentro do corredor C (50 e os inversos), três métodos,
  armazém padrão (λ = 2).
  - **A favor da seta (−x):** os três métodos fazem o mesmo. 48 dos 50 planos passam pela
    lombada e 2 ficam no C sem tocá-la. Nenhum tem contramão.
  - **Contra a seta (+x):** o original e o congelado ficam no corredor C em todos os 50
    pares, com contramão em todos (178,75 m e 179,18 m somados). O completo desvia por
    outro corredor em 6 pares e fica no C em contramão nos outros 44 (137,20 m).
  - **Limiar do desvio:** os 6 desvios são exatamente os pares contra a seta que
    atravessam a lombada com deslocamento em x de 6,15 m ou mais. Até 5,85 m, o completo
    sobe a lombada na contramão, como o original.
  - **Custo do desvio:** com deslocamento de 6,15 m, o desvio custa 17,30 contra 18,42 do
    original na contramão (16,44 m contra 6,17 m de caminho).
  - **Congelado:** no sentido +x, o rumo principal (primeiro passo do completo) é 0°. O
    costmap congelado fica então com a mesma penalidade em todo o corredor e não oferece
    motivo para desviar. Por isso o congelado repete o original (P25).
  - **Completo com custo um pouco maior que o original:** em 3 pares ficou ligeiramente
    acima (C039: 11,23 contra 11,19; C025: 15,62 contra 15,56; C009i: 17,51 contra 17,46).
    É o custo medido no plano suavizado (P24).
  - **q máximo:** é 0,637 em quase todos os planos, porque quase todos tocam a lombada.
- **Causa:** com λ = 2, a contramão custa 3c0 por metro. O desvio pelo B tem cerca de 9 a
  10 m a mais. Para trechos curtos, a contramão sai mais barata que o desvio: o modelo
  aceita contramão quando ela custa menos que a volta. É coerente com o custo, não é falha
  da busca.
- **O que foi feito:** nada (sem ajuste).
- **Situação:** registrado. O limiar de cerca de 6 m depende de λ e da geometria do mapa.

## P30. Limiar da contramão: a fórmula L < D/λ erra 3 de 150 casos, todos perto do limiar

- **Data:** 2026-12-15 (I10.6)
- **O que aconteceu:** 50 pares contra a seta no corredor C, método completo, λ = 2, 4 e 8.
  - **Acertos da previsão** (contramão se L < D/λ, κ = 1): 48 de 50 com λ = 2, 50 de 50
    com λ = 4 e 49 de 50 com λ = 8.
  - **Limiar observado:**
    - λ = 2: entre 5,85 m (maior L com contramão) e 6,15 m (menor L com desvio);
    - λ = 4: entre 3,75 m e 4,05 m;
    - λ = 8: entre 2,40 m e 2,50 m.
  - **Limiar previsto** (D médio / λ): 7,76, 4,03 e 2,02 m. A média não serve bem com
    λ = 2, porque D varia de par para par (o desvio é mais curto quando início e objetivo
    estão perto das pontas do corredor). A previsão par a par é que acerta.
  - **Erros:**

    | Par | λ | L (m) | D/λ (m) | Previsto | Observado |
    |---|---|---|---|---|---|
    | C001 | 2 | 5,85 | 5,40 | desvio | contramão |
    | C009i | 2 | 5,80 | 5,50 | desvio | contramão |
    | C043 | 8 | 2,40 | 2,33 | desvio | contramão |

    C043 também parou pela regra de aproximação (P26).
- **Causa:** nos três erros a busca está certa: a contramão custa menos que o melhor
  desvio medido com o corredor fechado.
  - Custo no campo, caminho bruto:
    - C001: 17,51 contra 17,73;
    - C009i: 17,65 contra 17,93;
    - C043: 21,62 contra 21,89.
  - O goal_cost do Smac confirma: C001 350,3 contra 354,7; C009i 353,1 contra 358,6.
  - A fórmula supõe c0 = 1 e custo c0 por metro no desvio. O desvio real custa cerca de 4%
    a mais por metro (c0 com inflação, penalidade da linha central, transições e
    diagonais). Isso desloca o limiar real para L um pouco maior que D/λ.
- **O que foi feito:** nada (sem ajuste).
- **Situação:** registrado. A fórmula descreve bem o comportamento; o erro dela é da ordem
  de 0,5 m no limiar.
- **Evidência:** `docs/evidencias/I10.6/limiar.md`.

## P31. MPPI derrubou o container do Nav2 com `consider_footprint: true`

- **Data:** 2026-12-15 (I7.0)
- **O que aconteceu:** no primeiro lançamento com o MPPI, o controller_server avisou
  "Inconsistent configuration in collision checking" e, logo depois, o container do Nav2
  caiu (SIGSEGV dentro do Magick; o processo terminou com código -6). O navegador ficou
  esperando o `amcl/get_state` para sempre.
- **Causa:** o exemplo de configuração do README do nav2_mppi_controller (ramo humble) usa
  `consider_footprint: true` no CostCritic. O Burger deste trabalho é circular: o costmap usa
  `robot_radius` e não tem `footprint`. O crítico tenta checar colisão por footprint sem ter um.
- **O que foi feito:**
  - Os processos do lançamento foram parados pelo PID e a saída parcial foi apagada (não
    havia nenhuma navegação).
  - `consider_footprint` voltou a `false`, o padrão da tabela de parâmetros do mesmo README,
    com o motivo comentado no `nav2_params_burger.yaml`. É uma escolha de configuração para
    um robô circular, não um ajuste de resultado.
- **Verificação:** os lançamentos seguintes carregaram os 8 críticos e navegaram (S1↔S3 com
  sucesso em todas as repetições).
- **Evidências:** `docs/evidencias/I7.0/sim_queda_consider_footprint.log`.
- **Situação:** resolvido.

## P32. Referência encadeada: S4→S2 travou na lombada e as execuções seguintes herdaram o erro

- **Data:** 2026-12-15 (I7.0)
- **O que aconteceu:** a primeira tentativa da referência no Gazebo usou um único lançamento
  para as 13 navegações. Cada navegação partia de onde a anterior parou.
  - S1↔S3 (3 + 3) e S2→S4 rep 1: sucesso.
  - S4→S2 rep 1: o robô parou no topo da lombada do corredor C, em x = 6,78, a 0,2 m da
    descida de 10°. A primeira falha de progresso do controlador aconteceu aos 44,2 s.
    - Nos 10 s anteriores, o robô andou 0,26 m e a inclinação variou de −11° a +22°: ele
      balançava no topo.
    - Na falha, o erro do AMCL era de 0,07 m. O AMCL só passou de 0,5 m aos 72,9 s, depois
      das recuperações (2 spin, 1 backup, 1 wait).
    - Em seguida vieram 7 recusas "Starting point in lethal space". Em todas, a pose do AMCL
      caía numa célula letal do próprio mapa estático, ou seja, era erro de localização junto
      à parede.
    - A tarefa terminou em falha aos 104,5 s, com o AMCL a 1,48 m da pose verdadeira.
  - S2→S4 e S4→S2, reps 2 e 3 (execuções 09–12): todas começaram com o robô ainda parado na
    lombada e com o AMCL errado em cerca de 1,5 m. Falharam em 26–35 s sem receber nenhum
    plano ("no valid path found").
  - Mesmo nas navegações com sucesso, o AMCL se atrasou ao longo do corredor A:
    - erro de até 0,64 m (S1→S3 rep 1);
    - com isso, a parada final ficou a 0,31 m do objetivo verdadeiro, acima da tolerância
      de 0,25 m. O robô para pelo AMCL, não pela pose verdadeira (o mesmo do P8).
  - Houve 1 aviso "Control loop missed its desired rate" no controller_server, durante a
    falha.
- **Causa:**
  - O procedimento encadeado propaga uma falha para as navegações seguintes. É um defeito do
    procedimento, não do MPPI.
  - O travamento inicial foi na lombada. A hipótese que registrei na hora, obstáculos
    fantasmas do LiDAR com o robô inclinado (P3), não pode ser conferida nesses bags, que não
    têm `/scan` nem costmap. O que dá para afirmar:
    - o robô travou com o AMCL ainda certo;
    - as recusas de "partida letal" vieram depois, com o AMCL já errado.
  - Ver P35.
- **O que foi feito:**
  - A referência passou a ser isolada: um lançamento por navegação, com o robô nascendo na
    estação de início (`gazebo_ref_isolada_i70.sh`).
  - Os resultados encadeados ficaram em `experiments/results/ref_gazebo_i70/encadeada/` como
    evidência e não entram na tabela da referência.
  - A falha da lombada não foi corrigida.
- **Verificação:** `docs/evidencias/I7.0/referencia_gazebo_encadeada.md` e
  `docs/evidencias/I7.0/falhas_s2s4_encadeada.md`. Os dois arquivos foram regenerados com
  os scripts finais (pose verdadeira = `/odom` do Gazebo, que nesses bags é a única fonte).
- **Situação:** procedimento substituído; a falha na lombada continua (P35).

## P33. Lote isolado preso: `kill -INT` não derrubava o `ros2 launch`

- **Data:** 2026-12-16 (I7.0)
- **O que aconteceu:**
  - O lote isolado parou depois da primeira navegação (S1→S3 rep 1, às 20:02 de
    2026-12-15) e ficou cerca de 10 h 50 min esperando o `ros2 launch` encerrar.
  - Ao derrubar o launch com SIGTERM, o gzserver, o robot_state_publisher e o container do
    Nav2 ficaram órfãos e tiveram de ser encerrados pelo PID.
- **Causa:** erro no script de lote.
  - Num bash não interativo, os processos postos em segundo plano com `&` nascem com SIGINT e
    SIGQUIT ignorados. O `/proc/<pid>/status` do launch mostrava `SigIgn` com esses dois
    sinais.
  - Assim, o `kill -INT` do script não tinha efeito e o `wait` não terminava.
- **O que foi feito:**
  - `set -m` (controle de jobs) no `gazebo_ref_isolada_i70.sh`: com ele, o launch recebe
    SIGINT normalmente e fica no próprio grupo de processos.
  - Se o launch não encerrar em 60 s, o script manda SIGTERM ao grupo.
  - O script também passou a pular as execuções que já estão no `runs.csv`.
- **Verificação:** depois da correção, cada lançamento encerrou com SIGINT antes do seguinte.
- **Situação:** resolvido.

## P34. Travamentos na inicialização: navegador esperando o `amcl/get_state` para sempre

- **Data:** 2026-12-16 (I7.0)
- **O que aconteceu:**
  - Em 4 de 9 lançamentos do lote isolado, o navegador (`BasicNavigator.waitUntilNav2Active`)
    ficou preso antes de enviar o objetivo:
    - S1S3_2: 3 lançamentos seguidos;
    - S3S1_2: 1 lançamento.
  - O sintoma é sempre o mesmo. Logo depois de "Managed nodes are active", o AMCL registra
    "failed to send response to /amcl/get_state (timeout): client will not receive
    response". O BasicNavigator espera essa resposta sem prazo.
  - O primeiro travamento (06:57) ficou cerca de 1 h parado até ser notado.
- **Causa:** não comprovada; o que foi observado:
  - **Nós sobrando:** havia 3 nós `/publish_stations` vivos no mesmo domínio ROS (69).
    - Eram processos órfãos (pai = systemd do usuário), iniciados em 2026-12-15 entre
      11:37 e 11:44, de lançamentos anteriores do `publish_stations.py`.
    - Não havia AMCL duplicado nem outro nó de simulação.
  - **Antes e depois:**
    - com os órfãos vivos: 4 travamentos em 9 lançamentos (os primeiros 4 passaram);
    - depois de encerrá-los: 0 travamentos em 7 lançamentos, sempre sem nenhum nó no grafo
      antes do lançamento.
    - A coincidência é forte, mas 7 lançamentos não bastam para afirmar a causa.
    - O mecanismo provável é o pedido de estado chegar antes de a descoberta entre o
      serviço do AMCL e o cliente terminar. É uma resposta de serviço do Fast DDS perdida
      por tempo, e mais participantes no domínio atrasam a descoberta.
  - **Memória compartilhada:** em `/dev/shm` havia arquivos de memória compartilhada do
    Fast DDS de processos encerrados desde 2026-12-15 (`fastrtps_port246xx`). Não foram
    apagados, para não misturar duas mudanças.
- **O que foi feito:**
  - Os 3 órfãos foram encerrados pelo PID.
  - O `gazebo_ref_isolada_i70.sh` passou a:
    - antes de cada lançamento, conferir com `ros2 node list` (sem daemon) se sobrou algum
      nó e encerrar pelo PID os processos de simulação que sobrarem, com registro em
      `logs/pre_<execução>.log`;
    - se o objetivo não for enviado em 180 s, derrubar e relançar, até 3 tentativas, e
      guardar os logs da tentativa travada como `*_travadoN.log`;
    - se um travamento ocorrer sem nós sobrando, usar um ROS_DOMAIN_ID próprio por
      tentativa (80, 81, …). Isso não chegou a ser necessário.
  - O S3S1_2 que estava travado foi descartado e refeito.
- **Verificação:** nos 7 lançamentos depois da mudança, todos os `pre_*.log` registram
  "nenhum nó no grafo", e todos enviaram o objetivo na primeira tentativa.
- **Evidências:**
  - os logs dos travamentos: `experiments/results/ref_gazebo_i70/isolada/logs/` (`sim_S1S3_2_travado_lote2.log`,
    `sim_S1S3_2_travado1.log`, `sim_S1S3_2_travado2.log` e `sim_S3S1_2_travado_lote3.log`, cada um com o seu `nav_*`);
  - as checagens: `pre_*.log`.
- **Situação:** contornado (checagem de nós e nova tentativa automática). A causa fica
  como hipótese.
- **Também nesta etapa:**
  - os bags passaram a gravar a pose verdadeira (`/gazebo/model_states`) a partir de
    S3S1_2, e o `/scan` e os costmaps a partir de S2S4_2;
  - os 5 bags anteriores (S1S3_1, S3S1_1, S2S4_1, S4S2_1, S1S3_2) não têm a pose
    verdadeira e não foram refeitos;
  - nesses 5, a métrica usa o `/odom` do Gazebo. Nas 7 execuções que têm as duas fontes,
    a diferença entre o `/odom` e a pose verdadeira foi de no máximo 0,014 m.

## P35. MPPI na lombada do corredor C: S4→S2 falhou 3 de 3, S2→S4 1 de 3

- **Data:** 2026-12-16 (I7.0)
- **O que aconteceu** (referência isolada, um lançamento por navegação; MPPI sem crítico
  novo; detalhes em `docs/evidencias/I7.0/falhas_s2s4.md`):
  - S4→S2 falhou nas 3 repetições, sempre na descida de 10° (lado oeste) ou logo acima dela:
    - rep 1: falha de progresso aos 61,2 s em x = 6,36, na rampa de 10°;
    - rep 2: o planejador recusou planos ("no valid path found") a partir de 53,4 s, com o
      robô no topo, em x = 7,01;
    - rep 3: falha de progresso aos 45,0 s em x = 6,48, na rampa de 10°.
  - S2→S4 falhou na rep 1, por falha de progresso aos 78,2 s em x = 8,49, na rampa de 5°
    (lado leste). As reps 2 e 3 tiveram sucesso. A rep 3 demorou 76 s e se afastou 0,43 m do
    plano.
  - Nas falhas de progresso, o robô andou 0,14–0,25 m nos 10 s anteriores e a inclinação
    variou de cerca de −11° a +23°: ele balança na transição da rampa sem avançar.
  - Depois vêm as recuperações (2 spin, 1 backup, 1 wait em todas). O AMCL passa de 0,5 m
    de erro entre 43,5 s e 92,2 s e chega a 1,5–1,9 m. Seguem recusas "Starting point in
    lethal space", nas quais a pose do AMCL cai numa célula letal do próprio mapa estático
    (erro de localização junto à parede), e a tarefa termina em falha.
- **Causa:**
  - **Obstáculo fantasma (P3), visto diretamente nos costmaps de S4S2_2 e S4S2_3:**
    - com o robô inclinado numa rampa, o LiDAR acerta o chão adiante e o costmap global
      marca uma faixa letal atravessando o corredor C (y 6,98–7,43, toda a largura livre),
      em lugares onde o mapa estático tem custo 0;
    - aparece uma faixa em x ≈ 10,4 ao subir a rampa de 5° e outra em x ≈ 3,9–5,0 ao
      descer a de 10°;
    - em S4S2_2, aos 51 s, as faixas cobriam x 4,0–10,3: o corredor ficou fechado nos dois
      sentidos e o planejador não achou caminho;
    - em S4S2_3, na falha, havia 79 células fantasmas no global (a mais próxima a 0,14 m do
      robô) e 18 no local.
  - **Balanço:** o robô balança na transição de 10° (inclinação até 23°). Não está claro se
    o MPPI provoca o balanço ou só não consegue vencê-lo.
  - **AMCL:** diverge depois das recuperações feitas sobre a rampa. Isso é consequência, não
    causa: na primeira falha o erro ainda era de 0,32–0,70 m.
  - Nas reps 1 de S2S4 e S4S2 não há costmap gravado. A posição e o padrão são os mesmos,
    mas o obstáculo fantasma nelas é inferido, não visto.
- **O que foi feito:** nada para corrigir, como pedido. A falha da lombada fica registrada
  como limitação da referência no modo de navegação completa.
- **Verificação:** `experiments/results/ref_gazebo_i70/isolada/falhas_s2s4.csv` e
  `docs/evidencias/I7.0/falhas_s2s4.md`, gerados por `gazebo_ref_falhas_i70.py`.
- **Situação:** aberto. Isso afeta a comparação do crítico direcional no corredor C: a
  falha acontece sem o crítico, então não deve ser atribuída a ele.

## P36. O container do Nav2 aborta ao ser encerrado

- **Data:** 2026-12-16 (I7.1)
- **O que aconteceu:**
  - Em todos os lançamentos do I7.0 e do I7.1, ao derrubar a simulação com SIGINT depois da
    navegação, o launch registra `[ERROR] process has died [..., exit code -6]` do
    `component_container_isolated`.
  - Isso acontece depois de "Goal succeeded" e do envio do SIGINT, também nas execuções sem o
    DirectionalCritic (referência do I7.0) e com ele desligado.
- **Causa:** não investigada. O código −6 é SIGABRT durante a destruição dos nós do Nav2 no
  desligamento.
- **O que foi feito:** nada. Não afeta as navegações, que já terminaram quando o erro aparece,
  nem os bags, que são fechados pelo navegador antes do SIGINT.
- **Verificação:**
  - O erro aparece em 15 dos 16 logs `sim_*.log` do I7.0 isolado (contando os travados) e nos
    5 do I7.1, sempre depois da linha "user interrupted with ctrl-c (SIGINT)".
  - A exceção é o S1S3_1 do I7.0, cuja simulação foi encerrada à força pelo PID no
    travamento do P33.
- **Situação:** registrado; fica como ruído conhecido nos logs.

## P37. Dois tropeços de procedimento no I7.1, sem efeito nos resultados

- **Data:** 2026-12-16 (I7.1)
- **O que aconteceu:**
  - Editei o `gazebo_critic_i71.sh` enquanto ele rodava. O bash lê o script aos poucos e, ao
    chegar ao trecho alterado, acusou erro de sintaxe (código 2) depois das três navegações
    planejadas. Nenhuma navegação a mais foi lançada.
  - A primeira execução com sondas (S1→S3) foi feita antes de o CSV das sondas ganhar o
    instante e a pose do robô. Sem a pose, não dá para separar os ciclos do corredor A.
- **Causa:** a especificação ganhou o acréscimo de medir S3→S1 e separar os ciclos do
  corredor A no meio da execução.
- **O que foi feito:**
  - A execução sem pose ficou em `experiments/results/mppi_critic_i71/ligado_sondas_sem_pose/`
    (e `docs/evidencias/I7.1/metricas_ligado_sondas_sem_pose.md`), fora do resumo.
  - As sondas passaram a gravar o tempo e a pose, e as execuções com sondas foram refeitas
    para S1→S3 e S3→S1.
- **Verificação:** as 5 navegações do I7.1 tiveram sucesso; os `pre_*.log` mostram nenhum nó
  sobrando antes de cada lançamento.
- **Situação:** resolvido.

## P38. E8: o AMCL voltou para (0, 0), o Nav2 caiu e o lote travou por 3 h

- **Data:** 2026-12-16 (E8)
- **O que aconteceu:**
  - Na execução 19 de 192 (Smac original, MPPI com o crítico, S1→S4, repetição 1), o lote
    parou às 09:35 e só foi percebido às 12:51.
  - O AMCL recebeu três `/initialpose` com (0, 0, 0) aos 7,4 s de simulação, depois da pose
    certa da estação (1,0; 0,8). O robô passou a ser localizado fora do mapa ("Robot is out of
    bounds of the costmap"), e o objetivo saiu de (0,00; −0,00).
  - Logo depois, o container do Nav2 morreu com SIGSEGV (pego pelo tratador de sinais do
    GraphicsMagick, "Magick: abort due to signal 11", código −6), com a navegação em curso.
  - O navegador (`gazebo_ref_i70.py`) esperou os 600 s do limite e travou em `cancelTask()`,
    que espera sem limite a resposta de um servidor que já não existe.
- **Causa:**
  - A pose zero vem do `BasicNavigator` do nav2_simple_commander instalado. Em
    `waitUntilNav2Active()`, se o `/amcl_pose` ainda não chegou, ele publica `initial_pose`, que
    por padrão é (0, 0, 0). É uma corrida: em todo o histórico (I7.0, I7.1 e as 18 execuções
    anteriores do E8), só esta execução tem essa mensagem ("Publishing Initial Pose").
  - O SIGSEGV não foi investigado (sem core dump). É a mesma assinatura do aborto no
    desligamento (P36), mas aqui no meio da navegação, com o robô localizado fora do mapa. Não dá
    para dizer em que componente ocorreu (MPPI, crítico, costmap ou outro).
- **O que foi feito** (só nos scripts do experimento; nenhum código do Nav2 nem do plugin):
  - `gazebo_ref_i70.py`: com `--pair`, `nav.initial_pose` passa a ser a estação de início
    (carimbo zero). Se a corrida acontecer de novo, o AMCL recebe a mesma pose do
    `set_initial_pose`.
  - `gazebo_ref_isolada_i70.sh`: durante a navegação, vigia o log da simulação. Se aparecer
    "process has died" antes do fim, encerra o navegador e a simulação, registra a queda em
    `quedas.csv` e guarda os logs e o bag com o sufixo `_queda<tentativa>`. Depois relança a
    execução, dentro das 3 tentativas. As quedas entram no resumo do E8 por configuração.
  - A tentativa que caiu ficou em `experiments/results/E8/orig_critico/logs/*_S1S4_1_queda1.log`
    e em `bags/S1S4_1_queda1`, registrada em `quedas.csv`. O lote foi retomado às 12:53 a partir
    dela.
- **Verificação:**
  - Na retomada, S1S4_1 saiu com uma única "Setting pose" em (1,000; 0,800).
  - A vigia não confunde o aborto do desligamento (P36) com queda: ele só aparece depois que o
    navegador termina.
- **Tropeço na retomada:**
  - Relancei o lote às 12:53 com `&` num shell não interativo, de novo o caso do P33. O
    SIGINT ficou ignorado por herança (`SigIgn` do launch com o bit do SIGINT).
  - Em cada execução, o `derruba` esperou 60 s e mandou SIGTERM ao grupo ("launch ... nao
    encerrou com SIGINT em 60 s", 22 vezes no `lote.log`). O gzserver da execução anterior
    sobrava e era encerrado pela conferência de nós.
  - As navegações e os bags dessas execuções (19 a 41) estão completos: a navegação já tinha
    terminado e o bag é fechado pelo navegador. Só o lote ficou mais lento, cerca de 170 s por
    execução em vez de cerca de 90 s.
  - Às 13:58, deixei a execução em curso terminar, encerrei o gzserver que sobrou (pelo PID) e
    relancei o lote como tarefa de segundo plano. O launch voltou a aceitar SIGINT.
- **Situação:** contornado. A causa do SIGSEGV continua em aberto.

## P39. E8: quatro travamentos na partida e o bag gigante da queda

- **Data:** 2026-12-16 (E8)
- **O que aconteceu:**
  - Quatro execuções não enviaram o objetivo em 180 s, o travamento do P34: campo_critico
    S1S4_3, orig_sem S4S2_3, orig_sem S2S3_3 e campo_sem S2S4_4.
  - Nos quatro casos, a conferência não achou nenhum nó sobrando antes do lançamento.
  - O bag da tentativa que caiu no P38 (`orig_critico/bags/S1S4_1_queda1`) tem 935 MB: o
    `ros2 bag record` seguiu gravando durante as 3 h em que o lote ficou parado.
- **Causa:**
  - Travamentos: a mesma do P34, não esclarecida.
  - Bag: consequência direta do travamento do P38.
- **O que foi feito:**
  - O próprio script tratou os quatro travamentos: guardou os logs como `*_travado1.log` e
    relançou. A segunda tentativa usou o ROS_DOMAIN_ID 80, por causa da regra "travamento sem
    nos sobrando", e as quatro tiveram sucesso no lançamento.
  - O bag da queda ficou fora do repositório (`.gitignore`), porque passa do limite de 100 MB
    por arquivo do GitHub. Os logs dessa tentativa estão versionados.
- **Verificação:** cada uma das quatro tem uma linha só no `runs.csv` da sua configuração, e o
  `lote.log` registra o relançamento.
- **Situação:** registrado. Com cerca de 2 % das partidas travando, o travamento do P34 continua
  em aberto.

## P40. E8: o crítico desacelera o robô na contramão e o AMCL diverge depois da falha

- **Data:** 2026-12-16 (E8)
- **O que aconteceu** (achados do resumo `docs/evidencias/E8/resumo.md`, sem ajuste nenhum):
  - **Desaceleração.** Com o Smac original, o crítico (peso 2,5) não tirou o robô da contramão
    do corredor A no S3→S1: 7,70 m de contramão, a mesma distância (13,15 m contra 13,07 m).
    Mas a viagem levou 15,6 s a mais (73,6 s contra 58,0 s). O custo do crítico é proporcional
    ao comprimento percorrido na contramão dentro do horizonte, por isso trajetórias mais lentas
    custam menos e o MPPI escolhe ir devagar.
  - **Saída da contramão.** Nos pares diagonais S1→S4, S2→S3, S3→S2 e S4→S1, o plano inicial do
    Smac original tem de 2,6 a 4,7 m de contramão. Com o crítico, a contramão do trajeto
    executado foi 0, com +0,03 a +0,33 m de distância e +0,2 a +6,3 s. O controlador se afastou do
    plano nos trechos curtos.
  - **AMCL depois da falha.** Nas 12 falhas (todas na lombada do corredor C), o erro do AMCL
    passou de 0,5 m antes da falha de progresso em só 5. Nas outras 7, isso aconteceu depois. O
    robô parado e inclinado na lombada parece levar o AMCL a divergir, e não o contrário.
- **Causa:**
  - Desaceleração: propriedade da formulação (custo integrado no comprimento, não no tempo).
  - AMCL: não investigada, só a ordem dos eventos.
- **O que foi feito:** nada; o E8 é só medição. Fica para a escolha da formulação e do peso.
- **Verificação:** tabelas "Por configuracao e par" e "Falhas" do resumo (colunas "Erro AMCL na
  falha" e "AMCL > 0,5 m desde").
- **Situação:** registrado.

## P41. E1: caminhos diferentes do original, mas de mesmo custo (empates do Smac)

- **Data:** 2026-12-17 (E1)
- **O que aconteceu:**
  - No campo (a), rampa só energia, o caminho bruto saiu idêntico ao original em só 4 dos 12
    pares entre estações e em 36 dos 400 aleatórios, com Hausdorff de até 1,05 m. Pela teoria
    (ω = ε ∇h é exato e M = c0² I), as geodésicas não mudam.
  - Os 372 pares diferentes custam exatamente o mesmo que o original nas duas métricas:
    |C_0(P_a) − C_0(P_0)| < 1e-6 e |C_a(P_a) − C_a(P_0)| < 1e-6. São empates: outro caminho
    ótimo, e não outra geodésica.
  - Também há empates nos outros campos: 41 no (b), 259 no (c), 47 no (d) e 86 no (e). No campo
    (b), 26 pares aleatórios e 1 par entre estações empatam sem que nenhum dos dois caminhos toque
    uma célula de rampa, ou seja, onde o campo é zero.
  - Em nenhum campo o Smac devolveu caminho mais caro que o original na própria métrica
    (dCf > 0 em 0 pares).
- **Causa:** não investigada. Hipóteses:
  - no campo (a), a heurística escalada por C_min (0,295) muda a ordem de expansão;
  - nos demais, o custo de cada passo calculado pelo campo (raiz de uᵀMu e soma de ω·u)
    difere do custo original nos últimos bits, e isso basta para decidir empates exatos.
- **O que foi feito:** nada no Smac nem no modelo. O resumo separa "idêntico" de "empate" (custo
  igual nas duas métricas).
- **Verificação:** `experiments/results/E1/nao_identicos.csv` (dC0 e dCf por par) e a tabela
  "Pares não idênticos" de `docs/evidencias/E1/resumo.md`.
- **Situação:** registrado. "Pares idênticos" subestima o acordo com a teoria; o critério que
  separa os casos é o custo.

## P42. E1: o campo de sentido uniforme muda 141 caminhos

- **Data:** 2026-12-17 (E1)
- **O que aconteceu:** com uma regra de mão única cobrindo o mapa (κ = 1, e = +x em toda célula),
  141 caminhos ficaram mais baratos no próprio campo que o original: 2 dos 12 pares entre estações
  e 139 dos 400 aleatórios. Um campo uniforme é exato e não deveria mudar geodésicas.
- **Causa:** a métrica do corredor usa c_b = c0: M = (1 + a)² c0² I e ω = −a c0 e. Onde c0 é
  constante, ω é exato e as geodésicas não mudam. Mas c0 = 1 + w m/252 varia na inflação do
  costmap, e lá d(c0 e) = ∂c0/∂y ≠ 0: o campo deixa de ser fechado. Os 141 pares mudados passam
  todos, no caminho original ou no com campo, por células de custo m > 0. Nenhum par com os dois
  caminhos só em células de custo 0 mudou.
- **O que foi feito:** nada (modelo inalterado).
- **Verificação:** contagem em `nao_identicos.csv` (campo `uniforme`, dCf < 0) cruzada com o
  costmap congelado.
- **Situação:** registrado. A previsão "campo uniforme não muda caminhos" só vale onde c0 é
  constante.

## P43. E1: dC ≠ ε·Δh quando o início ou o objetivo fica sobre a rampa

- **Data:** 2026-12-17 (E1)
- **O que aconteceu:** no campo (a), a diferença de custo C_a(P_a) − C_0(P_0) é igual a
  ε·[h(B) − h(A)] em todos os pares com Δh = 0: os 12 entre estações e 352 dos 400 aleatórios,
  incluindo os que atravessam a lombada ou a rampa inteira. Nos 48 pares com Δh ≠ 0, todos com o
  início ou o objetivo sobre uma rampa, ela erra por até 0,0228. Exemplo: no R094, ε·Δh = 0,0967
  e dC = 0,0739.
- **Causa:** discretização do custo, não mudança de caminho. O custo de cada passo usa o ∇h da
  célula de destino (Seção 4.1), então a soma de ε ∇h · passo não telescopa exatamente até
  ε·Δh quando a ponta fica no meio da rampa. Em todos os 48 pares, o erro é exatamente o mesmo
  medido no próprio caminho original (C_a(P_0) − C_0(P_0) − ε·Δh), e os caminhos empatam
  (P41). O erro é da ordem de ε·|∇h|·resolução: 4 × tan 10° × 0,05 ≈ 0,035.
- **O que foi feito:** nada.
- **Verificação:** `experiments/results/E1/e1_energia.csv` (colunas `erro` e `erro_no_original`).
- **Situação:** registrado.
