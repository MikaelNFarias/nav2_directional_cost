// Reproduz os planos de referencia do Smac original (experiments/reference/smac2d_original)
// com a biblioteca do Smac 2D do workspace: caminho celula a celula, custo (g do no final e
// soma de getTraversalCost), nos expandidos e plano suavizado identicos (bit a bit).
// Hoje confere que a ferramenta e deterministica; depois da modificacao do Smac, com o
// custo direcional desligado, e o teste de "comportamento identico ao original".
#include <gtest/gtest.h>

#include <cstdio>
#include <fstream>
#include <map>
#include <sstream>
#include <string>
#include <vector>

#include "directional_cost_experiments/smac2d_offline.hpp"

namespace dce = directional_cost_experiments;

namespace
{

const std::string kRepo = REPO_DIR;

std::vector<std::vector<std::string>> read_csv(const std::string & path)
{
  std::ifstream f(path);
  EXPECT_TRUE(f.good()) << path;
  std::vector<std::vector<std::string>> rows;
  std::string line;
  bool header = true;
  while (std::getline(f, line)) {
    if (line.empty() || line[0] == '#') {
      continue;
    }
    if (header) {
      header = false;
      continue;
    }
    std::vector<std::string> cols;
    std::stringstream ss(line);
    std::string c;
    while (std::getline(ss, c, ',')) {
      cols.push_back(c);
    }
    if (!line.empty() && line.back() == ',') {
      cols.push_back("");
    }
    rows.push_back(cols);
  }
  return rows;
}

std::string f9(float v)
{
  char b[32];
  std::snprintf(b, sizeof(b), "%.9g", v);
  return b;
}

std::string f17(double v)
{
  char b[40];
  std::snprintf(b, sizeof(b), "%.17g", v);
  return b;
}

void check_set(const std::string & set)
{
  const std::string ref = kRepo + "/experiments/reference/smac2d_original/" + set;
  auto costmap = dce::load_costmap(kRepo + "/experiments/data/costmap_global_planning.yaml");
  const auto params = dce::Smac2DParams::from_nav2_yaml(
    kRepo + "/directional_cost_bringup/config/nav2_params_burger_planning.yaml", "GridBased");
  dce::Smac2DOffline planner(costmap.get(), params);

  std::map<std::string, std::vector<std::string>> summary;
  for (const auto & r : read_csv(ref + "/summary.csv")) {
    summary[r[0]] = r;
  }
  std::map<std::string, std::vector<std::pair<unsigned, unsigned>>> cells;
  for (const auto & r : read_csv(ref + "/paths.csv")) {
    cells[r[0]].emplace_back(std::stoul(r[2]), std::stoul(r[3]));
  }
  std::map<std::string, std::vector<std::pair<std::string, std::string>>> smoothed;
  for (const auto & r : read_csv(ref + "/smoothed.csv")) {
    smoothed[r[0]].emplace_back(r[2], r[3]);
  }

  const auto pairs = read_csv(kRepo + "/experiments/pairs/" + set + ".csv");
  ASSERT_EQ(pairs.size(), summary.size());
  int n_same = 0;
  for (const auto & p : pairs) {
    const std::string & name = p[0];
    const auto & s = summary.at(name);
    const dce::PlanResult r = planner.plan(std::stod(p[1]), std::stod(p[2]), std::stod(p[3]), std::stod(p[4]));
    ASSERT_EQ(r.ok, s[1] == "1") << name;
    EXPECT_EQ(r.iterations, std::stoi(s[12])) << name << ": nos expandidos";
    EXPECT_EQ(f9(r.goal_cost), s[10]) << name << ": g do no final";
    EXPECT_EQ(f9(r.path_cost), s[11]) << name << ": soma de getTraversalCost";
    const auto & c = cells[name];
    ASSERT_EQ(r.cells.size(), c.size()) << name;
    bool same = true;
    for (std::size_t k = 0; k < c.size(); ++k) {
      same = same && r.cells[k].i == c[k].first && r.cells[k].j == c[k].second;
    }
    EXPECT_TRUE(same) << name << ": caminho da busca";
    const auto & sm = smoothed[name];
    ASSERT_EQ(r.smoothed.size(), sm.size()) << name;
    bool same_s = true;
    for (std::size_t k = 0; k < sm.size(); ++k) {
      same_s = same_s && f17(r.smoothed[k].first) == sm[k].first && f17(r.smoothed[k].second) == sm[k].second;
    }
    EXPECT_TRUE(same_s) << name << ": plano suavizado";
    n_same += same && same_s;
  }
  std::cout << "[ smac2d   ] " << set << ": " << n_same << " de " << pairs.size()
            << " planos identicos a referencia do Smac original" << std::endl;
}

}  // namespace

TEST(Smac2DReference, ParesDasEstacoes) {check_set("stations");}
TEST(Smac2DReference, ParesAleatorios200) {check_set("random_200");}

TEST(Smac2DReference, S1S3IgualAoNav2DoI9c)
{
  // docs/evidencias/I9c/plan_planejamento_S1S3.json: 261 poses em y = 0.775, de x = 0.975
  // a 13.975 (celulas (19, 15) a (279, 15)), comprimento 13.0 m.
  auto costmap = dce::load_costmap(kRepo + "/experiments/data/costmap_global_planning.yaml");
  const auto params = dce::Smac2DParams::from_nav2_yaml(
    kRepo + "/directional_cost_bringup/config/nav2_params_burger_planning.yaml", "GridBased");
  dce::Smac2DOffline planner(costmap.get(), params);
  const dce::PlanResult r = planner.plan(1.0, 0.8, 14.0, 0.8);
  ASSERT_TRUE(r.ok);
  ASSERT_EQ(r.smoothed.size(), 261u);
  EXPECT_EQ(r.start.i, 19u);
  EXPECT_EQ(r.start.j, 15u);
  EXPECT_EQ(r.goal.i, 279u);
  for (std::size_t k = 0; k < r.smoothed.size(); ++k) {
    EXPECT_EQ(r.cells[k].j, 15u);
    EXPECT_EQ(r.cells[k].i, 19u + k);
  }
  EXPECT_NEAR(r.length_smoothed_m, 13.0, 1e-6);
  EXPECT_EQ(r.goal_cost, 260.0f);     // 260 passos retos com custo 0 no costmap
}
