cmake_minimum_required(VERSION 3.8)
project(directional_cost_experiments)

if(NOT CMAKE_CXX_STANDARD)
  set(CMAKE_CXX_STANDARD 17)
  set(CMAKE_CXX_STANDARD_REQUIRED ON)
endif()

find_package(ament_cmake REQUIRED)
find_package(nav2_smac_planner REQUIRED)
find_package(nav2_costmap_2d REQUIRED)
find_package(nav2_util REQUIRED)
find_package(nav_msgs REQUIRED)
find_package(geometry_msgs REQUIRED)
find_package(rclcpp REQUIRED)
find_package(rclcpp_lifecycle REQUIRED)
find_package(yaml-cpp REQUIRED)
find_package(directional_cost_cpp REQUIRED)

# Linka so a biblioteca do plugin 2D (libnav2_smac_planner_2d.so), a mesma que o
# planner_server carrega para nav2_smac_planner/SmacPlanner2D. O pacote exporta as tres
# bibliotecas do Smac, que repetem os mesmos simbolos (AStarAlgorithm, Node2D...).
find_library(SMAC_2D_LIBRARY nav2_smac_planner_2d
  PATHS ${nav2_smac_planner_DIR}/../../../lib NO_DEFAULT_PATH REQUIRED)
message(STATUS "Smac 2D: ${SMAC_2D_LIBRARY}")

set(deps directional_cost_cpp nav2_costmap_2d nav2_util nav_msgs geometry_msgs rclcpp rclcpp_lifecycle)

add_executable(smac2d_offline src/smac2d_offline_main.cpp)
target_include_directories(smac2d_offline PRIVATE
  $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include> ${nav2_smac_planner_INCLUDE_DIRS})
target_link_libraries(smac2d_offline ${SMAC_2D_LIBRARY} yaml-cpp)
ament_target_dependencies(smac2d_offline ${deps})
target_compile_options(smac2d_offline PRIVATE -Wall -Wextra)

install(TARGETS smac2d_offline DESTINATION lib/${PROJECT_NAME})
install(DIRECTORY include/ DESTINATION include)

if(BUILD_TESTING)
  find_package(ament_cmake_gtest REQUIRED)
  # Planos de referencia do Smac original (I6.1): (a) custo direcional desligado, identico
  # bit a bit; (b) ligado com campo nulo, mesmos caminhos, nos e custo final (I6.2).
  ament_add_gtest(test_smac2d_reference test/test_smac2d_reference.cpp TIMEOUT 300)
  target_include_directories(test_smac2d_reference PRIVATE
    ${CMAKE_CURRENT_SOURCE_DIR}/include ${nav2_smac_planner_INCLUDE_DIRS})
  target_link_libraries(test_smac2d_reference ${SMAC_2D_LIBRARY} yaml-cpp)
  ament_target_dependencies(test_smac2d_reference ${deps})
  target_compile_definitions(test_smac2d_reference PRIVATE
    REPO_DIR="${CMAKE_CURRENT_SOURCE_DIR}/..")
  # Plugin SmacPlanner2D com o custo direcional pelos parametros do no (I6.2).
  ament_add_gtest(test_smac2d_plugin test/test_smac2d_plugin.cpp TIMEOUT 120)
  target_include_directories(test_smac2d_plugin PRIVATE ${nav2_smac_planner_INCLUDE_DIRS})
  target_link_libraries(test_smac2d_plugin ${SMAC_2D_LIBRARY})
  ament_target_dependencies(test_smac2d_plugin ${deps})
  target_compile_definitions(test_smac2d_plugin PRIVATE REPO_DIR="${CMAKE_CURRENT_SOURCE_DIR}/..")
endif()

ament_package()
