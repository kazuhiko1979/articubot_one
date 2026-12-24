from pathlib import Path

from ament_index_python.packages import get_package_prefix, get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def start_robot(context):
    # Check the optional driver before starting any of the robot processes.
    get_package_prefix('diffdrive_arduino')
    package_share = Path(get_package_share_directory('articubot_one'))
    controllers = str(package_share / 'config' / 'ros2_controllers.yaml')
    arduino_overrides = str(package_share / 'config' / 'arduino_controllers.yaml')

    return [
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(str(package_share / 'launch' / 'rsp.launch.py')),
            launch_arguments={
                'use_sim_time': 'false',
                'drive_mode': 'arduino',
                'serial_port': LaunchConfiguration('serial_port').perform(context),
                'encoder_cpr': LaunchConfiguration('encoder_cpr').perform(context),
            }.items(),
        ),
        Node(
            package='controller_manager',
            executable='ros2_control_node',
            parameters=[controllers, arduino_overrides],
            output='screen',
        ),
        Node(
            package='controller_manager',
            executable='spawner',
            name='robot_controller_spawner',
            arguments=[
                '--controller-manager', '/controller_manager',
                '--controller-manager-timeout', '60',
                '--controller', 'joint_state_broadcaster',
                '--controller', 'diff_drive_controller',
                '--inactive',
                '--controller-ros-args=--remap /diff_drive_controller/odom:=/odom',
            ],
            output='screen',
        ),
    ]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('serial_port', description='Path of the Arduino serial device'),
        DeclareLaunchArgument('encoder_cpr', description='Measured counts per wheel revolution'),
        OpaqueFunction(function=start_robot),
    ])
