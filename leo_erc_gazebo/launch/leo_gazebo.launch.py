import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    pkg_ros_gz_sim = get_package_share_directory("ros_gz_sim")
    pkg_leo_erc_gazebo = get_package_share_directory("leo_erc_gazebo")
    pkg_leo_gz_worlds = get_package_share_directory("leo_gz_worlds")

    world_name = DeclareLaunchArgument(
        "world_name",
        default_value=os.path.join(pkg_leo_gz_worlds, "worlds", "leo_empty.sdf"),
        description="Path to the Gazebo world SDF file",
    )
    gz_world_name = DeclareLaunchArgument(
        "gz_world_name",
        default_value="leo_empty",
        description="The <world name=\"...\"> declared in the world SDF file",
    )
    fixed = DeclareLaunchArgument("fixed", default_value="false")
    robot_ns = DeclareLaunchArgument("robot_ns", default_value="")
    model_name = DeclareLaunchArgument("model_name", default_value="leo")
    x = DeclareLaunchArgument("x", default_value="0.0")
    y = DeclareLaunchArgument("y", default_value="0.0")
    z = DeclareLaunchArgument("z", default_value="1.0")
    roll = DeclareLaunchArgument("R", default_value="0.0")
    pitch = DeclareLaunchArgument("P", default_value="0.0")
    yaw = DeclareLaunchArgument("Y", default_value="0.0")

    gz_sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_ros_gz_sim, "launch", "gz_sim.launch.py")
        ),
        launch_arguments={"gz_args": LaunchConfiguration("world_name")}.items(),
    )

    spawn_robot = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_leo_erc_gazebo, "launch", "spawn_robot.launch.py")
        ),
        launch_arguments={
            "gz_world_name": LaunchConfiguration("gz_world_name"),
            "fixed": LaunchConfiguration("fixed"),
            "robot_ns": LaunchConfiguration("robot_ns"),
            "model_name": LaunchConfiguration("model_name"),
            "x": LaunchConfiguration("x"),
            "y": LaunchConfiguration("y"),
            "z": LaunchConfiguration("z"),
            "R": LaunchConfiguration("R"),
            "P": LaunchConfiguration("P"),
            "Y": LaunchConfiguration("Y"),
        }.items(),
    )

    clock_bridge = Node(
        package="ros_gz_bridge",
        executable="parameter_bridge",
        name="clock_bridge",
        arguments=["/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock"],
        parameters=[
            {"qos_overrides./tf_static.publisher.durability": "transient_local"}
        ],
        output="screen",
    )

    return LaunchDescription(
        [
            world_name,
            gz_world_name,
            fixed,
            robot_ns,
            model_name,
            x,
            y,
            z,
            roll,
            pitch,
            yaw,
            gz_sim,
            clock_bridge,
            spawn_robot,
        ]
    )
