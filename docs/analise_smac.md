# Análise do nav2_smac_planner antes da modificação

Cópia analisada: `nav2_smac_planner/` deste repositório, versão 1.1.20 (ramo humble),
sem nenhuma alteração desde o commit `d171eb2` (I1). Todos os caminhos abaixo são
relativos a `nav2_smac_planner/`. Nesta etapa nenhum arquivo do Smac foi alterado
(conferido por md5 dos 80 arquivos antes e depois).

Unidade importante: dentro do A* tudo está em **células** do costmap (posições,
comprimentos de passo, heurística). A conversão para metros só acontece na entrada
(`worldToMap`) e na saída (`getWorldCoords`) de `SmacPlanner2D::createPlan`.

---

## 1. Custo de travessia no SmacPlanner2D

### 1.1 Função e fórmula

O laço do A* está em `AStarAlgorithm<NodeT>::createPath`
(`src/a_star.cpp:225-339`). Para cada vizinho:

```cpp
g_cost = current_node->getAccumulatedCost() + current_node->getTraversalCost(neighbor);  // a_star.cpp:320
...
addNode(g_cost + getHeuristicCost(neighbor), neighbor);                                  // a_star.cpp:328
```

O custo de um passo é `Node2D::getTraversalCost` (`src/node_2d.cpp:64-80`):

```cpp
float normalized_cost = child->getCost() / 252.0;                         // :66
const Coordinates A = getCoords(child->getIndex());                       // :67
const Coordinates B = getCoords(this->getIndex());                        // :68
const float & dx = A.x - B.x;                                             // :69
const float & dy = A.y - B.y;                                             // :70
static float sqrt_2 = sqrt(2);                                            // :71
if ((dx * dx + dy * dy) > 1.05) {                                         // :74
  return sqrt_2 * (1.0 + cost_travel_multiplier * normalized_cost);       // :75
}
return 1.0 + cost_travel_multiplier * normalized_cost;                    // :79
```

A fórmula exata, em células, é:

  **g(pai → filho) = L · (1 + w · c_filho / 252)**, com L = 1 (passo reto) ou √2 (diagonal),

onde:

- `w = cost_travel_multiplier`;
- `c_filho` é o valor do costmap (0–255) **da célula de destino** do passo.

O termo do costmap é **multiplicado pelo comprimento do passo**: a diagonal multiplica
o termo inteiro por √2, inclusive a parcela do costmap. Não é um valor somado por passo.

Outros detalhes:

- **Célula usada:** só a célula de destino entra no custo. A de origem e o ponto médio não entram.
- **Classificação do passo:** a diagonal é reconhecida por `dx² + dy² > 1.05` (linha 74). Num passo de 8-vizinhança, isso vale 1 ou 2.
- **Valor de `w`:**
  - `Node2D::cost_travel_multiplier` é um **membro estático** (`src/node_2d.cpp:26`, declarado em `include/nav2_smac_planner/node_2d.hpp:271`), com valor inicial 2.0;
  - o valor do ROS é copiado para ele em `initMotionModel` (`src/node_2d.cpp:106`);
  - no `nav2_params_burger.yaml` vale 2.0, explícito, e é o mesmo `w` de `rules_warehouse.yaml`.
- **Sem custo base:** não há penalidade de giro nem de mudança de direção no 2D.

### 1.2 Vizinhos e direção do passo

- **Vizinhança de 8 por índices lineares:** `index = x + y·W` (`include/nav2_smac_planner/node_2d.hpp:188-192`). Os deslocamentos são montados uma vez em `Node2D::initMotionModel`:
  ```cpp
  _neighbors_grid_offsets = {-1, +1, -x_size, +x_size, -x_size - 1,
    -x_size + 1, +x_size - 1, +x_size + 1};                              // node_2d.cpp:107-108
  ```
  `_neighbors_grid_offsets` também é estático (`src/node_2d.cpp:25`, `node_2d.hpp:272`).
- **`Node2D::getNeighbors`** (`src/node_2d.cpp:111-149`) percorre os 8 deslocamentos, descarta o "dar a volta" na borda (`|Δx| > 1 || |Δy| > 1`, linha 139) e pede o nó ao grafo pelo `NeighborGetter`.
- **`NeighborGetter`** (`src/a_star.cpp:256-265`) recusa índices `>= W·H`. Um índice negativo vira `unsigned` grande e também é recusado.
- **Validade e visita:** o vizinho só entra se `isNodeValid` (custo do costmap) e se ainda não foi visitado (`src/node_2d.cpp:144`).
- **Direção do passo:** não é guardada. Ela é **recalculada a partir dos índices** em `getTraversalCost`, como `(dx, dy) = coords(filho) − coords(pai)` (`src/node_2d.cpp:67-70`). O `getCoords(index)` de um argumento usa `_neighbors_grid_offsets[3]` (= W) como largura (`node_2d.hpp:216-220`).
- **Conjunto de direções:** só há 8 direções possíveis, (±1,0), (0,±1) e (±1,±1). A direção unitária fica disponível de graça dentro de `getTraversalCost`, que já tem pai (`this`) e filho.

### 1.3 Leitura do costmap e casos especiais

1. **Onde o valor é lido:** em `Node2D::isNodeValid` (`src/node_2d.cpp:52-62`), que chama `GridCollisionChecker::inCollision(index, traverse_unknown)` (`src/collision_checker.cpp:172-183`):
   ```cpp
   footprint_cost_ = costmap_->getCost(i);                       // :176
   if (footprint_cost_ == UNKNOWN && traverse_unknown) return false;  // :177-179
   return footprint_cost_ >= INSCRIBED;                          // :182
   ```
   Se o nó é válido, o valor fica guardado em `_cell_cost = collision_checker->getCost()` (`src/node_2d.cpp:60`, `collision_checker.cpp:185-189`). É esse valor que `getTraversalCost` usa via `child->getCost()` (`node_2d.hpp:108-111`).

2. **Constantes** (`include/nav2_smac_planner/constants.hpp:62-66`): `UNKNOWN = 255`, `OCCUPIED = 254`, `INSCRIBED = 253`, `MAX_NON_OBSTACLE = 252`, `FREE = 0`.

3. **Tratamento de cada valor:**

   | valor | tratamento |
   |---|---|
   | 0 (livre) | nenhum caso especial: o passo custa só L |
   | 1–252 | entra na fórmula; com 252, `normalized_cost` = 1 |
   | 253 (inscrito) | nó inválido (`>= INSCRIBED`), nunca é expandido |
   | 254 (letal) | nó inválido |
   | 255 (desconhecido), `allow_unknown: true` | **válido, e o custo usado é 255/252 ≈ 1,012**: o desconhecido custa um pouco mais que 252 |
   | 255, `allow_unknown: false` | nó inválido |

   No nosso `nav2_params_burger.yaml`, `allow_unknown: true` e `track_unknown_space: true`.

4. **O footprint não entra:** no 2D, o `setFootprint(..., radius=true, 0.0)` de `configure` (`src/smac_planner_2d.cpp:112-115`) não influencia a busca. `Node2D` usa a versão de `inCollision` por índice, que olha só a célula central. Quem garante a folga é a inflação.

5. **Início e objetivo** (`src/a_star.cpp:210-220`): o objetivo só precisa ser válido se a tolerância for < 0.001; o início sempre precisa. O caso início = objetivo é tratado antes, em `src/smac_planner_2d.cpp:234-248`.

6. **Leituras fora da busca:**
   - o *downsampling* opcional troca o costmap da busca (`src/smac_planner_2d.cpp:202-207`); no nosso caso está desligado;
   - o suavizador lê o costmap depois da busca e desfaz uma iteração se ela cair em custo `> MAX_NON_OBSTACLE` (`src/smoother.cpp:155-173`). Ele só checa colisão e **não conhece custo de travessia**; com o custo direcional ligado, a suavização pode deslocar um pouco o caminho sem considerar a direção.

---

## 2. Heurística no SmacPlanner2D

`Node2D::getHeuristicCost` (`src/node_2d.cpp:82-92`):

```cpp
auto dx = goal_coordinates.x - node_coords.x;
auto dy = goal_coordinates.y - node_coords.y;
return std::sqrt(dx * dx + dy * dy);
```

A heurística é a **distância euclidiana em células** até o objetivo, sem nenhum peso. O
comentário fala em "Moore distance", mas o código é euclidiano. O costmap é recebido e
ignorado.

- **Quem chama:** `AStarAlgorithm<NodeT>::getHeuristicCost` (`src/a_star.cpp:376-389`), que a usa como f = g + h (`a_star.cpp:328`).
- **Admissível e consistente com o custo original:** cada passo custa ≥ L ≥ distância percorrida, porque `1 + w·c/252 ≥ 1`.
- **A mesma função também mede a tolerância.** `getHeuristicCost` guarda o menor h já visto em `_best_heuristic_node` (`a_star.cpp:384-386`). Esse valor é comparado com `getToleranceHeuristic()` (`a_star.cpp:302` e `:333`), que é `tolerance / resolução` em células (`src/smac_planner_2d.cpp:256`). Ou seja, **a heurística também é a régua da tolerância do objetivo**. Isso importa para a proposta (seção 4).
- **Sem expansão analítica no 2D:** as especializações para `Node2D` devolvem `nullptr` (`src/analytic_expansion.cpp:254-280`).

---

## 3. Parâmetros: do ROS até as classes de nó

1. **Leitura em `SmacPlanner2D::configure`** (`src/smac_planner_2d.cpp:48-150`): cada parâmetro é declarado com `nav2_util::declare_parameter_if_not_declared(node, name + ".x", default)` e lido com `node->get_parameter`. O prefixo `name` é o id do plugin (`GridBased`). Exemplo: `cost_travel_multiplier` em `:73-75`, gravado em `_search_info.cost_penalty`.

2. **Destino dos valores:**
   - membros do planner: `_tolerance`, `_allow_unknown`, `_max_iterations`… (`include/nav2_smac_planner/smac_planner_2d.hpp:99-116`);
   - ou a struct `SearchInfo` (`include/nav2_smac_planner/types.hpp:35-49`), membro `_search_info` (`smac_planner_2d.hpp:116`).

3. **Caminho até o nó:**
   - `configure` cria `AStarAlgorithm<Node2D>(_motion_model, _search_info)` e chama `initialize` (`src/smac_planner_2d.cpp:118-125`), que guarda uma **cópia** de `SearchInfo` (`a_star.cpp:44`);
   - a cada plano, `createPlan` chama `_a_star->setCollisionChecker` (`smac_planner_2d.cpp:210`);
   - quando o tamanho do costmap muda (e sempre na primeira vez, porque `_x_size` começa em 0), isso chama `NodeT::initMotionModel(..., _search_info)` (`a_star.cpp:112-116`);
   - `Node2D::initMotionModel` copia `search_info.cost_penalty` para o **estático** `Node2D::cost_travel_multiplier` (`node_2d.cpp:106`).

   Ou seja, os parâmetros chegam ao nó como **membros estáticos da classe**, preenchidos em `initMotionModel`. Os nós são criados e destruídos aos milhares e não guardam parâmetros.

4. **Parâmetros dinâmicos** (`src/smac_planner_2d.cpp:328-414`): mudar `cost_travel_multiplier` recria o `_a_star` (`:344-346`, `:390-399`). Como `_x_size` volta a 0, `initMotionModel` roda de novo no próximo plano.

5. **Consequência dos estáticos:** dois plugins `SmacPlanner2D` no mesmo processo compartilham os estáticos de `Node2D`. Isso já vale hoje para `cost_travel_multiplier` e não nos afeta, porque temos um só planner (`GridBased`).

6. **Onde acrescentar os parâmetros novos:**
   - em `configure`, logo depois de `:75`, no mesmo padrão: `name + ".directional_cost.enabled"` (bool, padrão `false`) e `name + ".directional_cost.field_file"` (string, padrão `""`);
   - o campo (`directional_cost_cpp::DirectionalField`) seria carregado uma vez em `configure` e guardado num membro novo do planner (`std::shared_ptr`);
   - o ponteiro e a geometria do costmap seriam passados ao `Node2D` como estáticos novos (seção 4).

   Não é necessário mexer em `SearchInfo`, que é compartilhada pelos três planners.

---

## 4. Proposta (implementada no I6.2)

> **Implementada no I6.2**, com estas diferenças em relação ao texto abaixo, que é o da
> análise original:
> - **Fórmula ligada:** é L·C(u; c0), com c0 = 1 + w·m/252 como custo de base da métrica
>   (decisão do I6.2). Não é L·(C(u) + w·m/252): o termo do costmap entra em c0, e por
>   isso o corredor e a rampa também multiplicam a parte do costmap.
> - **Indexação:** o campo é consultado pelo índice de célula (mx, my) do Smac
>   (`directional_cost_cpp::cost_at_cell`), e não por coordenadas do mundo. Não há os
>   estáticos de origem e resolução; em troca, o `configure` exige que a grade do campo
>   seja a do costmap e recusa `downsample_costmap`.
> - **Heurística:** o fator é o `C_min` do `.yaml` do campo, em float arredondado para
>   baixo, e o `configure` exige C_min em (0, 1].
> - **Carga e ligação:** ficam em `nav2_smac_planner/directional_cost.hpp`
>   (`loadDirectionalField`, `directionalHeuristicScale`, `setDirectionalCost`), que o
>   plugin e a ferramenta `smac2d_offline` usam igualmente.
> - **Testes da seção 4.3:** os planos de referência foram gravados no I6.1. Com o
>   custo desligado, os 212 planos saem idênticos bit a bit. Com o campo nulo ligado,
>   também saem idênticos bit a bit, incluindo custo e suavização.

### 4.1 Custo direcional

Mudanças mínimas, todas no caminho do 2D:

1. **`node_2d.hpp`: três estáticos novos**
   - `static const directional_cost_cpp::DirectionalField * directional_field;` (`nullptr` = desligado);
   - `static double dc_origin_x, dc_origin_y, dc_resolution;`, para converter índice em mundo;
   - `static float heuristic_scale;` (padrão `1.0f`).

2. **`node_2d.cpp`, `getTraversalCost`: um único desvio no início**
   ```cpp
   if (directional_field == nullptr) {
     ... código original intacto (linhas 66-79) ...
   }
   // ligado:
   const float L = diagonal ? sqrt_2 : 1.0f;
   const double C = custo_direcional(pai, filho);   // edge_cost(...) / L em metros -> por célula
   return L * (C + cost_travel_multiplier * normalized_cost);
   ```
   Desligado, a função executa exatamente as mesmas instruções que hoje. A direção vem do `(dx, dy)` que a função já calcula (`:69-70`).

   A fórmula ligada mantém o termo do costmap como está e troca o "1.0" por C(u). Em metros, isso é `edge_cost / resolução + L·w·c/252`. É a forma em que o `w` de `rules_warehouse.yaml` foi escolhido igual ao `cost_travel_multiplier`.

3. **`smac_planner_2d.cpp`**
   - em `configure`: ler os dois parâmetros, carregar o campo e montar `heuristic_scale`;
   - em `createPlan`, junto do `setCollisionChecker` (`:210`): preencher origem e resolução a partir do costmap efetivamente usado. Esse costmap pode ser o reduzido, e o campo é consultado em coordenadas de mundo, então funciona com ou sem *downsampling*;
   - se `enabled` for verdadeiro e o arquivo não carregar, falhar no `configure` com erro claro, em vez de cair em silêncio para o Smac original;
   - `cleanup`: zerar o ponteiro estático.

4. **`CMakeLists.txt` / `package.xml` do Smac:** dependência de `directional_cost_cpp`, que é header-only e traz yaml-cpp.

### 4.2 Heurística com C_min

Para continuar admissível e consistente, h = C_min_ef · distância, com
C_min_ef = min(C_min do campo, C fora do campo). Assim todo passo custa ≥ C_min_ef · L ≥ C_min_ef · (queda da distância euclidiana).

No `field_warehouse` (valores depois do I6.0, com c_b = c0):

- C_min = 0,7361 (célula (136,135), lombada C). Antes do I6.0 era 0,8142;
- o mesmo valor sai validando **todas as 48 000 células**, não só as livres;
- fora do campo C = c0 = 1 (antes 1,08, ver 4.4);
- logo, C_min_ef = 0,7361.

Onde aplicar: **não** dentro de `Node2D::getHeuristicCost`. Esse valor também é a régua da tolerância (`a_star.cpp:384-386`, `:302`, `:333`), e escalá-lo ali encolheria a tolerância de 0,125 m para cerca de 0,10 m.

A forma de menor impacto é uma especialização `template<> float AStarAlgorithm<Node2D>::getHeuristicCost`. O arquivo `a_star.cpp` já especializa `initialize`, `setStart` e `setGoal` para `Node2D` (`:80-100`, `:132-170`). A especialização:

- guarda em `_best_heuristic_node` a distância pura, como hoje;
- devolve `distância * Node2D::heuristic_scale`.

O caso genérico (Híbrido, Lattice) não muda.

### 4.3 Garantia de comportamento idêntico com o custo desligado

- **Por construção:**
  - desligado (`enabled: false`, o padrão), `directional_field == nullptr` e `getTraversalCost` cai no bloco original sem nenhuma operação a mais;
  - `heuristic_scale` é `1.0f`, e `x * 1.0f == x` exatamente em ponto flutuante IEEE. Assim f, a ordem da fila e o desempate são os mesmos;
  - nenhum parâmetro existente muda de nome ou de padrão.
- **Por teste** (a fazer na próxima etapa, porque os testes atuais do Smac são frouxos, por exemplo `EXPECT_NEAR(..., 1.03f, 0.1f)` em `test/test_node2d.cpp:67`):
  1. antes de modificar, gravar planos de referência do Smac original: o caminho bruto (índices de célula) para N pares início/objetivo sorteados com semente fixa sobre o costmap do `warehouse`, mais os casos do `test/test_smac_2d.cpp`;
  2. depois de modificar, com o custo desligado, exigir **igualdade exata**: mesmas células, mesmo número de iterações, mesmo custo acumulado bit a bit;
  3. com o custo ligado e um campo nulo (κ = 0, sem rampas, C ≡ 1), comparar com o original. Esse teste depende da decisão em 4.4.
- **Na simulação:** o mesmo plano S1 → S3 do I9d (corredor A, 261 poses) com `enabled: false`.

### 4.4 Pontos em aberto para decidir antes de implementar

> **Decididos no I6.0** (núcleo Python e biblioteca C++; o Smac continua intocado):
> - item 1: a resistência ao rolamento passou para o "1" de c0, e o termo ε·C_rr
>   saiu das fórmulas. Logo, c_b = c0; sem corredor e sem rampa, C = c0 em qualquer
>   direção, e o Smac ligado com campo nulo deve coincidir com o original;
> - item 2: `edge_cost` passou a usar a **célula de destino** do passo, a mesma de
>   onde o Smac lê o costmap. Nos passos do Smac o destino é o centro da célula,
>   então a escolha não depende de arredondamento.
>
> O texto abaixo é a análise feita antes dessas decisões.

1. **Custo em terreno plano fora dos corredores.** Com c0 = 1, `combined_metric` dá M = 1,1664·I e C = **1,08**, e não 1. Isso vem de c_b = c0 + ε·C_rr = 1 + 4·0,02. Com a fórmula de 4.1, o Smac ligado sem campo custa 8% a mais por célula que o original. O caminho não muda, porque é um fator constante quando c = 0, mas a parte do costmap pesa relativamente menos. As opções são:
   - (a) aceitar e documentar;
   - (b) dividir C por 1,08 para o plano valer exatamente 1.

   Recomendo (b), porque assim "ligado com campo nulo" coincide com o original, e o `w` = 2,0 mantém o mesmo significado. Mas essa é uma escolha do modelo.

2. **Onde avaliar a métrica num passo.** A definição atual de `edge_cost` usa a célula do ponto médio. Nos passos de 8-vizinhança, o ponto médio:
   - de um passo reto cai **exatamente na borda** entre as duas células, e o `floor` depende do arredondamento de `(x − ox)/res`;
   - de uma diagonal cai num **canto**, e a célula escolhida pode ser uma das duas que o passo nem atravessa.

   Funciona, porque ida e volta usam a mesma célula e o C++ confere com o Python, mas é frágil. Alternativa: média das métricas das células de origem e destino, (C_pai(u) + C_filho(u))/2, calculada direto por índice de célula. A mudança é pequena, mas altera `edge_cost` e o arquivo de referência do I5.2.

3. **Escopo do Smac original.** O termo do costmap usa só a célula de destino. Proponho não mexer nisso, para preservar o comportamento original.

---

## 5. Híbrido-A* (NodeHybrid), resumido

### Custo de travessia

`NodeHybrid::getTraversalCost` (`src/node_hybrid.cpp:304-343`):

```
base   = d · (travel_distance_reward + cost_penalty · c_filho / 252)            // :319-321
reta (primitiva 0 ou 3)        : base                                          // :323-325
curva na mesma direção         : base · non_straight_penalty                   // :327-329
curva trocando de lado         : base · (non_straight_penalty + change_penalty)// :330-333
ré (primitiva > 2)             : × reverse_penalty                             // :337-340
```

Os termos, todos em células:

- **d:** é `travel_distance_cost = projections[0]._x`, a corda de um passo (`:378`). É o mesmo comprimento para todas as primitivas, porque as curvas usam uma corda de mesmo tamanho (`:116-118`, `:190-195`).
- **`travel_distance_reward`:** vale `1 − retrospective_penalty` (`:66`, `:159`).
- **`c_filho`:** vem de `isNodeValid` → `inCollision(x, y, θ)` (`src/collision_checker.cpp:90-170`). Com `use_radius` é a célula central; com footprint poligonal, pode ser o custo do footprint (`:150`).
- **Primeiro passo:** quando o nó pai é o início (sem primitiva), o passo custa só `d`, sem costmap nem penalidades (`:314-316`).

O termo do costmap também é multiplicado pelo comprimento.

### Direção do movimento, inclusive ré

As primitivas são deslocamentos fixos no referencial do robô (`HybridMotionTable::initDubin` em `:55-143`, `initReedsShepp` em `:148-220`):

- índices 0–2: frente, frente-esquerda, frente-direita;
- índices 3–5: **ré** (`-hypot`, `-delta_x`), só em Reeds-Shepp.

`getProjections` (`:222-249`) gira as primitivas pelo rumo do nó (`delta_xs[i][θ]`, pré-calculado em `:128-142`). `getNeighbors` (`:664-699`) grava a pose contínua do filho e `setMotionPrimitiveIndex(i)` (`:686-692`).

A direção do deslocamento no plano é `pose_filho − pose_pai`, ambas em ponto flutuante. Ela está disponível em `getTraversalCost`, como no 2D. Na ré, esse vetor aponta para **trás** do rumo θ. Para o custo de Randers o que conta é o deslocamento, não o rumo, então a ré não precisa de tratamento à parte. O rumo só entraria se o modelo quisesse distinguir "descer de ré" de "descer de frente". A primitiva (`> 2` = ré) já diz isso.

### Heurísticas

`NodeHybrid::getHeuristicCost` = max(obstáculos, distância) (`:345-354`).

- **Heurística de obstáculos** (`resetObstacleHeuristic` `:390-432`, `getObstacleHeuristic` `:434-544`):
  - é uma busca 2D em 8-vizinhança **a partir do objetivo**, sobre o costmap reduzido 2× (`:400-402`);
  - o passo custa `(1 ou √2) · (1 + cost_penalty · c/252)` (`:520-521`), e células com valor `>= INSCRIBED` são puladas (`:504`);
  - o resultado é multiplicado por 2 por causa da redução (`:448`, `:543`);
  - é a única que usa o costmap.

  Para o custo direcional, há duas opções:
  - escalar por C_min, que é simples e admissível;
  - usar o custo direcional nela, mais informativo. Nesse caso, como a busca anda do objetivo para o nó, a direção do robô é a **oposta** à da expansão: de `new_idx` para `idx`.

  Ela usa 1 e não `travel_distance_reward`, e a redução 2× já a torna aproximada.

- **Heurística de distância** (`getDistanceHeuristic` `:546-613`, tabela em `precomputeDistanceHeuristic` `:615-662`):
  - é o comprimento Dubins/Reeds-Shepp (OMPL) numa janela `lookup_table_size` em volta do objetivo;
  - fora da janela vale 0, a menos que a de obstáculos seja ≤ 0;
  - é geométrica e precisaria do fator C_min.

- **Expansão analítica** (`src/analytic_expansion.cpp:50-117`, `:120-210`, `:213-241`): **atenção**, o trecho final até o objetivo, até `analytic_expansion_max_length` (3 m por padrão), é aceito checando só colisão. Nenhum `getTraversalCost` é somado, então **o custo direcional não atuaria nesse trecho**. Para o Híbrido seria preciso somar o custo direcional ao longo dos pontos interpolados e decidir se a expansão é aceita, ou desligá-la perto de rampas.

### Parâmetros

- Lidos em `SmacPlannerHybrid::configure` (`src/smac_planner_hybrid.cpp:70-138`, `cost_penalty` em `:114-116`).
- Chegam ao nó pelos estáticos `NodeHybrid::motion_table`, `travel_distance_cost` etc. (`src/node_hybrid.cpp:37-44`, `include/nav2_smac_planner/node_hybrid.hpp:445-455`).
- O mecanismo é o mesmo do 2D, via `initMotionModel` (`:356-379`).
