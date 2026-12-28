from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    share = Path(get_package_share_directory('articubot_one'))
    follow = LaunchConfiguration('follow')
    use_sim_time = ParameterValue(LaunchConfiguration('use_sim_time'), value_type=bool)
    return LaunchDescription([
        DeclareLaunchArgument('follow', default_value='false', choices=['true', 'false']),
        DeclareLaunchArgument('use_sim_time', default_value='true', choices=['true', 'false']),
        DeclareLaunchArgument('config_file', default_value=str(share / 'config' / 'ball_tracker.yaml')),
        DeclareLaunchArgument('image_topic', default_value='/camera/image_raw'),
        DeclareLaunchArgument('camera_info_topic', default_value='/camera/camera_info'),
        Node(
            package='articubot_one',
            executable='ball_tracker',
            parameters=[LaunchConfiguration('config_file'), {
                'follow': ParameterValue(follow, value_type=bool),
                'use_sim_time': use_sim_time,
            }],
            remappings=[
                ('image', LaunchConfiguration('image_topic')),
                ('camera_info', LaunchConfiguration('camera_info_topic')),
            ],
            output='screen',
        ),
        Node(
            package='twist_mux',
            executable='twist_mux',
            name='twist_mux',
            condition=IfCondition(follow),
            parameters=[str(share / 'config' / 'ball_tracker_mux.yaml'), {
                'use_sim_time': use_sim_time,
            }],
            remappings=[('cmd_vel_out', '/diff_drive_controller/cmd_vel')],
            output='screen',
        ),
    ])
