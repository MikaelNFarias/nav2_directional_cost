#include "directional_cost_mppi_critic/directional_critic.hpp"

#include <chrono>
#include <cmath>
#include <stdexcept>
#include <string>

#include "nav2_core/exceptions.hpp"
#include "tf2/utils.h"

namespace directional_cost_mppi_critic
{

void DirectionalCritic::initialize()
{
  auto node = parent_.lock();
  // A classe base le "enabled" com padrao true; aqui o padrao e false: sem valor dado no
  // arquivo de parametros, o critico fica desligado.
  const auto & overrides = node->get_node_parameters_interface()->get_parameter_overrides();
  if (overrides.find(name_ + ".enabled") == overrides.end()) {
    enabled_ = false;
    node->set_parameter(rclcpp::Parameter(name_ + ".enabled", false));
  }
  auto getParam = parameters_handler_->getParamGetter(name_);
  getParam(field_file_, "field_file", std::string(""));
  getParam(cost_weight_, "cost_weight", 1.0f);
  getParam(cost_power_, "cost_power", 1);
  getParam(cost_travel_multiplier_, "cost_travel_multiplier", 2.0);
  getParam(map_frame_, "map_frame", std::string("map"));
  getParam(grid_topic_, "grid_topic", std::string("/global_costmap/costmap"));
  getParam(report_period_, "report_period", 200);
  RCLCPP_INFO(
    logger_, "DirectionalCritic: %s, peso %.3f, potencia %u, campo \"%s\"",
    enabled_ ? "ligado" : "desligado", cost_weight_, cost_power_, field_file_.c_str());
  if (enabled_) {
    ensureField();
  }
}

bool DirectionalCritic::ensureField()
{
  if (field_) {
    return true;
  }
  if (field_failed_) {
    return false;
  }
  auto node = parent_.lock();
  try {
    if (field_file_.empty()) {
      throw std::runtime_error("enabled = true, mas field_file esta vazio");
    }
    field_ = std::make_shared<directional_cost_cpp::DirectionalField>(field_file_);
  } catch (const std::exception & e) {
    field_failed_ = true;
    RCLCPP_ERROR(logger_, "DirectionalCritic: nao foi possivel carregar o campo: %s", e.what());
    throw std::runtime_error(std::string("DirectionalCritic: ") + e.what());
  }
  if (!grid_topic_.empty() && !grid_sub_) {
    grid_sub_ = node->create_subscription<nav_msgs::msg::OccupancyGrid>(
      grid_topic_, rclcpp::QoS(1).transient_local().reliable(),
      [this](const nav_msgs::msg::OccupancyGrid::ConstSharedPtr msg) {
        GlobalGrid g;
        g.origin_x = msg->info.origin.position.x;
        g.origin_y = msg->info.origin.position.y;
        g.resolution = static_cast<double>(msg->info.resolution);
        g.width = static_cast<int>(msg->info.width);
        g.height = static_cast<int>(msg->info.height);
        setGlobalGrid(g);
      });
  }
  RCLCPP_INFO(
    logger_, "DirectionalCritic: campo %s (%d x %d, lambda %.3g); conferindo a grade em %s",
    field_file_.c_str(), field_->width(), field_->height(), field_->lam(), grid_topic_.c_str());
  return true;
}

void DirectionalCritic::setGlobalGrid(const GlobalGrid & grid)
{
  if (!field_) {
    return;
  }
  const std::string err = check_field_grid(*field_, grid);
  std::lock_guard<std::mutex> lock(grid_mutex_);
  const GridState before = grid_state_.load();
  grid_ = grid;
  grid_error_ = err;
  grid_state_ = err.empty() ? GridState::Ok : GridState::Mismatch;
  if (!err.empty()) {
    RCLCPP_ERROR(logger_, "%s", err.c_str());
  } else if (before != GridState::Ok) {
    RCLCPP_INFO(logger_, "DirectionalCritic: grade do campo igual a do costmap global");
  }
}

bool DirectionalCritic::lookupTransform(Transform2D & tf)
{
  const std::string & frame = costmap_ros_->getGlobalFrameID();
  if (frame == map_frame_) {
    tf = Transform2D();
    return true;
  }
  try {
    const auto t = costmap_ros_->getTfBuffer()->lookupTransform(
      map_frame_, frame, tf2::TimePointZero);
    tf = Transform2D::from_yaw(
      tf2::getYaw(t.transform.rotation), t.transform.translation.x, t.transform.translation.y);
    return true;
  } catch (const std::exception & e) {
    auto node = parent_.lock();
    RCLCPP_WARN_THROTTLE(
      logger_, *node->get_clock(), 5000,
      "DirectionalCritic: sem transformada %s -> %s (%s); custo direcional nao somado",
      frame.c_str(), map_frame_.c_str(), e.what());
    return false;
  }
}

void DirectionalCritic::score(mppi::CriticData & data)
{
  if (!enabled_ || cost_weight_ == 0.0f) {
    return;
  }
  try {
    if (!ensureField()) {
      return;
    }
  } catch (const std::exception & e) {   // ligado em execucao com campo invalido
    throw nav2_core::PlannerException(e.what());
  }
  GridState state = grid_state_.load();
  if (state == GridState::Unknown) {
    auto node = parent_.lock();
    RCLCPP_WARN_THROTTLE(
      logger_, *node->get_clock(), 5000,
      "DirectionalCritic: grade do costmap global ainda nao recebida em %s; custo nao somado",
      grid_topic_.c_str());
    return;
  }
  GlobalGrid grid;
  {
    std::lock_guard<std::mutex> lock(grid_mutex_);
    if (grid_state_ == GridState::Mismatch) {
      throw nav2_core::PlannerException(grid_error_);
    }
    grid = grid_;
  }
  Transform2D tf;
  if (!lookupTransform(tf)) {
    return;
  }
  const auto t0 = std::chrono::steady_clock::now();
  const auto & X = data.trajectories.x;
  const auto & Y = data.trajectories.y;
  const std::size_t B = X.shape(0), T = X.shape(1);
  ScoreParams sp;
  sp.cost_travel_multiplier = cost_travel_multiplier_;
  const float * xp = X.data();
  const float * yp = Y.data();
  for (std::size_t b = 0; b < B; ++b) {
    const double D = trajectory_directional_cost(
      *field_, grid, costmap_, tf, xp + b * T, yp + b * T, T, sp);
    data.costs(b) += static_cast<float>(std::pow(static_cast<double>(cost_weight_) * D, cost_power_));
  }
  last_score_ms_ = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();
  sum_ms_ += last_score_ms_;
  max_ms_ = std::max(max_ms_, last_score_ms_);
  if (report_period_ > 0 && ++n_scores_ >= report_period_) {
    RCLCPP_INFO(
      logger_, "DirectionalCritic: score %.3f ms medio, %.3f ms max em %ld ciclos (%zu x %zu pontos)",
      sum_ms_ / static_cast<double>(n_scores_), max_ms_, n_scores_, B, T);
    sum_ms_ = max_ms_ = 0.0;
    n_scores_ = 0;
  }
}

}  // namespace directional_cost_mppi_critic

#include "pluginlib/class_list_macros.hpp"
PLUGINLIB_EXPORT_CLASS(directional_cost_mppi_critic::DirectionalCritic, mppi::critics::CriticFunction)
