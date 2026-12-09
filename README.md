# 四足机器人国赛：工业巡检与导航搬运

面向 **2026 年中国高校智能机器人创意大赛 · 足式机器人挑战赛 · 四足机器人大型组**，在绝影 Lite3、Jetson Xavier NX 和 Intel RealSense D455 上集成自主避障、仪表巡检、语音播报与长条抓放。

`main` 用于维护正式整合基线：**ROS 2 Foxy + Nav2 + cuVSLAM + WHZ 巡检 + 固定预设抓放**。软件接口、启动链和离线测试已接入；完整 L6 实车闭环仍需现场验收，代码合并不代表硬件验收通过。当前状态及遗留事项见[项目状态](docs/project_status_zh.md)。文档总入口见[docs/README.md](docs/README.md)。

## 使用入口

先阅读对应手册并确认部署、标定和现场条件。以下运动入口会连接机器人或发送任务，不应作为普通安装检查运行。

| 目标 | 入口 | 说明 |
|---|---|---|
| 抓放部署预检 | `scripts/preflight_l6_pick_place.sh` | 检查源码、镜像、模型、航点与两份固定预设 YAML；不执行抓放 |
| 抓放无运动启动检查 | `scripts/start_l6_pick_place_no_motion.sh` | 启动 ROS 图并检查依赖，任务未解锁、机械臂未授权 |
| 完整导航与巡检 | `scripts/start_l6.sh` | 正式 Cone → WHZ 路线，包含运动控制 |
| 完整导航、巡检与抓放 | `scripts/start_l6_pick_place.sh` | 要求明确的机械臂运动授权和比赛配置 |
| 按阶段启动重感知 | `scripts/start_l6_ondemand.sh` | 现场编排入口；含设备路径及旧进程清理，使用前核对部署环境 |
| cuVSLAM / D455 单栈诊断 | `scripts/start_cuvslam_rviz_gui.sh` | 定位、图像、TF 与时序检查 |

抓放部署步骤见[L6 抓放手册](docs/operations/pick-place-l6-runbook-zh.md)，锥桶验收见[L2/L3 操作手册](docs/operations/cone-avoidance-l2-l3-runbook-zh.md)，地图与定位见[cuVSLAM 手册](docs/operations/cuvslam-mapping-runbook-zh.md)。

## 系统架构

```text
D455 IR 双目 + IMU → cuVSLAM（Humble 容器）→ /odom、TF → Nav2（Foxy）
D455 Depth → 降采样 / 点云投影 → LaserScan UDP → 锥桶 costmap / 速度安全门
Lite3 前置 RTSP → WHZ 字母与仪表识别 → 多帧投票 → MP3 播报 → /whz/inspect
D455 感知 → YOLO / AprilTag → Host 桥接 → TaskManager
TaskManager → 导航 / 巡检 / 机械臂服务 → 两轮抓取与放置
```

| 模块 | 正式实现 |
|---|---|
| 定位 | NVIDIA Isaac ROS Visual SLAM / cuVSLAM，D455 IR 双目 + IMU |
| 导航 | Nav2、PGM 静态地图、NavFn、DWB；锥桶目标使用专用控制器参数 |
| 锥桶避障 | 同一 RealSense 进程提供深度，latest-only UDP 扫描与 `ConeInflatedVoxelLayer` |
| 巡检 | 独立 `whz` ROS 包；RTSP 按请求读取不同新帧，空间配对与投票 |
| 语音 | WHZ 投票成功后播放对应预录 MP3 一次；通用 TTS 节点仍为占位 |
| 抓取 | `competition_v1` 固定预设；AprilTag I2 精对齐为可选增强 |
| 放置 | 固定 J0 预设；J1 视觉放置已停用 |
| 任务管理 | 异步巡检与导航、深度模式切换、速度仲裁、两轮抓放及故障处理 |

主机运行 Ubuntu 20.04 / ROS 2 Foxy / Python 3.8；cuVSLAM 在 Isaac ROS Humble 容器中运行。比赛要求禁止使用激光雷达，AI 主机算力不高于 Xavier NX；环境与依赖见[Jetson 部署说明](docs/operations/deployment-jetson.md)。

## 巡检与任务语义

WHZ 的正式模型类别为 `A B C D green red yellow`，模型位于 `whz/assets/models/gauge_best.pt`。语义为黄色偏低/异常、绿色正常、红色偏高/异常。详见[WHZ 使用说明](whz/USAGE.md)。

音频位于 `whz/assets/audio/`；安装后从 `share/whz/assets/audio/` 查找。文件名由区域、水平、状态组成，例如 `ALA.mp3`、`AMN.mp3`、`AHA.mp3`。播放使用 `mpg123` 或 `ffplay`，成功结果中会报告 `audio_played`。`/speech/text` 文本接口本身不代表声音已经播放。

第四次巡检后，TaskManager 只接受**恰好两个已确认异常区域**：区域必须有有效检测、稳定检测，且状态为偏高或偏低。`freeze_two_zone_tasks()` 将这两个区域按物理顺序 A–D 排序，生成两个固定放置目标。

零个、一个、三个或四个异常，或出现无效/重复区域、未确认状态时，任务进入 `ABORT`，不会冻结任务队列或猜测补位。兼容配置 `abnormal_zone_fallback_order` 仍须是 A/B/C/D 的排列，但不再改变目标顺序，也不会用于填补异常区域。

实际路线为 `grab → zone_1 → grab → zone_2 → FINISH`，不会依次访问航点文件里的全部 A/B/C/D 放置区。

机械臂服务 `success` 仅表示动作序列完成，不证明抓住或放下物体。当前策略允许感知、I2 对齐或抓放结果标为 `uncertain` 后继续；定位失效、关键启动失败、启动所有权冲突及速度发布冲突仍需 `ABORT`。请求发出后须保持底盘静止至 `max_arm_sequence_sec` 保护时长结束，取消 ROS future 不能停止已经下发的舵机动作。

## 目录导览

| 路径 | 内容 |
|---|---|
| `configs/navigation/` | Nav2、航点、定位与外参参数 |
| `configs/manipulation/` | TaskManager 抓放默认配置，保持 fail-closed |
| `launch/` | 比赛、导航、静态 TF 与桥接启动文件 |
| `src/nodes/decision/` | TaskManager、巡检工作流、抓放对齐与任务选择 |
| `src/nodes/navigation/` | 导航客户端、速度仲裁、深度模式与安全门 |
| `docker/d455_perception/` | 容器内 YOLO / AprilTag 与锁定的消息协议 |
| `whz/` | 独立巡检包、模型、音频与运行说明 |
| `arm_new/` | 机械臂 API、服务接口、ROS 包与固定预设 |
| `ros2_plugins/` | Nav2 锥桶代价地图插件 |
| `navi/map/` | 场地地图与地图生成工具 |
| `scripts/` | 启动、部署预检、标定和诊断工具 |
| `tests/` | 不连接执行器的单元与契约测试 |
| `InstanceSegmentation/` | 视觉训练和早期实验资料 |
| `docs/` | 文档导航、运行手册、项目状态与参考资料 |

## 开发与验证

本地先运行离线回归；按改动范围补充 Python、Bash、YAML/XML 和 ROS 构建检查：

```bash
python -m unittest discover -s tests -v
python -m unittest discover -s arm_new/tests -v
git diff --check
```

离线测试不覆盖 D455、Docker/NVIDIA、Foxy 实际图、模型 GPU 推理、音响、底盘或机械臂。部署时固定源码 commit 和镜像 ID，核对 source/build/install 一致性，然后执行无运动启动检查。完整测试证据与尚未验证的边界见[项目状态](docs/project_status_zh.md)。

`main` 是统一交付入口，开发使用短期功能分支和 PR，合并后清理分支，历史用 tags 保留。具体约定见[CONTRIBUTING.md](CONTRIBUTING.md)。
