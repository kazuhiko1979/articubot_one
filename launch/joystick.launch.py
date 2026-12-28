from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    package_share = Path(get_package_share_directory('articubot_one'))
    config_file = LaunchConfiguration('config_file')
    use_sim_time = ParameterValue(LaunchConfiguration('use_sim_time'), value_type=bool)

    return LaunchDescription([
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='true',
            choices=['true', 'false'],
            description='Use simulation time (set false with the physical robot)',
        ),
        DeclareLaunchArgument(
            'device_id',
            default_value='0',
            description='Device index from joy_enumerate_devices',
        ),
        DeclareLaunchArgument(
            'input_driver',
            default_value='game_controller_node',
            choices=['game_controller_node', 'joy_node'],
            description='Use SDL gamepad mappings or the raw joystick axis order',
        ),
        DeclareLaunchArgument(
            'config_file',
            default_value=str(package_share / 'config' / 'joystick.yaml'),
            description='Parameter file for joy_node and teleop_node',
        ),
        DeclareLaunchArgument(
            'cmd_vel_topic',
            default_value='/diff_drive_controller/cmd_vel',
            description='Send to /cmd_vel_manual when using navigation.launch.py',
        ),
        Node(
            package='joy',
            executable=LaunchConfiguration('input_driver'),
            name='joy_node',
            parameters=[config_file, {
                'device_id': ParameterValue(LaunchConfiguration('device_id'), value_type=int),
                'use_sim_time': use_sim_time,
            }],
            output='screen',
        ),
        Node(
            package='teleop_twist_joy',
            executable='teleop_node',
            name='teleop_node',
            parameters=[config_file, {
                'use_sim_time': use_sim_time,
                'require_enable_button': True,
                'publish_stamped_twist': True,
                'frame': 'base_link',
            }],
            remappings=[('cmd_vel', LaunchConfiguration('cmd_vel_topic'))],
            output='screen',
        ),
    ])
