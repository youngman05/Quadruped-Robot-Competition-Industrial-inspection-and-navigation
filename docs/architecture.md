# 当前系统架构

本文只描述 `main` 上的正式运行链，详细参数以 `configs/`、`launch/` 和源码为准。

## 数据流

```text
D455 IR 双目 + IMU
        │
        ▼
cuVSLAM（Isaac ROS Humble 容器） ──► /odom、TF、定位状态
        │
        ├── D455 深度 ──► 深度投影/UDP 扫描 ──► Nav2 锥桶代价地图与速度安全门
        └── RGB/RTSP 感知 ──► YOLO / WHZ / AprilTag ──► Host 桥接
                                              │
                                              ▼
                                           TaskManager
                                   ┌──────────┼──────────┐
                                   ▼          ▼          ▼
                                  Nav2       WHZ      机械臂服务
```

## 正式模块

| 模块 | 代码入口 | 责任 |
|---|---|---|
| 定位 | `docker/`、`scripts/start_cuvslam_rviz_gui.sh` | 在 Humble 容器运行 cuVSLAM，并把定位数据交给 Foxy 主机。 |
| 导航 | `launch/navigation.launch.py`、`src/nodes/navigation/` | Nav2、静态地图、深度/锥桶障碍和速度仲裁。 |
| 巡检 | `whz/`、`src/nodes/decision/inspection_workflow.py` | RTSP 新帧、字母/仪表配对、多帧投票和预录音频。 |
| 感知桥接 | `docker/d455_perception/`、`src/nodes/perception/` | YOLO、AprilTag 和 Host 侧协议桥接。 |
| 任务管理 | `src/nodes/decision/task_manager.py` | 任务状态、异常区域选择、导航与两轮抓放编排。 |
| 机械臂 | `arm_new/`、`configs/manipulation/` | 固定抓放预设和显式运动授权。 |

## 关键边界

- 当前正式定位路线是 D455 + cuVSLAM；旧的 VINS、A*、Pure Pursuit 和文件中继设计只在 `docs/archive/legacy/` 留作历史参考。
- `main` 的默认配置保持 fail-closed。完整启动脚本可能发布速度或调用机械臂，必须按运行手册逐级授权。
- 离线测试验证接口和契约，不替代 Jetson、Foxy、Docker、GPU、音频、底盘或机械臂的现场验收。

## 追踪实现

修改启动链或话题协议时，同时更新 [项目状态](project_status_zh.md)、对应运行手册和相关契约测试。不要在本文件复制一份独立参数表，以免与源码漂移。
