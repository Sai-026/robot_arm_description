cmake_minimum_required(VERSION 3.8)
project(robot_arm_description)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

# Find dependencies
find_package(ament_cmake REQUIRED)
find_package(urdf REQUIRED)
find_package(rclpy REQUIRED)
find_package(xacro REQUIRED)

# Install directories (launch, urdf, rviz, etc.)
install(DIRECTORY
  launch
  urdf
  meshes
  rviz
  config
  worlds
  scripts
  DESTINATION share/${PROJECT_NAME}/
)

# Install Python scripts (Executables)
install(PROGRAMS
  scripts/box_spawner.py
  scripts/pick_place_controller.py
  scripts/simple_controller.py
  scripts/slider_control.py
  scripts/serial_bridge.py
  DESTINATION lib/${PROJECT_NAME}
)

ament_package()
