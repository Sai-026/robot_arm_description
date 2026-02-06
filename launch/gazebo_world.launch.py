import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node

def generate_launch_description():
    
    # POINT TO: robot_arm_description (where your files actually are)
    pkg_share = get_package_share_directory('robot_arm_description')
    
    world_file = os.path.join(pkg_share, 'worlds', 'robot_workspace.world')
    urdf_file = os.path.join(pkg_share, 'urdf', 'robotarm_with_gripper.urdf')
    
    with open(urdf_file, 'r') as infp:
        robot_desc = infp.read()
    if robot_desc.strip().startswith('<?xml'):
        robot_desc = robot_desc[robot_desc.find('?>') + 2:]
    
    # 1. Gazebo Launch
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            os.path.join(get_package_share_directory('gazebo_ros'), 
            'launch', 'gazebo.launch.py')
        ]),
        launch_arguments={'world': world_file, 'verbose': 'true'}.items()
    )
    
    # 2. Spawn Robot
    spawn_robot = Node(
        package='gazebo_ros',
        executable='spawn_entity.py',
        arguments=['-entity', 'robot_arm', '-topic', 'robot_description', '-z', '0.01'],
        output='screen'
    )

    # 3. Robot State Publisher
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{'robot_description': robot_desc}],
        output='screen'
    )
    
    # 4. Joint State Publisher GUI (Remapped to slider_commands)
    joint_state_publisher_gui = Node(
        package='joint_state_publisher_gui',
        executable='joint_state_publisher_gui',
        name='joint_state_publisher_gui',
        output='screen',
        remappings=[('/joint_states', '/slider_commands')]
    )

    # 5. Slider Bridge Script (Pointing to robot_arm_description)
    slider_bridge = Node(
        package='robot_arm_description',  # <--- CHANGED THIS
        executable='slider_control.py',
        name='slider_bridge',
        output='screen'
    )
    
    return LaunchDescription([
        gazebo,
        robot_state_publisher,
        spawn_robot,
        joint_state_publisher_gui,
        slider_bridge
    ])
