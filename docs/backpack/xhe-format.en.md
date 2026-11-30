# XHE data format {#xhe}

XHE (Xense Human-Experience) is the default recording format from Collector 0.5.0: each recording is written directly to one `.xhe.mcap` file while it records, holding only the raw layer, the data as the devices gave it, with no alignment and nothing derived. This page is the complete definition of the raw layer for XTac UMI G1 (the UMI grippers), following XHE spec 0.2. For how it differs from the LeRobot / Training MCAP exported from V1 projects, see [Projects, playback and export](projects-export.md).

- **Getting the files**: download a ZIP or upload to a remote backend from [task export](projects-export.md#export).
- **Scope**: this page covers only the raw layer the collector writes. TCP pose, gripper opening, 30Hz alignment and other derived values are not in the file; compute them as in [Common conversions](#derive).

## 1. File conventions {#file}

| Item | Convention |
|---|---|
| One file per episode | one recording (start to stop) is one MCAP, written directly while recording, with no intermediate format |
| Raw data only | whatever the device reports is recorded as reported. The only transform is remapping the headset SDK axes to `world`; no TCP pose, no opening, no alignment |
| Native rates | cameras 30 fps, visuotactile 60 fps, gripper and IMU 100Hz, poses at the headset's report rate; one message per sample, nothing dropped, filled in or resampled; channel metadata `time_mapping: native` |
| Message encoding | protobuf throughout, one type per topic. [Foxglove standard types](https://docs.foxglove.dev/docs/visualization/message-schemas/introduction) where one exists, `xhe.*` otherwise (see [section 5](#messages)); the message definitions are stored in the file's MCAP schema records |
| Video | H.264 or H.265, bitstream as produced, one frame per message, no B-frames; each stream starts with a keyframe (IDR) with parameter sets, then one every fixed number of frames, at most 2 seconds apart. Collector 0.5.0 uses 2 seconds: every 60 frames for 30 fps cameras, every 120 frames for 60 fps visuotactile |
| Compression | the file is not compressed |
| Layer | every channel's metadata carries `layer`; in an XHE recording all channels are `raw` |
| Missing values | fields the device did not report are left unset (proto3 `optional`; check presence when reading); a missing sample has no message. No 0, -1 or NaN placeholders |

## 2. Profiles {#profile}

The devices used in a recording are given by the `profile` in the `xhe.schema` metadata record, which decides the topics the recording must carry. XTac UMI G1 is product `xtac-umi-g1`, always soft-synchronized (`soft`).

| Console capture mode | `profile` | Name written by Collector 0.5.0 | Contents |
|---|---|---|---|
| Two grippers | `umi` | `umi.dual` | 2 grippers, each with 1 wrist fisheye + 2 visuotactile sensors + encoder + IMU; trackers located by the headset, no headset cameras recorded |
| Two grippers + headset stereo | `umi.pico-stereo` | `umi.dual.head-stereo` | `umi` + headset stereo cameras (1280×960 per eye) + headset pose |
| Two grippers + headset right mono | `umi.pico-mono` | `umi.dual.head-mono` | `umi` + headset right camera (1920×1440) + headset pose |

## 3. Topics {#topics}

Topics are named `/<modality>/<position>/<part>/<stream>`. `{left,right}` means one topic per side; "Required" and "Optional" are per profile, and "—" means the profile does not carry the topic. The three profiles have 37 (`umi`), 50 (`umi.pico-stereo`) and 47 (`umi.pico-mono`) required topics.

**Cameras and visuotactile sensors**

| Topic | Message type | `umi` | `pico-stereo` | `pico-mono` | Rate | Description |
|---|---|---|---|---|---|---|
| `/camera/{left,right}/wrist/video` | `foxglove.CompressedVideo` | Required | Required | Required | 30 fps | wrist fisheye, unrectified; 640×480 or 1920×1080 as set in the project |
| `/camera/head/{left,right}/video` | `foxglove.CompressedVideo` | — | Required | — | 30 fps | headset stereo fisheye, 1280×960 per eye |
| `/camera/head/video` | `foxglove.CompressedVideo` | — | — | Required | 30 fps | headset right fisheye, 1920×1440 |
| `…/calibration` for every camera | `foxglove.CameraCalibration` | Required | Required | Required | 1 per episode | intrinsics, see [Camera intrinsics](#calibration) |
| `…/timing` for every camera | `xhe.CameraTiming` | Required | Required | Required | one per video frame | per-frame timing, see [Per-frame timing](#timing) |
| `…/image` for every camera | `foxglove.RawImage` / `foxglove.CompressedImage` | Optional | Optional | Optional | as the video | uncompressed frames or per-frame JPEG instead of `…/video`; which one is in `xhe.capture.streams` |
| `/tactile/{left,right}/{finger_left,finger_right}/video` | `foxglove.CompressedVideo` | Required | Required | Required | 60 fps | visuotactile image, rectified and color-corrected by the collector, 700×400 by default |
| `…/timing` for every visuotactile stream | `xhe.CameraTiming` | Required | Required | Required | 60 fps | per-frame timing |
| `…/image` for every visuotactile stream | `foxglove.RawImage` / `foxglove.CompressedImage` | Optional | Optional | Optional | 60 fps | as above |

**Poses and motion**

| Topic | Message type | `umi` | `pico-stereo` | `pico-mono` | Rate | Description |
|---|---|---|---|---|---|---|
| `/pose/{left,right}/tracker` | `foxglove.PoseInFrame` | Required | Required | Required | native | pose of the tracker body on the gripper, parent `world`, child `{left,right}_tracker`; not the TCP |
| `/pose/{left,right}/tracker/tracking` | `xhe.TrackingState` | Required | Required | Required | as the pose | tracking state of each pose sample; the tracker confidence 0–4 is kept as `device_confidence` |
| `/pose/head` | `foxglove.PoseInFrame` | — | Required | Required | native | headset pose, parent `world`, child `head` |
| `/pose/head/tracking` | `xhe.TrackingState` | — | Required | Required | as the pose | tracking state of the headset pose |
| `/pose/head_<source>` | `foxglove.PoseInFrame` | Optional | Optional | Optional | native | the same quantity from another source |
| `/velocity/{left,right}/tracker` | `xhe.Twist` | Required | Required | Required | native | tracker linear and angular velocity as the headset SDK reported them, `frame_id = world` |
| `/velocity/head` | `xhe.Twist` | — | Required | Required | native | headset velocity |
| `/acceleration/{left,right}/tracker` | `xhe.Accel` | Required | Required | Required | native | tracker linear and angular acceleration as the headset SDK reported them |
| `/acceleration/head` | `xhe.Accel` | — | Required | Required | native | headset acceleration |
| `/tf_static` | `foxglove.FrameTransforms` | Required | Required | Required | 1 per episode | all fixed extrinsics, see [Static transforms](#tf) |

Velocities and accelerations are recorded as read; zeros while a device is still are real readings.

**Grippers**

| Topic | Message type | `umi` | `pico-stereo` | `pico-mono` | Rate | Description |
|---|---|---|---|---|---|---|
| `/gripper/{left,right}/state` | `foxglove.JointStates` | Required | Required | Required | 100Hz | encoder reading: one joint `{left,right}_gripper`, `position` (rad) and `velocity` (rad/s) as measured |
| `/imu/{left,right}/gripper` | `xhe.Imu` | Required | Required | Required | 100Hz | gripper IMU, `frame_id = {left,right}_gripper_imu` |

**Device companion topics**: every stream whose device reports a clock or counter has a `<topic>/device` (`xhe.DeviceStamp`), one message per message of the original topic, with the same timestamp.

| Topic | `umi` | `pico-stereo` | `pico-mono` |
|---|---|---|---|
| `/gripper/{left,right}/state/device`, `/imu/{left,right}/gripper/device` | Required | Required | Required |
| `/pose/{left,right}/tracker/device`, `/velocity/{left,right}/tracker/device`, `/acceleration/{left,right}/tracker/device` | Required | Required | Required |
| `/pose/head/device`, `/velocity/head/device`, `/acceleration/head/device` | — | Required | Required |

**Other optional topics**

| Topic | Message type | Rate | Description |
|---|---|---|---|
| `/devices/status` | `xhe.DeviceStatus` | on change | connection and battery of each device |
| `/events/operator` | `xhe.Event` | sparse | operator marks (such as a gripper button `subtask_start`); none in current recordings |
| `/time/clock/<domain>` | `xhe.ClockPair` | 1–30Hz | raw clock comparison samples |
| `/audio/head` | `foxglove.RawAudio` | chunked | raw PCM, only when the device provides it |

### Camera intrinsics {#calibration}

- **Model**: always `kannala_brandt` (OpenCV fisheye: fx, fy, cx, cy, k1–k4), for the camera's capture resolution, so Foxglove and OpenCV undistort them directly.
- **Wrist**: the calibration stored in the gripper for the capture resolution (640×480 and 1920×1080 are stored separately and never converted into each other). When the gripper has none for that resolution, that side has no `…/calibration`, noted under `unavailable` in `xhe.devices`.
- **Headset**: the headset reports PICO's equiDis62 model; the collector refits it to `kannala_brandt` over the field of view the image covers. The reported model, coefficients and fit error stay in the channel metadata `reported_distortion_model`, `reported_distortion_coefficients` and `kannala_brandt_refit`, and the vendor file is attached.
- **Visuotactile**: the images are already rectified and have no `…/calibration`.

### Per-frame timing {#timing}

`…/timing` matches the video frame for frame. Wrist cameras and visuotactile sensors give the source frame index, the capture time mapped from the UVC timestamp to the host clock, the host dequeue time and the raw UVC value; headset cameras give the frame index only.

## 4. Frames and static transforms {#frames}

| Frame | Meaning |
|---|---|
| `world` | each recording's own world frame, Z up, right-handed: reset by the headset from the frame at which you press start recording (see [Coordinate frames](../common/coordinates.md#world)). Different recordings' `world` frames are not guaranteed to match |
| `head` | child frame of the headset pose |
| `{left,right}_tracker` | body frame of the tracker on the gripper |
| `{left,right}_tcp` | gripper tool center point (TCP) |
| `{left,right}_gripper_imu` | gripper IMU sensor frame, axes as the sensor reports them |
| `<camera>_optical` | camera optical frame: X right, Y down, Z forward; `<camera>` is the topic's position and part joined by `_`, such as `left_wrist_optical`, `head_left_optical`, `head_optical` |

<span id="tf"></span>
`/tf_static` carries one message at the start of the recording with these transforms (`T_parent_child`, meters, quaternion x, y, z, w):

| Parent → child | `umi` | `pico-stereo` | `pico-mono` | Source |
|---|---|---|---|---|
| `{left,right}_tracker` → `{left,right}_tcp` | Required | Required | Required | each gripper's tracker-to-TCP calibration, as used at the start of the recording |
| `{left,right}_tcp` → `{left,right}_wrist_optical` | Required | Required | Required | design values from the gripper model ([XTac-UMI-Description](https://github.com/XenseRobotics-AI/XTac-UMI-Description)), not a per-unit calibration |
| `head` → `head_{left,right}_optical` | — | Required | — | camera extrinsics reported by the headset, converted into `head` |
| `head` → `head_optical` | — | — | Required | as above |

## 5. Message definitions {#messages}

**Foxglove standard types**: `CompressedVideo`, `CameraCalibration`, `RawImage`, `CompressedImage`, `PoseInFrame`, `FrameTransforms`, `JointStates`, `RawAudio`; fields in the [Foxglove documentation](https://docs.foxglove.dev/docs/visualization/message-schemas/introduction).

**`xhe.*` custom types** (`optional` fields may be unset; check presence when reading):

`xhe.CameraTiming`: per-frame timing of one camera or visuotactile stream, one per image message.

| No. | Field | Type | Description |
|---|---|---|---|
| 1 | `timestamp` | Timestamp | equals the image's timestamp |
| 2 | `frame_index` | optional uint64 | 0-based index of the source frame in this stream's raw recording |
| 3 | `capture_time` | optional Timestamp | capture time of the source frame on the host clock (mapped from the device time); unset without a device time |
| 4 | `receive_time` | optional Timestamp | time the host received (dequeued) the source frame |
| 5 | `device_time` | optional uint64 | raw device clock (UVC PTS, wraps); clock and unit in channel metadata `device_clock` |
| 6 | `repeated` | optional bool | this image repeats the previous image's source frame (re-timed channels only) |
| 7 | `trigger_index` | optional uint64 | hardware trigger pulse index; UMI cameras have no hardware trigger and leave it unset |
| 8 | `exposure_us` | optional uint32 | exposure time reported by the device (µs) |

`xhe.TrackingState`: tracking state of one tracked body, one per pose message.

| No. | Field | Type | Description |
|---|---|---|---|
| 1 | `timestamp` | Timestamp | equals the pose's timestamp |
| 2 | `child_frame_id` | string | the tracked body |
| 3 | `state` | optional State | `TRACKING` (1, pose valid), `LIMITED` (2, degraded), `LOST` (3), `INITIALIZING` (4); mapped from the device codes with channel metadata `state_map` |
| 4 | `valid` | optional bool | device-reported valid flag |
| 5 | `quality` | optional double | device-reported quality score, 0–1 |
| 6 | `device_status` | optional int32 | device-native status code |
| 7 | `device_confidence` | optional int32 | device-native confidence code (PICO tracker 0–4) |

`xhe.DeviceStamp`: what the device reported about one sample, for timing provenance, one per message of the original topic.

| No. | Field | Type | Description |
|---|---|---|---|
| 1 | `timestamp` | Timestamp | equals the paired message's timestamp |
| 2 | `receive_time` | optional Timestamp | host receive time |
| 3 | `device_time` | optional uint64 | raw device clock; clock and unit in channel metadata `device_clock` |
| 4 | `sequence` | optional uint64 | device sample counter |
| 5 | `flags` | optional uint32 | device-reported status bits; meaning in channel metadata `flags` |
| 6 | `query_begin_time` | optional uint64 | start of the query window of a query-type device (PICO SDK); clock in channel metadata `query_clock` |
| 7 | `query_end_time` | optional uint64 | end of the query window |

`xhe.Imu`: inertial measurement in the sensor frame `frame_id`; field names follow ROS `sensor_msgs/Imu`.

| No. | Field | Type | Description |
|---|---|---|---|
| 1 | `timestamp` | Timestamp | sample time |
| 2 | `frame_id` | string | sensor frame |
| 3 | `linear_acceleration` | optional Vector3 | m/s² |
| 4 | `angular_velocity` | optional Vector3 | rad/s |
| 5 | `magnetic_field` | optional Vector3 | T |
| 6 | `temperature` | optional double | °C |
| 7 | `linear_acceleration_raw` | optional Vector3i | raw device counts |
| 8 | `angular_velocity_raw` | optional Vector3i | as above |
| 9 | `magnetic_field_raw` | optional Vector3i | as above |
| 10 | `temperature_raw` | optional sint32 | as above |

Count-to-unit factors are in the channel metadata (`accel_scale`, `gyro_scale` and so on): physical value = raw count × factor.

`xhe.Twist` / `xhe.Accel`: velocity / acceleration of the body `child_frame_id`, expressed in `frame_id` (`frame_id = world` gives world-frame values).

| No. | Field | Type | Description |
|---|---|---|---|
| 1 | `timestamp` | Timestamp | sample time |
| 2 | `frame_id` | string | frame the values are expressed in |
| 3 | `child_frame_id` | string | the moving body |
| 4 | `linear` | optional Vector3 | Twist: m/s; Accel: m/s² |
| 5 | `angular` | optional Vector3 | Twist: rad/s; Accel: rad/s² |

`xhe.Event`: a discrete event.

| No. | Field | Type | Description |
|---|---|---|---|
| 1 | `timestamp` | Timestamp | event time |
| 2 | `kind` | string | `subtask_start` or `operator_tag` |
| 3 | `source` | optional string | source, such as `gripper_button`, `ui` |
| 4 | `label` | optional string | label |
| 5 | `metadata` | repeated KeyValuePair | everything else (`subtask_id`, `sequence`, `side`, `key_id` and so on) |

`xhe.DeviceStatus`: slow-changing state of one device, written on change.

| No. | Field | Type | Description |
|---|---|---|---|
| 1 | `timestamp` | Timestamp | time of the change |
| 2 | `device_id` | string | the device in `xhe.devices` |
| 3 | `connected` | optional bool | connected or not |
| 4 | `battery_level` | optional int32 | device-native battery level |

`xhe.ClockPair`: one raw clock comparison sample, the host monotonic clock against another clock domain.

| No. | Field | Type | Description |
|---|---|---|---|
| 1 | `monotonic_ns` | uint64 | host monotonic clock |
| 2 | `reference_ns` | uint64 | the other clock |
| 3 | `domain` | string | clock kind: `utc`, `device` and so on |
| 4 | `source` | string | the device or protocol that produced the pair |

`xhe.Vector3i`: `x`, `y`, `z`, all sint32.

## 6. Metadata records {#metadata}

MCAP metadata records hold strings only; structured values are JSON strings (marked "JSON" below). The collector writes five records:

`xhe.schema` (written at capture, never rewritten)

| Key | Required | Description |
|---|---|---|
| `version` | yes | spec version |
| `profile` | yes | see [section 2](#profile) |
| `product` | no | product name `xtac-umi-g1`; taken from the profile when absent |

`xhe.episode`

| Key | Required | Description |
|---|---|---|
| `episode_id` | yes | unique ID of this recording |
| `collector_device_id` | yes | the collection unit that recorded it: the `device_id` of the `host` entry in `xhe.devices` (its burned-in product serial number) |
| `project_id`, `task_id` | yes | the project and task it belongs to |
| `started_at_ns`, `duration_ns` | yes | start time (Unix nanoseconds) and duration |
| `task_name`, `prompt`, `operator_id`, `scene_id`, `success`, `primary_hand`, `quality_score`, `contact_frac_left`, `contact_frac_right` | no | task name, instruction, anonymized collector ID and so on |

`xhe.capture`

| Key | Required | Description |
|---|---|---|
| `capture_mode` | yes | capture mode |
| `sync_mode` | yes | `soft` for UMI: each stream is sampled on its own clock and matched by time; offsets are not corrected in the file |
| `streams` | yes | JSON: each stream's resolution, frame rate, codec and container (`video` / `image`) |
| `settings_fingerprint` | yes | fingerprint of the capture settings |
| `headset_mount`, `export_quality` | no | headset mounting, export quality |

`xhe.devices`

| Key | Required | Description |
|---|---|---|
| `devices` | yes | JSON list, one entry per device taking part in the capture, as the device reported it at the start of the recording |

Fields of each entry: `device_id` (required, serial number; channel metadata `device_id` points here), `kind` (required: `host`, `gripper`, `tracker`, `headset`, `camera`, `tactile_sensor`), `model` (required), `serial_number` (required), `firmware` (required, JSON: name → version), `software` (JSON), `position`, `parent`, `vendor`, `hardware_version`, `identity` (JSON), `bus` (JSON), `unavailable` (required fields the device does not expose).

- **Every UMI recording lists**: 1 host, 2 grippers, 2 wrist cameras, 4 visuotactile sensors, 1 headset and 2 trackers.
- **Firmware includes at least**: host `system_image`, `bsp`; gripper `gripper` (such as 1.3.1.0); cameras and visuotactile sensors `usb_release` (the USB descriptor's bcdDevice); headset `system`, `pui`.
- **Software includes at least**: host `collector`, `collector_commit`, `taccap_core`, `os`, `kernel`, `rockchip_mpp`, `rga`; headset `capture_app`.

`xhe.calibration` (frozen at the start of the recording: the values the device used)

| Key | Required | Description |
|---|---|---|
| `grippers` | yes | JSON: per side `{side, gripper_open_rad, gripper_closed_rad, source, calibrated_at}`; `gripper_open_rad` is the encoder travel from closed to fully open |
| `tracker_to_tcp` | no | JSON: per side, the tracker-to-TCP extrinsic and its source; read the value from `/tf_static` |

**Channel metadata** (string keys and values):

| Channels | Keys |
|---|---|
| All channels | `layer` (required) |
| Video (`CompressedVideo`) | `width`, `height`, `codec`, `nominal_fps`, `sensor_sn`, `role`, `source_name`, `time_mapping` |
| Visuotactile | `tactile_type`, `technology`, `sensor`, `area` |
| Raw sensor channels and their `…/device` | `device_id` (required, points into `xhe.devices`), `device_clock`, `flags`, `query_clock` |
| IMU | `accel_range`, `gyro_range`, `accel_scale`, `gyro_scale`, `factory_calibration_applied`, `rate_hz` |
| Gripper state | `joint_order`, `oxt_slots` |
| Poses | `source`, `primary`, `world_frame` (always `world`), `child_frame` |
| Velocities and accelerations | `source` |
| Tracking state | `state_map` (JSON: device code → `TrackingState.State`) |

**Attachments**: `calibration/<file>` (vendor calibration files unchanged; the structured copy is the `…/calibration` topic) and `tactile/{left,right}/{finger_left,finger_right}/color_grid.json` (the color-correction grid the collector used when rectifying the visuotactile images).

## 7. Time and units {#conventions}

| Item | Convention |
|---|---|
| Timestamps | `log_time` = the message's `timestamp` = sample time (host wall clock, Unix nanoseconds); `publish_time` = when the host received it; device clocks are in `…/timing` and `…/device` |
| Units | m, rad, N, Nm, ns; except fields whose name carries a unit suffix (`_us`, `_mm` and so on) |
| Quaternions | x, y, z, w |
| Transforms | `T_parent_child` = the child frame's pose in the parent frame, p_parent = T · p_child; chained as `T_world_left_tcp = T_world_left_tracker · T_left_tracker_left_tcp` |
| Device IDs | the host's burned-in product serial number (such as `TCGU01A44A0053B`); every other device by its own serial number |

## 8. Collector 0.5.0 versus spec 0.2 {#collector-050}

- `xhe.schema.profile` carries the earlier names (see [section 2](#profile)) and `product` is not written; `version` may be 0.1. For UMI the recorded content is the same as 0.2.
- The gripper IMU channel metadata carries `accel_scale`, `gyro_scale`, `rate_hz`, `mag_scale` and `temperature_scale`, but not `accel_range`, `gyro_range` or `factory_calibration_applied`.
- Headset camera `…/timing` carries the frame index only.
- `/events/operator` has no messages yet.

!!! warning "Remove device details and handle faces before sharing"
    `xhe.devices` and the channel metadata carry device serial numbers, and the wrist and headset images are not face-masked. Remove or replace this information and process the images before passing files to third parties or publishing them.

## 9. Common conversions {#derive}

- **Gripper opening** (0 = closed, 1 = fully open): `opening = position / gripper_open_rad`, with `position` from `/gripper/{side}/state` and `gripper_open_rad` from the same side's entry in `xhe.calibration`.
- **TCP pose**: `T_world_tcp = T_world_tracker · T_tracker_tcp`, with `T_world_tracker` from `/pose/{side}/tracker` and `T_tracker_tcp` from the `{side}_tracker` → `{side}_tcp` entry in `/tf_static`. The TCP linear velocity is `v_tcp = v_tracker + ω × (p_tcp − p_tracker)`; the angular velocity equals the tracker's.
- **Common grid**: the streams run at different rates; for a common grid such as 30Hz, interpolate or take the nearest frame by `log_time`.

## 10. Reading the file {#read}

**Foxglove**: open the `.xhe.mcap` directly; videos, poses and `/tf_static` are recognized. Choose `world` as the display frame.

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
