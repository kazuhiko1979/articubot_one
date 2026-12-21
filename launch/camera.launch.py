from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    package_share = Path(get_package_share_directory('articubot_one'))

    return LaunchDescription([
        DeclareLaunchArgument(
            'camera_index',
            default_value='0',
            description='Index of the camera detected by libcamera',
        ),
        DeclareLaunchArgument(
            'publish_description',
            default_value='true',
            choices=['true', 'false'],
            description='Start robot_state_publisher if it is not already running',
        ),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(str(package_share / 'launch' / 'rsp.launch.py')),
            launch_arguments={'use_sim_time': 'false'}.items(),
            condition=IfCondition(LaunchConfiguration('publish_description')),
        ),
        Node(
            package='camera_ros',
            executable='camera_node',
            name='camera',
            output='screen',
            parameters=[{
                'camera': ParameterValue(LaunchConfiguration('camera_index'), value_type=int),
                'frame_id': 'camera_link_optical',
                'width': 640,
                'height': 480,
                'use_sim_time': False,
            }],
        ),
    ])
