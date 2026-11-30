# Projects, playback and export

Manage recordings on the console's Project page. XHE projects support [playback](#playback) after finalization and batch export or upload of original XHE MCAP files by task. V1 projects retain the LeRobot and Training MCAP export workflows.

## The Project page {#projects}

The hierarchy is **project → task → recording**. Each recording shows frames, data size and [quality](#quality), with Playback and Delete at the end of the row.

![The Project page](../assets/backpack/project-list-live-en.webp)

| Where | Actions |
|---|---|
| Page header | New project, search by project / task name (case-insensitive, matches highlighted), filter by status |
| Project row | Capture configuration, New task, Edit (rename / upload backend / delete permanently) |
| Task row | Set as target (recordings go into this task), Export, Edit (edit task / delete task permanently) |
| Recording | Playback, Delete |

The fields for new projects and tasks are in [Picking a project and task](monitor-record.md#project-task).

## Playback {#playback}

Open the backpack console on a tablet or computer. Go to Project, find the recording under its task, and click Playback at the end of the row. The console plays the source file from the backpack without a download, and needs no Training MCAP or LeRobot export first. For XHE projects, wait until the recording passes the [finalization checks](monitor-record.md#record-stop) after stopping. Archived recordings cannot be played in the console; to review one, use a copy you saved elsewhere. The phone layout has no playback entry.

1. Click "Stream playback". The camera views, poses, and gripper opening play in sync. Drag the progress bar to seek.
2. Click "Recording information" to view the duration, frame count, data size and channel details.
3. Click "Back to projects" to return to the Project page.

![Earlier console playback screen with the progress bar and recording information control at the bottom](../assets/backpack/playback-live-en.webp)

!!! warning "Playback cannot run alongside preview or export"
    Playback, live preview and export share the backpack's hardware codec. Playback is refused, naming what holds it, while a device is using live preview or an export is running; a camera still counts as busy for up to 15 seconds after it disconnects. Likewise, starting an export during playback is refused. Click "Stop streaming" on the Live monitoring page or wait for the export to finish, then try again.

### Quality flags {#quality}

XHE projects check each camera when recording stops; if a camera exceeds the skipped-frame limit, the console names it and reports its frame counts, see [finalization checks after recording](monitor-record.md#record-stop). The Quality column on the Project page sums up each recording:

| Shows | Meaning |
|---|---|
| No issues detected | The episode is clean |
| Collecting statistics | Still recording |
| Incomplete statistics / No statistics | A failed or older recording without complete statistics |
| Recording failed / Recording error / Pico recording incident | The recording failed partway, or the headset had a fault during recording |
| Lagged N / Disconnected N / Bad N | Dropped frames, device dropouts or bad frames |
| Low frame rate … | Lists cameras that ran at a low frame rate |
| Missing camera channels: N / Camera channels without frames: N / Missing sensor channels: N | Expected streams are missing or have no frames |
| Tracking lost: N events / Tracking unavailable: N ms | How often and for how long the trackers lost tracking |

Replay flagged episodes first and delete the ones you cannot use on the Project page; recordings with missing streams or zero frames are also blocked at export.

## Export {#export}

Click Export on a task row to open "Export task data":

<div class="tc-pair" markdown>

![The export dialog: precheck and picking recordings](../assets/backpack/export-precheck-live-en.webp)

![The export dialog: destination, format and upload settings](../assets/backpack/export-options-en.webp)

</div>

1. **Precheck**: the task's recordings are checked automatically; on success it says the export can go ahead, otherwise it lists the blockers to fix before clicking "Export again".
2. **Pick recordings**: tick the recordings to process; the header checkbox selects all. With nothing ticked, download, upload, archive and delete are unavailable.
3. **Pick where it goes**: "Download to device" or "Upload to remote".
4. **Pick the format**: Choose original XHE for XHE projects. If downstream systems require LeRobot or Training MCAP, select V1 when creating the project. MCAP upload filenames follow the format.
5. **Start**: click "Download …" or "Upload …". Progress runs precheck → transcode → build → pack / upload → done; closing the dialog leaves it running in the background.
6. **Export notice**: if some episodes started with a hand outside the [starting range](monitor-record.md#initial-pose), the result says "N recordings start with a hand outside the configured range" and lists them; the export still completes.

### Download to device {#download}

Download the archive in the browser when it is ready. For XHE, select recordings by task to download a ZIP containing the original `.xhe.mcap` files. Multiple XHE recordings can also be selected from earlier projects.

Tick "Delete data from the backpack after the download completes" to free space after downloading, and pick one "What to delete" option:

- **Recordings and export package** (default): delete the original files of these recordings and the package you just downloaded.
- **Recordings only**: keep the package so you can download it again.

Nothing is deleted until the package has fully reached your computer; an interrupted download deletes nothing, and downloading again does not delete a second time. Deletion works like [archiving](#archive): the records stay, but these recordings can no longer be played back or exported again.

### Upload to remote {#upload}

Pick an [upload backend](system.md#upload) (or choose "+ New upload backend…" in the list to create one on the spot); optionally tick "Automatically archive after upload (delete local source files; keep metadata only)". If no backend is configured yet, the upload uses the global credentials saved on the device.

- **What is uploaded**: XHE projects upload one raw `<episode ID>.xhe.mcap` per recording; V1 projects upload a LeRobot dataset or one `.train.mcap` per recording, depending on the format chosen.
- **Remote folders**: grouped by recording date, at `project name / prefix-task name-date /` (Tencent Cloud COS can add a path inside the bucket in front); recordings from the same day keep being appended to the same folder. Tasks with earlier upload records keep their original folder.
- **Confirm the file list**: once packing finishes, "Confirm files to upload" lists the number of files, total size and each file; transfer starts only after you click "Confirm upload". If you close the dialog while it waits, reopening it lets you confirm.
- **Progress**: shows the current group and file number, bytes sent, upload speed, the current group's estimated time remaining, and the attempt number when retrying. Multiple recordings can be exported and uploaded concurrently, failed uploads retry automatically, and S3 transfers resume. A LeRobot dataset's metadata is committed last, so if an upload fails partway the remote copy stays at the previous complete batch.
- **Appending to the same dataset**: the video codec must match the data already on the remote.

| Backend | Formats |
|---|---|
| ModelScope | LeRobot dataset, MCAP; creates the repo `account/project name` automatically, private (recommended) or public |
| S3 object storage | LeRobot dataset, MCAP |
| Tencent Cloud COS | LeRobot dataset, MCAP |
| FTP / FTPS, NFS network storage | LeRobot dataset, MCAP |
| STS | MCAP only |

"MCAP" in the table means the raw `.xhe.mcap` for XHE projects and `.train.mcap` for V1 projects. XHE projects upload MCAP only.

**Publishing to ModelScope** is simply uploading with the ModelScope backend; there is no separate Publish button. Private or public applies only when the repo is first created; changing the setting later does not affect existing repos. A public release cannot be withdrawn from the device; use the ModelScope web console.

## Export formats {#formats}

V1 projects can export LeRobot or Training MCAP separately. XHE projects write `.xhe.mcap` directly and do not generate `.train.mcap` by default. XHE preserves native camera and sensor rates and all sensor readings (60 fps for tactile video). IMU readings come from the grippers. It stores USB camera capture timestamps, device and version information, and camera intrinsics for undistortion. Open it directly in Foxglove.

### LeRobot dataset {#lerobot}

A standard LeRobotDataset v3 at 30fps, with `meta/`, `data/` and `videos/`. The directory layout and how to load it are in the [LeRobotDataset v3.0 documentation](https://huggingface.co/docs/lerobot/lerobot-dataset-v3).

| Capture mode | `robot_type` | Video streams | State / action dims |
|---|---|---|---|
| Dual gripper | `bi_taccap_gripper` | 6 | 20 |
| Dual gripper + stereo headset | `xtac_umi_g1` | 8 | 29 |
| Dual gripper + headset right eye | `xtac_umi_g1` | 7 | 29 |

It also includes `meta/taccap_extrinsics.json` (tracker extrinsics) and `meta/xumi_collection_devices.json` (which devices recorded each episode and which version exported it).

- **Pose origin**: the headset and left / right TCP poses in state and action are relative to the headset at the start of each episode, see [Coordinate frames · Origin of exported data](../common/coordinates.md#episode-origin).
- **6-D rotation `r1..r6`**: same convention as the PC Edition — the **first two columns** of the rotation matrix R (world ← body), taken by column: `r1..r3` is the body X axis, `r4..r6` the body Y axis, and the third column is their cross product, see [What each frame records](../pc/recording.md#53). Here "world" is the episode-start headset frame from the bullet above (the recording-time world frame in Dual gripper mode). Under `mirrored-v1` the left-hand TCP is turned 180° about its own X axis, so compared with the same-axes convention `r4..r6` flip sign and `r1..r3` stay the same.
- **Dataset-level declarations**: `meta/info.json` states `tcp_frame_convention` (currently `mirrored-v1`: the left-hand TCP is the right-hand convention rotated 180° about its own X axis) and `headset_mount` (`head` / `neck`). A dataset can only have one mount; exporting a mix is an error.
- **Tracker confidence `observation.tracker_confidence`**: 2 values per frame (`left_tracker.confidence`, `right_tracker.confidence`), taken from the same tracker sample that the frame's pose comes from. It is not part of state or action. The export does not rewrite or drop any trajectory because of it; whether to mask unreliable frames is up to training.

    | Value | Meaning |
    |---|---|
    | 0 | In the headset's view and still; position reliable |
    | 1 | Tracking normally |
    | 2 | Out of the headset's view: orientation only, no position, so the TCP pose for this frame is unreliable |
    | 3, 4 | The device reports a tracking fault |
    | `-1` | Unknown: the headset app did not report confidence during recording |

- **Do not mix with exports from 0.4.3 or earlier**: the pose origin and the left-hand TCP convention both changed, so tell old and new data apart by the two fields above before merging.

### MCAP {#mcap}

For V1 projects, choose "V1 training MCAP" in the export dialog (or set it as the default export format when creating the project). It exports each recording on the training timeline, using the left wrist camera as the reference. Each recording becomes one `<episode ID>.train.mcap`, built from the same data as the [LeRobot dataset](#lerobot) in a different container, and opens directly in Foxglove. XHE projects do not use this path, see [XHE data format](xhe-format.md).

#### Timeline {#mcap-timeline}

- **Training grid**: the real time of every left wrist fisheye frame (nominally 30fps), limited to the span that every stream covers, with the first frame dropped. The grid is not strictly evenly spaced.
- **Training rows and images**: one per grid point; `log_time` and `publish_time` both equal the grid time.
- **Sensors**: gripper encoders, IMU, headset and tracker poses and so on are copied from the raw recording at their native rates with their original timestamps, without resampling.
- **Grid → source frames**: which frame of each stream every grid point picked (including the original frame number) is recorded in the `episode` metadata under `training_alignment_v1` and `training_alignment_selection_v1`.

#### Topics {#mcap-topics}

| Topic | Message type | Encoding | Description |
|---|---|---|---|
| `/train/state` | `taccap.train.State` | JSON | Observed state per grid point, element for element the same as LeRobot's `observation.state` |
| `/train/action` | `taccap.train.Action` | JSON | Action, the same as LeRobot's `action` (`action[i]` = `state[i+1]`) |
| `/train/tracker_confidence` | `taccap.train.TrackerConfidence` | JSON | Left and right tracker confidence, same values as [LeRobot's `observation.tracker_confidence`](#lerobot) |
| `/camera/{left,right}/{fisheye,tactile_1,tactile_2}/<codec>` | `foxglove.CompressedVideo` (H.264 / H.265) or `foxglove.CompressedImage` (MJPEG) | protobuf | Wrist fisheye and left-finger / right-finger visuotactile, one frame per grid point |
| `/camera/head/{left,right}/<codec>` | Same as above | protobuf | Headset video: both eyes in Dual gripper + stereo headset, `right` only in Dual gripper + headset right eye |
| `/mcu/{left,right}/encoder` | `taccap.mcu.Encoder` | JSON | Gripper opening: `position_rad` (rad), `velocity_rad_s` (rad/s), `opening` (normalized 0–1), `timestamp_us` (device clock, µs) |
| `/mcu/{left,right}/imu` | `taccap.mcu.Imu` | JSON | Gripper IMU: `accel_mg` (mg), `gyro_cdps` (0.01°/s), `mag_cut` (0.01µT), `temp_cc` (0.01°C) |
| `/pico/pose` | `taccap.pico.Pose` | JSON | Raw headset and tracker poses |
| `/pico/head/pose`, `/pico/{left,right}/ee/pose` | `foxglove.PoseInFrame` | JSON | Headset and left / right end-effector poses for display in Foxglove |
| `/tf` | `foxglove.FrameTransforms` | JSON | Frame transforms for display in Foxglove |
| `/events/device_status`, `/events/device_connection` | — | JSON | Device status and connection events |
| `/events/operator_tag`, `/events/subtask_state` | — | JSON | Button tags and subtask events |

- `<codec>` is `h264`, `h265` or `mjpeg`, set by the project's export video codec; video reuses the transcoded stream and is not encoded a second time.
- The camera count matches LeRobot: 6 in Dual gripper, 8 in Dual gripper + stereo headset, 7 in Dual gripper + headset right eye.
- Every state and action message carries two forms: nested by part (`left_tcp{x,y,z,r1..r6}`, `left_gripper.pos`, `right_tcp`, `right_gripper.pos`, plus `head{…}` in headset modes) and the flat array `values[]` (same order as LeRobot). The pose origin and 6-D rotation convention are the same as the [LeRobot dataset](#lerobot).
- The file is uncompressed, with no `/tf_static` and no attachments.

#### Metadata records {#mcap-metadata}

| Name | Main content |
|---|---|
| `xense_train_mcap` | `format_version` (`1`), `nominal_encoder_fps` (`30`), `timing` (`reference_camera_timestamps`), `rows`, `state_dim`, `robot_type`, `tcp_frame_convention`, `headset_mount`, `dimension_names` (comma-separated dimension names), `state_action_mapping` |
| `episode` | The recording itself: `episode_id`, `project_id`, `task_id`, `task_name`, `prompt` (language instruction), `capture_mode`, `started_at_ms`, left / right gripper travel calibration, camera calibration, capture devices and versions, grid alignment tables and more |
| `xumi_lerobot_episode` | `xumi_collection_devices` (capture devices) and `taccap_extrinsics` (tracker extrinsics), the same as LeRobot's `meta/` side files |
| `xense_lerobot_video_stats` | Per-stream video frame counts (when present) |

#### Compared with the raw recording {#mcap-vs-raw}

| | Raw recording | Exported `.train.mcap` |
|---|---|---|
| Where | On the backpack's data drive; [download individual recordings](#raw-mcap) in engineering mode | Downloaded or uploaded to a remote backend |
| Rate | Each stream at its device's native rate: visuotactile 120fps, wrist fisheye 30fps, gripper opening and IMU 100Hz | Images and state / action aligned to the left wrist fisheye frame times (nominally 30fps); sensors keep their native rates |
| Images | Raw frames, not rectified | Rectified according to the project settings |

#### ZIP layout {#mcap-zip}

The downloaded ZIP is stored without compression, with paths `<project name>/<prefix>-<task name>-<YYMMDD>/<episode ID>.train.mcap`. The prefix is `taccap-g1` for Dual gripper and `xtac-umi-g1` for both headset modes; the date is the recording start date in Beijing time, and a task that spans several days is split into several folders.

## Downloading raw recordings {#raw-mcap}

For XHE projects, use [task export](#export) to download a ZIP or upload the original `.xhe.mcap` files; their content and how to read them are in [XHE data format](xhe-format.md). The engineering-mode procedure below applies to individual legacy V1 source recordings for technical support or data analysis.

1. Enable engineering mode with guidance from technical support; the entry point is hidden in normal mode.
2. On the Project page, find the recording and click "Export raw MCAP"; the browser downloads that recording's `.mcap` file directly (desktop and mobile both work).

- Only recordings that are ready, or uploaded with their local source file retained, can be downloaded; archived ones cannot, so download before [archiving](#archive) if you need to keep the raw file.
- The download is the original file on the device, with no transcoding, rectification or 30Hz resampling; it differs from the task's exported `.train.mcap`.

## Archive {#archive}

Archiving **deletes the raw files on the device and keeps only the record**, to free space; archived recordings can no longer be replayed, re-exported or downloaded as raw MCAP.

Tick recordings in the export dialog and click Archive, or tick "Automatically archive after upload (delete local source files; keep metadata only)" when uploading. The confirmation separates recordings by whether they were uploaded or downloaded, and recordings never uploaded or downloaded need a final extra confirmation.

## Delete {#delete}

- **One recording**: click Delete on its row; the files go with it and cannot be recovered.
- **Several**: tick them in the export dialog and click "Delete permanently". Unlike archiving, the record goes too; copies already uploaded to a remote backend are unaffected.
- **A whole project or task**: "Delete permanently" in its Edit menu; you must type the name to confirm.
