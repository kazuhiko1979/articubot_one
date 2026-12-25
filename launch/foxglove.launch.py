from ipaddress import ip_address

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def start_bridge(context):
    address = LaunchConfiguration('address').perform(context)
    certfile = LaunchConfiguration('certfile').perform(context)
    keyfile = LaunchConfiguration('keyfile').perform(context)
    if bool(certfile) != bool(keyfile):
        raise ValueError('Specify both certfile and keyfile to enable TLS')
    if not certfile and not ip_address(address).is_loopback:
        raise ValueError('A non-loopback address requires certfile and keyfile')

    enable_teleop = IfCondition(LaunchConfiguration('enable_teleop')).evaluate(context)
    use_sim_time = IfCondition(LaunchConfiguration('use_sim_time')).evaluate(context)
    capabilities = ['connectionGraph']
    if enable_teleop:
        capabilities.append('clientPublish')

    return [
        Node(
            package='foxglove_bridge',
            executable='foxglove_bridge',
            parameters=[{
                'address': address,
                'port': int(LaunchConfiguration('port').perform(context)),
                'tls': bool(certfile),
                'certfile': certfile,
                'keyfile': keyfile,
                'use_sim_time': use_sim_time,
                'capabilities': capabilities,
                'sysinfo': False,
                'topic_whitelist': [
                    r'^/(clock|tf|tf_static|robot_description|joint_states|odom|scan)$',
                    r'^/camera/.*$',
                    r'^/diff_drive_controller/cmd_vel$',
                    r'^/web_teleop/cmd_vel$',
                ],
                'client_topic_whitelist': [r'^/web_teleop/cmd_vel$'],
            }],
            output='screen',
        ),
        Node(
            package='twist_stamper',
            executable='twist_stamper',
            name='web_twist_stamper',
            parameters=[{'use_sim_time': use_sim_time, 'frame_id': 'base_link'}],
            remappings=[
                ('cmd_vel_in', '/web_teleop/cmd_vel'),
                ('cmd_vel_out', '/diff_drive_controller/cmd_vel'),
            ],
            condition=IfCondition(LaunchConfiguration('enable_teleop')),
            output='screen',
        ),
    ]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('address', default_value='127.0.0.1', description='Listen IP'),
        DeclareLaunchArgument('port', default_value='8765', description='WebSocket port'),
        DeclareLaunchArgument('certfile', default_value='', description='TLS certificate file'),
        DeclareLaunchArgument('keyfile', default_value='', description='TLS private key file'),
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='true',
            choices=['true', 'false'],
            description='Use the Gazebo clock; set false for the physical robot',
        ),
        DeclareLaunchArgument(
            'enable_teleop',
            default_value='false',
            choices=['true', 'false'],
            description='Allow publishing on the browser teleoperation topic',
        ),
        OpaqueFunction(function=start_bridge),
    ])
