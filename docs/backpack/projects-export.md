# 项目、回放与导出

在控制台「项目」页管理录制数据。XHE 项目可在录制封存后[回放](#playback)，也可按任务批量导出或上传原始 XHE MCAP。V1 项目沿用 LeRobot 数据集和 Training MCAP 导出流程。

## 项目页 {#projects}

层级为 **项目 → 任务 → 录制条目**。每条录制显示帧数、数据量与[质量](#quality)，行尾是「回放」和「删除」。

![项目页](../assets/backpack/project-list-live.webp)

| 位置 | 操作 |
|---|---|
| 页头 | 新建项目、按项目 / 任务名称搜索（不区分大小写，命中处高亮）、按状态筛选 |
| 项目行 | 采集配置、新建任务、编辑（改名 / 上传后端 / 彻底删除） |
| 任务行 | 设为目标（录制都落进这个任务）、导出、编辑（改任务 / 彻底删除任务） |
| 录制条目 | 回放、删除 |

新建项目与任务的字段见[选项目与任务](monitor-record.md#project-task)。

## 回放 {#playback}

用平板或电脑打开背包控制台，进入「项目」，在对应任务下找到录制条目，点击行尾的「回放」。回放读取设备上的源文件，无需下载，也无需先导出 Training MCAP 或 LeRobot 数据集。XHE 项目停录后，等条目通过[封存检查](monitor-record.md#record-stop)再回放。已归档的录制无法在控制台回放，可到之前保存副本的位置查看。手机版界面没有回放入口。

1. 点击「在线播放」。相机画面、位姿和夹爪开合度同步播放，可拖动进度条定位。
2. 点击「录制信息」查看录制时长、帧数、数据量和通道信息。
3. 点击「返回项目」回到项目页。

![旧版控制台回放界面，底部显示播放进度条和录制信息入口](../assets/backpack/playback-live.webp)

!!! warning "回放与预览、导出不能同时进行"
    回放、实时预览和导出共用背包的硬件编解码器。有设备正在使用实时预览，或有导出正在运行时，回放会被拒绝，并提示占用方；相机断开后最多 15 秒内仍视为占用。反过来，回放进行中发起导出也会被拒绝。请在实时监控页点击「关闭推流」，或等待导出结束后重试。

### 质量标记 {#quality}

XHE 项目停录时逐路检查相机，跳帧超限时控制台会显示异常相机及其帧数，见[停录后的封存检查](monitor-record.md#record-stop)。项目页「质量」列汇总每条录制的情况：

| 显示 | 含义 |
|---|---|
| 未发现异常 | 这条是干净的 |
| 统计中 | 还在录制 |
| 未完成统计 / 暂无统计 | 录制失败或较早的录制，没有完整统计 |
| 录制失败 / 录制异常 / Pico 录制故障 | 录制中途出错，或头显在录制中出了故障 |
| 滞后 N / 断 N / 坏 N | 丢帧、设备掉线或坏帧次数 |
| 帧率偏低 … | 列出帧率偏低的相机 |
| 缺少 N 路相机 / N 路相机无帧 / 缺少 N 路传感器 | 本该有的数据路缺失或一帧都没有 |
| 追踪丢失 N 次 / 追踪失效 N ms | 追踪器丢失追踪的次数和累计时长 |

有标记的先回放看一遍，不能用就在项目页删掉；缺路或零帧的录制导出时也会被拦下。

## 导出 {#export}

任务行点「导出」打开「导出任务数据」：

<div class="tc-pair" markdown>

![导出对话框：预检与选录制](../assets/backpack/export-precheck-live.webp)

![导出对话框：去向、格式与上传设置](../assets/backpack/export-options.webp)

</div>

1. **预检**：自动检查任务下的录制，通过显示「预检通过，可导出或上传」；未通过时列出阻塞项，按提示处理后点「重新导出」。
2. **选录制**：勾选本次要处理的录制，表头的复选框可一次全选。不勾选时不能下载、上传、归档或删除。
3. **选去向**：「下载到设备」或「上传到远端」。
4. **选格式**：XHE 项目可选择原始 XHE。需要 LeRobot 或 Training MCAP 的下游应在创建项目时选择 V1。按 MCAP 格式上传时，文件名随格式变化。
5. **开始**：点「下载 …」或「上传 …」。进度依次是 预检 → 转码 → 构建 → 打包 / 上传 → 完成；关掉对话框也会在后台继续。
6. **导出提示**：如有条目开录时双手不在[初始范围](monitor-record.md#initial-pose)内，会提示「N 条录制开录时双手位置不在设定范围内」并列出编号；导出照常完成。

### 下载到设备 {#download}

完成后通过浏览器下载压缩包。XHE 项目可按任务选择多条录制，下载包含原始 `.xhe.mcap` 的 ZIP。也可从历史项目中多选 XHE 录制。

勾选「下载完成后自动删除背包上的数据」可在下载后腾出空间，「删除范围」二选一：

- **原始录制和导出包**（默认）：删掉这批录制的原始文件和刚下载的压缩包。
- **仅原始录制**：保留压缩包，之后还能再次下载。

只有压缩包完整下载到本机后才删除；下载中断不删，重复下载也不会再删一次。删除方式与[归档](#archive)相同，保留记录，之后这批录制不能再回放或重新导出。

### 上传到远端 {#upload}

选一个[上传后端](system.md#upload)（或在下拉框里点「＋ 新建上传后端…」就地新建），可勾选「上传完成后自动归档（删除本地源，只留元数据）」。还没有配置任何后端时，本次使用设备已保存的全局凭据。

- **上传什么**：XHE 项目每条录制上传一个原始 `<录制编号>.xhe.mcap`；V1 项目按所选格式上传 LeRobot 数据集或每条一个 `.train.mcap`。
- **远端目录**：按录制日期分组，路径为 `项目名称 / 前缀-任务名-日期 /`（腾讯云 COS 可在前面加一级桶内路径），同一天的录制持续追加到同一目录。已有旧版上传记录的任务继续用原目录。
- **确认文件清单**：打包完成后弹出「确认本次上传文件」，列出要上传的文件个数、总大小和文件列表，点「确认上传」才开始传输。等待确认期间关掉对话框，再打开仍可确认。
- **进度**：显示当前组与文件序号、已传字节、上传速度、当前组预计剩余时间，重试时显示第几次尝试。支持多条录制边导出边上传，失败时自动重试，S3 可断点续传。LeRobot 数据集的元信息最后提交，中途失败时远端仍是上一批的完整状态。
- **续传同一数据集**：视频编码须与远端已有数据一致。

| 后端 | 支持的格式 |
|---|---|
| ModelScope | LeRobot 数据集、MCAP；自动建仓库 `账号名/项目名称`，可选私有（推荐）或公开 |
| S3 对象存储 | LeRobot 数据集、MCAP |
| 腾讯云 COS | LeRobot 数据集、MCAP |
| FTP / FTPS、NFS 网络存储 | LeRobot 数据集、MCAP |
| STS | 仅 MCAP |

表中「MCAP」在 XHE 项目里指原始 `.xhe.mcap`，在 V1 项目里指 `.train.mcap`。XHE 项目只上传 MCAP。

**发布到 ModelScope** 就是选 ModelScope 后端上传，没有单独的发布按钮。私有或公开只在首次建仓库时生效，之后改设置不影响已有仓库。公开发布无法从设备上撤回，需要到 ModelScope 网页控制台处理。

## 导出格式 {#formats}

V1 项目可分别导出 LeRobot 或 Training MCAP。XHE 项目直接生成 `.xhe.mcap`，默认不生成 `.train.mcap`。XHE 保留各路相机及传感器的原生帧率和全部传感器读数（触觉 60 fps）。其中 IMU 读数来自夹爪。文件记录 USB 相机采集时间、设备和版本信息，并提供用于去畸变的相机内参。可用 Foxglove 直接打开。

### LeRobot 数据集 {#lerobot}

标准 LeRobotDataset v3.0，30fps，包含 `meta/`、`data/`、`videos/`。目录结构与读取方法见 [LeRobotDataset v3.0 官方文档](https://huggingface.co/docs/lerobot/lerobot-dataset-v3)。

| 采集模式 | `robot_type` | 视频路数 | 状态 / 动作维度 |
|---|---|---|---|
| 双爪 | `bi_taccap_gripper` | 6 | 20 |
| 双爪 + 头显双目 | `xtac_umi_g1` | 8 | 29 |
| 双爪 + 头显右单目 | `xtac_umi_g1` | 7 | 29 |

另附 `meta/taccap_extrinsics.json`（追踪器外参）与 `meta/xumi_collection_devices.json`（每条数据由哪套设备采集、由哪个版本导出）。

- **位姿原点**：状态与动作里的头显、左右 TCP 位姿以每条开录时的头显为原点，见[坐标系 · 导出数据的原点](../common/coordinates.md#episode-origin)。
- **6-D 旋转 `r1..r6`**：与 PC 版同一取法，按列取旋转矩阵 R（世界 ← 本体）的前两列，`r1..r3` 为本体 X 轴、`r4..r6` 为本体 Y 轴，第三列为二者叉积，见[每帧记录内容](../pc/recording.md#53)。这里的「世界」是上一条说的开录头显原点系（「双爪」模式为录制时的世界系）。左手 TCP 在 `mirrored-v1` 下绕自身 X 轴转了 180°，相比同轴约定 `r4..r6` 整体反号、`r1..r3` 不变。
- **数据集级声明**：`meta/info.json` 写明 `tcp_frame_convention`（当前为 `mirrored-v1`，左手 TCP 是右手约定绕自身 X 轴转 180°）和 `headset_mount`（`head` / `neck`）。一个数据集只能有一种佩戴方式，混在一起导出会报错。
- **追踪器置信度 `observation.tracker_confidence`**：逐帧 2 维（`left_tracker.confidence`、`right_tracker.confidence`），取这一帧位姿所用的那条追踪器样本自带的置信度，不计入状态与动作。导出不会因此改写或剔除轨迹，是否掩掉不可信的帧由训练侧决定。

    | 值 | 含义 |
    |---|---|
    | 0 | 在头显视野内、静止，位置可信 |
    | 1 | 正常追踪 |
    | 2 | 出了头显视野，只有方向、没有位置，这一帧的 TCP 位姿不可信 |
    | 3、4 | 设备判定追踪异常 |
    | `-1` | 未知：录制时头显应用没有上报置信度 |

- **和 0.4.3 及更早的导出不能混用**：位姿原点、左手 TCP 约定都变了，合并新旧数据前按上面两个字段区分。

### MCAP {#mcap}

V1 项目在导出对话框选「V1 训练 MCAP」（也可在新建项目时设为默认导出格式）：以左腕相机为参考，按训练时间轴导出每条录制。每条录制一个 `<录制编号>.train.mcap`，与 [LeRobot 数据集](#lerobot)同源，只是换了封装，可直接用 Foxglove 打开。XHE 项目不走这条路径，见 [XHE 数据格式](xhe-format.md)。

#### 时间轴 {#mcap-timeline}

- **训练网格**：取左腕鱼眼每一帧的真实时刻作为网格（名义 30fps），只保留各路数据时间都覆盖的那一段，并去掉第一帧。网格不是严格等间隔的。
- **训练行与图像**：每个网格点一条，`log_time` 与 `publish_time` 都等于网格时刻。
- **传感器**：夹爪编码器、IMU、头显与追踪器位姿等照搬原始录制，保留原生频率和原始时间戳，不重采样。
- **网格 → 源帧**：每个网格点选中了各路的哪一帧（含原始帧号），记录在 `episode` 元数据的 `training_alignment_v1` 与 `training_alignment_selection_v1`。

#### 话题 {#mcap-topics}

| 话题 | 消息类型 | 编码 | 说明 |
|---|---|---|---|
| `/train/state` | `taccap.train.State` | JSON | 每个网格点的观测状态，与 LeRobot 的 `observation.state` 逐元素相同 |
| `/train/action` | `taccap.train.Action` | JSON | 动作，与 LeRobot 的 `action` 相同（`action[i]` = `state[i+1]`） |
| `/train/tracker_confidence` | `taccap.train.TrackerConfidence` | JSON | 左右追踪器置信度，取值同 [LeRobot 的 `observation.tracker_confidence`](#lerobot) |
| `/camera/{left,right}/{fisheye,tactile_1,tactile_2}/<编码>` | `foxglove.CompressedVideo`（H.264 / H.265）或 `foxglove.CompressedImage`（MJPEG） | protobuf | 腕部鱼眼、左指 / 右指视触觉，每个网格点一帧 |
| `/camera/head/{left,right}/<编码>` | 同上 | protobuf | 头显画面：「双爪 + 头显双目」两路，「双爪 + 头显右单目」只有 `right` |
| `/mcu/{left,right}/encoder` | `taccap.mcu.Encoder` | JSON | 夹爪开合：`position_rad`（rad）、`velocity_rad_s`（rad/s）、`opening`（0–1 归一化开合度）、`timestamp_us`（设备时钟，µs） |
| `/mcu/{left,right}/imu` | `taccap.mcu.Imu` | JSON | 夹爪 IMU：`accel_mg`（mg）、`gyro_cdps`（0.01°/s）、`mag_cut`（0.01µT）、`temp_cc`（0.01°C） |
| `/pico/pose` | `taccap.pico.Pose` | JSON | 头显与追踪器的原始位姿 |
| `/pico/head/pose`、`/pico/{left,right}/ee/pose` | `foxglove.PoseInFrame` | JSON | 供 Foxglove 显示的头显与左右末端位姿 |
| `/tf` | `foxglove.FrameTransforms` | JSON | 供 Foxglove 显示的坐标变换 |
| `/events/device_status`、`/events/device_connection` | — | JSON | 设备状态与连接事件 |
| `/events/operator_tag`、`/events/subtask_state` | — | JSON | 按键标记与子任务事件 |

- `<编码>` 是 `h264`、`h265` 或 `mjpeg`，由项目的导出视频编码决定；视频直接复用转码结果，不再二次编码。
- 相机路数与 LeRobot 相同：「双爪」6 路，「双爪 + 头显双目」8 路，「双爪 + 头显右单目」7 路。
- 状态与动作每条消息同时给出两种写法：按部位嵌套（`left_tcp{x,y,z,r1..r6}`、`left_gripper.pos`、`right_tcp`、`right_gripper.pos`，头显模式另有 `head{…}`）与扁平数组 `values[]`（顺序同 LeRobot）。位姿原点与 6-D 旋转约定同 [LeRobot 数据集](#lerobot)。
- 文件不压缩，不含 `/tf_static` 和附件。

#### 元数据记录 {#mcap-metadata}

| 名称 | 主要内容 |
|---|---|
| `xense_train_mcap` | `format_version`（`1`）、`nominal_encoder_fps`（`30`）、`timing`（`reference_camera_timestamps`）、`rows`、`state_dim`、`robot_type`、`tcp_frame_convention`、`headset_mount`、`dimension_names`（逗号分隔的维度名）、`state_action_mapping` |
| `episode` | 录制本身的信息：`episode_id`、`project_id`、`task_id`、`task_name`、`prompt`（语言指令）、`capture_mode`、`started_at_ms`、左右夹爪行程标定、相机标定、采集设备与版本、网格对齐表等 |
| `xumi_lerobot_episode` | `xumi_collection_devices`（采集设备）与 `taccap_extrinsics`（追踪器外参），同 LeRobot 的 `meta/` 附带文件 |
| `xense_lerobot_video_stats` | 各路视频的帧数统计（有则写） |

#### 与原始记录的区别 {#mcap-vs-raw}

| | 原始记录 | 导出的 `.train.mcap` |
|---|---|---|
| 在哪 | 背包数据盘；可在工程模式下[按单条下载](#raw-mcap) | 下载或上传到远端 |
| 频率 | 各路按设备原生频率：视触觉 120fps，腕部鱼眼 30fps，夹爪开合与 IMU 100Hz | 图像与状态 / 动作对齐到左腕鱼眼的帧时刻（名义 30fps）；传感器保留原生频率 |
| 图像 | 原始画面，未矫正 | 按项目设置矫正后的画面 |

#### 压缩包结构 {#mcap-zip}

下载的 ZIP 只打包不压缩，路径为 `<项目名称>/<前缀>-<任务名>-<YYMMDD>/<录制编号>.train.mcap`：前缀「双爪」为 `taccap-g1`，两种头显模式为 `xtac-umi-g1`；日期为录制开始时的北京时间，同一任务跨天会分成多个目录。

## 下载原始录制 {#raw-mcap}

XHE 项目可通过[任务导出](#export)下载 ZIP 或上传原始 `.xhe.mcap`，文件内容与读取方法见 [XHE 数据格式](xhe-format.md)。以下工程模式步骤用于下载旧版 V1 的单条原始录制，供技术支持或数据分析使用。

1. 在技术支持指导下开启工程模式；普通模式不显示此入口。
2. 在「项目」页找到目标录制，点「导出原始 MCAP」，浏览器直接下载该条的 `.mcap` 文件（电脑、手机均可）。

- 只有已就绪，或已上传且仍保留本地源文件的录制可以下载；已归档的不行，需要保留原始文件请在[归档](#archive)前下载。
- 下载的是设备上的原件，不转码、不矫正、不做 30Hz 重采样，和任务导出的 `.train.mcap` 不同。

## 归档 {#archive}

归档会**删掉设备上的原始文件，只保留记录**，用来腾出空间；归档后不能再回放、重新导出或下载原始 MCAP。

在导出对话框勾选录制后点「归档」，或上传时勾选「上传完成后自动归档」。确认时会按录制是否已上传、是否已下载分开提示，从未上传或下载过的录制需要最后再确认一次。

## 删除 {#delete}

- **单条**：录制行点「删除」，连同文件一起删除，不可恢复。
- **多条**：在导出对话框勾选后点「彻底删除」。和归档不同，删除连记录一起去掉；已上传到远端的副本不受影响。
- **整个项目或任务**：编辑菜单里「彻底删除」，需要输入名称确认。
