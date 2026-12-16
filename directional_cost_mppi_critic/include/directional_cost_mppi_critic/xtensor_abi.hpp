// Os tipos xt::xtensor do CriticData tem de ser os mesmos do nav2_mppi_controller instalado:
// ele foi compilado com XTENSOR_USE_XSIMD e alinhamento de 32 bytes (AVX), como mostram os
// simbolos de libmppi_critics.so (xsimd::aligned_allocator<float, 32>). O CMakeLists deste
// pacote define XTENSOR_USE_XSIMD e compila com -mavx2 -mfma; aqui se confere.
#ifndef DIRECTIONAL_COST_MPPI_CRITIC__XTENSOR_ABI_HPP_
#define DIRECTIONAL_COST_MPPI_CRITIC__XTENSOR_ABI_HPP_

#ifndef XTENSOR_USE_XSIMD
#error "directional_cost_mppi_critic: compile com XTENSOR_USE_XSIMD (o mesmo do nav2_mppi_controller)"
#endif

#include <xsimd/xsimd.hpp>

static_assert(
  XSIMD_DEFAULT_ALIGNMENT == 32,
  "directional_cost_mppi_critic: o nav2_mppi_controller usa alinhamento de 32 bytes (AVX)");

#endif  // DIRECTIONAL_COST_MPPI_CRITIC__XTENSOR_ABI_HPP_
