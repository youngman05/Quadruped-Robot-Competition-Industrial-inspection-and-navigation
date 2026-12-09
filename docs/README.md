# 文档导航

本文档目录只保留当前仓库可执行的说明，并将历史材料与外部资料分开。根目录 [README.md](../README.md) 介绍项目范围和快速入口；[项目状态](project_status_zh.md) 是当前实现与验收边界的唯一状态来源。

## 先读

- [项目状态与交付边界](project_status_zh.md)：当前正式基线、已知限制和现场验收清单。
- [系统架构](architecture.md)：按当前源码整理的模块边界和数据流。
- [贡献与交付约定](../CONTRIBUTING.md)：分支、PR、验证和机器人安全规则。

## 运行手册

- [Jetson 部署](operations/deployment-jetson.md)：Ubuntu、ROS 2 Foxy、RealSense 和容器部署前提。
- [L6 抓放运行手册](operations/pick-place-l6-runbook-zh.md)：无运动预检、授权和现场抓放验收。
- [锥桶避障 L2/L3 验收规程](operations/cone-avoidance-l2-l3-runbook-zh.md)：隔离条件下的感知、代价地图和速度门检查。
- [cuVSLAM 建图验收规程](operations/cuvslam-mapping-runbook-zh.md)：定位、时序和回环验证。

## 参考资料

- [参考资料说明](reference/README.md)：依赖版本、外部资料和生成文件的存放原则。
- [RealSense API 参考](reference/realsense-api.md)：D455 流、内参、对齐和反投影示例。
- [地图说明](../navi/map/README.md)：地图数据、坐标系和 PGM 生成方式。
- [配置说明](../configs/README.md)：ROS、相机、导航和抓放配置入口。

## 历史归档

[archive/](archive/README.md) 只保存帮助理解历史决策的旧文档，不作为当前运行依据。若归档内容与源码或项目状态冲突，以当前源码、启动脚本和项目状态为准。

## 文档规则

- 文档中的命令默认只用于离线检查；会连接机器人、发布速度或调用机械臂的入口必须先阅读对应运行手册。
- 日志、截图、轨迹、模型训练缓存和临时部署脚本不提交到仓库。
- 比赛规则、厂商 SDK 和仪表素材等大体积 PDF 不作为运行依赖，按 [参考资料说明](reference/README.md) 获取受控副本。
