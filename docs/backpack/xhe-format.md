# XHE 数据格式 {#xhe}

Collector 0.5.0 起，新建项目默认用 XHE 录制：每条录制直接写成一个 `.xhe.mcap` 文件，保留各路传感器的原生频率与设备读数，不对齐、不换算。本页说明这个文件里有什么、各量的单位和坐标系，以及怎么读出夹爪开合度和末端（TCP）位姿。

- **怎么拿到**：在[任务导出](projects-export.md#export)里下载 ZIP 或上传到远端，见[下载原始录制](projects-export.md#raw-mcap)。
- **版本**：本页按 XHE 规格 0.2 编写，对应 Collector 0.5.0。文件里的规格版本见元数据记录 [`xhe.schema`](#metadata)。
- **和 V1 的区别**：V1 项目导出的 LeRobot 数据集和 Training MCAP 已按 30Hz 对齐、算好 TCP 位姿与开合度；XHE 文件里只有原始读数，这些量按[常用换算](#derive)自己算。

## 文件结构 {#file}

| 项目 | 约定 |
|---|---|
| 容器 | [MCAP](https://mcap.dev)，一条录制（开始到停止）一个文件 |
| 消息编码 | 全部 protobuf，消息定义随文件一起存（MCAP schema 记录），读取时不需要另外的 `.proto` |
| 消息类型 | 有 [Foxglove 标准类型](https://docs.foxglove.dev/docs/visualization/message-schemas/introduction)的用标准类型，其余是 `xhe.*` 自定义类型 |
| 压缩 | 文件整体不压缩，视频本身已是 H.264 |
| 层 | 每个通道的元数据都有 `layer`，XHE 录制里全部是 `raw`（原始层：如实记录设备给出的数据，不加工、不推算） |
| 附件 | 原厂标定文件原样附在 `calibration/…` 下；结构化的内参以各相机的 `…/calibration` 话题为准 |

## 采集模式与话题 {#topics}

文件对应的采集模式写在 `xhe.schema` 的 `profile` 里：

| 控制台采集模式 | `profile` | Collector 0.5.0 写入的名字 | 画面 |
|---|---|---|---|
| 双爪 | `umi` | `umi.dual` | 腕部 2 路 + 视触觉 4 路 |
| 双爪 + 头显双目 | `umi.pico-stereo` | `umi.dual.head-stereo` | 再加头显左右目，并有头显位姿 |
| 双爪 + 头显右单目 | `umi.pico-mono` | `umi.dual.head-mono` | 再加头显右目，并有头显位姿 |

下表中 `{left,right}` 表示左右各一个话题；`{side}` 同理。

**相机与视触觉**

| 话题 | 消息类型 | 频率 | 内容 |
|---|---|---|---|
| `/camera/{left,right}/wrist/video` | `foxglove.CompressedVideo` | 30 fps | 腕部鱼眼，未矫正；分辨率按项目设置（640×480 或 1920×1080） |
| `/camera/head/{left,right}/video` | `foxglove.CompressedVideo` | 30 fps | 头显双目鱼眼，每眼 1280×960（仅双目模式） |
| `/camera/head/video` | `foxglove.CompressedVideo` | 30 fps | 头显右目，1920×1440（仅右单目模式） |
| `/tactile/{left,right}/{finger_left,finger_right}/video` | `foxglove.CompressedVideo` | 60 fps | 视触觉图像，已几何矫正与校色，默认 700×400 |
| 每路相机的 `…/calibration` | `foxglove.CameraCalibration` | 每条录制 1 条 | 内参，`kannala_brandt` 模型（即 OpenCV fisheye：fx、fy、cx、cy、k1–k4），与该路采集分辨率对应，见下方说明 |
| 每路相机、视触觉的 `…/timing` | `xhe.CameraTiming` | 与该路视频一一对应 | 逐帧原始帧号；腕部相机与视触觉另有采集时刻、主机接收时刻和设备时间戳（UVC PTS），头显相机只有帧号 |

- **腕部内参**：取自夹爪内存的、与采集分辨率对应的标定（640×480 与 1920×1080 分开存）。夹爪没有该分辨率的标定时，这一侧不写 `…/calibration`，并在 `xhe.devices` 里注明。
- **头显内参**：头显上报的是 PICO 的 equiDis62 模型，Collector 拟合成 `kannala_brandt` 写入；上报的原始模型与系数、拟合误差保留在该通道的元数据里。
- 视触觉图像已经矫正，没有 `…/calibration`。

**位姿**

| 话题 | 消息类型 | 内容 |
|---|---|---|
| `/pose/{left,right}/tracker` | `foxglove.PoseInFrame` | 夹爪上追踪器本体的位姿，在 `world` 系下；**不是 TCP**，换算见[常用换算](#derive) |
| `/pose/head` | `foxglove.PoseInFrame` | 头显位姿（带头显的模式） |
| `/velocity/{left,right}/tracker`、`/velocity/head` | `xhe.Twist` | 线速度、角速度，头显 SDK 原值 |
| `/acceleration/{left,right}/tracker`、`/acceleration/head` | `xhe.Accel` | 线加速度、角加速度，头显 SDK 原值 |
| 每个位姿话题的 `…/tracking` | `xhe.TrackingState` | 逐帧跟踪状态，追踪器置信度 0–4 原样保留在 `device_confidence` |
| `/tf_static` | `foxglove.FrameTransforms` | 全部固定外参，录制开始时写一条 |

位姿与速度按头显上报的原生频率记录，每个样本一条消息。

**夹爪**

| 话题 | 消息类型 | 频率 | 内容 |
|---|---|---|---|
| `/gripper/{left,right}/state` | `foxglove.JointStates` | 100Hz | 编码器读数：一个关节 `{side}_gripper`，`position`（rad）与 `velocity`（rad/s） |
| `/imu/{left,right}/gripper` | `xhe.Imu` | 100Hz | 夹爪 IMU，传感器坐标系 `{side}_gripper_imu`；换算系数在通道元数据 `accel_scale`、`gyro_scale` |

**伴随话题**：夹爪状态、IMU、各位姿 / 速度 / 加速度话题各有一个 `<话题>/device`（`xhe.DeviceStamp`），与原话题逐条对应，记设备时钟、样本计数和状态位，时钟名与单位写在通道元数据 `device_clock`。只做时间对齐分析时才需要它们。

**可选话题**：`/devices/status`（`xhe.DeviceStatus`，设备连接与电量，变化时才写）、`/events/operator`（`xhe.Event`，操作员标记，目前录制里没有）。

## 元数据记录 {#metadata}

MCAP 的 Metadata 记录只能存字符串，结构化的值存成 JSON 字符串。

| 记录 | 常用键 | 说明 |
|---|---|---|
| `xhe.schema` | `version`、`profile`、`product` | 规格版本、采集模式（见[上表](#topics)）、产品 `xtac-umi-g1`。Collector 0.5.0 可能写 `version` 0.1 且不写 `product`，UMI 的内容与 0.2 相同 |
| `xhe.episode` | `episode_id`、`project_id`、`task_id`、`task_name`、`started_at_ns`、`duration_ns` | 这条录制属于哪个项目与任务、开始时刻与时长 |
| `xhe.capture` | `capture_mode`、`sync_mode`、`streams`、`headset_mount` | `streams` 是 JSON：每路的分辨率、帧率、编码；`sync_mode` 为 `soft`（各路按自己的时钟采，不做硬件同步） |
| `xhe.devices` | `devices` | JSON 列表，每台设备一条：序列号、型号、固件与软件版本；通道元数据里的 `device_id` 指向这里 |
| `xhe.calibration` | `grippers`、`tracker_to_tcp` | `grippers` 每侧一条，含 `gripper_open_rad`（从闭合到全开的编码器行程），用于算开合度 |

!!! warning "对外分享前去掉设备信息、处理人脸"
    `xhe.devices` 和通道元数据带设备序列号；腕部与头显画面未做人脸打码。转给第三方或公开发布前，先删掉或替换这些信息并处理画面。

## 约定 {#conventions}

| 项目 | 约定 |
|---|---|
| 时间 | `log_time` = 消息里的 `timestamp` = 采样时刻（主机墙钟，Unix 纳秒）；`publish_time` = 主机收到的时刻 |
| 频率 | 各路按原生频率记录，一帧（一个样本）一条消息，不丢、不补、不重采样；通道元数据 `time_mapping: native` |
| 同步 | 软同步：各路按采样时刻对齐即可，偏差不在文件里修正 |
| 单位 | m、rad、rad/s、m/s²、ns；字段名带单位后缀的除外（如 `_us`） |
| 四元数 | x、y、z、w 顺序 |
| 世界系 `world` | Z 轴向上、右手系，即 XTac UMI XR 启动时冻结的世界系，见[坐标系](../common/coordinates.md)。与 V1 导出不同，XHE 不把原点移到每条录制开始时的头显 |
| 变换 | `T_parent_child` 表示子系在父系中的位姿，p_parent = T · p_child |
| 相机光学系 | `<相机>_optical`：X 右、Y 下、Z 前，如 `left_wrist_optical`、`head_left_optical` |
| 视频 | H.264，每条消息一帧，无 B 帧；每路首帧是带参数集的关键帧（IDR），从文件开头即可解码。关键帧每 2 秒一个：30 fps 的相机每 60 帧，60 fps 的视触觉每 120 帧 |
| 缺失值 | 设备没报的字段不设，整条样本缺失就没有那条消息；不用 0、-1、NaN 占位 |

`/tf_static` 里的固定外参：

| 父系 → 子系 | 来源 |
|---|---|
| `{side}_tracker` → `{side}_tcp` | 录制开始时使用的追踪器到夹爪末端的外参 |
| `{side}_tcp` → `{side}_wrist_optical` | 夹爪模型的设计值，见 [XTac-UMI-Description](https://github.com/XenseRobotics-AI/XTac-UMI-Description) |
| `head` → `head_{left,right}_optical` 或 `head_optical` | 头显上报的相机外参（带头显的模式） |

## 常用换算 {#derive}

XHE 只记设备读数，下面两个量要自己算：

- **夹爪开合度**（0 = 闭合，1 = 全开）：`opening = position / gripper_open_rad`。`position` 取自 `/gripper/{side}/state`，`gripper_open_rad` 取自 `xhe.calibration` 中同侧的一条。
- **TCP 位姿**：`T_world_tcp = T_world_tracker · T_tracker_tcp`。`T_world_tracker` 取自 `/pose/{side}/tracker`，`T_tracker_tcp` 取自 `/tf_static` 中 `{side}_tracker` → `{side}_tcp` 的一条。TCP 线速度为 `v_tcp = v_tracker + ω × (p_tcp − p_tracker)`，角速度与追踪器相同。

## 读取 {#read}

**Foxglove**：直接打开 `.xhe.mcap`，视频、位姿、`/tf_static` 都能识别，选 `world` 为显示坐标系即可查看双手与头显位姿。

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

各路频率不同，需要统一网格（如 30Hz 训练数据）时，按 `log_time` 自行插值或取最近帧。
