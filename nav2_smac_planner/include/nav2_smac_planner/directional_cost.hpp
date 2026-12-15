// Custo direcional no SmacPlanner2D (TCC): carga do campo e ligacao com o Node2D.
//
// Com o campo ligado, Node2D::getTraversalCost devolve L * C(u), com C a metrica de
// Randers do campo (directional_cost_cpp) na celula de destino e custo de base
// c0 = 1 + w * m / 252, e a heuristica do AStarAlgorithm<Node2D> vira C_min * distancia.
// Desligado (padrao), o Smac executa o codigo original. Ver docs/analise_smac.md, secao 4.
#ifndef NAV2_SMAC_PLANNER__DIRECTIONAL_COST_HPP_
#define NAV2_SMAC_PLANNER__DIRECTIONAL_COST_HPP_

#include <memory>
#include <string>

#include "nav2_costmap_2d/costmap_2d.hpp"

namespace directional_cost_cpp
{
class DirectionalField;
}  // namespace directional_cost_cpp

namespace nav2_smac_planner
{

/**
 * @brief Carrega o campo direcional e confere que o .yaml traz C_min em (0, 1].
 * Erro: std::runtime_error com a mensagem.
 */
std::shared_ptr<const directional_cost_cpp::DirectionalField> loadDirectionalField(
  const std::string & field_file);

/**
 * @brief Confere que a grade do campo e a do costmap (tamanho, origem e resolucao, esta
 * comparada em float32 como o Costmap2D a guarda). Chamada a cada plano (createPlan): no
 * configure o costmap ainda pode nao ter o tamanho do mapa (P15). Erro: std::runtime_error
 * com a mensagem.
 */
void checkDirectionalGrid(
  const directional_cost_cpp::DirectionalField & field, const nav2_costmap_2d::Costmap2D & costmap);

/**
 * @brief Fator da heuristica: C_min do campo, em float, arredondado para baixo
 */
float directionalHeuristicScale(const directional_cost_cpp::DirectionalField & field);

/**
 * @brief Liga (campo nao nulo) ou desliga (nullptr) o custo direcional para as proximas
 * buscas do Node2D (estaticos, como cost_travel_multiplier)
 */
void setDirectionalCost(
  const directional_cost_cpp::DirectionalField * field, float heuristic_scale);

}  // namespace nav2_smac_planner

#endif  // NAV2_SMAC_PLANNER__DIRECTIONAL_COST_HPP_
