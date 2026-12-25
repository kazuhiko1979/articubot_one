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
            'publish_description',
            default_value='true',
            choices=['true', 'false'],
            description='Start robot_state_publisher if it is not already running',
        ),
        DeclareLaunchArgument(
            'serial_port',
            description='USB serial device for the RPLIDAR A1, preferably under /dev/serial',
        ),
        DeclareLaunchArgument(
            'inverted',
            default_value='false',
            choices=['true', 'false'],
            description='Invert scan order for an upside-down sensor',
        ),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(str(package_share / 'launch' / 'rsp.launch.py')),
            launch_arguments={'use_sim_time': 'false'}.items(),
            condition=IfCondition(LaunchConfiguration('publish_description')),
        ),
        Node(
            package='rplidar_ros',
            executable='rplidar_composition',
            name='rplidar',
            output='screen',
            parameters=[{
                'channel_type': 'serial',
                'serial_port': ParameterValue(LaunchConfiguration('serial_port'), value_type=str),
                'serial_baudrate': 115200,
                'frame_id': 'laser_frame',
                'angle_compensate': True,
                'inverted': ParameterValue(LaunchConfiguration('inverted'), value_type=bool),
            }],
        ),
    ])
