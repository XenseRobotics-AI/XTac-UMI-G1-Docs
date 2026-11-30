# XHE data format {#xhe}

From Collector 0.5.0, new projects record in XHE by default: each recording is written directly to one `.xhe.mcap` file that keeps every sensor at its native rate with the readings as the devices reported them, with no alignment and no derived values. This page describes what the file contains, the units and coordinate frames, and how to get the gripper opening and the tool center point (TCP) pose from it.

- **Getting the files**: download a ZIP or upload to a remote backend from [task export](projects-export.md#export); see [Downloading raw recordings](projects-export.md#raw-mcap).
- **Version**: this page follows XHE spec 0.2, as written by Collector 0.5.0. The spec version of a file is in the [`xhe.schema`](#metadata) metadata record.
- **Difference from V1**: the LeRobot datasets and Training MCAP exported from V1 projects are aligned to 30Hz with the TCP pose and opening already computed; an XHE file holds only the raw readings, so compute those as in [Common conversions](#derive).

## File structure {#file}

| Item | Convention |
|---|---|
| Container | [MCAP](https://mcap.dev), one file per recording (start to stop) |
| Message encoding | protobuf throughout; the message definitions are stored in the file (MCAP schema records), so no separate `.proto` files are needed to read it |
| Message types | [Foxglove standard types](https://docs.foxglove.dev/docs/visualization/message-schemas/introduction) where one exists, `xhe.*` custom types otherwise |
| Compression | the file is not compressed; the video is already H.264 |
| Layer | every channel's metadata carries `layer`; in an XHE recording all channels are `raw` (the raw layer: the data as the devices gave it, not processed or derived) |
| Attachments | the vendor calibration files, unchanged, under `calibration/…`; the structured intrinsics are the `…/calibration` topic of each camera |

## Capture modes and topics {#topics}

The capture mode of a file is the `profile` in `xhe.schema`:

| Console capture mode | `profile` | Name written by Collector 0.5.0 | Streams |
|---|---|---|---|
| Two grippers | `umi` | `umi.dual` | 2 wrist cameras + 4 visuotactile sensors |
| Two grippers + headset stereo | `umi.pico-stereo` | `umi.dual.head-stereo` | adds the headset's left and right cameras, plus the headset pose |
| Two grippers + headset right mono | `umi.pico-mono` | `umi.dual.head-mono` | adds the headset's right camera, plus the headset pose |

In the tables below, `{left,right}` means one topic per side; `{side}` likewise.

**Cameras and visuotactile sensors**

| Topic | Message type | Rate | Content |
|---|---|---|---|
| `/camera/{left,right}/wrist/video` | `foxglove.CompressedVideo` | 30 fps | wrist fisheye, unrectified; resolution as set in the project (640×480 or 1920×1080) |
| `/camera/head/{left,right}/video` | `foxglove.CompressedVideo` | 30 fps | headset stereo fisheye, 1280×960 per eye (stereo mode only) |
| `/camera/head/video` | `foxglove.CompressedVideo` | 30 fps | headset right camera, 1920×1440 (right mono mode only) |
| `/tactile/{left,right}/{finger_left,finger_right}/video` | `foxglove.CompressedVideo` | 60 fps | visuotactile image, geometrically rectified and color-corrected, 700×400 by default |
| `…/calibration` for every camera | `foxglove.CameraCalibration` | 1 per recording | intrinsics, `kannala_brandt` model (OpenCV fisheye: fx, fy, cx, cy, k1–k4), for that camera's capture resolution; see the notes below |
| `…/timing` for every camera and visuotactile stream | `xhe.CameraTiming` | one per video frame | per-frame source frame index; wrist cameras and visuotactile sensors also carry the capture time, host receive time and device timestamp (UVC PTS), headset cameras the frame index only |

- **Wrist intrinsics**: the calibration stored in the gripper for the capture resolution (640×480 and 1920×1080 are stored separately). When the gripper has none for that resolution, that side has no `…/calibration`, and `xhe.devices` notes it.
- **Headset intrinsics**: the headset reports PICO's equiDis62 model; Collector refits it to `kannala_brandt`. The reported model and coefficients and the fit error stay in the channel metadata.
- Visuotactile images are already rectified and have no `…/calibration`.

**Poses**

| Topic | Message type | Content |
|---|---|---|
| `/pose/{left,right}/tracker` | `foxglove.PoseInFrame` | pose of the tracker body on the gripper, in `world`; **not the TCP**, see [Common conversions](#derive) |
| `/pose/head` | `foxglove.PoseInFrame` | headset pose (modes with the headset) |
| `/velocity/{left,right}/tracker`, `/velocity/head` | `xhe.Twist` | linear and angular velocity, as the headset SDK reported them |
| `/acceleration/{left,right}/tracker`, `/acceleration/head` | `xhe.Accel` | linear and angular acceleration, as the headset SDK reported them |
| `…/tracking` for every pose topic | `xhe.TrackingState` | per-sample tracking state; the tracker confidence 0–4 is kept as `device_confidence` |
| `/tf_static` | `foxglove.FrameTransforms` | all fixed extrinsics, one message at the start of the recording |

Poses and velocities are recorded at the headset's native report rate, one message per sample.

**Grippers**

| Topic | Message type | Rate | Content |
|---|---|---|---|
| `/gripper/{left,right}/state` | `foxglove.JointStates` | 100Hz | encoder reading: one joint `{side}_gripper` with `position` (rad) and `velocity` (rad/s) |
| `/imu/{left,right}/gripper` | `xhe.Imu` | 100Hz | gripper IMU in the sensor frame `{side}_gripper_imu`; scale factors in the channel metadata `accel_scale`, `gyro_scale` |

**Companion topics**: the gripper state, the IMU and every pose / velocity / acceleration topic each have a `<topic>/device` (`xhe.DeviceStamp`), one message per message of the original topic, holding the device clock, sample counter and status bits; the clock name and unit are in the channel metadata `device_clock`. You only need them for timing analysis.

**Optional topics**: `/devices/status` (`xhe.DeviceStatus`, device connection and battery, written on change) and `/events/operator` (`xhe.Event`, operator marks; none in current recordings).

## Metadata records {#metadata}

MCAP metadata records hold strings only; structured values are stored as JSON strings.

| Record | Common keys | Description |
|---|---|---|
| `xhe.schema` | `version`, `profile`, `product` | spec version, capture mode (see [the table above](#topics)) and product `xtac-umi-g1`. Collector 0.5.0 may write `version` 0.1 and omit `product`; for UMI the content is the same as 0.2 |
| `xhe.episode` | `episode_id`, `project_id`, `task_id`, `task_name`, `started_at_ns`, `duration_ns` | the project and task the recording belongs to, its start time and duration |
| `xhe.capture` | `capture_mode`, `sync_mode`, `streams`, `headset_mount` | `streams` is JSON with each stream's resolution, frame rate and codec; `sync_mode` is `soft` (each stream sampled on its own clock, no hardware sync) |
| `xhe.devices` | `devices` | JSON list, one entry per device: serial number, model, firmware and software versions; the `device_id` in channel metadata points here |
| `xhe.calibration` | `grippers`, `tracker_to_tcp` | `grippers` has one entry per side including `gripper_open_rad` (encoder travel from closed to fully open), used to compute the opening |

!!! warning "Remove device details and handle faces before sharing"
    `xhe.devices` and the channel metadata carry device serial numbers, and the wrist and headset images are not face-masked. Remove or replace this information and process the images before passing files to third parties or publishing them.

## Conventions {#conventions}

| Item | Convention |
|---|---|
| Time | `log_time` = the message's `timestamp` = the sample time (host wall clock, Unix nanoseconds); `publish_time` = when the host received it |
| Rate | every stream at its native rate, one message per frame (sample), nothing dropped, filled in or resampled; channel metadata `time_mapping: native` |
| Sync | soft sync: align streams by sample time; offsets are not corrected in the file |
| Units | m, rad, rad/s, m/s², ns; except fields whose name carries a unit suffix (such as `_us`) |
| Quaternions | x, y, z, w order |
| World frame `world` | Z up, right-handed: the world frame frozen when XTac UMI XR starts, see [Coordinate frames](../common/coordinates.md). Unlike V1 exports, XHE does not move the origin to the headset at the start of each recording |
| Transforms | `T_parent_child` is the child frame's pose in the parent frame, p_parent = T · p_child |
| Camera optical frames | `<camera>_optical`: X right, Y down, Z forward, such as `left_wrist_optical`, `head_left_optical` |
| Video | H.264, one frame per message, no B-frames; each stream starts with a keyframe (IDR) with parameter sets, decodable from the start of the file. One keyframe every 2 seconds: every 60 frames for 30 fps cameras, every 120 frames for 60 fps visuotactile |
| Missing values | fields the device did not report are left unset, and a missing sample has no message; no 0, -1 or NaN placeholders |

Fixed extrinsics in `/tf_static`:

| Parent → child | Source |
|---|---|
| `{side}_tracker` → `{side}_tcp` | the tracker-to-gripper-tip extrinsic in use at the start of the recording |
| `{side}_tcp` → `{side}_wrist_optical` | design values from the gripper model, see [XTac-UMI-Description](https://github.com/XenseRobotics-AI/XTac-UMI-Description) |
| `head` → `head_{left,right}_optical` or `head_optical` | camera extrinsics reported by the headset (modes with the headset) |

## Common conversions {#derive}

XHE records device readings only; compute these two yourself:

- **Gripper opening** (0 = closed, 1 = fully open): `opening = position / gripper_open_rad`, with `position` from `/gripper/{side}/state` and `gripper_open_rad` from the same side's entry in `xhe.calibration`.
- **TCP pose**: `T_world_tcp = T_world_tracker · T_tracker_tcp`, with `T_world_tracker` from `/pose/{side}/tracker` and `T_tracker_tcp` from the `{side}_tracker` → `{side}_tcp` entry in `/tf_static`. The TCP linear velocity is `v_tcp = v_tracker + ω × (p_tcp − p_tracker)`; the angular velocity equals the tracker's.

## Reading the file {#read}

**Foxglove**: open the `.xhe.mcap` directly; videos, poses and `/tf_static` are recognized. Choose `world` as the display frame to see both hands and the headset.

**Python**:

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

    # tracker-to-TCP extrinsics
    tf = {}
    for _, _, _, msg in reader.iter_decoded_messages(topics=["/tf_static"]):
        for t in msg.transforms:
            tf[(t.parent_frame_id, t.child_frame_id)] = to_mat(t.translation, t.rotation)
    t_tracker_tcp = tf[("left_tracker", "left_tcp")]

    # left gripper opening
    for _, _, message, msg in reader.iter_decoded_messages(topics=["/gripper/left/state"]):
        opening = msg.joints[0].position / grippers["left"]["gripper_open_rad"]
        print(message.log_time, opening)

    # left gripper TCP pose
    for _, _, message, msg in reader.iter_decoded_messages(topics=["/pose/left/tracker"]):
        t_world_tcp = to_mat(msg.pose.position, msg.pose.orientation) @ t_tracker_tcp
        print(message.log_time, t_world_tcp[:3, 3])
```

The streams run at different rates; when you need a common grid (such as 30Hz training data), interpolate or take the nearest frame by `log_time`.
