from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
import xacro


def start_state_publisher(context):
    package_share = Path(get_package_share_directory('articubot_one'))
    robot_description = xacro.process_file(
        str(package_share / 'description' / 'robot.urdf.xacro'),
        mappings={
            'camera_mode': LaunchConfiguration('camera_mode').perform(context),
            'drive_mode': LaunchConfiguration('drive_mode').perform(context),
        },
    ).toxml()

    return [
        Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            output='screen',
            parameters=[{
                'robot_description': robot_description,
                'use_sim_time': LaunchConfiguration('use_sim_time'),
            }],
        ),
    ]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='false',
            description='Use sim time if true',
        ),
        DeclareLaunchArgument(
            'camera_mode',
            default_value='rgb',
            choices=['rgb', 'rgbd'],
            description='Camera sensor type in the robot description',
        ),
        DeclareLaunchArgument(
            'drive_mode',
            default_value='gazebo',
            choices=['gazebo', 'ros2_control'],
            description='Drive system in the simulation portion of the robot description',
        ),
        OpaqueFunction(function=start_state_publisher),
    ])
