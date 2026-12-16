cmake_minimum_required(VERSION 3.8)
project(directional_cost_mppi_critic)

if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)   # roda a cada ciclo do MPPI
endif()
if(NOT CMAKE_CXX_STANDARD)
  set(CMAKE_CXX_STANDARD 17)
  set(CMAKE_CXX_STANDARD_REQUIRED ON)
endif()

find_package(ament_cmake REQUIRED)
find_package(directional_cost_cpp REQUIRED)
find_package(nav2_mppi_controller REQUIRED)
find_package(nav2_costmap_2d REQUIRED)
find_package(nav2_core REQUIRED)
find_package(nav2_util REQUIRED)
find_package(nav_msgs REQUIRED)
find_package(pluginlib REQUIRED)
find_package(rclcpp REQUIRED)
find_package(rclcpp_lifecycle REQUIRED)
find_package(tf2 REQUIRED)
find_package(tf2_ros REQUIRED)

set(dependencies nav2_mppi_controller nav2_costmap_2d nav2_core nav2_util nav_msgs pluginlib rclcpp
  rclcpp_lifecycle tf2 tf2_ros)

add_library(${PROJECT_NAME} SHARED src/directional_critic.cpp src/cost_probe.cpp)
target_include_directories(${PROJECT_NAME} PUBLIC
  $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>
  $<INSTALL_INTERFACE:include>)
# Os tipos xt::xtensor do CriticData tem de ser os do nav2_mppi_controller instalado:
# XTENSOR_USE_XSIMD com alinhamento de 32 bytes (AVX). Ver include/.../xtensor_abi.hpp.
target_compile_definitions(${PROJECT_NAME} PUBLIC XTENSOR_USE_XSIMD)
target_compile_options(${PROJECT_NAME} PUBLIC -mavx2 -mfma)
target_compile_options(${PROJECT_NAME} PRIVATE -Wall -Wextra -Wpedantic)
ament_target_dependencies(${PROJECT_NAME} ${dependencies})
target_link_libraries(${PROJECT_NAME} directional_cost_cpp::directional_cost_cpp)

pluginlib_export_plugin_description_file(nav2_mppi_controller critics.xml)

install(TARGETS ${PROJECT_NAME}
  ARCHIVE DESTINATION lib
  LIBRARY DESTINATION lib
  RUNTIME DESTINATION bin)
install(DIRECTORY include/ DESTINATION include)

if(BUILD_TESTING)
  find_package(ament_cmake_gtest REQUIRED)
  ament_add_gtest(test_directional_critic test/test_directional_critic.cpp TIMEOUT 300)
  target_link_libraries(test_directional_critic ${PROJECT_NAME})
  ament_target_dependencies(test_directional_critic ${dependencies})
  target_compile_definitions(test_directional_critic PRIVATE
    FIELD_WAREHOUSE_YAML="${CMAKE_CURRENT_SOURCE_DIR}/../directional_cost_bringup/config/field_warehouse.yaml"
    FIELD_EMPTY_YAML="${CMAKE_CURRENT_SOURCE_DIR}/../experiments/data/field_empty.yaml")
endif()

ament_export_include_directories(include)
ament_export_libraries(${PROJECT_NAME})
ament_export_dependencies(${dependencies} directional_cost_cpp)
ament_package()
