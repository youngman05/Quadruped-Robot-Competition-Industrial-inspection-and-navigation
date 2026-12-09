#!/usr/bin/env python3
"""Launch the Foxy Nav2 stack for the single Phase 1 competition map."""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, LogInfo, TimerAction
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration, PythonExpression
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PARAMS = str(PROJECT_ROOT / "configs" / "navigation" / "nav2_params.yaml")
DEFAULT_DEPTH_PARAMS = str(
    PROJECT_ROOT / "configs" / "navigation" / "nav2_depth_obstacles.yaml"
)
DEFAULT_CONE_PARAMS = str(
    PROJECT_ROOT / "configs" / "navigation" / "nav2_cone_obstacles.yaml"
)
DEFAULT_MAP = str(PROJECT_ROOT / "navi" / "map" / "competition_field_phase1.yaml")
DEFAULT_BT_XML = str(
    Path(get_package_share_directory("nav2_bt_navigator"))
    / "behavior_trees"
    / "navigate_w_replanning_and_recovery.xml"
)


def generate_launch_description() -> LaunchDescription:
    params_file = LaunchConfiguration("params_file")
    map_yaml = LaunchConfiguration("map_yaml")
    enable_depth_pipeline = LaunchConfiguration("enable_depth_pipeline")
    depth_params_file = LaunchConfiguration("depth_params_file")
    depth_frames_dir = LaunchConfiguration("depth_frames_dir")
    enable_cone_mode_control = LaunchConfiguration("enable_cone_mode_control")
    enable_cone_avoidance = LaunchConfiguration("enable_cone_avoidance")
    cone_params_file = LaunchConfiguration("cone_params_file")
    static_mode = PythonExpression([
        "'", enable_depth_pipeline, "' != 'true' and '",
        enable_cone_avoidance, "' != 'true'",
    ])
    depth_mode = PythonExpression([
        "'", enable_depth_pipeline, "' == 'true' and '",
        enable_cone_avoidance, "' != 'true'",
    ])
    cone_mode = PythonExpression([
        "'", enable_cone_avoidance, "' == 'true' and '",
        enable_depth_pipeline, "' != 'true'",
    ])

    declare_params = DeclareLaunchArgument(
        "params_file",
        default_value=DEFAULT_PARAMS,
        description="Absolute path to the stable Nav2 parameter YAML.",
    )
    declare_map = DeclareLaunchArgument(
        "map_yaml",
        default_value=DEFAULT_MAP,
        description="Absolute path to the active Nav2 map YAML.",
    )
    declare_enable_depth_pipeline = DeclareLaunchArgument(
        "enable_depth_pipeline",
        default_value="false",
        description=(
            "Enable relayed D455 pointcloud, dynamic costmaps, and the "
            "fail-closed velocity gate."
        ),
    )
    declare_depth_params = DeclareLaunchArgument(
        "depth_params_file",
        default_value=DEFAULT_DEPTH_PARAMS,
        description="Nav2 dynamic-obstacle parameter overlay.",
    )
    declare_depth_frames_dir = DeclareLaunchArgument(
        "depth_frames_dir",
        default_value=str(
            Path.home() / "workspaces" / "isaac_ros-dev" / "camera_frames"
        ),
        description="Host directory shared with the Docker depth relay.",
    )
    declare_enable_cone_avoidance = DeclareLaunchArgument(
        "enable_cone_avoidance",
        default_value="false",
        description=(
            "Enable latest-only D455 LaserScan UDP, local/global ConeInflatedVoxelLayer, "
            "and the fail-closed cone scan velocity gate."
        ),
    )
    declare_enable_cone_mode_control = DeclareLaunchArgument(
        "enable_cone_mode_control",
        default_value="false",
        description=(
            "Enable acknowledged AVOIDANCE/DISABLED switching for the formal cone gate."
        ),
    )
    declare_cone_params = DeclareLaunchArgument(
        "cone_params_file",
        default_value=DEFAULT_CONE_PARAMS,
        description="Cone controller and dual-costmap parameter overlay.",
    )

    map_server = Node(
        package="nav2_map_server",
        executable="map_server",
        name="map_server",
        output="screen",
        parameters=[{
            "use_sim_time": False,
            "yaml_filename": map_yaml,
            "frame_id": "map",
            "topic_name": "/map",
        }],
    )

    # Only one planner/controller pair may be active. The selected profile
    # supplies the corresponding costmap and controller configuration.
    planner_static = Node(
        package="nav2_planner",
        executable="planner_server",
        name="planner_server",
        output="screen",
        parameters=[params_file],
        condition=IfCondition(static_mode),
    )
    planner_depth = Node(
        package="nav2_planner",
        executable="planner_server",
        name="planner_server",
        output="screen",
        parameters=[params_file, depth_params_file],
        condition=IfCondition(depth_mode),
    )
    planner_cone = Node(
        package="nav2_planner",
        executable="planner_server",
        name="planner_server",
        output="screen",
        parameters=[params_file, cone_params_file],
        condition=IfCondition(cone_mode),
    )

    controller_static = Node(
        package="nav2_controller",
        executable="controller_server",
        name="controller_server",
        output="screen",
        parameters=[params_file],
        remappings=[("/cmd_vel", "/cmd_vel_nav2")],
        condition=IfCondition(static_mode),
    )
    controller_depth = Node(
        package="nav2_controller",
        executable="controller_server",
        name="controller_server",
        output="screen",
        parameters=[params_file, depth_params_file],
        remappings=[("/cmd_vel", "/cmd_vel_nav2")],
        condition=IfCondition(depth_mode),
    )
    controller_cone = Node(
        package="nav2_controller",
        executable="controller_server",
        name="controller_server",
        output="screen",
        parameters=[params_file, cone_params_file],
        remappings=[("/cmd_vel", "/cmd_vel_nav2")],
        condition=IfCondition(cone_mode),
    )

    recoveries = Node(
        package="nav2_recoveries",
        executable="recoveries_server",
        name="recoveries_server",
        output="screen",
        parameters=[params_file],
        remappings=[("/cmd_vel", "/cmd_vel_nav2")],
    )

    cmd_vel_arbiter_cone = Node(
        package="quadruped_robot_competition",
        executable="cmd_vel_arbiter",
        name="cmd_vel_arbiter",
        output="screen",
        parameters=[{"output_topic": "/cmd_vel_selected"}],
        condition=IfCondition(cone_mode),
    )

    cmd_vel_arbiter_direct = Node(
        package="quadruped_robot_competition",
        executable="cmd_vel_arbiter",
        name="cmd_vel_arbiter",
        output="screen",
        parameters=[{"output_topic": "/cmd_vel"}],
        condition=IfCondition(static_mode),
    )
    cmd_vel_arbiter_gated = Node(
        package="quadruped_robot_competition",
        executable="cmd_vel_arbiter",
        name="cmd_vel_arbiter",
        output="screen",
        parameters=[{"output_topic": "/cmd_vel_selected"}],
        condition=IfCondition(depth_mode),
    )

    depth_relay_publisher = Node(
        package="quadruped_robot_competition",
        executable="depth_relay_publisher",
        name="depth_relay_publisher",
        output="screen",
        parameters=[{"frames_dir": depth_frames_dir}],
        condition=IfCondition(depth_mode),
    )
    depth_optical_tf = Node(
        package="tf2_ros",
        executable="static_transform_publisher",
        name="camera_depth_optical_tf",
        arguments=[
            "0", "0", "0",
            "-0.5", "0.5", "-0.5", "0.5",
            "camera_link", "camera_depth_optical_frame",
        ],
        output="screen",
        condition=IfCondition(depth_mode),
    )
    depth_safety_gate = Node(
        package="quadruped_robot_competition",
        executable="depth_safety_gate",
        name="depth_safety_gate",
        output="screen",
        condition=IfCondition(depth_mode),
    )

    cone_scan_udp_bridge = Node(
        package="quadruped_robot_competition",
        executable="cone_scan_udp_bridge",
        name="cone_scan_udp_bridge",
        output="screen",
        parameters=[{
            "enable_dds": True,
            "source_scan_topic": "/cone_obstacle/scan_humble",
            "source_depth_topic": "/camera/depth/image_rect_raw",
            "max_rate_hz": 5.0,
        }],
        condition=IfCondition(cone_mode),
    )
    cone_mode_relay = Node(
        package="quadruped_robot_competition",
        executable="depth_relay_publisher",
        name="cone_mode_relay",
        output="screen",
        parameters=[{
            "frames_dir": depth_frames_dir,
            "publish_depth_data": False,
        }],
        condition=IfCondition(PythonExpression([
            "'", enable_cone_avoidance, "' == 'true' and '",
            enable_depth_pipeline, "' != 'true' and '",
            enable_cone_mode_control, "' == 'true'",
        ])),
    )
    cone_scan_safety_gate = Node(
        package="quadruped_robot_competition",
        executable="cone_scan_safety_gate",
        name="cone_scan_safety_gate",
        output="screen",
        parameters=[{
            "enable_mode_control": ParameterValue(
                enable_cone_mode_control,
                value_type=bool,
            ),
            "mode_status_topic": "/depth/mode_status",
            "required_consecutive_frames": 3,
            "health_timeout_sec": 0.20,
            "output_rate_hz": 40.0,
        }],
        condition=IfCondition(cone_mode),
    )

    bt_navigator = Node(
        package="nav2_bt_navigator",
        executable="bt_navigator",
        name="bt_navigator",
        output="screen",
        parameters=[params_file, {"default_bt_xml_filename": DEFAULT_BT_XML}],
    )
    # nav2_params.yaml lists these lifecycle nodes. The conditional planner
    # and controller intentionally reuse their names, with exactly one active
    # pair per mode; mode overlays contain no second lifecycle configuration.
    lifecycle = Node(
        package="nav2_lifecycle_manager",
        executable="lifecycle_manager",
        name="lifecycle_manager",
        output="screen",
        parameters=[params_file],
    )

    startup_info = LogInfo(
        msg=[
            "Nav2 Foxy DWB stack starting | map: ",
            map_yaml,
            " | params: ",
            params_file,
            " | depth_pipeline: ",
            enable_depth_pipeline,
            " | cone_avoidance: ",
            enable_cone_avoidance,
            " | cmd_vel: static=arbiter -> /cmd_vel; depth/cone=arbiter -> safety gate -> /cmd_vel",
        ]
    )

    return LaunchDescription([
        declare_params,
        declare_map,
        declare_enable_depth_pipeline,
        declare_depth_params,
        declare_depth_frames_dir,
        declare_enable_cone_avoidance,
        declare_enable_cone_mode_control,
        declare_cone_params,
        startup_info,
        map_server,
        cmd_vel_arbiter_direct,
        cmd_vel_arbiter_gated,
        cmd_vel_arbiter_cone,
        depth_relay_publisher,
        depth_optical_tf,
        depth_safety_gate,
        cone_scan_udp_bridge,
        cone_mode_relay,
        cone_scan_safety_gate,
        planner_static,
        planner_depth,
        planner_cone,
        controller_static,
        controller_depth,
        controller_cone,
        recoveries,
        bt_navigator,
        TimerAction(period=3.0, actions=[lifecycle]),
    ])
