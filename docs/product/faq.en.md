# Frequently asked questions

Five kinds of questions come up most: coordinate frames, intrinsics and extrinsics, accuracy verification, export and upload, and playback. Each entry gives the answer and where it comes from; the details are in the linked pages. Wherever the two configurations ([Backpack Kit](../backpack/index.md) / [Developer Kit](../pc/index.md)) differ, they are written up separately.

## Coordinate frames {#frames}

??? question "How is the world frame defined, and where is its origin?"
    Right-handed and gravity-aligned, established by the headset:

    | Axis | Direction |
    |---|---|
    | Origin | Where the headset was when the frame was established (or reset) |
    | X | Forward, along the normal of the headset's front camera mounting face |
    | Y | Left |
    | Z | Up |

    - **Backpack Kit**: each time you start recording, the headset rebuilds the world frame at its current position, oriented by gravity; every recording has its own world frame, and restarting XR does not affect the data.
    - **Developer Kit**: established and frozen the moment XR starts; **restarting XR establishes a new frame**, so do not restart it while collecting one dataset.

    See [The world frame](../common/coordinates.md#world).

??? question "Why do two recordings' pose values not line up?"
    - **Backpack Kit**: export takes **the headset position at frame 0 of each recording** as the origin and that frame's horizontal heading as the X axis, with translation and yaw removed (pitch and roll kept). Pico's frame reset only zeroes heading and height, so the horizontal position can still be off by a few centimetres to tens of centimetres; zeroing each episode is what makes the starting point consistent within a dataset. "Dual gripper" mode records no headset pose and skips this transform. See [Origin of exported data](../common/coordinates.md#episode-origin).
    - **Developer Kit**: it uses the world frame above directly, with **no** per-episode zeroing. If XR was restarted before recording, the two episodes are offset as a whole, and they can only be treated as separate datasets.

??? question "What is the 6-D rotation `r1..r6` in a pose?"
    The **first two columns** of the rotation matrix R (world ← body), taken by column: `r1..r3` is the body X axis and `r4..r6` the body Y axis, both as directions in the world frame; the third column is the cross product of the two, which you can recompute yourself.

    The Backpack Kit's exported left-hand TCP is turned 180° about its own X axis under the `mirrored-v1` convention, so compared with the same-axes convention **`r4..r6` flip sign and `r1..r3` stay the same**. `tcp.*` and `head.*` are taken the same way. See [What each frame records](../pc/recording.md#53) and [Export formats](../backpack/projects-export.md#lerobot).

??? question "What are `tcp.*` and `head.*`, and are they in the same world frame?"
    - **`tcp.*`**: the gripper tip (the midpoint of the two fingers), converted from the tracker pose through the built-in tracker-to-tip transform. The Developer Kit dataset does not carry the raw tracker pose (the `tracker pose` in the Rerun panel is for inspection only); the Backpack Kit's raw MCAP records headset and tracker poses, and what gets exported is the converted `tcp.*`. The gripper's own frame, the tip definition and the tracker mounting position are set by the URDF / MJCF in [XTac-UMI-Description](https://github.com/XenseRobotics-AI/xtac-umi-description); to change the transform, see [RobotConfig](../pc/recording.md#robotconfig).
    - **`head.*`**: the headset pose, mapped into the same world frame through the same Pico→world transform, with the same layout. It is both an observation and an action: a policy can command the head's orientation just as it commands a gripper.

## Intrinsics and extrinsics {#calibration}

??? question "Where are the wrist fisheye camera's intrinsics, and can an uncalibrated gripper be used?"
    The intrinsics live in **each gripper's own flash**. For a gripper that was never calibrated, the SDK falls back to a set of built-in reference intrinsics and prints a warning: rectification does not fail, but it is only good enough for viewing — to measure in pixels on the rectified image, write this gripper's calibration first.

    - Read: `g.calibration.resolve_fisheye()` returns `(cal, is_reference, reason)`; `read_intrinsics.py` exports them read-only.
    - Write: `fisheye_cal.py set-fisheye right --from-npz cam.npz` (add `--follower` for a follower gripper).
    - When recording on the Developer Kit, `--robot.wrist_undistort=true` rectifies with this gripper's flash intrinsics before writing; falling back to the reference intrinsics warns and is recorded in `meta/hardware.json`. See [Wrist camera fisheye undistortion](../pc/recording.md#57).

    How the parameters are stored in the file, and how to rebuild the rectification in OpenCV, is covered in the next two questions.

??? question "How are the undistortion parameters stored in an `.xhe.mcap`, and what does each field mean?"
    They live in the file-level metadata record `xhe.capture`, under the `taccap.recording` key, as `xumi.camera_calibration.v1`, keyed by camera topic; the wrist camera is `/camera/{left|right}/fisheye/h264`. Below is the actual content from a 1920×1080 sample (numbers truncated):

    ```json
    {
      "rectify_kind": "fisheye",
      "source_size": [1920, 1080],
      "rectified": false,
      "rectify_enabled": false,
      "rectify_config": {
        "fx": 474.6485, "fy": 473.8540, "cx": 969.8588, "cy": 555.7504,
        "k1": -0.01787, "k2": -0.00044, "k3": -0.00084, "k4": -0.00006,
        "calibrated_width": 1920, "calibrated_height": 1080,
        "balance": 0.0, "edge_compression": 0.0
      },
      "projection": {
        "model": "opencv_fisheye",
        "width": 1920, "height": 1080,
        "camera_matrix": [[474.6485, 0.0, 969.8588], [0.0, 473.8540, 555.7504], [0.0, 0.0, 1.0]],
        "distortion_coefficients": [-0.01787, -0.00044, -0.00084, -0.00006]
      }
    }
    ```

    | Field | Meaning |
    |---|---|
    | `source_size` | Width and height of the raw wrist frames in this file |
    | `rectified` | Whether the pixels in the file are **already** rectified. `false` means raw fisheye; if `true`, do not rectify again |
    | `rectify_enabled` | Export switch frozen at record start: whether export applies undistortion |
    | `rectify_config` | The undistortion recipe. Independent of whether the pixels are already rectified, so the remap table can be rebuilt offline |
    | `fx` / `fy` | Focal length in pixels, in the units of `calibrated_width × calibrated_height` |
    | `cx` / `cy` | Principal point in pixels, on the same basis |
    | `k1`–`k4` | Kannala-Brandt radial distortion coefficients acting on the incidence angle θ; **resolution-independent** and never scaled |
    | `calibrated_width` / `calibrated_height` | Resolution the eight intrinsics were calibrated at: 640×480 (VGA slot) or 1920×1080 (the 1080p slot introduced in firmware 1.3.1) |
    | `balance` | Framing 0–1: 0 = natural focal length cropped to no black border; 1 = 0.70 wide view keeping the full-frame border |
    | `edge_compression` | Edge compression 0–1: 0 = standard pinhole projection; 1 = progressive edge compression, a wider usable view with less stretch |
    | `projection` | Geometry of the pixels in this file. For raw fisheye it is the `opencv_fisheye` K and D, already converted to `source_size` |

    The eight intrinsics are written into each gripper's flash by the production test tool; xhe only records the copy read at record start together with its calibration resolution, so the same remap table can be rebuilt on a machine without the device. The device uses the OpenCV fisheye (Kannala-Brandt) model:

    ```text
    f' = f × (1 − 0.30 · balance)          # balance 0 → natural focal; 1 → 0.70 wide
    α  = 1 − 0.50 · edge_compression       # 0 → standard pinhole; 1 → atan edge compression
    r  = |((u − cx)/f'x, (v − cy)/f'y)|    # pixel (u, v) in the undistorted image
    θ  = atan(α · r) / α
    θd = θ · (1 + k1θ² + k2θ⁴ + k3θ⁶ + k4θ⁸)
    x  = cx + fx · (u − cx)/f'x · θd/r     # same for y
    ```

    - **Valid pixels**: the source coordinate must lie inside the frame and inside a circle centred on the principal point with radius `0.99 × min(cx, W−1−cx, cy, H−1−cy)`. This lens's image circle is essentially inscribed in the frame height, so undistorting the whole frame leaves black borders all around.
    - **Crop**: `balance = 0` takes the largest centred all-valid rectangle; `balance = 1` uses the full frame and keeps the black border; values in between interpolate linearly. The crop is then scaled back to `source_size`, so the shape matches the raw frames.
    - **The two intrinsics slots are not interchangeable**: 640×480 and 1920×1080 are different crops, so `fx` / `cx` cannot be scaled per axis. Only a 4:3 capture can reuse the 640×480 intrinsics by scaling; a 16:9 capture must use the 1080p slot, otherwise the recording is flagged with a size mismatch and recording is refused while correction is on.
    - **Intrinsic source**: `fisheye_calibration_sources` in the same recording says whether each side is `per_unit` (calibrated on this gripper) or `model_default` (model-level reference intrinsics).
    - **In Foxglove / Rerun**: the `/camera/{side}/wrist/calibration` channel (`foxglove.CameraCalibration`, with the model reported as `kannala_brandt`) renders the undistorted view directly.

??? question "How do I rectify the wrist fisheye, crop the black border and save it with OpenCV?"
    The script below reads the calibration and the wrist video, decodes one frame, undistorts and crops it with the device's recipe, and saves the result. It has been run against 0.5.x `.xhe.mcap` files (1920×1080, both sides).

    ```bash
    pip install numpy opencv-python-headless mcap
    python xhe_fisheye.py EP-xxxx.xhe.mcap --side left --frame 300 -o left.png            # single frame
    python xhe_fisheye.py EP-xxxx.xhe.mcap --side left --frame 0 --count 90 -o left.mp4  # 90 consecutive frames to mp4
    python xhe_fisheye.py EP-xxxx.xhe.mcap --side left --frame 300 --no-resize -o crop.png  # crop only, keep the cropped size
    python xhe_fisheye.py EP-xxxx.xhe.mcap --side left --verify                           # cross-check against cv2.fisheye
    ```

    ```python
    #!/usr/bin/env python3
    # Read the wrist fisheye calibration and video from an .xhe.mcap, undistort and crop with the
    # same geometry the device uses, then save a single frame, several frames or an mp4.
    # Requires: pip install numpy opencv-python-headless mcap
    # Usage:
    #   python xhe_fisheye.py EP.xhe.mcap --side left --frame 300 -o left.png
    #   python xhe_fisheye.py EP.xhe.mcap --side left --frame 0 --count 90 -o left.mp4
    #   python xhe_fisheye.py EP.xhe.mcap --side left --frame 300 --no-resize -o crop.png
    #   python xhe_fisheye.py EP.xhe.mcap --side left --verify
    import argparse, json, os, tempfile
    import numpy as np
    import cv2
    from mcap.reader import make_reader


    def read_calibration(path, side):
        key = f'/camera/{side}/fisheye/h264'
        with open(path, 'rb') as f:
            for md in make_reader(f).iter_metadata():
                if md.name == 'xhe.capture':
                    episode = json.loads(md.metadata['taccap.recording'])
                    cameras = json.loads(episode['xumi.camera_calibration.v1'])['cameras']
                    if key in cameras:
                        cal = cameras[key]
                        if cal.get('rectified'):
                            raise SystemExit('rectified=true: the pixels are already rectified, do not undistort again')
                        return cal
        raise SystemExit(f'{path} has no calibration for {key}')


    def varint(buf, i):
        value = shift = 0
        while True:
            byte = buf[i]; i += 1
            value |= (byte & 0x7F) << shift
            if not byte & 0x80:
                return value, i
            shift += 7


    def video_payload(buf):
        # foxglove.CompressedVideo: take only field 3 (the H.264 data)
        i = 0
        while i < len(buf):
            key, i = varint(buf, i)
            field, wire = key >> 3, key & 7
            if wire == 2:
                n, i = varint(buf, i)
                value, i = buf[i:i + n], i + n
                if field == 3:
                    return value
            elif wire == 0:
                _, i = varint(buf, i)
            elif wire == 5:
                i += 4
            elif wire == 1:
                i += 8
        return None


    def iter_frames(path, side, start, count):
        # Write the stream to a temp file, decode it with OpenCV, stop after start+count frames
        with tempfile.NamedTemporaryFile(suffix='.h264', delete=False) as tmp:
            stream = tmp.name
        try:
            with open(path, 'rb') as f, open(stream, 'wb') as out:
                for _, _, msg in make_reader(f).iter_messages(topics=[f'/camera/{side}/wrist/video']):
                    data = video_payload(msg.data)
                    if data:
                        out.write(data)
            cap = cv2.VideoCapture(stream)
            for index in range(start + count):
                ok, frame = cap.read()
                if not ok:
                    raise SystemExit(f'decoding failed at frame {index} (fewer than {start + count} frames?)')
                if index >= start:
                    yield index, frame
            cap.release()
        finally:
            os.unlink(stream)


    def crop_roi(valid, balance):
        # Largest centered all-valid rectangle (24 bisection steps), then interpolate to full frame by balance
        h, w = valid.shape
        integral = np.zeros((h + 1, w + 1), np.int64)
        integral[1:, 1:] = np.cumsum(np.cumsum(~valid, axis=0), axis=1)

        def centered(scale):
            cw = min(max(int(np.floor(w * scale + 0.5)), 1), w)
            ch = min(max(int(np.floor(h * scale + 0.5)), 1), h)
            left, top = (w - cw) // 2, (h - ch) // 2
            return left, top, left + cw, top + ch

        low, high = 0.05, 1.0
        for _ in range(24):
            mid = (low + high) / 2
            l, t, r, b = centered(mid)
            if integral[b, r] - integral[t, r] - integral[b, l] + integral[t, l] == 0:
                low = mid
            else:
                high = mid
        l, t, r, b = centered(low)
        k = max(0.0, min(balance, 1.0))
        l = int(np.floor(l * (1 - k) + 0.5)); t = int(np.floor(t * (1 - k) + 0.5))
        r = int(np.floor(r + (w - r) * k + 0.5)); b = int(np.floor(b + (h - b) * k + 0.5))
        l, t = max(0, l), max(0, t)
        return l, t, min(r, w) - l, min(b, h) - t


    def build_maps(cal):
        # Same geometry as the device's build_fisheye_undistort_map; returns remap tables, valid mask, crop window
        w, h = cal['source_size']
        recipe = cal['rectify_config']
        K = np.array(cal['projection']['camera_matrix'], np.float64)
        D = np.array(cal['projection']['distortion_coefficients'], np.float64)
        balance = float(np.clip(recipe.get('balance', 0.0), 0.0, 1.0))
        alpha = 1.0 - 0.5 * float(np.clip(recipe.get('edge_compression', 0.0), 0.0, 1.0))

        Kn = K.copy()
        Kn[0, 0] *= 1.0 - 0.30 * balance   # balance 0: natural focal length, 1: the 0.70 wide view
        Kn[1, 1] *= 1.0 - 0.30 * balance

        xs, ys = np.meshgrid(np.arange(w, dtype=np.float64), np.arange(h, dtype=np.float64))
        nx = (xs - Kn[0, 2]) / Kn[0, 0]
        ny = (ys - Kn[1, 2]) / Kn[1, 1]
        r = np.hypot(nx, ny)
        theta = np.arctan(alpha * r) / alpha
        t2 = theta * theta
        theta_d = theta * (1 + D[0] * t2 + D[1] * t2 ** 2 + D[2] * t2 ** 3 + D[3] * t2 ** 4)
        ratio = np.where(r > 1e-12, theta_d / np.maximum(r, 1e-12), 1.0)
        sx = K[0, 2] + K[0, 0] * nx * ratio
        sy = K[1, 2] + K[1, 1] * ny * ratio

        valid = (sx >= 0) & (sy >= 0) & (sx <= w - 1) & (sy <= h - 1)
        radius = 0.99 * min(K[0, 2], w - 1 - K[0, 2], K[1, 2], h - 1 - K[1, 2])
        if radius > 0:
            valid &= (sx - K[0, 2]) ** 2 + (sy - K[1, 2]) ** 2 <= radius * radius
        map_x = np.where(valid, sx, -2.0).astype(np.float32)   # -2: no valid source, remap outputs black
        map_y = np.where(valid, sy, -2.0).astype(np.float32)
        return dict(map_x=map_x, map_y=map_y, valid=valid, K=K, Kn=Kn, D=D, alpha=alpha,
                    balance=balance, size=(w, h), roi=crop_roi(valid, balance))


    def verify(m):
        # Cross-check against OpenCV's own implementation (comparable only when edge_compression=0)
        if abs(m['alpha'] - 1.0) > 1e-9:
            print('edge_compression != 0: OpenCV has no equivalent, skipping the cross-check'); return
        rx, ry = cv2.fisheye.initUndistortRectifyMap(m['K'], m['D'], np.eye(3), m['Kn'], m['size'], cv2.CV_32FC1)
        err = np.hypot(m['map_x'] - rx, m['map_y'] - ry)[m['valid']]
        print(f'cv2.fisheye cross-check: {err.size} valid pixels, max error {err.max():.4f} px, mean {err.mean():.5f} px')


    def process(frame, m, resize):
        full = cv2.remap(frame, m['map_x'], m['map_y'], cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        l, t, cw, ch = m['roi']
        crop = full[t:t + ch, l:l + cw]
        return cv2.resize(crop, m['size'], interpolation=cv2.INTER_LINEAR) if resize else crop


    def main():
        ap = argparse.ArgumentParser()
        ap.add_argument('mcap')
        ap.add_argument('--side', default='left', choices=['left', 'right'])
        ap.add_argument('--frame', type=int, default=0, help='first frame index')
        ap.add_argument('--count', type=int, default=1, help='number of consecutive frames')
        ap.add_argument('--no-resize', action='store_true', help='save the cropped size, do not resize back to the capture size')
        ap.add_argument('--verify', action='store_true', help='cross-check against cv2.fisheye and exit')
        ap.add_argument('-o', '--out', default='rectified.png', help='.png / .mp4 / directory')
        args = ap.parse_args()

        cal = read_calibration(args.mcap, args.side)
        m = build_maps(cal)
        print('source_size:', m['size'], 'balance:', m['balance'], 'alpha:', m['alpha'], 'crop roi:', m['roi'])
        if args.verify:
            verify(m); return

        writer = None
        if args.out.endswith('.png') is False and args.out.endswith('.mp4') is False:
            os.makedirs(args.out, exist_ok=True)
        for index, frame in iter_frames(args.mcap, args.side, args.frame, args.count):
            out = process(frame, m, not args.no_resize)
            if args.out.endswith('.mp4'):
                if writer is None:
                    writer = cv2.VideoWriter(args.out, cv2.VideoWriter_fourcc(*'mp4v'), 30.0, (out.shape[1], out.shape[0]))
                writer.write(out)
            else:
                path = args.out if args.out.endswith('.png') else os.path.join(args.out, f'{index:06d}.png')
                cv2.imwrite(path, out)
        if writer is not None:
            writer.release()
        print('saved:', args.out, 'output shape:', out.shape)


    if __name__ == '__main__':
        main()
    ```

    Output:

    ```text
    source_size: (1920, 1080) balance: 0.0 alpha: 1.0 crop roi: (104, 58, 1711, 963)
    saved: left.png output shape: (1080, 1920, 3)
    ```

    - The output has the same size as the raw frame (the crop is scaled back); to see the bare crop only, drop `cv2.resize` from the `return` and return the crop directly.
    - If you already have a single frame as an image, drop `read_frame` and use `cv2.imread` instead.
    - Do not run it on a file with `rectified: true`; and do not change `cx` to centre the image.
    - Long recordings write the whole stream to a temporary file (as much space as the recording); to look at only the opening frames, `break` out of the loop early.

??? question "Where do the tactile intrinsics / rectification parameters come from?"
    They are fixed by the sensor model; nothing is calibrated on site. The reference image is each episode's first frame of the `rectify` stream, and at export it is geometrically rectified in the orientation chosen for the project (700×400 by default, or 400×700 with a further 90° counterclockwise). Recording always keeps the raw image; rectification happens only at export. See [Wrist fisheye rectification](../backpack/system.md#undistort) and [Export formats](../backpack/projects-export.md#lerobot).

??? question "Do I need to calibrate the tracker-to-gripper-tip extrinsics myself?"
    No: there is one built-in transform per side. Check it yourself:

    ```bash
    python -m lerobot.robots.taccap_gripper.check_tracker --side right
    ```

    It prints `raw` (the tracker's own pose) and `ee` (the tip pose) at 10Hz. **Pivot check**: rest the midpoint of the two fingers on a fixed point and turn the handle; `ee xyz` should barely move while `raw xyz` changes widely — if not, the tracker is mounted wrong. See [Pico4U tracker self-check](../pc/calibration.md).

??? question "Which extrinsics come with the exported data?"
    The Backpack Kit's exported LeRobot dataset carries `meta/taccap_extrinsics.json`, which records **per episode** `tracker_bindings` (which tracker is bound to which side), `tracker_to_ee` (the tracker-to-tip transform used for that episode, including its version number) and `gripper_open_rad` (each gripper's full opening travel read at record start, used to normalise the encoder readings); data exported under an earlier rule also carries `legacy_extrinsics` / `legacy_world_pose` flags. `meta/xumi_collection_devices.json` records which device set and which version exported each recording. See [Export formats](../backpack/projects-export.md#lerobot).

??? question "How do I get the headset stereo cameras' intrinsics and extrinsics?"
    XTac UMI XR delivers them along with the camera parameters, referenced to **the headset body (head pose)**:

    - Extrinsics: the main field `cameraExtrinsics` is already the head pose extrinsics (`cameraExtrinsicsReferenceFrame=native_pico_head_pose`), so **the receiving side must not multiply by `T_H_I` again**; the SDK's original values are in `cameraExtrinsicsSdk`.
    - Intrinsics: computed for each reopened capture from the per-eye width and height and the FOV.
    - Only `640x480` (default), `1024x768` and `1280x960` are supported, all 4:3; any other value, or a first frame whose size disagrees, is an error.

    Developer Kit parameters are in [Optional: head camera](../pc/recording.md#56).

## Accuracy and verification {#accuracy}

??? question "What is the nominal accuracy, and how do I verify the pose chain?"
    | Metric | Nominal |
    |---|---|
    | Positioning | < 3mm |
    | Multi-device time sync | 5ms |
    | Visuotactile force accuracy / deformation accuracy | 0.2N / 0.1mm |
    | Headset pose streaming | [XTac UMI XR](../common/pico4.md#pico-app) sends the headset pose to the collection unit |
    | Tactile video and gripper IMU | XHE records tactile video at 60fps and the gripper IMU at 100Hz. Through the SDK, gripper firmware 1.3.1 can report accelerometer and gyroscope at up to 1125Hz, magnetometer up to 100Hz |

    These are system specifications, not a per-unit factory report; real accuracy depends on the tracker's field of view, mounting and site lighting. You can verify it yourself in three steps:

    1. **Stillness for drift**: leave the gripper on the table without moving it; the pose should fluctuate at the millimetre level, not wander steadily.
    2. **Pivot check**: rest the midpoint of the two fingers on a fixed point and turn; `ee xyz` should barely move. This one catches wrong mounting, reversed bindings and a wrong transform at once.
    3. **Trajectory review**: under `--display_data=true` the gripper is drawn as a triad at `tcp.*` with a trail; lying flat, it should read X forward / Y left / Z up. See [The pose view during collection](../common/coordinates.md#world-view).

    Source: [Technical specifications](specs.md#tracking).

??? question "How do I verify that a dataset itself is complete?"
    - **Developer Kit**: `lerobot-check-dataset --repo-id <org>/<name>` checks that `meta/` is complete, the episode count agrees, parquet row counts and indices are contiguous, and there are no NaNs; video frame counts must be exactly equal. Run it before uploading or sharing. See [Checking the data](../pc/dataset.md#62).
    - **Developer Kit visualization**: the Doctor panel in [`xense-lerobot-viewer`](https://github.com/XenseRobotics-AI/xense-lerobot-viewer) runs 13 read-only checks, and can replay against the 3D URDF for comparison.
    - **Backpack Kit**: a quality check runs automatically on stopping and marks the episode "data suspect" if any of these hits (too short, a camera channel with zero frames, tracking lost for more than 20%, a missing tactile rectification recipe, a frame rate below nominal for more than 5%); there is also a [precheck](../backpack/projects-export.md#export) before export. See [After stopping](../backpack/monitor-record.md#record-stop).

??? question "How do I check that the gripper opening reading is correct?"
    Closed, `gripper.pos` should read about 0; fully open, it reaches 1.0. If it clearly falls short of 1.0 at full open, that unit is badly calibrated and needs recalibrating; on the Developer Kit, a gripper that was never calibrated is refused at connect. See [Confirm it took effect](../pc/calibration.md#413).

    This is **travel (opening) calibration**, a different thing from the fisheye intrinsics: an uncalibrated fisheye falls back to the reference intrinsics and collection carries on as normal, while an uncalibrated opening makes the reading untrustworthy or refuses the connection.

??? question "How valuable is tactile data for training? Does a grasp that touches nothing hurt?"
    Tactile is the core modality. In a grasp that touches nothing the tactile image shows no contact deformation, so that frame carries almost no information; while collecting, watch the preview to confirm the grasp makes real contact, see [Collection standards](../pc/recording.md#practice). Raw tactile is 640×480 at up to 120Hz, and it is rectified according to the project settings at export.

## Export and upload {#export}

??? question "What can the Backpack Kit export, and where can it be uploaded?"
    - **Formats**: XHE projects download a ZIP per task or upload the original `.xhe.mcap`; V1 projects export **LeRobotDataset v3.0** (`meta/` + `data/` + `videos/`, 30fps) or **Training MCAP** (`.train.mcap`, aligned to 30Hz). New projects default to XHE; choose V1 when creating a project whose downstream needs LeRobot or Training MCAP. See [Export formats](../backpack/projects-export.md#formats).
    - **Destination**: download the archive to a tablet / computer, or upload to ModelScope, S3, Tencent Cloud COS, FTP / FTPS or NFS (STS supports MCAP only). The file list is shown before uploading, and the transfer starts only after you confirm. See [Upload to remote](../backpack/projects-export.md#upload).

??? question "Why is disk space not freed after uploading?"
    Local files are kept by default. To free space you have to **archive** separately (tick "Automatically archive after upload" when uploading, or archive by hand later). Archiving deletes the raw files, after which the recording cannot be replayed, re-exported or downloaded as raw MCAP. See [Archive](../backpack/projects-export.md#archive).

??? question "Why does it ask for a re-export after an upgrade?"
    The first export after upgrading to 0.5.0 rebuilds the old export cache. Historical changes: 0.4.6 changed the pose origin and the left-hand convention, and 0.4.7 changed to taking each camera's nearest frame independently and interpolating pose and opening at the frame timestamp. Recordings whose raw files are still kept can be re-exported following the [export version notes](../backpack/troubleshooting.md#export).

??? question "Can Backpack Kit and Developer Kit data be merged for training?"
    Yes: both are LeRobotDataset v3. But camera key names and field layout differ, so compare each side's `meta/info.json` before merging; for the Backpack Kit also use `tcp_frame_convention` (currently `mirrored-v1`) to distinguish the left- and right-hand conventions. See [How the two differ](editions.md).

??? question "How large is one dataset?"
    A Backpack Kit LeRobot dataset is about **0.5GB per hour**, set mainly by the project's "Export quality" (High quality / Standard / Compact, chosen when the project is created and not changeable afterwards). See [LeRobot dataset size](../backpack/troubleshooting.md#export). For the Developer Kit see [storage planning](../pc/dataset.md#storage-planning).

??? question "How is data delivered on the Developer Kit?"
    Recordings live under `$HF_LEROBOT_HOME`; uploading is both an off-site backup and the delivery:

    ```bash
    lerobot-push-dataset-to-hub \
        --repo-id <your_org>/<your_dataset> \
        --dataset-path ~/.cache/huggingface/lerobot/<your_org>/<your_dataset>
    ```

    Optional `--private`, `--upload-large-folder` and `--no-videos`; run `hf auth login` before uploading, and run `lerobot-check-dataset` once. See [Pushing to the Hugging Face Hub and backup](../pc/dataset.md#64).

??? question "How does a raw recording differ from an exported MCAP?"
    XHE writes `.xhe.mcap` directly, retains native stream rates and sensor readings, and opens in Foxglove; a V1 export produces `.train.mcap` aligned to 30Hz, with images corrected according to project settings. Legacy V1 engineering mode also supports downloading individual raw recordings for analysis. See [MCAP](../backpack/projects-export.md#mcap).

## Replay {#replay}

??? question "How do I watch a recording?"
    - **Backpack Kit**: once an XHE recording is finalized, click "Playback" on its row on the console's Project page; archived recordings cannot be replayed. Playback cannot run alongside live preview or an export, see [Playback](../backpack/projects-export.md#playback).
    - **Developer Kit while recording**: `--display_data=true` opens Rerun for the live views, scalars and the `/world` 3D trajectory (trail about 3 seconds).
    - **Developer Kit after recording**: open it locally with `xense-lerobot-viewer`; the video and telemetry timelines are synced, and 3D URDF replay treats the pose as the end-effector TCP by default; you can also upload and view it online in the LeRobot Dataset Visualizer. See [Replay and visualization](../pc/dataset.md#replay).

??? question "Can `lerobot-replay` play recorded actions back onto real hardware?"
    **Not with XTac UMI's gripper types**: `send_action()` on `taccap_gripper` / `bi_taccap_gripper` / `xtac_umi_g1` is a no-op — the collection grippers are passive demonstration devices whose motors are not commanded by the program, and the opening is moved by hand. Replaying these datasets therefore neither drives the gripper nor raises an error.

    To execute on real hardware, implement a `send_action()` adapter on **your own robot**, then point `lerobot-replay` at that robot type.

??? question "The 3D trajectory does not match the video on replay?"
    First confirm that the video and the data are from the same episode (switch episodes in the viewer), then that the dataset has not been edited (`lerobot-edit-dataset` re-encodes the video). Pose jumps usually mean a tracker was lost (on the Developer Kit, also that XR was restarted) during collection; see [Pose anomalies on the monitor page](../backpack/troubleshooting.md#tracker).
