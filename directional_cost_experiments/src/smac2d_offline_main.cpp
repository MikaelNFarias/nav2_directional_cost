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
// --frozen-heading <psi em graus> (I8.1, campo congelado, estilo Jeong et al.): converte o
// costmap com o campo (--directional-field, ou o field_file dos parametros) na direcao fixa
// psi (m' = 252 (C(u_psi) - 1) / w, directional_cost_cpp/frozen.hpp), roda o Smac ORIGINAL
// (custo direcional desligado) sobre o costmap congelado e grava:
//   frozen_costmap.{yaml,bin}: o costmap congelado e as contagens (celulas mudadas,
//                              saturadas em 0 com C < 1 e em 252);
//   frozen_cost.csv          : comprimento e custo do plano no campo completo (edge_cost,
//                              celula de destino, c0 do costmap ORIGINAL).
// Com --reference, directional.csv compara do mesmo jeito o plano congelado com a referencia.
// --no-scale-heuristic (I10.3, E5): com o custo direcional ligado, heuristica so com a
// distancia, sem o fator C_min (directional_cost.scale_heuristic = false).
#include <sys/stat.h>

#include <algorithm>
#include <cmath>
#include <memory>
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iostream>
#include <map>
#include <sstream>
#include <string>
#include <vector>

#include "directional_cost_cpp/frozen.hpp"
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
    " [--reference <dir>] [--frozen-heading <graus>] [--no-scale-heuristic]\n";
  return 2;
}

}  // namespace

int main(int argc, char ** argv)
{
  std::string costmap_yaml, params_yaml, pairs_csv, out_dir, planner_id = "GridBased", field_override;
  bool no_directional = false;
  std::string reference_dir;
  bool frozen = false;
  bool no_scale_heuristic = false;
  double frozen_deg = 0.0;
  for (int k = 1; k < argc; ++k) {
    const std::string a = argv[k];
    if (a == "--no-directional") {
      no_directional = true;
      continue;
    }
    if (a == "--no-scale-heuristic") {
      no_scale_heuristic = true;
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
    } else if (a == "--frozen-heading") {
      frozen = true;
      frozen_deg = std::stod(argv[++k]);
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
    if (no_scale_heuristic) {
      params.directional_scale_heuristic = false;
    }
    const auto pairs = read_pairs(pairs_csv);
    mkdirs(out_dir);

    // Campo congelado (I8.1): o campo so entra no costmap; o Smac roda sem custo direcional.
    // O custo no campo completo e avaliado com o costmap original (orig_costmap).
    auto orig_costmap = dce::load_costmap(costmap_yaml);
    std::unique_ptr<directional_cost_cpp::DirectionalField> frozen_field;
    directional_cost_cpp::FrozenReport frep;
    const double psi = frozen_deg * directional_cost_cpp::kPi / 180.0;
    if (frozen) {
      const std::string ff = !field_override.empty() ? field_override : params.directional_field_file;
      if (ff.empty() || no_directional) {
        throw std::runtime_error("--frozen-heading precisa de um campo (--directional-field)");
      }
      frozen_field = std::make_unique<directional_cost_cpp::DirectionalField>(ff);
      nav2_smac_planner::checkDirectionalGrid(*frozen_field, *costmap);
      if (std::abs(frozen_field->w() - params.cost_travel_multiplier) > 1e-12) {
        throw std::runtime_error(
                "--frozen-heading: o w do campo (" + std::to_string(frozen_field->w()) +
                ") nao e o cost_travel_multiplier do Smac (" +
                std::to_string(params.cost_travel_multiplier) + ")");
      }
      frep = directional_cost_cpp::freeze_costmap(
        *frozen_field, costmap->getCharMap(), static_cast<int>(costmap->getSizeInCellsX()),
        static_cast<int>(costmap->getSizeInCellsY()), psi, frozen_field->w());
      params.directional_cost_enabled = false;
      params.directional_field_file = ff;
      const std::size_t n = static_cast<std::size_t>(costmap->getSizeInCellsX()) *
        costmap->getSizeInCellsY();
      std::ofstream(out_dir + "/frozen_costmap.bin", std::ios::binary).write(
        reinterpret_cast<const char *>(costmap->getCharMap()), static_cast<std::streamsize>(n));
      std::ofstream fy(out_dir + "/frozen_costmap.yaml");
      fy << "# GERADO por smac2d_offline --frozen-heading (I8.1): costmap congelado na direcao psi,\n"
         << "# m' = 252 (C(u_psi) - 1) / w nas celulas livres, saturado em [0, 252]\n"
         << "format_version: 1\ndescription: costmap congelado (campo " << ff << ", de " << costmap_yaml << ")\n"
         << "data_file: frozen_costmap.bin\ndtype: uint8\n"
         << "layout: size_y x size_x, indice i + j * size_x, linha 0 = menor y\n"
         << "resolution: " << fmt("%.17g", costmap->getResolution()) << "\norigin:\n- "
         << fmt("%.17g", costmap->getOriginX()) << "\n- " << fmt("%.17g", costmap->getOriginY()) << "\n"
         << "size_x: " << costmap->getSizeInCellsX() << "\nsize_y: " << costmap->getSizeInCellsY() << "\n"
         << "frozen:\n  psi_deg: " << fmt("%.17g", frozen_deg) << "\n  psi_rad: " << fmt("%.17g", psi)
         << "\n  w: " << fmt("%.17g", frep.w) << "\n  cells_free: " << frep.cells_free
         << "\n  cells_changed: " << frep.cells_changed << "\n  saturated_0_C_below_1: " << frep.below_1
         << "\n  saturated_252: " << frep.above_252 << "\n";
      std::cout << "costmap congelado em psi = " << fmt("%g", frozen_deg) << " graus: " << frep.cells_free
                << " celulas livres, " << frep.cells_changed << " mudadas, " << frep.below_1
                << " saturadas em 0 (C < 1), " << frep.above_252 << " saturadas em 252\n";
    }
    dce::Smac2DOffline planner(costmap.get(), params);
    const directional_cost_cpp::DirectionalField * eval_field =
      frozen ? frozen_field.get() : planner.field();
    std::ofstream frozen_csv;
    if (frozen) {
      frozen_csv.open(out_dir + "/frozen_cost.csv");
      frozen_csv << "# GERADO por smac2d_offline --frozen-heading " << fmt("%.17g", frozen_deg)
                 << ": Smac original sobre o costmap congelado; custo do plano no campo completo "
                 << params.directional_field_file << " (soma de edge_cost, celula de destino, c0 = 1 + w*m/252 "
                 "com o costmap original " << costmap_yaml << "; c0_1: c0 = 1)\n"
                 << "pair,ok,len_raw_m,len_smoothed_m,dcost_raw,dcost_smoothed,dcost_raw_c0_1\n";
    }

    std::ofstream sum(out_dir + "/summary.csv"), paths(out_dir + "/paths.csv"),
    smooth(out_dir + "/smoothed.csv");
    const std::string hdr = "# GERADO por directional_cost_experiments/smac2d_offline: costmap " +
      costmap_yaml + ", parametros " + params_yaml + " (" + planner_id + "), pares " + pairs_csv +
      ", custo direcional " + (planner.directional() ? "LIGADO (" + params.directional_field_file +
      (params.directional_scale_heuristic ? std::string() : std::string(", heuristica SEM escala")) + ")" :
      std::string("desligado")) +
      (frozen ? "; costmap CONGELADO em psi = " + fmt("%.17g", frozen_deg) + " graus com o campo " +
      params.directional_field_file : std::string()) + "\n";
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
      if (!planner.directional() && !frozen) {
        throw std::runtime_error("--reference exige o custo direcional ligado (ou --frozen-heading)");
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
      if (frozen_csv.is_open()) {
        const auto & f = *eval_field;
        const float w = static_cast<float>(params.cost_travel_multiplier);
        frozen_csv << pr.name << ',' << (r.ok ? 1 : 0) << ',' << fmt("%.17g", r.length_raw_m) << ','
                   << fmt("%.17g", r.length_smoothed_m) << ','
                   << fmt("%.17g", dce::directional_cost(f, *orig_costmap, w, r.raw, true)) << ','
                   << fmt("%.17g", dce::directional_cost(f, *orig_costmap, w, r.smoothed, true)) << ','
                   << fmt("%.17g", dce::directional_cost(f, *orig_costmap, w, r.raw, false)) << '\n';
      }
      if (dirf.is_open()) {
        const auto & f = *eval_field;
        const auto & costmap = orig_costmap;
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
