# Versions and upgrades

Serial and version numbers here are examples; go by what you read on your own devices. Full change history: [CHANGELOG](https://github.com/XenseRobotics-AI/xense-taccap-lerobot/blob/main/CHANGELOG.md).

## You must upgrade to the latest versions {#required}

!!! warning "Bring every item up to the versions in the table below before collecting; this is not optional"
    The firmware needs [command set V2.1](#v21) for travel calibration, the images bundled with SDK 0.5.1 fix the [known defects](#ota-when), and `gripper.pos` normalization only holds once all three are in place. An uncalibrated leader, or one on too-old firmware, cannot connect; other mismatches still write to disk "normally", but the data will not line up.

| Component | Minimum | How to check |
|---|---|---|
| `xense-taccap-lerobot` | `0.5.1+xtac.0.1.6` | `pip show lerobot`, or look at `pyproject.toml` |
| `xense.taccap` SDK | **0.5.1** | `python -c "import xense.taccap as t; print(t.__version__)"` |
| Gripper firmware | Leader and follower **≥ 1.3.1** (bundled with SDK 0.5.1) | Run [`calibrate.py`](calibration.md#41) or [read it directly](#check-versions) |
| Encoder calibration on every leader | Zero + travel limit written to flash | [Gripper calibration (zero + travel)](calibration.md#41) |
| Pico OS (headset system) | **≥ 5.15.8** | Headset Settings → General → About; see [Pico4 headset and tracker setup](../common/pico4.md) |
| XTac UMI XR (headset app) | **≥ 0.4.6** | Headset app library; see [Installing XTac UMI XR](../common/pico4.md#pico-app) |
| XenseVR PC Service | ≥ v0.2.0; install v0.2.1 on a new machine | `Version` from `dpkg -s xensevr-pc-service` |

Order (upgrading produces no calibration values, so calibration comes last):

```mermaid
flowchart LR
    A[Pull repo + submodules] --> B[Rebuild xense.taccap] --> C[Flash firmware OTA] --> D[Calibrate each leader]
```

That is [Repo and submodule update](#repo-update) → [Firmware OTA upgrade](#ota) → [Gripper calibration](calibration.md#41).

- Existing data need not be re-recorded; before mixing it with new data, confirm both batches have `gripper.pos` on the same scale.
- After upgrading, redo the environment verification, the device self-check and a short validation episode.

## Compatibility baseline

For collection PC hardware, see [Collection PC requirements](install.md#host-spec).

| Component | Supported range / constraint | Verified baseline |
|---|---|---|
| OS / architecture | Ubuntu 22.04 / 24.04, amd64 | 22.04.5 / 24.04.4, x86_64 |
| Linux kernel | Not a constraint | 6.8 / 6.14 / 7.0 |
| NVIDIA driver | ≥ 570.144 | 570.144 / 580.126.09 / 595.71.05 |
| Python | ≥ 3.12 (`conda_environment.yaml` pins `python=3.12`) | 3.12.13 |
| PyTorch | `torch>=2.2.1,<2.11.0`; `torchvision>=0.21.0,<0.26.0` | 2.10.0 / 0.25.0 |
| `torchcodec` | `>=0.2.1,<0.11.0`, `setup_env.sh` aligns it to the current torch | 0.10.0 |
| PyAV | `av>=15.0.0,<16.0.0`, the install script pins 15.1.0 | 15.1.0 |
| `rerun-sdk` | `>=0.24.0,<0.27.0` | 0.26.2 |
| `opencv-python` | `==4.12.0.88` | 4.12.0.88 |
| NumPy | `>=1.26.4` | 2.2.6 |
| `xense-taccap-lerobot` | Based on lerobot 0.5.1, version `0.5.1+xtac.0.1.6` | `v0.1.6` |
| `xense.taccap` SDK | Matched to the main repo's submodule `third_party/taccap-gripper` | 0.5.1 (tag `v0.5.1`) |
| Gripper firmware | Leader and follower ≥ 1.3.1 | Leader and follower 1.3.1, command set V2.11, bundled with SDK 0.5.1, with `firmware/manifest.json` as the authority |
| `xensesdk` | Provided by the install script | 2.1.2 |
| XenseVR PC Service (`.deb`) | ≥ v0.2.0 (v0.2.0 onward relays [head camera](recording.md#56) frames) | v0.2.1 |
| `xensevr_pc_service_sdk` | In the main repo; links the `.deb`'s C SDK | 0.2.1, the version comes from the `.deb` |

The `.deb` (`/opt/apps/roboticsservice/SDK`) is the only source of the Pico4 C SDK and `--install` does not rebuild it, so a machine still on v0.2.0 builds the bindings against the old SDK.

## Three numbering schemes: V2.1 is a command set, not a firmware version {#v21}

| Number | Current value | What it is |
|---|---|---|
| Wire framing | `V1.8` | How bytes are packed into frames; changes very rarely |
| **Command set** | **`V2.11`** in firmware 1.3.1. Travel calibration requires `V2.1` or later | The commands the firmware implements. `EncoderMaxCal`, used by travel calibration, came with V2.1 (V2.0 fisheye calibration, V1.9 the LED and the private motor parameters) |
| Firmware build | leader ≥ 1.2.0 / follower ≥ 1.1.0 | The specific image; a threshold, not an equality: a higher build (such as leader 1.2.2) supports V2.1 just as well |

New enough is not defect-free; see [Do I need to flash](#ota-when).

## How to check versions {#check-versions}

The firmware version is not in the SN; read it with `GetVersion`. This also prints the SDK version:

```bash
python - <<'EOF'
import xense.taccap as t
from xense.taccap import scan_grippers, LeaderGripper, Cmd
print("xense.taccap", t.__version__, "(needs >= 0.5.1)")
for ep in scan_grippers():
    g = LeaderGripper(mcu_device=ep.mcu_device)   # read-only version query, works for both roles
    ack = g.transport.send_cmd(Cmd.GetVersion, b"", 500)
    print(f"  {ep.firmware_sn}  {ep.side.name:5}  fw={ack.data[0]}.{ack.data[1]}.{ack.data[2]}")
EOF
```

Output before flashing (two leaders on the old `fw` 1.2.5; after flashing it should read 1.3.1):

```text
xense.taccap 0.5.1 (needs >= 0.5.1)
  TCGU01A28Z0023m  Left   fw=1.2.5
  TCGU01A28Z0024m  Right  fw=1.2.5
```

- Open both roles with `LeaderGripper`; `FollowerGripper` refuses a follower with firmware older than 1.2.5.
- Only `mcu_device` is passed and `normalize_position` keeps its default `False`, so an uncalibrated gripper still reports.
- The ACK's fourth byte `build` is always 0; compare by `MAJOR.MINOR.PATCH`.

The other components:

```bash
python - <<'EOF'
import importlib.metadata as M
for p in ("lerobot", "taccap-gripper", "xensesdk", "torch", "torchvision",
          "torchcodec", "av", "rerun-sdk", "opencv-python", "numpy"):
    try:
        print(f"{p:16} {M.version(p)}")
    except M.PackageNotFoundError:
        print(f"{p:16} not installed")
EOF
nvidia-smi --query-gpu=driver_version,name --format=csv,noheader      # must be >= 570.144
dpkg -s xensevr-pc-service 2>/dev/null | grep -E '^(Package|Version|Architecture):'
python -c "import xensevr_pc_service_sdk as xrt; print('pico camera API:', hasattr(xrt, 'has_pico_camera_frame'))"
```

`pip show xensevr-pc-service-sdk` shows the `.deb` version read from `dpkg` at build time; for the head camera interface check `has_pico_camera_frame`; for gripper SNs and roles see the [self-check](quickstart.md#self-check).

## What's new {#whats-new}

After moving to any new version you **must re-run `./setup_env.sh --install`**, see [Repo and submodule update](#repo-update).

### 0.1.6 {#whats-new-016}

Released 2026-11-25. The corresponding `lerobot-xense` version is 0.5.1. Both collection repositories update the SDK submodule to 0.5.1.

- The gripper SDK moves to **0.5.1** and the bundled firmware to leader / follower **1.3.1**; [flash it](#ota). 1.3.1 stores a separate fisheye calibration for 640×480 and 1920×1080 wrist cameras; the SDK adapts to the firmware's capabilities and still runs on 1.2.7 / 1.2.17. Changes in the SDK itself are in [SDK · Migrating from older versions](../sdk/index.md#migrate).
- **Visuotactile image orientation fixed**: the driver used to turn the portrait image landscape with a transpose, which is a 90° clockwise rotation plus a left-right flip, so visuotactile images recorded on the Developer Kit were mirrored relative to the Backpack Kit (contact points and shear directions reversed). It now rotates 90° clockwise, matching the Backpack Kit. Old and new recordings have different visuotactile orientation, so do not mix them in one dataset; flipping an old dataset's visuotactile frames left-right once makes them match the new ones.
- Follower grippers (`--robot.role=follower`) can be recorded: the opening is now read from motor status and converted with the device's own travel calibration, matching the SDK's `g.position()`; read-only, the motor is never enabled.
- 1920×1080 wrist cameras open: MJPEG is requested before resolution and frame rate, so `--robot.wrist_camera_width=1920 --robot.wrist_camera_height=1080` no longer fails with `failed to set fps=30`.
- New visuotactile modules (serials with a role suffix, such as `GSPS01A29Z0023m`) and wrist cameras whose serial ends in an upper-case `S` are recognized.
- Follower firmware 1.2.17 resends an uplink frame when host and gripper transmit at the same time; on followers with the improved control-UART hardware both copies arrive, the old SDK kept both and the controller took one extra step. 0.4.6 drops the duplicate, so motor status in push mode is back to 100Hz.

### 0.1.5 {#whats-new-015}

- Merging datasets (`lerobot-edit-dataset` merge / `aggregate_datasets`) no longer turns the fixed-length columns (`action`, `observation.state`) of video-only datasets into variable-length ones. The merged result used to disagree with its own `info.json` without any error; re-merge datasets merged before to restore them. Recording is unaffected.

### 0.1.4 {#whats-new-014}

- The gripper SDK moves to 0.4.5 and the bundled firmware to leader **1.2.7** / follower **1.2.17**; [flash it](#ota).
- The new firmware moves the IMU / encoder device timestamps to a 1MHz timebase that older host software does not understand. Upgrade to collection 0.1.4 (SDK 0.4.5) before flashing; recording uses host time only, so the data format is unchanged.

### 0.1.3 {#whats-new-013}

!!! warning "Headset dataset fields are renamed and incompatible with older data"
    The headset camera keys `left_head` / `right_head` become `head_left` / `head_right` (the directories under `videos/` are renamed with them), and the head pose dimensions `head_camera.*` become `head.*`, with the same values and meaning, matching the Backpack Kit export. Update any downstream code that reads the datasets to the new names. The `--robot.head_camera_*` config options do not go into the dataset and keep their names.

- The gripper SDK moves to 0.4.4; the bundled firmware is unchanged (leader 1.2.6 / follower 1.2.16). New visuotactile and full-chain check examples, see [SDK examples](../sdk/index.md#tactile).
- The Docker image includes third-party license notices (since 0.1.2).

### 0.1.1 {#whats-new-011}

- The gripper SDK moves to 0.4.3, bundling firmware leader 1.2.6 (unchanged) / follower 1.2.16.
- Follower force-position control (`ForcePositionController`) follows a streamed target more smoothly: tracking lag grows by about 10–15ms, and a stall short of a target that is still moving enters `HOLDING_FORCE` about 150ms later. Collection with leader grippers only is unaffected.

### 0.1.0 {#whats-new-010}

- **`--robot.type` decides whether the headset is recorded**: bimanual setups gain `xtac_umi_g1` (headset stereo and head pose), `bi_taccap_gripper` does not record the headset; `--robot.enable_head_camera` contradicting the type is an error, see [Recording](recording.md#52).
- The gripper SDK moves to 0.4.1, bundling firmware leader 1.2.6 / follower 1.2.14.
- `meta/runtimes/` is no longer written; `meta/info.json` gains `collection_stack`, naming the recording software, see [Dataset](dataset.md#61).
- `lerobot-check-dataset` requires exact video frame counts: missing frames raise an error and extra frames a warning; editing a dataset re-encodes with the collection encoder.
- The Docker image can speak voice prompts from inside the container.
- The repo, submodule and image paths moved to the `XenseRobotics-AI` organization.

## Repo and submodule update {#repo-update}

Both collection repositories, `xense-taccap-lerobot` 0.1.6 and `lerobot-xense` 0.5.1, use SDK submodule 0.5.1. After updating either collection repository, run `git fetch --tags --force` and `git submodule update` there. Then reinstall the SDK in its collection environment. The commands below apply to `xense-taccap-lerobot`:

```bash
git fetch --tags --force
git checkout v0.1.6
git submodule update --init --recursive --progress
./setup_env.sh --install     # realign the dependencies and rebuild xense.taccap
git submodule status         # the submodule should match v0.5.1
```

!!! warning "`xense.taccap` must be rebuilt after pulling the submodule"
    `git submodule update` only updates files and does not rebuild, after which `import xense.taccap` fails with an error like `AttributeError: module 'xense.taccap._taccap_native' has no attribute 'GripperAutoCalConfig'`. Even with an unchanged SDK version (0.4.1, say) there can be C++ changes, so re-run `./setup_env.sh --install` every time, or rebuild just the SDK (no sudo needed):

    ```bash
    cd ~/xense-taccap-lerobot
    LIBRARY_PATH="${CONDA_PREFIX}/lib" \
      uv pip install -e third_party/taccap-gripper --no-deps --no-build-isolation
    python -c "import xense.taccap as t; print(t.__version__)"
    ```

<span id="submodule-ssh"></span>

!!! warning "The submodule URL is SSH"
    On a machine without a GitHub SSH key, [switch to HTTPS](install.md#22) once before cloning or updating. A machine that already updates fine needs nothing and **must not run `git submodule sync`**, which switches back to SSH. The [Docker path](install.md#docker) is unaffected.

## Firmware OTA upgrade {#ota}

### Do I need to flash {#ota-when}

Flash if any of these holds:

- [`calibrate.py`](calibration.md#41) reports `needs command set >= V2.1` and exits;
- the leader will not connect and the error says to do an OTA first;
- the firmware is below 1.3.1 (see the [follower firmware version table](../follower/firmware.md#check-version)): leader and follower must be 1.3.1 or later, and older firmware has known defects.

Unless the board is replaced or the firmware erased, once is enough.

### How to flash

!!! warning "Upgrade the SDK first, then flash the firmware"
    - Images follow the SDK: bring the submodule to SDK 0.5.1 and flash and verify with it to reach 1.3.1; never flash with an SDK older than 0.1.7.
    - Install the matching SDK before updating the firmware. Starting with leader firmware 1.2.7, IMU and encoder device timestamps use a 1MHz timer and wrap after about 71 minutes. The field format is unchanged, but its semantics have changed. Update any application that parses device timestamps.
    - The `version` field in `firmware/manifest.json` is the authority on the image version; do not infer it from the SDK version.

The images live in `third_party/taccap-gripper/firmware/`, current release only, with the version in the file name; each image and its version is in the `manifest.json` there:

```bash
python -c "import json;m=json.load(open('third_party/taccap-gripper/firmware/manifest.json'));[print(i['file'],i['version']) for i in m['images'].values()]"
```

| Image | Role |
|---|---|
| `tc-gu-01-master-1.3.1.bin` | Leader gripper (SN ending in `m`) |
| `tc-gu-01-slave-1.3.1.bin` | Follower gripper (SN ending in `s`) |

Choose by role, not by side (left/right): `TCGU01A28Z0023m` ends in `m`, so use the leader image; both grippers on a setup are often leaders.

```bash
# 1. Confirm each gripper's role
python -c "from xense.taccap import scan_grippers
for g in scan_grippers(): print(g.firmware_sn, '->', 'master' if g.firmware_sn.endswith('m') else 'slave')"

# 2. Flash: every plugged-in gripper gets the image for its role
python third_party/taccap-gripper/python/examples/ota_update.py --all

# 3. After unplug and replug, read back the flashed version with the script in "How to check versions"
```

For step 3, use the script in [How to check versions](#check-versions) to verify firmware 1.3.1. The upgrade preserves motor parameters, motor model, and gripper settings. Upgraded devices retain existing 640×480 calibration. Calibrate 1920×1080 before using that resolution. [Verify opening and travel calibration](calibration.md#41) and complete it if missing.

- The image name is resolved against the path you gave, the SDK root and the SDK's `firmware/`, in that order, so the script can be run from any directory; it is checked before connecting.
- `--target-version` is normally unnecessary: it only tags the verification log and partition metadata; the script looks the version up in `manifest.json` by CRC32, so you need it only for an image `manifest.json` does not know.
- The write takes about 1 second and the reboot about 1–3 seconds; the new firmware goes to the spare partition and replaces the running one only after it verifies, so a failed transfer cannot brick the gripper.

Other forms:

- With one leader (or follower) plugged in, the role alone is enough: `ota_update.py master` / `ota_update.py slave`.
- For one of several of the same role, add the side after the role: `ota_update.py master left` / `ota_update.py slave right` (SDK 0.5.0 and later); or pass the image file name plus a side or SN: `ota_update.py tc-gu-01-master-1.3.1.bin left`.

!!! danger "Flashing the wrong role leaves a gripper that will not start and must be returned to the factory for recovery"
    `ota_update.py` identifies the image by CRC32 against `manifest.json` and refuses a role mismatch unless `--force`; a hand-built image is let through with a note. Do not cut power or unplug anything during the upgrade.

!!! danger "You must unplug and replug once after flashing"
    This is a step of the upgrade, not a troubleshooting move.

    - The soft reset after OTA does not power-cycle the USB serial bridge. The device can appear healthy and still drop status frames until the power cycle below.
    - Unplug and replug only after the gripper has finished rebooting. Leader: unplug and replug USB. Follower: unplug the 24V power cable, wait about 2 seconds and plug it back in, leaving USB connected (controller and motor both run on 24V).
