// Custo direcional pelo plugin SmacPlanner2D (I6.2), pela mesma via do planner_server:
// parametros directional_cost.enabled / .field_file no no, configure e createPlan.
// - grade do campo diferente da do costmap: o plano falha (conferida a cada plano, I6.4);
// - campo nulo ligado: plano identico ao do plugin desligado;
// - cleanup desliga o custo direcional (Node2D::directional_field volta a nullptr);
// - directional_cost.scale_heuristic (I10.3): C_min (padrao) ou 1.
#include <gtest/gtest.h>

#include <memory>
#include <stdexcept>
#include <string>

#include "nav2_costmap_2d/costmap_2d_ros.hpp"
#include "nav2_smac_planner/node_2d.hpp"
#include "nav2_smac_planner/smac_planner_2d.hpp"
#include "rclcpp/rclcpp.hpp"
#include "rclcpp_lifecycle/lifecycle_node.hpp"

namespace
{

const std::string kField = std::string(REPO_DIR) + "/experiments/data/field_empty.yaml";

struct Rclcpp
{
  Rclcpp() {rclcpp::init(0, nullptr);}
  ~Rclcpp() {rclcpp::shutdown();}
};
Rclcpp g_rclcpp;

// Costmap2DROS vazio (custo 0) com a grade pedida.
std::shared_ptr<nav2_costmap_2d::Costmap2DROS> make_costmap(const std::string & name, double w, double h)
{
  auto c = std::make_shared<nav2_costmap_2d::Costmap2DROS>(name);
  c->set_parameter(rclcpp::Parameter("width", static_cast<int>(w)));
  c->set_parameter(rclcpp::Parameter("height", static_cast<int>(h)));
  c->set_parameter(rclcpp::Parameter("resolution", 0.05));
  c->set_parameter(rclcpp::Parameter("plugins", std::vector<std::string>{}));
  c->on_configure(rclcpp_lifecycle::State());
  return c;
}

nav_msgs::msg::Path plan_with(
  const std::shared_ptr<nav2_costmap_2d::Costmap2DROS> & costmap, bool enabled, const std::string & node_name)
{
  auto node = std::make_shared<rclcpp_lifecycle::LifecycleNode>(node_name);
  node->declare_parameter("GridBased.directional_cost.enabled", enabled);
  node->declare_parameter("GridBased.directional_cost.field_file", kField);
  node->declare_parameter("GridBased.cost_travel_multiplier", 2.0);
  nav2_smac_planner::SmacPlanner2D planner;
  planner.configure(node, "GridBased", nullptr, costmap);
  planner.activate();
  EXPECT_EQ(nav2_smac_planner::Node2D::directional_field, nullptr);   // so liga no createPlan
  geometry_msgs::msg::PoseStamped s, g;
  s.pose.position.x = 1.0;
  s.pose.position.y = 0.8;
  s.pose.orientation.w = 1.0;
  g.pose.position.x = 13.0;
  g.pose.position.y = 6.3;
  g.pose.orientation.w = 1.0;
  const nav_msgs::msg::Path p = planner.createPlan(s, g);
  EXPECT_EQ(nav2_smac_planner::Node2D::directional_field != nullptr, enabled);
  planner.deactivate();
  planner.cleanup();
  EXPECT_EQ(nav2_smac_planner::Node2D::directional_field, nullptr);
  return p;
}

}  // namespace

TEST(Smac2DPlugin, GradeConferidaACadaPlano)
{
  // P15 (I6.4): como no Nav2, o costmap tem outra grade no configure (aqui 5 x 5 m = 100 x
  // 100 celulas) e so depois ganha a do mapa. O configure carrega o campo sem conferir a
  // grade; o createPlan confere a cada plano.
  auto costmap = make_costmap("costmap_cresce", 5.0, 5.0);
  auto node = std::make_shared<rclcpp_lifecycle::LifecycleNode>("smac_grade_cresce");
  node->declare_parameter("GridBased.directional_cost.enabled", true);
  node->declare_parameter("GridBased.directional_cost.field_file", kField);
  nav2_smac_planner::SmacPlanner2D planner;
  ASSERT_NO_THROW(planner.configure(node, "GridBased", nullptr, costmap));
  planner.activate();
  geometry_msgs::msg::PoseStamped s, g;
  s.pose.position.x = 1.0;
  s.pose.position.y = 0.8;
  s.pose.orientation.w = 1.0;
  g.pose.position.x = 4.0;
  g.pose.position.y = 3.0;
  g.pose.orientation.w = 1.0;
  // grade diferente: o plano falha (vazio), em vez de planejar sem o campo
  EXPECT_TRUE(planner.createPlan(s, g).poses.empty());
  // o costmap ganha a grade do campo (300 x 160): o mesmo plugin passa a planejar
  costmap->getCostmap()->resizeMap(300, 160, 0.05, 0.0, 0.0);
  const nav_msgs::msg::Path p = planner.createPlan(s, g);
  EXPECT_GT(p.poses.size(), 10u);
  EXPECT_NE(nav2_smac_planner::Node2D::directional_field, nullptr);
  planner.deactivate();
  planner.cleanup();

  // ligado sem arquivo: falha no configure
  auto node2 = std::make_shared<rclcpp_lifecycle::LifecycleNode>("smac_sem_arquivo");
  node2->declare_parameter("GridBased.directional_cost.enabled", true);
  nav2_smac_planner::SmacPlanner2D planner2;
  EXPECT_THROW(planner2.configure(node2, "GridBased", nullptr, costmap), std::runtime_error);
}

TEST(Smac2DPlugin, CampoNuloDaOMesmoPlano)
{
  auto costmap = make_costmap("costmap_certo", 15.0, 8.0);     // 300 x 160, a grade do campo
  const nav_msgs::msg::Path off = plan_with(costmap, false, "smac_desligado");
  const nav_msgs::msg::Path on = plan_with(costmap, true, "smac_ligado");
  ASSERT_GT(off.poses.size(), 100u);
  ASSERT_EQ(on.poses.size(), off.poses.size());
  for (std::size_t k = 0; k < off.poses.size(); ++k) {
    EXPECT_EQ(on.poses[k].pose.position.x, off.poses[k].pose.position.x) << k;
    EXPECT_EQ(on.poses[k].pose.position.y, off.poses[k].pose.position.y) << k;
  }
}

// I10.3 (E5): directional_cost.scale_heuristic (padrao true) escala a heuristica por C_min;
// false deixa so a distancia (fator 1), como no original.
TEST(Smac2DPlugin, ScaleHeuristic)
{
  const std::string field = std::string(REPO_DIR) + "/directional_cost_bringup/config/field_warehouse.yaml";
  const float c_min = nav2_smac_planner::directionalHeuristicScale(
    *nav2_smac_planner::loadDirectionalField(field));
  ASSERT_LT(c_min, 0.8f);
  auto costmap = make_costmap("costmap_escala", 15.0, 8.0);
  for (int k = 0; k < 3; ++k) {
    auto node = std::make_shared<rclcpp_lifecycle::LifecycleNode>("smac_escala_" + std::to_string(k));
    node->declare_parameter("GridBased.directional_cost.enabled", true);
    node->declare_parameter("GridBased.directional_cost.field_file", field);
    node->declare_parameter("GridBased.cost_travel_multiplier", 2.0);
    if (k > 0) {
      node->declare_parameter("GridBased.directional_cost.scale_heuristic", k == 1);
    }
    nav2_smac_planner::SmacPlanner2D planner;
    planner.configure(node, "GridBased", nullptr, costmap);
    planner.activate();
    geometry_msgs::msg::PoseStamped s, g;
    s.pose.position.x = 1.0;
    s.pose.position.y = 0.8;
    s.pose.orientation.w = 1.0;
    g.pose.position.x = 13.0;
    g.pose.position.y = 6.3;
    g.pose.orientation.w = 1.0;
    EXPECT_GT(planner.createPlan(s, g).poses.size(), 100u);
    EXPECT_EQ(nav2_smac_planner::Node2D::heuristic_scale, k == 2 ? 1.0f : c_min) << "caso " << k;
    planner.deactivate();
    planner.cleanup();
  }
}
