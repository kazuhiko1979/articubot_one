from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
import xacro


def start_state_publisher(context):
    package_share = Path(get_package_share_directory('articubot_one'))
    drive_mode = LaunchConfiguration('drive_mode').perform(context)
    wheel_collision = LaunchConfiguration('wheel_collision').perform(context)
    if wheel_collision == 'auto':
        wheel_collision = 'sphere' if drive_mode == 'ros2_control' else 'cylinder'
    mappings = {
        'camera_mode': LaunchConfiguration('camera_mode').perform(context),
        'drive_mode': drive_mode,
        'wheel_collision': wheel_collision,
    }
    if drive_mode == 'arduino':
        serial_port = LaunchConfiguration('serial_port').perform(context)
        encoder_cpr = LaunchConfiguration('encoder_cpr').perform(context)
        if not Path(serial_port).is_absolute() or not Path(serial_port).is_char_device():
            raise ValueError('serial_port must be the absolute path of an existing serial device')
        try:
            counts = int(encoder_cpr)
        except ValueError as exc:
            raise ValueError('encoder_cpr must be a positive integer') from exc
        if counts <= 0:
            raise ValueError('encoder_cpr must be a positive integer')
        mappings.update(serial_port=serial_port, encoder_cpr=str(counts))
    robot_description = xacro.process_file(
        str(package_share / 'description' / 'robot.urdf.xacro'),
        mappings=mappings,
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
            'wheel_collision',
            default_value='auto',
            choices=['auto', 'cylinder', 'sphere'],
            description='Drive wheel contact geometry (auto: sphere for ros2_control)',
        ),
        DeclareLaunchArgument(
            'drive_mode',
            default_value='gazebo',
            choices=['gazebo', 'ros2_control', 'arduino', 'virtual_wheels'],
            description='Drive system in the robot description',
        ),
        DeclareLaunchArgument(
            'serial_port',
            default_value='',
            description='Arduino serial device (required in arduino mode)',
        ),
        DeclareLaunchArgument(
            'encoder_cpr',
            default_value='',
            description='Encoder counts per wheel revolution (required in arduino mode)',
        ),
        OpaqueFunction(function=start_state_publisher),
    ])
