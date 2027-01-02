from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node


def generate_launch_description():
    share = Path(get_package_share_directory('articubot_one'))

    return LaunchDescription([
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(str(share / 'launch' / 'rsp.launch.py')),
            launch_arguments={'drive_mode': 'virtual_wheels', 'use_sim_time': 'false'}.items(),
        ),
        Node(
            package='controller_manager',
            executable='ros2_control_node',
            parameters=[str(share / 'config' / 'ros2_controllers.yaml'), {'use_sim_time': False}],
            output='screen',
        ),
        Node(
            package='controller_manager',
            executable='spawner',
            name='virtual_wheels_spawner',
            arguments=[
                '--controller-manager-timeout', '60',
                '--service-call-timeout', '20',
                '--controller', 'joint_state_broadcaster',
                '--controller', 'diff_drive_controller',
                '--controller-ros-args=--remap /diff_drive_controller/odom:=/odom',
            ],
            output='screen',
        ),
    ])
