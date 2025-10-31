import os

from ament_index_python.packages import get_package_share_directory

from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.actions import ExecuteProcess ,DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution , Command
from launch_ros.substitutions import FindPackageShare
from launch.event_handlers import OnProcessExit
from launch.actions import RegisterEventHandler

from launch_ros.actions import Node

controllers_yaml = os.path.join(
    get_package_share_directory('my_own_arm'),
    'config',
    'my_controllers.yaml'
)

def generate_launch_description():
    package_name='my_own_arm'
    # Check if we're told to use sim time
    use_sim_time = LaunchConfiguration('use_sim_time')

    # Process the URDF file
    pkg_path = os.path.join(get_package_share_directory('my_own_arm'))
    xacro_file = os.path.join(pkg_path,'urdf','robot.urdf.xacro')
    controllers_yaml = os.path.join(pkg_path, 'config', 'my_controllers.yaml')
    robot_description_config = Command([
        'xacro ', xacro_file,
        ' use_sim_time:=', use_sim_time,
        ' controllers_yaml:=', controllers_yaml
        ])

    
    # Create a robot_state_publisher node
    params = {'robot_description': robot_description_config, 'use_sim_time': use_sim_time}
    node_robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[params]
    )

    gz = ExecuteProcess(
        cmd=[
            'gazebo', '--verbose',
            '-s', 'libgazebo_ros_init.so',
            '-s', 'libgazebo_ros_factory.so'
        ],
        output='screen'
    )

    spawn_entity = Node(
        package='gazebo_ros',
        executable='spawn_entity.py',
        arguments=[
            '-topic','robot_description',
            '-entity','my_own_arm'
        ], 
        output='screen',
    )   

    joint_spawner = Node(
        package="controller_manager",
        executable="spawner",
        arguments=["joint_controller"]
    )

    joint_state_broadcaster_spawner = Node(
        package="controller_manager",
        executable="spawner",
        arguments=["joint_state_broadcaster"]
    )

    delay_spawner = RegisterEventHandler(
    OnProcessExit(
        target_action=spawn_entity,
        on_exit=[
            joint_state_broadcaster_spawner,
            joint_spawner,
        ],
        )
    )

    return LaunchDescription([
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='false',
            description='Use sim time if true'),

        DeclareLaunchArgument(
            'controllers_yaml',
            default_value=controllers_yaml,
        ),

        node_robot_state_publisher,
        gz,
        spawn_entity,
        delay_spawner,
    ])