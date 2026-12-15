// Compara a biblioteca do Smac 2D do workspace com os planos de referencia do Smac
// original (experiments/reference/smac2d_original, gravados no I6.1, antes da modificacao):
// (a) custo direcional desligado (padrao): caminho celula a celula, custo (g do no final e
//     soma de getTraversalCost), nos expandidos e plano suavizado identicos, bit a bit;
// (b) custo direcional ligado com um campo nulo (experiments/data/field_empty: kappa = 0,
//     grad h = 0, C_min = 1): mesmos caminhos e nos expandidos, custo final a 1e-9;
// (c) campo congelado (I8.1) com o campo nulo, em varias direcoes psi: o costmap congelado e
//     igual ao original e o Smac original sobre ele da os planos da referencia, bit a bit.
#include <gtest/gtest.h>

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <map>
#include <sstream>
#include <string>
#include <vector>

#include "directional_cost_cpp/frozen.hpp"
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

dce::Smac2DParams planning_params(bool empty_field)
{
  auto params = dce::Smac2DParams::from_nav2_yaml(
    kRepo + "/directional_cost_bringup/config/nav2_params_burger_planning.yaml", "GridBased");
  if (empty_field) {
    params.directional_cost_enabled = true;
    params.directional_field_file = kRepo + "/experiments/data/field_empty.yaml";
  }
  return params;
}

// empty_field = false: teste (a), exige igualdade bit a bit.
// empty_field = true: teste (b), caminho e nos identicos e custo final a 1e-9.
// frozen_psi (rad, nao NaN): teste (c), costmap congelado com o campo nulo, Smac original.
void check_set(const std::string & set, bool empty_field, double frozen_psi = std::nan(""))
{
  const std::string ref = kRepo + "/experiments/reference/smac2d_original/" + set;
  auto costmap = dce::load_costmap(kRepo + "/experiments/data/costmap_global_planning.yaml");
  if (!std::isnan(frozen_psi)) {
    ASSERT_FALSE(empty_field);
    const directional_cost_cpp::DirectionalField f(kRepo + "/experiments/data/field_empty.yaml");
    const auto orig = dce::load_costmap(kRepo + "/experiments/data/costmap_global_planning.yaml");
    const auto rep = directional_cost_cpp::freeze_costmap(
      f, costmap->getCharMap(), static_cast<int>(costmap->getSizeInCellsX()),
      static_cast<int>(costmap->getSizeInCellsY()), frozen_psi, f.w());
    EXPECT_EQ(rep.cells_changed, 0u);
    const std::size_t n = static_cast<std::size_t>(costmap->getSizeInCellsX()) * costmap->getSizeInCellsY();
    ASSERT_TRUE(std::equal(costmap->getCharMap(), costmap->getCharMap() + n, orig->getCharMap()))
      << "costmap congelado com o campo nulo diferente do original, psi " << frozen_psi;
  }
  const auto params = planning_params(empty_field);
  ASSERT_EQ(params.directional_cost_enabled, empty_field);
  dce::Smac2DOffline planner(costmap.get(), params);
  ASSERT_EQ(planner.directional(), empty_field);
  if (empty_field) {
    ASSERT_EQ(planner.heuristic_scale(), 1.0f);
  }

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
  int n_same = 0, n_cells = 0, n_iter = 0, n_smooth = 0, n_cost = 0, n_cost_bits = 0;
  double max_cost_diff = 0.0;
  double t_sum = 0.0;
  for (const auto & p : pairs) {
    const std::string & name = p[0];
    const auto & s = summary.at(name);
    const dce::PlanResult r = planner.plan(std::stod(p[1]), std::stod(p[2]), std::stod(p[3]), std::stod(p[4]));
    ASSERT_EQ(r.ok, s[1] == "1") << name;
    t_sum += r.total_ms;
    const bool same_iter = r.iterations == std::stoi(s[12]);
    EXPECT_TRUE(same_iter) << name << ": nos expandidos " << r.iterations << " x referencia " << s[12];
    const bool cost_bits = f9(r.goal_cost) == s[10] && f9(r.path_cost) == s[11];
    // O CSV guarda o custo (float) com %.9g, que volta ao float exato com stof; lido como
    // double, o texto ficaria a ate ~5e-7 do float e a comparacao a 1e-9 nao faria sentido.
    const double cost_diff = std::max(
      std::abs(static_cast<double>(r.goal_cost) - static_cast<double>(std::stof(s[10]))),
      std::abs(static_cast<double>(r.path_cost) - static_cast<double>(std::stof(s[11]))));
    max_cost_diff = std::max(max_cost_diff, cost_diff);
    if (empty_field) {
      EXPECT_LE(cost_diff, 1e-9) << name << ": custo final " << f9(r.goal_cost) << " x referencia " << s[10];
    } else {
      EXPECT_EQ(f9(r.goal_cost), s[10]) << name << ": g do no final";
      EXPECT_EQ(f9(r.path_cost), s[11]) << name << ": soma de getTraversalCost";
    }
    const auto & c = cells[name];
    bool same = r.cells.size() == c.size();
    for (std::size_t k = 0; same && k < c.size(); ++k) {
      same = r.cells[k].i == c[k].first && r.cells[k].j == c[k].second;
    }
    EXPECT_TRUE(same) << name << ": caminho da busca (" << r.cells.size() << " x " << c.size() << " celulas)";
    const auto & sm = smoothed[name];
    bool same_s = r.smoothed.size() == sm.size();
    for (std::size_t k = 0; same_s && k < sm.size(); ++k) {
      same_s = f17(r.smoothed[k].first) == sm[k].first && f17(r.smoothed[k].second) == sm[k].second;
    }
    if (!empty_field) {
      EXPECT_TRUE(same_s) << name << ": plano suavizado";
    }
    n_cells += same;
    n_iter += same_iter;
    n_smooth += same_s;
    n_cost += cost_diff <= 1e-9;
    n_cost_bits += cost_bits;
    n_same += same && same_s && same_iter && cost_bits;
  }
  std::printf(
    "[ smac2d   ] %s, custo direcional %s: %d planos; caminho igual %d, nos expandidos iguais %d, "
    "custo a 1e-9 %d (bit a bit %d, maior diferenca %.3g), suavizado igual %d; tudo identico %d; "
    "tempo medio %.3f ms\n",
    set.c_str(), empty_field ? "LIGADO (campo nulo)" : "desligado", static_cast<int>(pairs.size()),
    n_cells, n_iter, n_cost, n_cost_bits, max_cost_diff, n_smooth, n_same, t_sum / pairs.size());
}

}  // namespace

// (a) custo direcional desligado: identico ao Smac original
TEST(Smac2DReference, ParesDasEstacoes) {check_set("stations", false);}
TEST(Smac2DReference, ParesAleatorios200) {check_set("random_200", false);}
// (b) custo direcional ligado com campo nulo
TEST(Smac2DCampoNulo, ParesDasEstacoes) {check_set("stations", true);}
TEST(Smac2DCampoNulo, ParesAleatorios200) {check_set("random_200", true);}
// (c) campo congelado com o campo nulo: Smac original sobre o costmap congelado
TEST(Smac2DCongeladoCampoNulo, ParesDasEstacoesEmQuatroDirecoes)
{
  for (double psi : {0.0, 1.5707963267948966, 2.0, -2.5}) {
    check_set("stations", false, psi);
  }
}
TEST(Smac2DCongeladoCampoNulo, ParesAleatorios200) {check_set("random_200", false, 0.3);}

TEST(Smac2DCampoNulo, GradeDiferenteEhRecusada)
{
  // campo nulo (300 x 160) sobre um costmap com outra grade: a grade e conferida a cada
  // plano (I6.4, P15); o plano falha com mensagem clara, sem planejar sem o campo
  auto params = planning_params(true);
  nav2_costmap_2d::Costmap2D other(200, 160, 0.05, 0.0, 0.0, 0);
  dce::Smac2DOffline p_other(&other, params);
  dce::PlanResult r = p_other.plan(1.0, 0.8, 9.0, 0.8);
  EXPECT_FALSE(r.ok);
  EXPECT_NE(r.error.find("nao e a do costmap"), std::string::npos) << r.error;
  EXPECT_TRUE(r.cells.empty());
  // a grade muda depois de construido (como o costmap global quando o mapa chega): o
  // proximo plano ja usa a grade nova
  other.resizeMap(300, 160, 0.05, 0.0, 0.0);
  r = p_other.plan(1.0, 0.8, 9.0, 0.8);
  EXPECT_TRUE(r.ok) << r.error;
  // mesma grade, mas resolucao 0.05 em double (o Costmap2D do mapa usa a de float32):
  // aceita, porque a comparacao e em float32 (P13)
  nav2_costmap_2d::Costmap2D same(300, 160, 0.05, 0.0, 0.0, 0);
  EXPECT_TRUE(dce::Smac2DOffline(&same, params).plan(1.0, 0.8, 9.0, 0.8).ok);
  nav2_costmap_2d::Costmap2D coarse(300, 160, 0.1, 0.0, 0.0, 0);
  EXPECT_FALSE(dce::Smac2DOffline(&coarse, params).plan(1.0, 0.8, 9.0, 0.8).ok);
  nav2_costmap_2d::Costmap2D shifted(300, 160, 0.05, 0.05, 0.0, 0);
  EXPECT_FALSE(dce::Smac2DOffline(&shifted, params).plan(1.0, 0.8, 9.0, 0.8).ok);
}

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
