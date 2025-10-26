from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, PathJoinSubstitution, FindExecutable
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory
import os

def generate_launch_description():
    # Package paths
    pkg_quadruped_description_final = get_package_share_directory('quadruped_description_final')
    pkg_gazebo_ros = get_package_share_directory('gazebo_ros')

    # Xacro file path
    xacro_file = os.path.join(pkg_quadruped_description_final, 'urdf', 'quadruped.xacro')

    # Process xacro to URDF dynamically
    robot_description = Command([
        PathJoinSubstitution([FindExecutable(name='xacro')]),
        ' ',
        xacro_file
    ])

    # Gazebo launch
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_gazebo_ros, 'launch', 'gazebo.launch.py')
        ),
        launch_arguments={'world': os.path.join(pkg_quadruped_description_final, 'worlds', 'quadruped.world')}.items()
    )

    # Publish robot_state
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{'robot_description': robot_description}],
        output='screen'
    )

    # Spawn entity
    spawn_entity = Node(
        package='gazebo_ros',
        executable='spawn_entity.py',
        arguments=[
            '-topic', 'robot_description',
            '-entity', 'quadruped',
            '-x', '0.0',
            '-y', '0.0',
            '-z', '0.32'   # spawn 20 cm above ground
        ],
        output='screen'
    )

    # Controller spawners
    joint_state_spawner = Node(
        package='controller_manager',
        executable='spawner',
        arguments=['joint_state_broadcaster', '--controller-manager', '/controller_manager'],
        output='screen'
    )

    position_controller_spawner = Node(
        package='controller_manager',
        executable='spawner',
        arguments=['quadruped_position_controller', '--controller-manager', '/controller_manager'],
        output='screen'
    )

    # Timing
    delayed_joint_state_spawner = TimerAction(period=5.0, actions=[joint_state_spawner])
    delayed_position_controller_spawner = TimerAction(period=7.0, actions=[position_controller_spawner])

    return LaunchDescription([
        gazebo,
        robot_state_publisher,
        spawn_entity,
        delayed_joint_state_spawner,
        delayed_position_controller_spawner
    ])