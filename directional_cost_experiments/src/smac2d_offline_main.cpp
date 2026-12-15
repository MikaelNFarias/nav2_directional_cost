// smac2d_offline: roda a busca do SmacPlanner2D sobre um costmap congelado para uma lista
// de pares e grava os planos (I6.1).
//
//   smac2d_offline --costmap experiments/data/costmap_global_planning.yaml
//     --params directional_cost_bringup/config/nav2_params_burger_planning.yaml
//     --pairs experiments/pairs/stations.csv --out experiments/reference/smac2d_original/stations
//
// Arquivo de pares (CSV; linhas com '#' sao comentario): name,sx,sy,gx,gy em metros.
// Saida em --out:
//   summary.csv  : um plano por linha (celulas, comprimento, custo, nos expandidos, tempo)
//   paths.csv    : caminho da busca, celula a celula (pair,k,i,j)
//   smoothed.csv : plano final depois do suavizador (pair,k,x,y), como o Nav2 devolve
// Custo direcional (I6.2): directional_cost.enabled e .field_file vem do arquivo de
// parametros; --directional-field <yaml> liga o custo com esse campo e --no-directional o
// desliga, por cima do arquivo.
// --reference <dir> (I6.3, so com o custo direcional ligado): le paths.csv e smoothed.csv
// de outra execucao (os planos do Smac original, por exemplo) e grava directional.csv com
// comprimento e custo direcional (edge_cost, celula de destino) do plano novo e do plano
// de referencia avaliados no mesmo campo.
#include <sys/stat.h>

#include <algorithm>
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iostream>
#include <map>
#include <sstream>
#include <string>
#include <vector>

#include "directional_cost_experiments/smac2d_offline.hpp"

namespace dce = directional_cost_experiments;

namespace
{

struct Pair
{
  std::string name;
  double sx, sy, gx, gy;
};

std::vector<Pair> read_pairs(const std::string & path)
{
  std::ifstream f(path);
  if (!f) {
    throw std::runtime_error("nao abriu " + path);
  }
  std::vector<Pair> out;
  std::string line;
  bool header = true;
  while (std::getline(f, line)) {
    if (line.empty() || line[0] == '#') {
      continue;
    }
    if (header) {
      header = false;
      if (line.rfind("name,", 0) == 0) {
        continue;
      }
    }
    std::stringstream ss(line);
    Pair p;
    std::string tok;
    std::getline(ss, p.name, ',');
    double * v[4] = {&p.sx, &p.sy, &p.gx, &p.gy};
    for (double * d : v) {
      if (!std::getline(ss, tok, ',')) {
        throw std::runtime_error("linha invalida em " + path + ": " + line);
      }
      *d = std::stod(tok);
    }
    out.push_back(p);
  }
  return out;
}

void mkdirs(const std::string & dir)
{
  std::string cur;
  std::stringstream ss(dir);
  std::string part;
  if (!dir.empty() && dir[0] == '/') {
    cur = "/";
  }
  while (std::getline(ss, part, '/')) {
    if (part.empty()) {
      continue;
    }
    cur += part + "/";
    if (mkdir(cur.c_str(), 0775) != 0 && errno != EEXIST) {
      throw std::runtime_error("nao criou " + cur + ": " + std::strerror(errno));
    }
  }
}

std::string fmt(const char * f, double v)
{
  char b[64];
  std::snprintf(b, sizeof(b), f, v);
  return b;
}

// Linhas de um CSV gerado por esta ferramenta (sem comentarios '#' e sem o cabecalho).
std::vector<std::vector<std::string>> read_rows(const std::string & path)
{
  std::ifstream f(path);
  if (!f) {
    throw std::runtime_error("nao abriu " + path);
  }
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
    rows.push_back(cols);
  }
  return rows;
}

int usage()
{
  std::cerr << "uso: smac2d_offline --costmap <yaml> --params <nav2_params.yaml> --pairs <csv> --out <dir>"
    " [--planner-id GridBased] [--directional-field <campo.yaml> | --no-directional]"
    " [--reference <dir>]\n";
  return 2;
}

}  // namespace

int main(int argc, char ** argv)
{
  std::string costmap_yaml, params_yaml, pairs_csv, out_dir, planner_id = "GridBased", field_override;
  bool no_directional = false;
  std::string reference_dir;
  for (int k = 1; k < argc; ++k) {
    const std::string a = argv[k];
    if (a == "--no-directional") {
      no_directional = true;
      continue;
    }
    if (k + 1 >= argc) {
      return usage();
    }
    if (a == "--costmap") {
      costmap_yaml = argv[++k];
    } else if (a == "--params") {
      params_yaml = argv[++k];
    } else if (a == "--pairs") {
      pairs_csv = argv[++k];
    } else if (a == "--out") {
      out_dir = argv[++k];
    } else if (a == "--reference") {
      reference_dir = argv[++k];
    } else if (a == "--directional-field") {
      field_override = argv[++k];
    } else if (a == "--planner-id") {
      planner_id = argv[++k];
    } else {
      return usage();
    }
  }
  if (costmap_yaml.empty() || params_yaml.empty() || pairs_csv.empty() || out_dir.empty()) {
    return usage();
  }

  try {
    auto costmap = dce::load_costmap(costmap_yaml);
    auto params = dce::Smac2DParams::from_nav2_yaml(params_yaml, planner_id);
    if (!field_override.empty()) {
      params.directional_cost_enabled = true;
      params.directional_field_file = field_override;
    }
    if (no_directional) {
      params.directional_cost_enabled = false;
    }
    const auto pairs = read_pairs(pairs_csv);
    dce::Smac2DOffline planner(costmap.get(), params);
    mkdirs(out_dir);

    std::ofstream sum(out_dir + "/summary.csv"), paths(out_dir + "/paths.csv"),
    smooth(out_dir + "/smoothed.csv");
    const std::string hdr = "# GERADO por directional_cost_experiments/smac2d_offline: costmap " +
      costmap_yaml + ", parametros " + params_yaml + " (" + planner_id + "), pares " + pairs_csv +
      ", custo direcional " + (planner.directional() ? "LIGADO (" + params.directional_field_file + ")" :
      std::string("desligado")) + "\n";
    sum << hdr << "# custos em unidades do Smac (celulas); goal_cost = g do no final no A*;"
      " path_cost = soma de Node2D::getTraversalCost; tempos variam de uma execucao para outra\n"
      << "pair,ok,error,start_i,start_j,goal_i,goal_j,n_cells,length_raw_m,length_smoothed_m,"
      "goal_cost,path_cost,expanded,search_ms,total_ms,smoother_ok\n";
    paths << hdr << "pair,k,i,j\n";
    smooth << hdr << "pair,k,x,y\n";

    // Planos de referencia (I6.3)
    std::map<std::string, std::vector<std::pair<double, double>>> ref_raw, ref_smooth;
    std::ofstream dirf;
    if (!reference_dir.empty()) {
      if (!planner.directional()) {
        throw std::runtime_error("--reference exige o custo direcional ligado");
      }
      for (const auto & row : read_rows(reference_dir + "/paths.csv")) {
        const auto pose = nav2_smac_planner::getWorldCoords(
          std::stof(row[2]), std::stof(row[3]), costmap.get());
        ref_raw[row[0]].emplace_back(pose.position.x, pose.position.y);
      }
      for (const auto & row : read_rows(reference_dir + "/smoothed.csv")) {
        ref_smooth[row[0]].emplace_back(std::stod(row[2]), std::stod(row[3]));
      }
      dirf.open(out_dir + "/directional.csv");
      dirf << hdr << "# referencia: " << reference_dir << "\n"
           << "# custo direcional em metros: soma de edge_cost (celula de destino) ao longo do plano;"
           " dcost com c0 = 1 + w*m/252 (o que o Smac minimiza), dcost_c0_1 com c0 = 1 (so o campo);"
           " raw = caminho da busca (centros das celulas), smoothed = plano suavizado\n"
           << "pair,same_raw_path,new_len_raw_m,new_len_smoothed_m,new_dcost_raw,new_dcost_smoothed,"
           "new_dcost_raw_c0_1,orig_len_raw_m,orig_len_smoothed_m,orig_dcost_raw,orig_dcost_smoothed,"
           "orig_dcost_raw_c0_1\n";
    }

    double t_sum = 0.0, it_sum = 0.0;
    int n_ok = 0;
    for (const auto & pr : pairs) {
      const dce::PlanResult r = planner.plan(pr.sx, pr.sy, pr.gx, pr.gy);
      std::string err = r.error;
      std::replace(err.begin(), err.end(), ',', ';');
      sum << pr.name << ',' << (r.ok ? 1 : 0) << ',' << err << ',' << r.start.i << ',' << r.start.j
          << ',' << r.goal.i << ',' << r.goal.j << ',' << r.cells.size() << ','
          << fmt("%.17g", r.length_raw_m) << ',' << fmt("%.17g", r.length_smoothed_m) << ','
          << fmt("%.9g", r.goal_cost) << ',' << fmt("%.9g", r.path_cost) << ',' << r.iterations << ','
          << fmt("%.4f", r.search_ms) << ',' << fmt("%.4f", r.total_ms) << ',' << (r.smoother_ok ? 1 : 0)
          << '\n';
      for (std::size_t k = 0; k < r.cells.size(); ++k) {
        paths << pr.name << ',' << k << ',' << r.cells[k].i << ',' << r.cells[k].j << '\n';
      }
      for (std::size_t k = 0; k < r.smoothed.size(); ++k) {
        smooth << pr.name << ',' << k << ',' << fmt("%.17g", r.smoothed[k].first) << ','
               << fmt("%.17g", r.smoothed[k].second) << '\n';
      }
      if (dirf.is_open()) {
        const auto & f = *planner.field();
        const float w = static_cast<float>(params.cost_travel_multiplier);
        const auto & orr = ref_raw[pr.name];
        const auto & ors = ref_smooth[pr.name];
        dirf << pr.name << ',' << (orr == r.raw ? 1 : 0) << ',' << fmt("%.17g", r.length_raw_m) << ','
             << fmt("%.17g", r.length_smoothed_m) << ','
             << fmt("%.17g", dce::directional_cost(f, *costmap, w, r.raw, true)) << ','
             << fmt("%.17g", dce::directional_cost(f, *costmap, w, r.smoothed, true)) << ','
             << fmt("%.17g", dce::directional_cost(f, *costmap, w, r.raw, false)) << ','
             << fmt("%.17g", dce::polyline_length(orr)) << ',' << fmt("%.17g", dce::polyline_length(ors)) << ','
             << fmt("%.17g", dce::directional_cost(f, *costmap, w, orr, true)) << ','
             << fmt("%.17g", dce::directional_cost(f, *costmap, w, ors, true)) << ','
             << fmt("%.17g", dce::directional_cost(f, *costmap, w, orr, false)) << '\n';
      }
      if (r.ok) {
        ++n_ok;
        t_sum += r.total_ms;
        it_sum += r.iterations;
      }
      std::cout << pr.name << ": " << (r.ok ? "ok" : "FALHOU (" + r.error + ")") << ", "
                << r.cells.size() << " celulas, " << fmt("%.3f", r.length_smoothed_m) << " m, custo "
                << fmt("%.6g", r.path_cost) << ", " << r.iterations << " nos, "
                << fmt("%.2f", r.total_ms) << " ms\n";
    }
    std::cout << "planos: " << pairs.size() << ", com sucesso: " << n_ok;
    if (n_ok > 0) {
      std::cout << "; tempo medio " << fmt("%.2f", t_sum / n_ok) << " ms; nos expandidos medios "
                << fmt("%.1f", it_sum / n_ok);
    }
    std::cout << "\nsaida em " << out_dir << std::endl;
  } catch (const std::exception & e) {
    std::cerr << "erro: " << e.what() << std::endl;
    return 1;
  }
  return 0;
}
