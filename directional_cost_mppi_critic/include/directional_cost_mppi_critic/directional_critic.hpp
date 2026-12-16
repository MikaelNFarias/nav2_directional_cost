// Critico direcional do MPPI (nav2_mppi_controller do Humble).
//
// Soma a cada trajetoria amostrada (cost_weight * D)^cost_power, com D a conta de
// directional_score.hpp. Parametros (no namespace do critico, ex. FollowPath.DirectionalCritic):
//   enabled (false)        desligado por padrao: nao le o campo e nao soma nada;
//   field_file ("")        .yaml do campo (generate_field.py), mesma grade do mapa;
//   cost_weight (1.0), cost_power (1);
//   cost_travel_multiplier (2.0)  w de c0 = 1 + w m / 252, o mesmo do Smac;
//   map_frame ("map")      frame do campo; a transformada do frame do costmap local para ele
//                          e lida uma vez por ciclo;
//   grid_topic ("/global_costmap/costmap")  costmap global, contra o qual a grade do campo e
//                          conferida como no Smac; ate a conferencia, nada e somado;
//   report_period (200)    a cada N ciclos ligados, registra o tempo do score (0 = nunca).
// Grade diferente da do costmap global: o score lanca nav2_core::PlannerException (o
// controller_server aborta a navegacao), como o Smac lanca no createPlan.
#ifndef DIRECTIONAL_COST_MPPI_CRITIC__DIRECTIONAL_CRITIC_HPP_
#define DIRECTIONAL_COST_MPPI_CRITIC__DIRECTIONAL_CRITIC_HPP_

#include <atomic>
#include <memory>
#include <mutex>
#include <string>

#include "directional_cost_cpp/field.hpp"
#include "directional_cost_mppi_critic/directional_score.hpp"
#include "directional_cost_mppi_critic/xtensor_abi.hpp"
#include "nav2_mppi_controller/critic_function.hpp"
#include "nav_msgs/msg/occupancy_grid.hpp"

namespace directional_cost_mppi_critic
{

class DirectionalCritic : public mppi::critics::CriticFunction
{
public:
  void initialize() override;
  void score(mppi::CriticData & data) override;

  // Recebe a grade do costmap global e faz a conferencia (publico para os testes).
  void setGlobalGrid(const GlobalGrid & grid);
  bool enabled() const {return enabled_;}
  double lastScoreMs() const {return last_score_ms_;}

protected:
  bool ensureField();
  bool lookupTransform(Transform2D & tf);

  std::string field_file_;
  float cost_weight_{1.0f};
  unsigned int cost_power_{1};
  double cost_travel_multiplier_{2.0};
  std::string map_frame_{"map"};
  std::string grid_topic_{"/global_costmap/costmap"};
  int report_period_{200};

  std::shared_ptr<const directional_cost_cpp::DirectionalField> field_;
  bool field_failed_{false};
  rclcpp::Subscription<nav_msgs::msg::OccupancyGrid>::SharedPtr grid_sub_;
  std::mutex grid_mutex_;
  enum class GridState {Unknown, Ok, Mismatch};
  std::atomic<GridState> grid_state_{GridState::Unknown};
  GlobalGrid grid_;
  std::string grid_error_;

  // tempo do score
  double last_score_ms_{0.0};
  double sum_ms_{0.0};
  double max_ms_{0.0};
  long n_scores_{0};
};

}  // namespace directional_cost_mppi_critic

#endif  // DIRECTIONAL_COST_MPPI_CRITIC__DIRECTIONAL_CRITIC_HPP_
