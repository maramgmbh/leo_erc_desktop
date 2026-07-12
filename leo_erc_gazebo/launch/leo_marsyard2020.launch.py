import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource


def generate_launch_description():
    pkg_leo_erc_gazebo = get_package_share_directory("leo_erc_gazebo")
    pkg_leo_erc_gazebo_worlds = get_package_share_directory("leo_erc_gazebo_worlds")

    return LaunchDescription(
        [
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(
                    os.path.join(
                        pkg_leo_erc_gazebo, "launch", "leo_gazebo.launch.py"
                    )
                ),
                launch_arguments={
                    "world_name": os.path.join(
                        pkg_leo_erc_gazebo_worlds, "worlds", "marsyard2020.sdf"
                    ),
                    "gz_world_name": "marsyard2020",
                }.items(),
            ),
        ]
    )
