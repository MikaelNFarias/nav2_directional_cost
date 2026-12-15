// Planejamento offline com a busca do SmacPlanner2D (I6.1).
//
// Carrega um costmap congelado (experiments/scripts/capture_costmap.py) e repete, para
// cada par inicio/objetivo, os passos de SmacPlanner2D::createPlan
// (nav2_smac_planner/src/smac_planner_2d.cpp:193-326) com as MESMAS classes da
// biblioteca do Smac (AStarAlgorithm<Node2D>, GridCollisionChecker, Smoother, linkadas
// de libnav2_smac_planner_2d.so) e os parametros lidos do mesmo arquivo de parametros
// do Nav2. A configuracao repete SmacPlanner2D::configure (smac_planner_2d.cpp:48-150).
//
// Diferencas em relacao ao plugin, e por que nao mudam o plano:
// - nao ha no ROS: GridCollisionChecker recebe node nulo (so usado para log) e os
//   parametros vem do YAML, com os mesmos padroes de configure;
// - o mutex do costmap nao e travado (o costmap e congelado);
// - nao publica unsmoothed_plan.
// O custo direcional (I6.2) usa os mesmos parametros e as mesmas funcoes do plugin
// (directional_cost.enabled e .field_file; loadDirectionalField e setDirectionalCost).
#ifndef DIRECTIONAL_COST_EXPERIMENTS__SMAC2D_OFFLINE_HPP_
#define DIRECTIONAL_COST_EXPERIMENTS__SMAC2D_OFFLINE_HPP_

#include <yaml-cpp/yaml.h>

#include <chrono>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <limits>
#include <memory>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

#include "directional_cost_cpp/field.hpp"
#include "nav2_costmap_2d/costmap_2d.hpp"
#include "nav2_smac_planner/a_star.hpp"
#include "nav2_smac_planner/collision_checker.hpp"
#include "nav2_smac_planner/directional_cost.hpp"
#include "nav2_smac_planner/node_2d.hpp"
#include "nav2_smac_planner/smoother.hpp"
#include "nav2_smac_planner/types.hpp"
#include "nav2_smac_planner/utils.hpp"
#include "nav_msgs/msg/path.hpp"

namespace directional_cost_experiments
{

// Diretorio de um caminho de arquivo (com a barra final), ou "" se nao houver.
inline std::string dir_of(const std::string & path)
{
  const auto p = path.find_last_of('/');
  return p == std::string::npos ? std::string() : path.substr(0, p + 1);
}

// Costmap congelado: <nome>.yaml + <nome>.bin (uint8, indice i + j * size_x).
inline std::unique_ptr<nav2_costmap_2d::Costmap2D> load_costmap(const std::string & yaml_path)
{
  const YAML::Node m = YAML::LoadFile(yaml_path);
  if (m["format_version"].as<int>() != 1 || m["dtype"].as<std::string>() != "uint8") {
    throw std::runtime_error("costmap: formato nao suportado em " + yaml_path);
  }
  const unsigned int nx = m["size_x"].as<unsigned int>();
  const unsigned int ny = m["size_y"].as<unsigned int>();
  const double res = m["resolution"].as<double>();
  const double ox = m["origin"][0].as<double>();
  const double oy = m["origin"][1].as<double>();
  auto cm = std::make_unique<nav2_costmap_2d::Costmap2D>(nx, ny, res, ox, oy, 0);
  const std::string bin = dir_of(yaml_path) + m["data_file"].as<std::string>();
  std::ifstream f(bin, std::ios::binary);
  if (!f) {
    throw std::runtime_error("costmap: nao abriu " + bin);
  }
  f.read(reinterpret_cast<char *>(cm->getCharMap()), static_cast<std::streamsize>(nx) * ny);
  if (f.gcount() != static_cast<std::streamsize>(nx) * ny || f.peek() != EOF) {
    throw std::runtime_error("costmap: tamanho de " + bin + " nao bate com " + yaml_path);
  }
  return cm;
}

// Parametros do SmacPlanner2D, com os padroes de SmacPlanner2D::configure e
// SmootherParams::get (types.hpp).
struct Smac2DParams
{
  std::string plugin{"nav2_smac_planner/SmacPlanner2D"};
  double tolerance{0.125};
  bool downsample_costmap{false};
  int downsampling_factor{1};
  double cost_travel_multiplier{1.0};
  bool allow_unknown{true};
  int max_iterations{1000000};
  int max_on_approach_iterations{1000};
  bool use_final_approach_orientation{false};
  double max_planning_time{2.0};
  double smoother_tolerance{1e-10};
  int smoother_max_iterations{1000};
  double smoother_w_data{0.2};
  double smoother_w_smooth{0.3};
  bool smoother_do_refinement{true};
  // Custo direcional (I6.2): directional_cost.enabled e directional_cost.field_file
  bool directional_cost_enabled{false};
  std::string directional_field_file;
  // I10.3 (E5): directional_cost.scale_heuristic (false: heuristica so com a distancia)
  bool directional_scale_heuristic{true};

  // Le planner_server.ros__parameters.<planner_id> de um arquivo de parametros do Nav2.
  static Smac2DParams from_nav2_yaml(const std::string & path, const std::string & planner_id)
  {
    const YAML::Node root = YAML::LoadFile(path);
    const YAML::Node n = root["planner_server"]["ros__parameters"][planner_id];
    if (!n) {
      throw std::runtime_error("parametros: planner_server." + planner_id + " nao existe em " + path);
    }
    Smac2DParams p;
    auto get = [&n](const char * k, auto & v) {
        if (n[k]) {v = n[k].as<std::decay_t<decltype(v)>>();}
      };
    get("plugin", p.plugin);
    get("tolerance", p.tolerance);
    get("downsample_costmap", p.downsample_costmap);
    get("downsampling_factor", p.downsampling_factor);
    get("cost_travel_multiplier", p.cost_travel_multiplier);
    get("allow_unknown", p.allow_unknown);
    get("max_iterations", p.max_iterations);
    get("max_on_approach_iterations", p.max_on_approach_iterations);
    get("use_final_approach_orientation", p.use_final_approach_orientation);
    get("max_planning_time", p.max_planning_time);
    if (const YAML::Node d = n["directional_cost"]) {
      if (d["enabled"]) {p.directional_cost_enabled = d["enabled"].as<bool>();}
      if (d["field_file"]) {p.directional_field_file = d["field_file"].as<std::string>();}
      if (d["scale_heuristic"]) {p.directional_scale_heuristic = d["scale_heuristic"].as<bool>();}
    }
    if (const YAML::Node s = n["smoother"]) {
      if (s["tolerance"]) {p.smoother_tolerance = s["tolerance"].as<double>();}
      if (s["max_iterations"]) {p.smoother_max_iterations = s["max_iterations"].as<int>();}
      if (s["w_data"]) {p.smoother_w_data = s["w_data"].as<double>();}
      if (s["w_smooth"]) {p.smoother_w_smooth = s["w_smooth"].as<double>();}
      if (s["do_refinement"]) {p.smoother_do_refinement = s["do_refinement"].as<bool>();}
    }
    if (p.plugin != "nav2_smac_planner/SmacPlanner2D") {
      throw std::runtime_error("parametros: " + planner_id + " usa " + p.plugin + ", nao SmacPlanner2D");
    }
    if (p.downsample_costmap && p.downsampling_factor > 1) {
      throw std::runtime_error("parametros: downsample_costmap nao e suportado pela ferramenta offline");
    }
    return p;
  }
};

struct Cell
{
  unsigned int i, j;
};

struct PlanResult
{
  bool ok{false};
  std::string error;                 // mensagem do Smac quando ok = false
  Cell start{0, 0}, goal{0, 0};      // celulas de worldToMap
  std::vector<Cell> cells;           // caminho da busca, do inicio ao fim
  std::vector<std::pair<double, double>> raw;       // centros das celulas (getWorldCoords)
  std::vector<std::pair<double, double>> smoothed;  // plano final, depois do suavizador
  bool smoother_ok{false};
  int iterations{0};                 // nos expandidos (contador do createPath)
  float goal_cost{std::numeric_limits<float>::quiet_NaN()};   // g do no final (AStar)
  float path_cost{std::numeric_limits<float>::quiet_NaN()};   // soma de getTraversalCost
  double length_raw_m{0.0};
  double length_smoothed_m{0.0};
  double search_ms{0.0};             // createPath
  double total_ms{0.0};              // createPlan inteiro (busca + conversao + suavizacao)
};

inline double polyline_length(const std::vector<std::pair<double, double>> & p)
{
  double L = 0.0;
  for (std::size_t k = 1; k < p.size(); ++k) {
    L += std::hypot(p[k].first - p[k - 1].first, p[k].second - p[k - 1].second);
  }
  return L;
}

// Custo direcional de uma polilinha, em metros (I6.3): soma de
// directional_cost_cpp::edge_cost(campo, c0, p[k-1], p[k]) (celula de destino). Com
// use_costmap, c0 = 1 + w * m / 252, com m o custo do costmap na celula de p[k], como no
// Smac (Node2D::getDirectionalTraversalCost); sem, c0 = 1 (so o campo).
inline double directional_cost(
  const directional_cost_cpp::DirectionalField & field, const nav2_costmap_2d::Costmap2D & costmap,
  float w, const std::vector<std::pair<double, double>> & p, bool use_costmap)
{
  double total = 0.0;
  for (std::size_t k = 1; k < p.size(); ++k) {
    double c0 = 1.0;
    if (use_costmap) {
      unsigned int mx, my;
      if (!costmap.worldToMap(p[k].first, p[k].second, mx, my)) {
        throw std::runtime_error("directional_cost: ponto fora do costmap");
      }
      const float normalized_cost = costmap.getCost(mx, my) / 252.0;
      c0 = 1.0 + w * normalized_cost;
    }
    total += directional_cost_cpp::edge_cost(
      field, c0, p[k - 1].first, p[k - 1].second, p[k].first, p[k].second);
  }
  return total;
}

class Smac2DOffline
{
public:
  using Node2D = nav2_smac_planner::Node2D;

  // Repete SmacPlanner2D::configure (smac_planner_2d.cpp:63-132).
  Smac2DOffline(nav2_costmap_2d::Costmap2D * costmap, const Smac2DParams & p)
  : costmap_(costmap), p_(p), collision_checker_(costmap, 1, nullptr)
  {
    search_info_.cost_penalty = static_cast<float>(p_.cost_travel_multiplier);    // :73-75
    max_iterations_ = p_.max_iterations;
    max_on_approach_iterations_ = p_.max_on_approach_iterations;
    if (max_on_approach_iterations_ <= 0) {                                       // :96-101
      max_on_approach_iterations_ = std::numeric_limits<int>::max();
    }
    if (max_iterations_ <= 0) {                                                   // :103-108
      max_iterations_ = std::numeric_limits<int>::max();
    }
    collision_checker_.setFootprint(nav2_costmap_2d::Footprint(), true, 0.0);     // :111-115
    a_star_ = std::make_unique<nav2_smac_planner::AStarAlgorithm<Node2D>>(         // :118-125
      nav2_smac_planner::MotionModel::TWOD, search_info_);
    a_star_->initialize(
      p_.allow_unknown, max_iterations_, max_on_approach_iterations_, p_.max_planning_time, 0.0, 1);
    nav2_smac_planner::SmootherParams sp;                                         // :128-132
    sp.tolerance_ = p_.smoother_tolerance;
    sp.max_its_ = p_.smoother_max_iterations;
    sp.w_data_ = p_.smoother_w_data;
    sp.w_smooth_ = p_.smoother_w_smooth;
    sp.do_refinement_ = p_.smoother_do_refinement;
    sp.holonomic_ = true;
    smoother_ = std::make_unique<nav2_smac_planner::Smoother>(sp);
    smoother_->initialize(1e-50);
    if (p_.directional_cost_enabled) {                                            // I6.2
      if (p_.downsample_costmap && p_.downsampling_factor > 1) {
        throw std::runtime_error("directional_cost: o campo tem a grade do costmap; nao use downsample_costmap");
      }
      directional_field_ = nav2_smac_planner::loadDirectionalField(p_.directional_field_file);
      heuristic_scale_ = p_.directional_scale_heuristic ?
        nav2_smac_planner::directionalHeuristicScale(*directional_field_) : 1.0f;
    }
  }

  bool directional() const {return directional_field_ != nullptr;}
  const directional_cost_cpp::DirectionalField * field() const {return directional_field_.get();}
  float heuristic_scale() const {return heuristic_scale_;}

  const Smac2DParams & params() const {return p_;}

  // Repete SmacPlanner2D::createPlan (smac_planner_2d.cpp:193-326) para (sx, sy) -> (gx, gy)
  // em metros, no quadro do costmap.
  PlanResult plan(double sx, double sy, double gx, double gy)
  {
    using clock = std::chrono::steady_clock;
    PlanResult r;
    const clock::time_point a = clock::now();                                     // :198
    nav2_costmap_2d::Costmap2D * costmap = costmap_;                               // :203
    if (directional_field_) {                                // grade conferida a cada plano (I6.4)
      try {
        nav2_smac_planner::checkDirectionalGrid(*directional_field_, *costmap);
      } catch (const std::exception & e) {
        r.error = e.what();
        r.total_ms = std::chrono::duration<double, std::milli>(clock::now() - a).count();
        return r;
      }
    }
    a_star_->setCollisionChecker(&collision_checker_);                            // :210
    nav2_smac_planner::setDirectionalCost(directional_field_.get(), heuristic_scale_);

    unsigned int mx_start, my_start, mx_goal, my_goal;                            // :213-219
    costmap->worldToMap(sx, sy, mx_start, my_start);
    a_star_->setStart(mx_start, my_start, 0);
    costmap->worldToMap(gx, gy, mx_goal, my_goal);
    a_star_->setGoal(mx_goal, my_goal, 0);
    r.start = {mx_start, my_start};
    r.goal = {mx_goal, my_goal};

    if (mx_start == mx_goal && my_start == my_goal) {                             // :234-248
      if (costmap->getCost(mx_start, my_start) == nav2_costmap_2d::LETHAL_OBSTACLE) {
        r.error = "start and goal on the same lethal cell";
        return r;
      }
      r.ok = true;
      r.cells = {r.start};
      r.raw = r.smoothed = {{sx, sy}};
      r.total_ms = std::chrono::duration<double, std::milli>(clock::now() - a).count();
      return r;
    }

    Node2D::CoordinateVector path;                                                // :251-267
    int num_iterations = 0;
    std::string error;
    const clock::time_point s0 = clock::now();
    try {
      if (!a_star_->createPath(
          path, num_iterations, static_cast<float>(p_.tolerance) / static_cast<float>(costmap->getResolution())))
      {
        error = num_iterations < a_star_->getMaxIterations() ?
          "no valid path found" : "exceeded maximum iterations";
      }
    } catch (const std::runtime_error & e) {
      error = std::string("invalid use: ") + e.what();
    }
    r.search_ms = std::chrono::duration<double, std::milli>(clock::now() - s0).count();
    r.iterations = num_iterations;
    if (!error.empty()) {                                                         // :269-275
      r.error = error;
      r.total_ms = std::chrono::duration<double, std::milli>(clock::now() - a).count();
      return r;
    }

    // g do no final, pelo proprio A*: o objetivo, se foi alcancado (createPath volta pelo
    // backtrace do no final, path[0]).
    if (a_star_->getGoal() && path.front().x == static_cast<float>(mx_goal) &&
      path.front().y == static_cast<float>(my_goal))
    {
      r.goal_cost = a_star_->getGoal()->getAccumulatedCost();
    }

    nav_msgs::msg::Path plan;                                                     // :278-282
    plan.poses.reserve(path.size());
    geometry_msgs::msg::PoseStamped pose;
    for (int k = static_cast<int>(path.size()) - 1; k >= 0; --k) {
      pose.pose = nav2_smac_planner::getWorldCoords(path[k].x, path[k].y, costmap);
      plan.poses.push_back(pose);
      r.cells.push_back({static_cast<unsigned int>(path[k].x), static_cast<unsigned int>(path[k].y)});
      r.raw.emplace_back(pose.pose.position.x, pose.pose.position.y);
    }

    const double time_remaining = p_.max_planning_time -                          // :290-292
      std::chrono::duration<double>(clock::now() - a).count();
    r.smoother_ok = smoother_->smooth(plan, costmap, time_remaining);             // :300
    r.total_ms = std::chrono::duration<double, std::milli>(clock::now() - a).count();

    for (const auto & ps : plan.poses) {
      r.smoothed.emplace_back(ps.pose.position.x, ps.pose.position.y);
    }
    r.path_cost = path_cost(r.cells);
    r.length_raw_m = polyline_length(r.raw);
    r.length_smoothed_m = polyline_length(r.smoothed);
    r.ok = true;
    return r;
  }

  // Custo do caminho pela funcao do proprio Smac: soma, na ordem da busca, de
  // Node2D::getTraversalCost(pai -> filho), com o custo da celula do filho lido do costmap
  // (como Node2D::isNodeValid). Igual ao g do no final quando o objetivo e alcancado.
  // Usa o custo direcional se este planejador o tiver ligado.
  float path_cost(const std::vector<Cell> & cells) const
  {
    nav2_smac_planner::setDirectionalCost(directional_field_.get(), heuristic_scale_);
    if (cells.empty()) {
      return std::numeric_limits<float>::quiet_NaN();
    }
    const unsigned int nx = costmap_->getSizeInCellsX();
    float g = 0.0f;
    for (std::size_t k = 1; k < cells.size(); ++k) {
      Node2D parent(Node2D::getIndex(cells[k - 1].i, cells[k - 1].j, nx));
      Node2D child(Node2D::getIndex(cells[k].i, cells[k].j, nx));
      child.setCost(static_cast<float>(costmap_->getCost(cells[k].i, cells[k].j)));
      g = g + parent.getTraversalCost(&child);
    }
    return g;
  }

private:
  nav2_costmap_2d::Costmap2D * costmap_;
  Smac2DParams p_;
  nav2_smac_planner::SearchInfo search_info_{};
  nav2_smac_planner::GridCollisionChecker collision_checker_;
  std::unique_ptr<nav2_smac_planner::AStarAlgorithm<Node2D>> a_star_;
  std::unique_ptr<nav2_smac_planner::Smoother> smoother_;
  std::shared_ptr<const directional_cost_cpp::DirectionalField> directional_field_;
  float heuristic_scale_{1.0f};
  int max_iterations_{0};
  int max_on_approach_iterations_{0};
};

}  // namespace directional_cost_experiments

#endif  // DIRECTIONAL_COST_EXPERIMENTS__SMAC2D_OFFLINE_HPP_
