import shlex
from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import EqualsSubstitution, LaunchConfiguration
from launch_ros.actions import Node


def start_gazebo(context, gz_launch_file):
    world = LaunchConfiguration('world').perform(context)
    gui = IfCondition(LaunchConfiguration('gui')).evaluate(context)
    joystick = IfCondition(LaunchConfiguration('joystick')).evaluate(context)
    if joystick and LaunchConfiguration('drive_mode').perform(context) != 'ros2_control':
        raise ValueError('joystick:=true requires drive_mode:=ros2_control')
    # The ros_gz_sim Jazzy launcher passes gz_args through a shell.
    # GPU-based sensors still need rendering when the graphical client is disabled.
    gazebo_args = '-r ' if gui else '-r -s --headless-rendering '
    return [
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(str(gz_launch_file)),
            launch_arguments={
                'gz_args': gazebo_args + shlex.quote(world),
                'on_exit_shutdown': 'true',
            }.items(),
        ),
    ]


def generate_launch_description():
    package_share = Path(get_package_share_directory('articubot_one'))
    gazebo_share = Path(get_package_share_directory('ros_gz_sim'))
    camera_mode = LaunchConfiguration('camera_mode')
    drive_mode = LaunchConfiguration('drive_mode')

    return LaunchDescription([
        DeclareLaunchArgument(
            'world',
            default_value=str(package_share / 'worlds' / 'empty.world'),
            description='Path to the Gazebo world file',
        ),
        DeclareLaunchArgument(
            'gui',
            default_value='true',
            choices=['true', 'false'],
            description='Start the Gazebo graphical client',
        ),
        DeclareLaunchArgument(
            'joystick',
            default_value='false',
            choices=['true', 'false'],
            description='Start local gamepad teleoperation with ros2_control',
        ),
        DeclareLaunchArgument(
            'camera_mode',
            default_value='rgb',
            choices=['rgb', 'rgbd'],
            description='Simulate an RGB camera or an RGB-D camera',
        ),
        DeclareLaunchArgument(
            'wheel_collision',
            default_value='auto',
            choices=['auto', 'cylinder', 'sphere'],
            description='Drive wheel contact geometry (auto: sphere for ros2_control)',
        ),
        DeclareLaunchArgument(
            'drive_mode',
            default_value='gazebo',
            choices=['gazebo', 'ros2_control'],
            description='Use native Gazebo DiffDrive or ros2_control',
        ),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(str(package_share / 'launch' / 'rsp.launch.py')),
            launch_arguments={
                'use_sim_time': 'true',
                'camera_mode': camera_mode,
                'drive_mode': drive_mode,
                'wheel_collision': LaunchConfiguration('wheel_collision'),
            }.items(),
        ),
        OpaqueFunction(
            function=start_gazebo,
            args=[gazebo_share / 'launch' / 'gz_sim.launch.py'],
        ),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(str(package_share / 'launch' / 'joystick.launch.py')),
            launch_arguments={'use_sim_time': 'true'}.items(),
            condition=IfCondition(LaunchConfiguration('joystick')),
        ),
        Node(
            package='ros_gz_bridge',
            executable='parameter_bridge',
            name='gazebo_bridge',
            parameters=[{'config_file': str(package_share / 'config' / 'gazebo_bridge.yaml')}],
            output='screen',
        ),
        Node(
            package='ros_gz_bridge',
            executable='parameter_bridge',
            name='gazebo_depth_bridge',
            parameters=[{
                'config_file': str(package_share / 'config' / 'gazebo_depth_bridge.yaml'),
            }],
            condition=IfCondition(EqualsSubstitution(camera_mode, 'rgbd')),
            output='screen',
        ),
        Node(
            package='ros_gz_bridge',
            executable='parameter_bridge',
            name='gazebo_drive_bridge',
            parameters=[{
                'config_file': str(package_share / 'config' / 'gazebo_drive_bridge.yaml'),
            }],
            condition=IfCondition(EqualsSubstitution(drive_mode, 'gazebo')),
            output='screen',
        ),
        Node(
            package='ros_gz_sim',
            executable='create',
            arguments=['-topic', '/robot_description', '-name', 'articubot_one', '-z', '0.055'],
            output='screen',
        ),
        Node(
            package='controller_manager',
            executable='spawner',
            name='drive_controller_spawner',
            arguments=[
                '--controller-manager', '/controller_manager',
                '--controller-manager-timeout', '60',
                '--switch-timeout', '30',
                '--controller', 'joint_state_broadcaster',
                '--controller', 'diff_drive_controller',
                '--controller-ros-args=--remap /diff_drive_controller/odom:=/odom',
            ],
            condition=IfCondition(EqualsSubstitution(drive_mode, 'ros2_control')),
            output='screen',
        ),
    ])
