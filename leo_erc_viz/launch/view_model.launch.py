import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction
from launch.conditions import IfCondition, UnlessCondition
from launch.launch_context import LaunchContext
from launch.launch_description_sources import AnyLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
import xacro


def launch_state_publishers(context: LaunchContext, model, gui):
    robot_desc = xacro.process_file(context.perform_substitution(model)).toxml()
    gui = context.perform_substitution(gui)

    robot_state_publisher = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        name="robot_state_publisher",
        output="screen",
        parameters=[{"robot_description": robot_desc}],
    )

    joint_state_publisher = Node(
        package="joint_state_publisher",
        executable="joint_state_publisher",
        name="joint_state_publisher",
        output="screen",
        parameters=[{"publish_default_efforts": True}],
        condition=UnlessCondition(gui),
    )

    joint_state_publisher_gui = Node(
        package="joint_state_publisher_gui",
        executable="joint_state_publisher_gui",
        name="joint_state_publisher_gui",
        output="screen",
        parameters=[{"publish_default_efforts": True}],
        condition=IfCondition(gui),
    )

    return [robot_state_publisher, joint_state_publisher, joint_state_publisher_gui]


def generate_launch_description():
    pkg_description = get_package_share_directory("leo_erc_description")
    pkg_viz = get_package_share_directory("leo_erc_viz")

    gui = DeclareLaunchArgument("gui", default_value="true")
    model = DeclareLaunchArgument(
        "model",
        default_value=os.path.join(pkg_description, "urdf", "leo_erc.urdf.xacro"),
    )

    rviz = IncludeLaunchDescription(
        AnyLaunchDescriptionSource(
            os.path.join(pkg_viz, "launch", "rviz.launch.xml")
        ),
        launch_arguments={"config": "robot"}.items(),
    )

    return LaunchDescription(
        [
            gui,
            model,
            OpaqueFunction(
                function=launch_state_publishers,
                args=[LaunchConfiguration("model"), LaunchConfiguration("gui")],
            ),
            rviz,
        ]
    )
