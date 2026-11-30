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

Open the backpack console on a tablet or computer. Go to Project, find the recording under its task, and click Playback at the end of the row. The console plays the source file from the backpack without a download. Archived recordings cannot be played in the console. To review one, use a copy you saved elsewhere.

**XHE projects in Collector 0.5.0**. After stopping the recording, wait for it to pass the [finalization checks](monitor-record.md#record-stop). Then open playback from the Project page. Playback requires no Training MCAP or LeRobot export.

**Playback controls in Collector 0.4.7**

Use a tablet or computer. The phone layout has no playback entry.

1. Click "Stream playback". The camera views, poses, and gripper opening play in sync. Drag the progress bar to seek.
2. Click "Recording information" to view the duration and channel details.
3. Click "Back to projects" to return to the Project page.

![Earlier console playback screen with the progress bar and recording information control at the bottom](../assets/backpack/playback-live-en.webp)

!!! warning "Playback restrictions in Collector 0.4.7"
    Playback is blocked while a device is using live preview or an export is transcoding. Click "Stop streaming" on the Live monitoring page or wait for transcoding to finish, then try again.

### Quality flags {#quality}

In Collector 0.5.0, XHE projects check each camera after recording. If a camera exceeds the skipped-frame limit, the console identifies it and reports its frame counts. See [finalization checks after recording](monitor-record.md#record-stop).

The Project page in Collector 0.4.7 shows these flags in the Quality column:

| Shows | Meaning |
|---|---|
| No issues detected | The episode is clean |
| Lag N / Drop N / Bad N | Dropped frames, device dropouts or bad frames |
| Collecting statistics | Still recording |
| Incomplete statistics / No statistics | A failed or older recording without complete statistics |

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

Pick an [upload backend](system.md#upload) (or create one on the spot); optionally tick "Automatically archive after upload (delete local source files; keep metadata only)".

- **Confirm the file list**: once packing finishes, "Confirm files to upload" lists the number of files, total size and each file; transfer starts only after you click "Confirm upload". If you close the dialog while it waits, reopening it lets you confirm.
- **Progress**: Shows the file number, bytes sent, upload speed, and the current group's estimated time remaining. Collector 0.5.0 can export and upload multiple recordings concurrently, retry failed uploads, and resume S3 transfers. See [Upload configurations](system.md#upload).

| Backend | Formats |
|---|---|
| ModelScope | LeRobot dataset, MCAP; creates the repo automatically, private or public |
| S3 object storage | LeRobot dataset, MCAP |
| Tencent Cloud COS | LeRobot dataset, MCAP |
| FTP / FTPS, NFS network storage | LeRobot dataset, MCAP |
| STS | MCAP only |

**Publishing to ModelScope** is simply uploading with the ModelScope backend; there is no separate Publish button. A public release cannot be withdrawn.

## Export formats {#formats}

V1 projects can export LeRobot or Training MCAP separately. XHE projects write `.xhe.mcap` directly and do not generate `.train.mcap` by default. XHE preserves native camera and sensor rates and all sensor readings (60 fps for tactile video). IMU readings come from the grippers. It stores USB camera capture timestamps, device and version information, and camera intrinsics for undistortion. Open it directly in Foxglove.

### LeRobot dataset {#lerobot}

A standard LeRobotDataset v3 at 30fps, with `meta/`, `data/` and `videos/`. The directory layout and how to load it are in the [LeRobotDataset v3.0 documentation](https://huggingface.co/docs/lerobot/lerobot-dataset-v3).

| Capture mode | `robot_type` | Video streams | State / action dims |
|---|---|---|---|
| Dual gripper | `bi_taccap_gripper` | 6 | 20 (32 with TCP velocity) |
| Dual gripper + stereo headset | `xtac_umi_g1` | 8 | 29 (41 with TCP velocity) |
| Dual gripper + headset right eye | `xtac_umi_g1` | 7 | 29 (41 with TCP velocity) |

**TCP velocity**: when the headset app reported tracker velocity during recording, 12 more dims are appended to state and action: `left_tcp.vx/vy/vz/wx/wy/wz` and `right_tcp.vx/vy/vz/wx/wy/wz`, the linear (m/s) and angular (rad/s) velocity of the left and right TCP, in the same frame as the poses. The first 20 / 29 dims keep their order. Whether a dataset has these 12 dims is decided by its first recording; a dataset cannot mix recordings with and without velocity, and exporting such a mix reports a dimension conflict.

It also includes `meta/taccap_extrinsics.json` (tracker extrinsics) and `meta/xumi_collection_devices.json` (which devices recorded each episode and which version exported it).

- **Pose origin**: the headset and left / right TCP poses in state and action are relative to the headset at the start of each episode, see [Coordinate frames · Origin of exported data](../common/coordinates.md#episode-origin).
- **6-D rotation `r1..r6`**: same convention as the PC Edition — the **first two columns** of the rotation matrix R (world ← body), taken by column: `r1..r3` is the body X axis, `r4..r6` the body Y axis, and the third column is their cross product, see [What each frame records](../pc/recording.md#53). Here "world" is the episode-start headset frame from the bullet above (the recording-time world frame in Dual gripper mode). Under `mirrored-v1` the left-hand TCP is turned 180° about its own X axis, so compared with the same-axes convention `r4..r6` flip sign and `r1..r3` stay the same.
- **Dataset-level declarations**: `meta/info.json` states `tcp_frame_convention` (currently `mirrored-v1`: the left-hand TCP is the right-hand convention rotated 180° about its own X axis) and `headset_mount` (`head` / `neck`). A dataset can only have one mount; exporting a mix is an error.
- **Do not mix with exports from 0.4.3 or earlier**: the pose origin and the left-hand TCP convention both changed, so tell old and new data apart by the two fields above before merging.

### MCAP {#mcap}

The export is a training MCAP: one `.train.mcap` file per recording, built from the same data as the LeRobot dataset in a different container. It holds the state and action aligned to 30Hz, every video stream and the sensor data, and opens directly in Foxglove and similar tools.

This table compares legacy V1 source recordings with Training MCAP. In Collector 0.5.0, Training MCAP images retain their original frame numbers, with improvements to data organization and storage efficiency:

| | Raw recording | Exported `.train.mcap` |
|---|---|---|
| Where | On the backpack's data drive; [download individual recordings](#raw-mcap) in engineering mode | Downloaded or uploaded to a remote backend |
| Rate | Each stream at its device's native rate: visuotactile 120fps, wrist fisheye 30fps, gripper opening and IMU 100Hz | All aligned to 30Hz |
| Images | Raw frames, not rectified | Rectified according to the project settings |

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
