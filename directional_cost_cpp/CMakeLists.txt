cmake_minimum_required(VERSION 3.8)
project(directional_cost_cpp)

if(NOT CMAKE_CXX_STANDARD)
  set(CMAKE_CXX_STANDARD 17)
  set(CMAKE_CXX_STANDARD_REQUIRED ON)
endif()

find_package(ament_cmake REQUIRED)
find_package(yaml-cpp REQUIRED)

# Biblioteca so de cabecalhos.
add_library(${PROJECT_NAME} INTERFACE)
target_include_directories(${PROJECT_NAME} INTERFACE
  $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>
  $<INSTALL_INTERFACE:include>)
target_compile_features(${PROJECT_NAME} INTERFACE cxx_std_17)
target_link_libraries(${PROJECT_NAME} INTERFACE yaml-cpp)

install(DIRECTORY include/ DESTINATION include)
install(TARGETS ${PROJECT_NAME} EXPORT export_${PROJECT_NAME})

if(BUILD_TESTING)
  find_package(ament_cmake_gtest REQUIRED)
  ament_add_gtest(test_directional_cost_cpp test/test_metric.cpp test/test_field.cpp test/test_golden.cpp
    test/test_frozen.cpp)
  target_link_libraries(test_directional_cost_cpp ${PROJECT_NAME})
  target_compile_options(test_directional_cost_cpp PRIVATE -Wall -Wextra -Wpedantic -Werror)
  # Arquivo do campo do armazem, gerado por directional_cost_bringup/scripts/generate_field.py.
  target_compile_definitions(test_directional_cost_cpp PRIVATE
    FIELD_WAREHOUSE_YAML="${CMAKE_CURRENT_SOURCE_DIR}/../directional_cost_bringup/config/field_warehouse.yaml"
    FIELD_WAREHOUSE_V1_YAML="${CMAKE_CURRENT_SOURCE_DIR}/test/data/field_warehouse_v1.yaml"
    FIELD_EMPTY_YAML="${CMAKE_CURRENT_SOURCE_DIR}/../experiments/data/field_empty.yaml"
    COSTMAP_BIN="${CMAKE_CURRENT_SOURCE_DIR}/../experiments/data/costmap_global_planning.bin"
    FIELD_RING_YAML="${CMAKE_CURRENT_SOURCE_DIR}/../directional_cost_bringup/config/field_ring.yaml"
    # Referencias geradas por directional_cost_core/scripts/make_golden.py.
    GOLDEN_DIR="${CMAKE_CURRENT_SOURCE_DIR}/test/data")
endif()

ament_export_targets(export_${PROJECT_NAME})
ament_export_dependencies(yaml-cpp)
ament_package()
