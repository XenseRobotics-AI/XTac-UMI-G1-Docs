# XHE 数据格式 {#xhe}

XHE（Xense Human-Experience）是 Collector 0.5.0 起的默认录制格式：每条录制在录制时直接写成一个 `.xhe.mcap` 文件，只含原始层，即如实记录设备给出的数据，不对齐、不推算。本页是 XTac UMI G1（UMI 夹爪）原始层的完整定义，依据 XHE 规格 0.2；与 V1 项目导出的 LeRobot / Training MCAP 的区别见[项目、回放与导出](projects-export.md)。

- **怎么拿到**：在[任务导出](projects-export.md#export)里下载 ZIP 或上传到远端。
- **范围**：本页只覆盖采集端写出的原始层。TCP 位姿、开合度、30Hz 对齐等派生量不在文件里，按[常用换算](#derive)自行计算。

## 1. 文件约定 {#file}

| 项目 | 约定 |
|---|---|
| 一集一个文件 | 一次录制（开始到停止）一个 MCAP，录制时直接写出，不经其他格式 |
| 只记原始数据 | 设备报什么记什么。唯一的变换是把头显 SDK 的坐标轴换到 `world`；不算 TCP 位姿、不算开合度、不做对齐 |
| 原生频率 | 相机 30 fps、视触觉 60 fps、夹爪与 IMU 100Hz、位姿按头显上报频率；一个样本一条消息，不丢、不补、不重采样，通道元数据 `time_mapping: native` |
| 消息编码 | 一律 protobuf，一个话题只有一种类型。有 [Foxglove 标准类型](https://docs.foxglove.dev/docs/visualization/message-schemas/introduction)的用标准类型，其余用 `xhe.*`（见[第 5 节](#messages)）；消息定义随文件存在 MCAP schema 记录里 |
| 视频 | H.264 或 H.265，码流原样，一条消息一帧，无 B 帧；每路首帧是带参数集的关键帧（IDR），之后每隔固定帧数一个，两个关键帧相隔不超过 2 秒。Collector 0.5.0 为 2 秒：30 fps 相机每 60 帧，60 fps 视触觉每 120 帧 |
| 压缩 | 文件整体不压缩 |
| 层 | 每个通道的元数据都有 `layer`，XHE 录制里全部是 `raw` |
| 缺失值 | 设备没报的字段不设（proto3 `optional`，读取时查 presence）；整条样本缺失就没有那条消息。不用 0、-1、NaN 占位 |

## 2. Profile {#profile}

一条录制用了哪些设备写在元数据 `xhe.schema` 的 `profile` 里，它决定这条录制必须有哪些话题。XTac UMI G1 对应产品名 `xtac-umi-g1`，同步方式一律为软同步（`soft`）。

| 控制台采集模式 | `profile` | Collector 0.5.0 写入的名字 | 组成 |
|---|---|---|---|
| 双爪 | `umi` | `umi.dual` | 2 只夹爪，每只 1 路腕部鱼眼 + 2 路视触觉 + 编码器 + IMU；追踪器由头显定位，不录头显相机 |
| 双爪 + 头显双目 | `umi.pico-stereo` | `umi.dual.head-stereo` | `umi` + 头显双目（每眼 1280×960）+ 头显位姿 |
| 双爪 + 头显右单目 | `umi.pico-mono` | `umi.dual.head-mono` | `umi` + 头显右目（1920×1440）+ 头显位姿 |

## 3. 话题 {#topics}

命名规则为 `/<模态>/<位置>/<部件>/<流>`。`{left,right}` 表示左右各一个话题，「必有」「可选」按 profile 给出，「—」表示该 profile 没有这个话题。三种 profile 的必有话题分别为 37（`umi`）、50（`umi.pico-stereo`）、47（`umi.pico-mono`）个。

**相机与视触觉**

| 话题 | 消息类型 | `umi` | `pico-stereo` | `pico-mono` | 频率 | 说明 |
|---|---|---|---|---|---|---|
| `/camera/{left,right}/wrist/video` | `foxglove.CompressedVideo` | 必有 | 必有 | 必有 | 30 fps | 腕部鱼眼，未矫正；640×480 或 1920×1080，按项目设置 |
| `/camera/head/{left,right}/video` | `foxglove.CompressedVideo` | — | 必有 | — | 30 fps | 头显双目鱼眼，每眼 1280×960 |
| `/camera/head/video` | `foxglove.CompressedVideo` | — | — | 必有 | 30 fps | 头显右目鱼眼，1920×1440 |
| 每路相机的 `…/calibration` | `foxglove.CameraCalibration` | 必有 | 必有 | 必有 | 每集 1 条 | 内参，见[相机内参](#calibration) |
| 每路相机的 `…/timing` | `xhe.CameraTiming` | 必有 | 必有 | 必有 | 与视频逐帧对应 | 逐帧时序，见[逐帧时序](#timing) |
| 每路相机的 `…/image` | `foxglove.RawImage` / `foxglove.CompressedImage` | 可选 | 可选 | 可选 | 同视频 | 代替 `…/video` 存非压缩帧或逐帧 JPEG，用哪种见 `xhe.capture.streams` |
| `/tactile/{left,right}/{finger_left,finger_right}/video` | `foxglove.CompressedVideo` | 必有 | 必有 | 必有 | 60 fps | 视触觉图像，采集端已矫正并校色，默认 700×400 |
| 每路视触觉的 `…/timing` | `xhe.CameraTiming` | 必有 | 必有 | 必有 | 60 fps | 逐帧时序 |
| 每路视触觉的 `…/image` | `foxglove.RawImage` / `foxglove.CompressedImage` | 可选 | 可选 | 可选 | 60 fps | 同上 |

**位姿与运动**

| 话题 | 消息类型 | `umi` | `pico-stereo` | `pico-mono` | 频率 | 说明 |
|---|---|---|---|---|---|---|
| `/pose/{left,right}/tracker` | `foxglove.PoseInFrame` | 必有 | 必有 | 必有 | 原生 | 夹爪上追踪器本体的位姿，父系 `world`，子系 `{left,right}_tracker`；不是 TCP |
| `/pose/{left,right}/tracker/tracking` | `xhe.TrackingState` | 必有 | 必有 | 必有 | 同位姿 | 每个位姿样本的跟踪状态，追踪器置信度 0–4 保留在 `device_confidence` |
| `/pose/head` | `foxglove.PoseInFrame` | — | 必有 | 必有 | 原生 | 头显位姿，父系 `world`，子系 `head` |
| `/pose/head/tracking` | `xhe.TrackingState` | — | 必有 | 必有 | 同位姿 | 头显位姿的跟踪状态 |
| `/pose/head_<source>` | `foxglove.PoseInFrame` | 可选 | 可选 | 可选 | 原生 | 同一量的其他来源 |
| `/velocity/{left,right}/tracker` | `xhe.Twist` | 必有 | 必有 | 必有 | 原生 | 追踪器线速度与角速度，头显 SDK 原值，`frame_id = world` |
| `/velocity/head` | `xhe.Twist` | — | 必有 | 必有 | 原生 | 头显速度 |
| `/acceleration/{left,right}/tracker` | `xhe.Accel` | 必有 | 必有 | 必有 | 原生 | 追踪器线加速度与角加速度，头显 SDK 原值 |
| `/acceleration/head` | `xhe.Accel` | — | 必有 | 必有 | 原生 | 头显加速度 |
| `/tf_static` | `foxglove.FrameTransforms` | 必有 | 必有 | 必有 | 每集 1 条 | 全部固定外参，见[静态变换](#tf) |

速度与加速度按设备读数原样记录，设备静止时的 0 也是真实读数。

**夹爪**

| 话题 | 消息类型 | `umi` | `pico-stereo` | `pico-mono` | 频率 | 说明 |
|---|---|---|---|---|---|---|
| `/gripper/{left,right}/state` | `foxglove.JointStates` | 必有 | 必有 | 必有 | 100Hz | 编码器读数：一个关节 `{left,right}_gripper`，`position`（rad）与 `velocity`（rad/s）为实测值 |
| `/imu/{left,right}/gripper` | `xhe.Imu` | 必有 | 必有 | 必有 | 100Hz | 夹爪 IMU，`frame_id = {left,right}_gripper_imu` |

**设备伴随话题**：每个设备报时钟或计数的流都有一个 `<话题>/device`（`xhe.DeviceStamp`），与原话题逐条对应、时间戳相同。

| 话题 | `umi` | `pico-stereo` | `pico-mono` |
|---|---|---|---|
| `/gripper/{left,right}/state/device`、`/imu/{left,right}/gripper/device` | 必有 | 必有 | 必有 |
| `/pose/{left,right}/tracker/device`、`/velocity/{left,right}/tracker/device`、`/acceleration/{left,right}/tracker/device` | 必有 | 必有 | 必有 |
| `/pose/head/device`、`/velocity/head/device`、`/acceleration/head/device` | — | 必有 | 必有 |

**其他可选话题**

| 话题 | 消息类型 | 频率 | 说明 |
|---|---|---|---|
| `/devices/status` | `xhe.DeviceStatus` | 变化时 | 各设备的连接与电量 |
| `/events/operator` | `xhe.Event` | 稀疏 | 操作员标记（如夹爪按键 `subtask_start`）；目前的录制里没有 |
| `/time/clock/<domain>` | `xhe.ClockPair` | 1–30Hz | 原始对时样本 |
| `/audio/head` | `foxglove.RawAudio` | 分块 | 原始 PCM，设备提供时才有 |

### 相机内参 {#calibration}

- **模型**：一律 `kannala_brandt`（OpenCV fisheye：fx、fy、cx、cy、k1–k4），对应该相机的采集分辨率，Foxglove 与 OpenCV 可直接去畸变。
- **腕部**：取夹爪里与采集分辨率对应的标定（640×480 与 1920×1080 分开存，不互相换算）。夹爪没有该分辨率的标定时，这一侧没有 `…/calibration`，并在 `xhe.devices` 的 `unavailable` 中注明。
- **头显**：头显上报 PICO equiDis62 模型，采集端在画面覆盖的视场内拟合成 `kannala_brandt`；上报的模型、系数与拟合误差保留在通道元数据 `reported_distortion_model`、`reported_distortion_coefficients`、`kannala_brandt_refit` 中，原厂文件作为附件。
- **视触觉**：图像已矫正，没有 `…/calibration`。

### 逐帧时序 {#timing}

`…/timing` 与视频逐帧一一对应：腕部相机与视触觉给出原始帧号、由 UVC 时间戳换算到主机时钟的采集时刻、主机出队时刻和 UVC 原值；头显相机只有帧号。

## 4. 坐标系与静态变换 {#frames}

| 坐标系 | 含义 |
|---|---|
| `world` | 每条录制自己的世界系，Z 轴向上、右手系；即追踪系统的会话世界系（XTac UMI XR 启动时冻结，见[坐标系](../common/coordinates.md)）。不同录制的 `world` 不保证相同 |
| `head` | 头显位姿的子系 |
| `{left,right}_tracker` | 夹爪上追踪器的本体系 |
| `{left,right}_tcp` | 夹爪末端（TCP） |
| `{left,right}_gripper_imu` | 夹爪 IMU 的传感器系，轴向按传感器原样 |
| `<相机>_optical` | 相机光学系：X 右、Y 下、Z 前；`<相机>` 为话题中位置与部件以 `_` 相连，如 `left_wrist_optical`、`head_left_optical`、`head_optical` |

<span id="tf"></span>
`/tf_static` 在录制开始时写一条，含以下变换（`T_parent_child`，米，四元数 x、y、z、w）：

| 父系 → 子系 | `umi` | `pico-stereo` | `pico-mono` | 来源 |
|---|---|---|---|---|
| `{left,right}_tracker` → `{left,right}_tcp` | 必有 | 必有 | 必有 | 每台夹爪的追踪器到 TCP 标定，录制开始时所用的值 |
| `{left,right}_tcp` → `{left,right}_wrist_optical` | 必有 | 必有 | 必有 | 夹爪模型的设计值（[XTac-UMI-Description](https://github.com/XenseRobotics-AI/XTac-UMI-Description)），不是逐台标定 |
| `head` → `head_{left,right}_optical` | — | 必有 | — | 头显上报的相机外参，换算到 `head` 系 |
| `head` → `head_optical` | — | — | 必有 | 同上 |

## 5. 消息定义 {#messages}

**Foxglove 标准类型**：`CompressedVideo`、`CameraCalibration`、`RawImage`、`CompressedImage`、`PoseInFrame`、`FrameTransforms`、`JointStates`、`RawAudio`，字段见 [Foxglove 文档](https://docs.foxglove.dev/docs/visualization/message-schemas/introduction)。

**`xhe.*` 自定义类型**（`optional` 字段可能不设，读取时查 presence）：

`xhe.CameraTiming`：一路相机或视触觉的逐帧时序，与图像消息一一对应。

| 号 | 字段 | 类型 | 说明 |
|---|---|---|---|
| 1 | `timestamp` | Timestamp | 等于对应图像的时间戳 |
| 2 | `frame_index` | optional uint64 | 源帧在本路原始录制中的序号，从 0 起 |
| 3 | `capture_time` | optional Timestamp | 源帧的采集时刻（主机时钟，由设备时间换算）；没有设备时间时不设 |
| 4 | `receive_time` | optional Timestamp | 主机收到（出队）源帧的时刻 |
| 5 | `device_time` | optional uint64 | 设备原始时钟（UVC PTS，会回绕）；时钟与单位见通道元数据 `device_clock` |
| 6 | `repeated` | optional bool | 本帧重复上一帧的源帧（仅重定时的通道） |
| 7 | `trigger_index` | optional uint64 | 硬件触发序号；UMI 的相机没有硬件触发，不设 |
| 8 | `exposure_us` | optional uint32 | 设备上报的曝光时间（µs） |

`xhe.TrackingState`：一个跟踪本体的跟踪状态，与位姿消息一一对应。

| 号 | 字段 | 类型 | 说明 |
|---|---|---|---|
| 1 | `timestamp` | Timestamp | 等于对应位姿的时间戳 |
| 2 | `child_frame_id` | string | 被跟踪的本体 |
| 3 | `state` | optional State | `TRACKING`（1，位姿有效）、`LIMITED`（2，降级）、`LOST`（3）、`INITIALIZING`（4）；由通道元数据 `state_map` 从设备码换算 |
| 4 | `valid` | optional bool | 设备上报的有效位 |
| 5 | `quality` | optional double | 设备上报的质量分，0–1 |
| 6 | `device_status` | optional int32 | 设备原生状态码 |
| 7 | `device_confidence` | optional int32 | 设备原生置信度（PICO 追踪器 0–4） |

`xhe.DeviceStamp`：设备对一个样本的上报，用于时间溯源，与原话题逐条对应。

| 号 | 字段 | 类型 | 说明 |
|---|---|---|---|
| 1 | `timestamp` | Timestamp | 等于配对消息的时间戳 |
| 2 | `receive_time` | optional Timestamp | 主机收到时刻 |
| 3 | `device_time` | optional uint64 | 设备原始时钟；时钟与单位见通道元数据 `device_clock` |
| 4 | `sequence` | optional uint64 | 设备样本计数 |
| 5 | `flags` | optional uint32 | 设备上报的状态位；含义见通道元数据 `flags` |
| 6 | `query_begin_time` | optional uint64 | 查询型设备（PICO SDK）的查询窗口起点；时钟见通道元数据 `query_clock` |
| 7 | `query_end_time` | optional uint64 | 查询窗口终点 |

`xhe.Imu`：传感器坐标系 `frame_id` 下的惯性测量，字段名沿用 ROS `sensor_msgs/Imu`。

| 号 | 字段 | 类型 | 说明 |
|---|---|---|---|
| 1 | `timestamp` | Timestamp | 采样时刻 |
| 2 | `frame_id` | string | 传感器坐标系 |
| 3 | `linear_acceleration` | optional Vector3 | m/s² |
| 4 | `angular_velocity` | optional Vector3 | rad/s |
| 5 | `magnetic_field` | optional Vector3 | T |
| 6 | `temperature` | optional double | °C |
| 7 | `linear_acceleration_raw` | optional Vector3i | 设备原始计数 |
| 8 | `angular_velocity_raw` | optional Vector3i | 同上 |
| 9 | `magnetic_field_raw` | optional Vector3i | 同上 |
| 10 | `temperature_raw` | optional sint32 | 同上 |

计数到物理量的系数见通道元数据（`accel_scale`、`gyro_scale` 等），物理量 = 原始计数 × 系数。

`xhe.Twist` / `xhe.Accel`：本体 `child_frame_id` 在 `frame_id` 系下表达的速度 / 加速度（`frame_id = world` 即世界系下的量）。

| 号 | 字段 | 类型 | 说明 |
|---|---|---|---|
| 1 | `timestamp` | Timestamp | 采样时刻 |
| 2 | `frame_id` | string | 表达所用的坐标系 |
| 3 | `child_frame_id` | string | 运动的本体 |
| 4 | `linear` | optional Vector3 | Twist：m/s；Accel：m/s² |
| 5 | `angular` | optional Vector3 | Twist：rad/s；Accel：rad/s² |

`xhe.Event`：离散事件。

| 号 | 字段 | 类型 | 说明 |
|---|---|---|---|
| 1 | `timestamp` | Timestamp | 事件时刻 |
| 2 | `kind` | string | `subtask_start` 或 `operator_tag` |
| 3 | `source` | optional string | 来源，如 `gripper_button`、`ui` |
| 4 | `label` | optional string | 标签 |
| 5 | `metadata` | repeated KeyValuePair | 其余内容（`subtask_id`、`sequence`、`side`、`key_id` 等） |

`xhe.DeviceStatus`：设备的慢变状态，变化时写一条。

| 号 | 字段 | 类型 | 说明 |
|---|---|---|---|
| 1 | `timestamp` | Timestamp | 变化时刻 |
| 2 | `device_id` | string | 对应 `xhe.devices` 中的设备 |
| 3 | `connected` | optional bool | 是否连接 |
| 4 | `battery_level` | optional int32 | 设备原生电量值 |

`xhe.ClockPair`：一次原始对时样本，主机单调时钟对另一个时钟域。

| 号 | 字段 | 类型 | 说明 |
|---|---|---|---|
| 1 | `monotonic_ns` | uint64 | 主机单调时钟 |
| 2 | `reference_ns` | uint64 | 对方时钟 |
| 3 | `domain` | string | 时钟种类：`utc`、`device` 等 |
| 4 | `source` | string | 产生这对样本的设备或协议 |

`xhe.Vector3i`：`x`、`y`、`z`，均为 sint32。

## 6. 元数据记录 {#metadata}

MCAP 的 Metadata 记录只存字符串，结构化的值存成 JSON 字符串（下表标「JSON」）。采集端写五条记录：

`xhe.schema`（采集时写，之后不改）

| 键 | 必填 | 说明 |
|---|---|---|
| `version` | 是 | 规格版本 |
| `profile` | 是 | 见[第 2 节](#profile) |
| `product` | 否 | 产品名 `xtac-umi-g1`；不写时由 profile 推出 |

`xhe.episode`

| 键 | 必填 | 说明 |
|---|---|---|
| `episode_id` | 是 | 这次录制的唯一 ID |
| `collector_device_id` | 是 | 录制它的采集单元，等于 `xhe.devices` 中 `host` 条目的 `device_id`（主机烧录的产品序列号） |
| `project_id`、`task_id` | 是 | 所属项目与任务 |
| `started_at_ns`、`duration_ns` | 是 | 开始时刻（Unix 纳秒）与时长 |
| `task_name`、`prompt`、`operator_id`、`scene_id`、`success`、`primary_hand`、`quality_score`、`contact_frac_left`、`contact_frac_right` | 否 | 任务名、指令、匿名采集员 ID 等 |

`xhe.capture`

| 键 | 必填 | 说明 |
|---|---|---|
| `capture_mode` | 是 | 采集模式 |
| `sync_mode` | 是 | UMI 为 `soft`：各路按自己的时钟采、按时间对齐，偏差不在文件里修正 |
| `streams` | 是 | JSON：每路的分辨率、帧率、编码、容器（`video` / `image`） |
| `settings_fingerprint` | 是 | 采集设置的指纹 |
| `headset_mount`、`export_quality` | 否 | 头显佩戴方式、导出质量 |

`xhe.devices`

| 键 | 必填 | 说明 |
|---|---|---|
| `devices` | 是 | JSON 列表，每台参与采集的设备一条，内容为录制开始时设备的上报 |

每条设备的字段：`device_id`（必填，序列号；通道元数据的 `device_id` 指向它）、`kind`（必填：`host`、`gripper`、`tracker`、`headset`、`camera`、`tactile_sensor`）、`model`（必填）、`serial_number`（必填）、`firmware`（必填，JSON：名称 → 版本）、`software`（JSON）、`position`、`parent`、`vendor`、`hardware_version`、`identity`（JSON）、`bus`（JSON）、`unavailable`（设备报不出的必填项）。

- **UMI 每条录制必须列出**：主机 1、夹爪 2、腕部相机 2、视触觉 4、头显 1、追踪器 2。
- **固件至少包括**：主机 `system_image`、`bsp`；夹爪 `gripper`（如 1.3.1.0）；相机与视触觉 `usb_release`（USB 描述符的 bcdDevice）；头显 `system`、`pui`。
- **软件至少包括**：主机 `collector`、`collector_commit`、`taccap_core`、`os`、`kernel`、`rockchip_mpp`、`rga`；头显 `capture_app`。

`xhe.calibration`（录制开始时冻结，为设备当时使用的值）

| 键 | 必填 | 说明 |
|---|---|---|
| `grippers` | 是 | JSON：每侧 `{side, gripper_open_rad, gripper_closed_rad, source, calibrated_at}`；`gripper_open_rad` 为从闭合到全开的编码器行程 |
| `tracker_to_tcp` | 否 | JSON：每侧追踪器到 TCP 的外参及其来源；读取时以 `/tf_static` 为准 |

**通道元数据**（字符串键值）：

| 适用通道 | 键 |
|---|---|
| 所有通道 | `layer`（必填） |
| 视频（`CompressedVideo`） | `width`、`height`、`codec`、`nominal_fps`、`sensor_sn`、`role`、`source_name`、`time_mapping` |
| 视触觉 | `tactile_type`、`technology`、`sensor`、`area` |
| 原始传感器通道及其 `…/device` | `device_id`（必填，对应 `xhe.devices`）、`device_clock`、`flags`、`query_clock` |
| IMU | `accel_range`、`gyro_range`、`accel_scale`、`gyro_scale`、`factory_calibration_applied`、`rate_hz` |
| 夹爪状态 | `joint_order`、`oxt_slots` |
| 位姿 | `source`、`primary`、`world_frame`（恒为 `world`）、`child_frame` |
| 速度与加速度 | `source` |
| 跟踪状态 | `state_map`（JSON：设备码 → `TrackingState.State`） |

**附件**：`calibration/<文件>`（原厂标定文件原样，结构化副本为 `…/calibration` 话题）、`tactile/{left,right}/{finger_left,finger_right}/color_grid.json`（采集端矫正视触觉图像时使用的校色网格）。

## 7. 时间与单位 {#conventions}

| 项目 | 约定 |
|---|---|
| 时间戳 | `log_time` = 消息的 `timestamp` = 采样时刻（主机墙钟，Unix 纳秒）；`publish_time` = 主机收到的时刻；设备自己的时钟在 `…/timing` 与 `…/device` |
| 单位 | m、rad、N、Nm、ns；字段名带单位后缀的除外（`_us`、`_mm` 等） |
| 四元数 | x、y、z、w |
| 变换 | `T_parent_child` = 子系在父系中的位姿，p_parent = T · p_child；链式 `T_world_left_tcp = T_world_left_tracker · T_left_tracker_left_tcp` |
| 设备 ID | 主机为烧录的产品序列号（如 `TCGU01A44A0053B`）；其余设备为各自序列号 |

## 8. Collector 0.5.0 与规格 0.2 的差异 {#collector-050}

- `xhe.schema.profile` 写的是旧名字（见[第 2 节](#profile)），不写 `product`；`version` 可能为 0.1。UMI 的落盘内容与 0.2 相同。
- 夹爪 IMU 的通道元数据写了 `accel_scale`、`gyro_scale`、`rate_hz`、`mag_scale`、`temperature_scale`，未写 `accel_range`、`gyro_range`、`factory_calibration_applied`。
- 头显相机的 `…/timing` 只有帧号。
- `/events/operator` 目前没有消息。

!!! warning "对外分享前去掉设备信息、处理人脸"
    `xhe.devices` 与通道元数据带设备序列号；腕部与头显画面未做人脸打码。转给第三方或公开发布前，先删除或替换这些信息并处理画面。

## 9. 常用换算 {#derive}

- **夹爪开合度**（0 = 闭合，1 = 全开）：`opening = position / gripper_open_rad`。`position` 取自 `/gripper/{side}/state`，`gripper_open_rad` 取自 `xhe.calibration` 中同侧一条。
- **TCP 位姿**：`T_world_tcp = T_world_tracker · T_tracker_tcp`。`T_world_tracker` 取自 `/pose/{side}/tracker`，`T_tracker_tcp` 取自 `/tf_static` 中 `{side}_tracker` → `{side}_tcp` 一条。TCP 线速度 `v_tcp = v_tracker + ω × (p_tcp − p_tracker)`，角速度与追踪器相同。
- **对齐到统一网格**：各路频率不同，需要 30Hz 等统一网格时，按 `log_time` 插值或取最近帧。

## 10. 读取 {#read}

**Foxglove**：直接打开 `.xhe.mcap`，视频、位姿、`/tf_static` 都能识别，显示坐标系选 `world`。

**Python**：

```bash
pip install mcap mcap-protobuf-support numpy scipy
```

```python
import json
import numpy as np
from mcap.reader import make_reader
from mcap_protobuf.decoder import DecoderFactory
from scipy.spatial.transform import Rotation as R

def to_mat(translation, rotation):
    m = np.eye(4)
    m[:3, :3] = R.from_quat([rotation.x, rotation.y, rotation.z, rotation.w]).as_matrix()
    m[:3, 3] = [translation.x, translation.y, translation.z]
    return m

with open("episode.xhe.mcap", "rb") as f:
    reader = make_reader(f, decoder_factories=[DecoderFactory()])

    meta = {m.name: dict(m.metadata) for m in reader.iter_metadata()}
    print("profile:", meta["xhe.schema"]["profile"])
    grippers = {g["side"]: g for g in json.loads(meta["xhe.calibration"]["grippers"])}

    # 追踪器到 TCP 的外参
    tf = {}
    for _, _, _, msg in reader.iter_decoded_messages(topics=["/tf_static"]):
        for t in msg.transforms:
            tf[(t.parent_frame_id, t.child_frame_id)] = to_mat(t.translation, t.rotation)
    t_tracker_tcp = tf[("left_tracker", "left_tcp")]

    # 左夹爪开合度
    for _, _, message, msg in reader.iter_decoded_messages(topics=["/gripper/left/state"]):
        opening = msg.joints[0].position / grippers["left"]["gripper_open_rad"]
        print(message.log_time, opening)

    # 左夹爪 TCP 位姿
    for _, _, message, msg in reader.iter_decoded_messages(topics=["/pose/left/tracker"]):
        t_world_tcp = to_mat(msg.pose.position, msg.pose.orientation) @ t_tracker_tcp
        print(message.log_time, t_world_tcp[:3, 3])
```
