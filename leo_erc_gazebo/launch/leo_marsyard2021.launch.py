import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node


def generate_launch_description():
    pkg_leo_erc_gazebo = get_package_share_directory("leo_erc_gazebo")
    pkg_leo_erc_gazebo_worlds = get_package_share_directory("leo_erc_gazebo_worlds")

    x, y, z, yaw = "-1.11", "-14.86", "1.5", "1.72"

    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_leo_erc_gazebo, "launch", "leo_gazebo.launch.py")
        ),
        launch_arguments={
            "world_name": os.path.join(
                pkg_leo_erc_gazebo_worlds, "worlds", "marsyard2021.sdf"
            ),
            "gz_world_name": "marsyard2021",
            "x": x,
            "y": y,
            "z": z,
            "Y": yaw,
        }.items(),
    )

    ground_truth_filter = Node(
        package="leo_erc_gazebo",
        executable="ground_truth_filter",
        name="ground_truth_filter",
        parameters=[
            {"use_sim_time": True},
            {"x_offset": float(x)},
            {"y_offset": float(y)},
            {"z_offset": 1.17},
            {"yaw_offset": float(yaw)},
        ],
    )

    return LaunchDescription([gazebo, ground_truth_filter])
