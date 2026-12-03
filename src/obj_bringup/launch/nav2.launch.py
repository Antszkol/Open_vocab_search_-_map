"""Nav2 (navigation only) for the ROSbot sim.

No map_server / AMCL: RTAB-Map provides /map and map->odom.
cmd_vel path: Nav2 (Twist) -> /nav2/cmd_vel -> twist_stamper -> /autonomous/cmd_vel (TwistStamped)
-> twist_mux_controller of the ROSbot (manual 100 > autonomous 10).
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

LIFECYCLE_NODES = ['controller_server', 'planner_server', 'behavior_server', 'bt_navigator']


def generate_launch_description():
    share = get_package_share_directory('obj_bringup')
    use_sim_time = LaunchConfiguration('use_sim_time')
    params_file = LaunchConfiguration('params_file')
    nav2_cmd_vel = LaunchConfiguration('nav2_cmd_vel_topic')
    mux_cmd_vel = LaunchConfiguration('mux_cmd_vel_topic')

    common = {'output': 'screen', 'parameters': [params_file, {'use_sim_time': use_sim_time}]}
    tf_remap = [('/tf', 'tf'), ('/tf_static', 'tf_static')]
    vel_remap = [('cmd_vel', nav2_cmd_vel)]

    controller = Node(package='nav2_controller', executable='controller_server',
                      name='controller_server', remappings=tf_remap + vel_remap, **common)
    planner = Node(package='nav2_planner', executable='planner_server',
                   name='planner_server', remappings=tf_remap, **common)
    behaviors = Node(package='nav2_behaviors', executable='behavior_server',
                     name='behavior_server', remappings=tf_remap + vel_remap, **common)
    bt_nav = Node(package='nav2_bt_navigator', executable='bt_navigator',
                  name='bt_navigator', remappings=tf_remap, **common)
    lifecycle = Node(package='nav2_lifecycle_manager', executable='lifecycle_manager',
                     name='lifecycle_manager_navigation', output='screen',
                     parameters=[{'use_sim_time': use_sim_time, 'autostart': True,
                                  'node_names': LIFECYCLE_NODES}])

    # stamp must be sim time, otherwise twist_mux_controller drops it as stale/future
    stamper = Node(package='twist_stamper', executable='twist_stamper', name='twist_stamper',
                   output='screen', parameters=[{'use_sim_time': use_sim_time}],
                   remappings=[('cmd_vel_in', nav2_cmd_vel), ('cmd_vel_out', mux_cmd_vel)])

    return LaunchDescription([
        DeclareLaunchArgument('use_sim_time', default_value='true'),
        DeclareLaunchArgument('params_file',
                              default_value=os.path.join(share, 'config', 'nav2_params.yaml')),
        DeclareLaunchArgument('nav2_cmd_vel_topic', default_value='/nav2/cmd_vel'),
        DeclareLaunchArgument('mux_cmd_vel_topic', default_value='/autonomous/cmd_vel'),
        controller, planner, behaviors, bt_nav, lifecycle, stamper,
    ])
