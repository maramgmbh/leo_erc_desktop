import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.launch_context import LaunchContext
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
import xacro


def ns_prefix(robot_ns: str) -> str:
    if robot_ns in ("", "/"):
        return ""
    return robot_ns + "/"


def spawn_robot(
    context: LaunchContext, robot_ns, model_name, gz_world_name, fixed, x, y, z, R, P, Y
):
    pkg_description = get_package_share_directory("leo_erc_description")
    pkg_gazebo = get_package_share_directory("leo_erc_gazebo")

    robot_ns = context.perform_substitution(robot_ns)
    model_name = context.perform_substitution(model_name)
    gz_world_name = context.perform_substitution(gz_world_name)

    prefix = ns_prefix(robot_ns)

    robot_desc = xacro.process_file(
        os.path.join(pkg_description, "urdf", "leo_erc_sim.urdf.xacro"),
        mappings={
            "robot_ns": robot_ns,
            "fixed": context.perform_substitution(fixed),
        },
    ).toxml()

    with open(os.path.join(pkg_description, "urdf", "probe.urdf")) as f:
        probe_desc = f.read()

    gazebo_name = model_name if robot_ns == "" else model_name + "_" + robot_ns

    robot_state_publisher = Node(
        namespace=robot_ns,
        package="robot_state_publisher",
        executable="robot_state_publisher",
        name="robot_state_publisher",
        output="both",
        parameters=[{"use_sim_time": True}, {"robot_description": robot_desc}],
    )

    spawn = Node(
        namespace=robot_ns,
        package="ros_gz_sim",
        executable="create",
        name="ros_gz_sim_create",
        output="both",
        arguments=[
            "-topic", "robot_description",
            "-name", gazebo_name,
            "-x", context.perform_substitution(x),
            "-y", context.perform_substitution(y),
            "-z", context.perform_substitution(z),
            "-R", context.perform_substitution(R),
            "-P", context.perform_substitution(P),
            "-Y", context.perform_substitution(Y),
        ],
    )

    parameter_bridge = Node(
        package="ros_gz_bridge",
        executable="parameter_bridge",
        name="parameter_bridge",
        arguments=[
            prefix + "cmd_vel@geometry_msgs/msg/Twist]gz.msgs.Twist",
            prefix + "odom@nav_msgs/msg/Odometry[gz.msgs.Odometry",
            prefix + "ground_truth_raw@nav_msgs/msg/Odometry[gz.msgs.Odometry",
            prefix + "tf@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V",
            prefix + "imu/data_raw@sensor_msgs/msg/Imu[gz.msgs.IMU",
            prefix + "camera/camera_info@sensor_msgs/msg/CameraInfo[gz.msgs.CameraInfo",
            prefix + "joint_states@sensor_msgs/msg/JointState[gz.msgs.Model",
            prefix + "zed2/left_raw/camera_info@sensor_msgs/msg/CameraInfo[gz.msgs.CameraInfo",
            prefix + "zed2/left/camera_info@sensor_msgs/msg/CameraInfo[gz.msgs.CameraInfo",
            prefix + "zed2/left/points@sensor_msgs/msg/PointCloud2[gz.msgs.PointCloudPacked",
            prefix + "zed2/right_raw/camera_info@sensor_msgs/msg/CameraInfo[gz.msgs.CameraInfo",
            prefix + "zed2/right/camera_info@sensor_msgs/msg/CameraInfo[gz.msgs.CameraInfo",
            prefix + "zed2/imu/data@sensor_msgs/msg/Imu[gz.msgs.IMU",
        ],
        parameters=[
            {"qos_overrides./tf_static.publisher.durability": "transient_local"}
        ],
        output="screen",
    )

    world_entity_bridge = Node(
        package="ros_gz_bridge",
        executable="parameter_bridge",
        name="world_entity_bridge",
        arguments=[
            f"/world/{gz_world_name}/create@ros_gz_interfaces/srv/SpawnEntity",
            f"/world/{gz_world_name}/remove@ros_gz_interfaces/srv/DeleteEntity",
        ],
        output="screen",
    )

    image_topics = [
        prefix + "camera/image_raw",
        prefix + "zed2/left_raw/image_raw_color",
        prefix + "zed2/left/image",
        prefix + "zed2/left/depth_image",
        prefix + "zed2/right_raw/image_raw_color",
        prefix + "zed2/right/image_rect_color",
    ]
    image_bridges = [
        Node(
            package="ros_gz_image",
            executable="image_bridge",
            name="image_bridge_" + str(i),
            arguments=[topic],
            output="screen",
        )
        for i, topic in enumerate(image_topics)
    ]

    rgbd_odometry = Node(
        namespace=prefix + "gazebo/zed2",
        package="rtabmap_odom",
        executable="rgbd_odometry",
        name="rgbd_odometry",
        arguments=["--ros-args", "--log-level", "rgbd_odometry:=warn"],
        parameters=[
            {"use_sim_time": True},
            {"frame_id": prefix + "base_link"},
            {"odom_frame_id": prefix + "odom"},
            {"publish_tf": False},
        ],
        remappings=[
            ("rgb/image", "/" + prefix + "zed2/left/image"),
            ("rgb/camera_info", "/" + prefix + "zed2/left/camera_info"),
            ("depth/image", "/" + prefix + "zed2/left/depth_image"),
        ],
    )

    cmd_vel_relay = Node(
        namespace=robot_ns,
        package="topic_tools",
        executable="relay",
        name="cmd_vel_relay",
        arguments=["cmd_vel", "gazebo/controllers/diff_drive/cmd_vel"],
        parameters=[{"use_sim_time": True}],
    )

    odom_compat_node = Node(
        namespace=robot_ns,
        package="leo_erc_gazebo",
        executable="odom_compat_node",
        name="odom_compat_node",
        parameters=[{"use_sim_time": True}],
    )

    zed2_imu_transform_broadcaster = Node(
        namespace=robot_ns,
        package="leo_erc_gazebo",
        executable="zed2_imu_transform_broadcaster",
        name="zed2_imu_transform_broadcaster",
        parameters=[
            {"use_sim_time": True},
            {"tf_frame_prefix": prefix},
            {
                "transform_file": os.path.join(
                    pkg_gazebo, "config", "zed2", "left_cam_imu_transform.yaml"
                )
            },
        ],
    )

    pdu_node = Node(
        namespace=robot_ns,
        package="leo_erc_gazebo",
        executable="pdu_node",
        name="pdu_node",
        parameters=[
            {"use_sim_time": True},
            {"probe_description": probe_desc},
            {"probe_basename": prefix + "probe"},
            {
                "spawn_reference_frame": model_name
                + "::"
                + prefix
                + "base_footprint"
            },
            {"world_name": gz_world_name},
            os.path.join(pkg_gazebo, "config", "pdu.yaml"),
        ],
    )

    return [
        robot_state_publisher,
        spawn,
        parameter_bridge,
        world_entity_bridge,
        *image_bridges,
        rgbd_odometry,
        cmd_vel_relay,
        odom_compat_node,
        zed2_imu_transform_broadcaster,
        pdu_node,
    ]


def generate_launch_description():
    fixed = DeclareLaunchArgument("fixed", default_value="false")
    robot_ns = DeclareLaunchArgument("robot_ns", default_value="")
    model_name = DeclareLaunchArgument("model_name", default_value="leo")
    gz_world_name = DeclareLaunchArgument("gz_world_name", default_value="leo_empty")
    x = DeclareLaunchArgument("x", default_value="0.0")
    y = DeclareLaunchArgument("y", default_value="0.0")
    z = DeclareLaunchArgument("z", default_value="1.0")
    roll = DeclareLaunchArgument("R", default_value="0.0")
    pitch = DeclareLaunchArgument("P", default_value="0.0")
    yaw = DeclareLaunchArgument("Y", default_value="0.0")

    return LaunchDescription(
        [
            fixed,
            robot_ns,
            model_name,
            gz_world_name,
            x,
            y,
            z,
            roll,
            pitch,
            yaw,
            OpaqueFunction(
                function=spawn_robot,
                args=[
                    LaunchConfiguration("robot_ns"),
                    LaunchConfiguration("model_name"),
                    LaunchConfiguration("gz_world_name"),
                    LaunchConfiguration("fixed"),
                    LaunchConfiguration("x"),
                    LaunchConfiguration("y"),
                    LaunchConfiguration("z"),
                    LaunchConfiguration("R"),
                    LaunchConfiguration("P"),
                    LaunchConfiguration("Y"),
                ],
            ),
        ]
    )
