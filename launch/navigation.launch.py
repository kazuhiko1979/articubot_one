from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from nav2_common.launch import RewrittenYaml


def generate_launch_description():
    share = Path(get_package_share_directory('articubot_one'))
    nav2_share = Path(get_package_share_directory('nav2_bringup'))
    use_sim_time = LaunchConfiguration('use_sim_time')

    # Retain the installed Jazzy defaults except for robot and velocity settings.
    overrides = {
        f'{node}.ros__parameters.enable_stamped_cmd_vel': 'true'
        for node in ('controller_server', 'behavior_server', 'velocity_smoother',
                     'collision_monitor', 'docking_server')
    }
    overrides.update({
        'bt_navigator.ros__parameters.default_server_timeout': '1000',
        'controller_server.ros__parameters.FollowPath.plugin':
            'nav2_regulated_pure_pursuit_controller::RegulatedPurePursuitController',
        'controller_server.ros__parameters.FollowPath.desired_linear_vel': '0.15',
        'controller_server.ros__parameters.FollowPath.rotate_to_heading_angular_vel': '0.75',
        'controller_server.ros__parameters.progress_checker.required_movement_radius': '0.12',
        'controller_server.ros__parameters.general_goal_checker.xy_goal_tolerance': '0.10',
        'local_costmap.local_costmap.ros__parameters.robot_radius': '0.26',
        'global_costmap.global_costmap.ros__parameters.robot_radius': '0.26',
        'planner_server.ros__parameters.GridBased.allow_unknown': 'false',
        'collision_monitor.ros__parameters.cmd_vel_in_topic': '/cmd_vel_selected',
        'collision_monitor.ros__parameters.cmd_vel_out_topic': '/diff_drive_controller/cmd_vel',
    })

    return LaunchDescription([
        DeclareLaunchArgument('use_sim_time', default_value='true', choices=['true', 'false']),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(str(nav2_share / 'launch' / 'navigation_launch.py')),
            launch_arguments={
                'use_sim_time': use_sim_time,
                'use_composition': 'False',
                'params_file': RewrittenYaml(
                    source_file=str(nav2_share / 'params' / 'nav2_params.yaml'),
                    param_rewrites=overrides,
                    convert_types=True,
                ),
            }.items(),
        ),
        Node(
            package='twist_mux',
            executable='twist_mux',
            name='twist_mux',
            parameters=[str(share / 'config' / 'twist_mux.yaml'), {
                'use_sim_time': ParameterValue(use_sim_time, value_type=bool),
            }],
            remappings=[('cmd_vel_out', '/cmd_vel_selected')],
            output='screen',
        ),
    ])
