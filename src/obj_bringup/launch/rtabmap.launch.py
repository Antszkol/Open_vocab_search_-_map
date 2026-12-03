"""RTAB-Map (RGB-D + 2D lidar) for the ROSbot sim. All topics are launch args / remaps."""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def _nodes(context):
    p = {k: LaunchConfiguration(k).perform(context) for k in (
        'rgb_topic', 'depth_topic', 'camera_info_topic', 'scan_topic', 'odom_topic',
        'params_file', 'database_path', 'delete_db')}
    use_sim_time = LaunchConfiguration('use_sim_time').perform(context) == 'true'

    rtabmap_args = ['-d'] if p['delete_db'] == 'true' else []
    rtabmap_params = [p['params_file'], {'use_sim_time': use_sim_time,
                                         'database_path': p['database_path']}]

    # depth is 32FC1 (m), same 640 width as color in sim, so no registration step
    sync = Node(
        package='rtabmap_sync', executable='rgbd_sync', name='rgbd_sync', output='screen',
        parameters=[{'use_sim_time': use_sim_time, 'approx_sync': True,
                     'approx_sync_max_interval': 0.05, 'qos': 1}],
        remappings=[('rgb/image', p['rgb_topic']),
                    ('depth/image', p['depth_topic']),
                    ('rgb/camera_info', p['camera_info_topic']),
                    ('rgbd_image', 'rgbd_image')])

    slam = Node(
        package='rtabmap_slam', executable='rtabmap', name='rtabmap', output='screen',
        parameters=rtabmap_params, arguments=rtabmap_args,
        remappings=[('scan', p['scan_topic']), ('odom', p['odom_topic']),
                    ('rgbd_image', 'rgbd_image')])

    viz = Node(
        package='rtabmap_viz', executable='rtabmap_viz', name='rtabmap_viz', output='screen',
        condition=IfCondition(LaunchConfiguration('viz')),
        parameters=[{'use_sim_time': use_sim_time, 'frame_id': 'base_link',
                     'subscribe_rgbd': True, 'subscribe_scan': True,
                     'subscribe_odom_info': False, 'approx_sync': True}],
        remappings=[('scan', p['scan_topic']), ('odom', p['odom_topic']),
                    ('rgbd_image', 'rgbd_image')])
    return [sync, slam, viz]


def generate_launch_description():
    share = get_package_share_directory('obj_bringup')
    return LaunchDescription([
        DeclareLaunchArgument('use_sim_time', default_value='true'),
        DeclareLaunchArgument('rgb_topic', default_value='/camera/color/image_raw'),
        DeclareLaunchArgument('depth_topic', default_value='/camera/depth/image_raw'),
        DeclareLaunchArgument('camera_info_topic', default_value='/camera/color/camera_info'),
        DeclareLaunchArgument('scan_topic', default_value='/scan'),
        DeclareLaunchArgument('odom_topic', default_value='/odometry/filtered'),
        DeclareLaunchArgument('params_file',
                              default_value=os.path.join(share, 'config', 'rtabmap.yaml')),
        DeclareLaunchArgument('database_path', default_value='~/.ros/rtabmap_sim.db'),
        DeclareLaunchArgument('delete_db', default_value='true',
                              description='start with a fresh database (-d)'),
        DeclareLaunchArgument('viz', default_value='false'),
        OpaqueFunction(function=_nodes),
    ])
