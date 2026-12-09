# 协作与交付约定

`main` 维护统一的正式整合基线。新功能和修复从最新 `main` 创建短期分支，通过 PR 合并；不在 `main` 上直接开发或强制推送。项目完成后通常只需保留 `main` 和仍在维护的分支，历史实验及发布版本用 tags 留存。

## 开发流程

1. 确认工作目录无待保全改动，再获取最新主线并创建分支。

   ```bash
   git fetch origin --prune
   git switch main
   git pull --ff-only
   git switch -c codex/fix-description
   ```

   若 `main` 已被其他 worktree 使用，使用独立 worktree；不要强制重置、覆盖未提交内容或删除仍有工作的目录。

2. 在开发机修改代码、配置与相关文档。Jetson 用于部署和硬件验证；必须在 Jetson 临时修复时，把差异带回分支并核对安装副本。
3. 执行相关离线回归与静态检查。提交前检查具体文件，避免 `git add .` 带入日志、凭据或实验输出。

   ```bash
   python -m unittest discover -s tests -v
   python -m unittest discover -s arm_new/tests -v
   git diff --check
   git status --short
   git add <明确的文件路径>
   git commit -m "fix: describe the resulting behavior"
   git push -u origin HEAD
   ```

4. 创建 PR，描述问题、行为变化、验证结果和硬件验证边界。代码离线通过可以合并为软件基线；未经实测的功能必须在文档中标明，不能写成整机已验收。
5. 合并后获取 `main`，确认成果可达，再删除已合并的远端和本地临时分支。仍有独有成果的分支应先审查或建立归档 tag，不能仅因名称过旧而删除。

## 分支与历史

- 分支只承担正在进行的工作，例如 `codex/fix-depth-mode`、`feature/inspection`。
- 发布版本用有说明的 tag；旧实验可用 `archive/<日期>/<主题>` tag 指向原提交。
- 不把所有实验线机械合并：保留经验证的正式实现，替代方案通过历史索引说明用途与状态。
- 删除分支前核对独有提交、未提交文件、worktree 归属和回滚点。tag 只能保存已提交内容，不能保护未跟踪文件。
- `task_plan.md` / `findings.md` / `progress.md` 按项目记忆规则维护；日志与任务完成状态不能替代代码和实测证据。

## 验证和部署

测试按能力逐级执行：离线单元/契约测试 → Jetson/Foxy 构建与依赖检查 → 无执行器或无运动启动检查 → 现场监督的单段测试 → 完整 L6。跳过的层级须明确记录。

正式部署固定源码 commit、镜像 ID、模型和现场配置，使用与源码匹配的新 `build/install/log`。至少核对 `quadruped_robot_competition`、`whz`、`arm_new_interfaces` 和 `arm_new_ros` 的安装来源。`colcon build` 成功不证明旧安装文件已更新。

部署环境检查入口是 `scripts/tools/check_jetson_env.sh`。抓放配置、预检与启动步骤以[L6 手册](docs/operations/pick-place-l6-runbook-zh.md)为准。网络或认证不可用时可用 Git bundle 同步已提交历史，并核对 commit；不得把凭据写入仓库。

感知修改应验证稳定字段、多帧投票和 `audio_played`，不要把单帧原始颜色直接当任务结论。导航修改应检查 TF、时间戳、QoS、唯一速度发布者和故障时的零速行为。

## 机器人安全规范

没有现场安全确认前，不发布非零 `/cmd_vel`，不发导航目标或机械臂动作。Lite3 运动测试前必须确认：

- 有人现场看护，急停或手动接管可用。
- 场地空旷，机器人、机械臂、电源和传感器连接状态已确认。
- 只读状态 topic 正常；第一条控制命令只能是零速度。
- 当前测试已获得授权，控制进程及速度发布者的所有权明确。

机械臂配置文件的 `enable_motion` 保持 `false`，运动由专用入口和显式授权解锁。ROS future 超时或取消不能视为舵机已停止；已发请求后底盘需保持静止至保护时长结束，物理急停/断能能力须在现场验证。

实测记录应包含源码和镜像版本、参数、动作范围、结果、停止原因与日志路径。硬件验证失败后，先修正根因，再决定下一次测试范围；不自动重跑完整任务。

## 提交内容

不提交凭据、现场日志、rosbag、视频、构建目录或新产生的大型数据集。仓库已包含的必要模型与音频属于运行资源；更新时说明来源、用途、版本或哈希，避免引入重复副本。通用实验输出保留在本地或独立归档，README 只索引正式运行入口。
