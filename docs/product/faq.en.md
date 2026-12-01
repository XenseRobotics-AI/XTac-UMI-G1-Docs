# Frequently asked questions

The five kinds of questions customers ask most: how the coordinate frames are defined, where the intrinsics and extrinsics come from, how to verify data accuracy, how to export and upload data, and how to replay recorded data. Each entry gives the answer and where it comes from; the details are in the linked pages.

Both configurations ([Backpack Kit](../backpack/index.md) / [Developer Kit](../pc/index.md)) use the same grippers and headset, and the sensor-side definitions are identical; wherever the two differ below, they are written up separately.

## Coordinate frames {#frames}

??? question "How is the world frame defined, and where is its origin?"
    Right-handed and gravity-aligned, established by the headset:

    | Axis | Direction |
    |---|---|
    | Origin | Where the headset was when the frame was established (or reset) |
    | X | Forward, along the normal of the headset's front camera mounting face |
    | Y | Left |
    | Z | Up |

    - **Backpack Kit**: each time you press start recording, the headset resets it from that frame's gravity direction; every recording has its own world frame, and restarting XR does not affect the data.
    - **Developer Kit**: established and frozen when XR starts; **restarting XR establishes a new frame**, changing both the origin and the orientation, so do not restart it while collecting one dataset.

    See [The world frame](../common/coordinates.md#world).

??? question "Why do the pose values of two recordings not line up?"
    The reason differs between the two:

    - **Backpack Kit**: from 0.4.6, exported state and action take **the headset position at frame 0 of each recording** as the origin and the headset's horizontal heading at frame 0 as the X axis, with translation and yaw removed (pitch and roll kept). This is deliberate: when Pico resets its frame it only zeroes heading and height, and the horizontal position can still be off by a few centimetres to tens of centimetres; zeroing each episode makes the starting point consistent within a dataset. "Dual gripper" mode records no headset pose and skips this transform. See [Origin of exported data](../common/coordinates.md#episode-origin).
    - **Developer Kit**: it uses the world frame above directly, with **no** per-episode zeroing. If XR was restarted before recording, two episodes' poses are offset as a whole, and they can only be treated as separate datasets.

??? question "What is the 6-D rotation `r1..r6` in a pose?"
    The **first two columns** of the rotation matrix R (world ← body), taken by column:

    - `r1..r3` = the first column = the direction of the body X axis in the world frame;
    - `r4..r6` = the second column = the body Y axis;
    - the third column is the cross product of the first two; recompute it yourself.

    The Backpack Kit's exported left-hand TCP is turned 180° about its own X axis under the `mirrored-v1` convention, so compared with the same-axes convention **`r4..r6` flip sign and `r1..r3` stay the same**. `tcp.*` and `head.*` are taken the same way. See [What each frame records](../pc/recording.md#53) and [Export formats](../backpack/projects-export.md#lerobot).

??? question "Which point does `tcp.*` refer to, and how does it relate to the tracker pose?"
    `tcp.*` is the **gripper tip** (the midpoint of the two fingers) in the world frame, converted from the tracker pose through the built-in tracker-to-tip transform. On the Developer Kit the raw tracker pose is not written to the dataset (the `tracker pose` in the Rerun panel is for inspection only); the Backpack Kit's raw MCAP does record headset and tracker poses, and the exported dataset carries the converted `tcp.*`. The gripper's own frame, the tip definition and the tracker mounting position are set by the URDF / MJCF in [XTac-UMI-Description](https://github.com/XenseRobotics-AI/XTac-UMI-Description); to change the transform, see [RobotConfig](../pc/recording.md#robotconfig).

??? question "Which frame is `head.*` in? Is it the same world frame as `tcp.*`?"
    Yes. The headset's Pico pose is mapped into the world frame that `tcp.*` lives in through the same Pico→world transform as the trackers, with the same position and 6-D rotation layout. So `head.*` is both an observation and an action: a policy can command the head's orientation just as it commands a gripper.

## Intrinsics and extrinsics {#calibration}

??? question "Where are the wrist fisheye camera's intrinsics, and can an uncalibrated gripper be used?"
    The intrinsics live in **each gripper's own flash**. For a gripper that was never calibrated, the SDK automatically falls back to a set of built-in reference intrinsics and prints a warning: rectification does not fail, but it is only good enough for viewing — to measure in pixels on the rectified image, write this gripper's calibration first.

    - Read: `g.calibration.resolve_fisheye()` in the SDK returns `(cal, is_reference, reason)`; the `read_intrinsics.py` script exports them read-only.
    - Write: `fisheye_cal.py set-fisheye right --from-npz cam.npz` (add `--follower` for a follower gripper).
    - When recording on the Developer Kit, `--robot.wrist_undistort=true` rectifies with this gripper's flash intrinsics before writing; falling back to the reference intrinsics warns and is recorded in `meta/hardware.json`. See [Wrist camera fisheye undistortion](../pc/recording.md#57).

    Field-by-field meanings and a ready-to-run OpenCV example are in the next two questions.

??? question "How are the undistortion parameters stored in an `.xhe.mcap`, and what does each field mean?"

    They live in the file-level metadata record `xhe.capture`, under the `taccap.recording` key, as `xumi.camera_calibration.v1`, keyed by camera topic; the wrist camera is `/camera/{left|right}/fisheye/h264`. Below is the actual content from a 1920×1080 recording (numbers truncated):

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
    | `balance` | Framing 0–1: 0 = natural focal length cropped to no black border; 1 = 0.70× wide view keeping the full-frame border |
    | `edge_compression` | Edge compression 0–1: 0 = standard pinhole projection; 1 = progressive edge compression, a wider usable view with less stretch |
    | `projection` | Geometry of the pixels in this file. For raw fisheye it is the `opencv_fisheye` K and D, already converted to `source_size` |

    The eight intrinsics are written into each gripper's flash by the production test tool; the xhe file only records the copy read at record start together with its calibration resolution, so the same remap table can be rebuilt on a machine without the device.

    The device rebuilds the projection with the OpenCV fisheye (Kannala-Brandt) model:

    ```text
    f' = f × (1 − 0.30 · balance)          # balance 0 → natural focal; 1 → 0.70× wide
    α  = 1 − 0.50 · edge_compression       # 0 → standard pinhole; 1 → atan edge compression
    r  = |((u − cx)/f'x, (v − cy)/f'y)|    # pixel (u, v) in the undistorted image
    θ  = atan(α · r) / α
    θd = θ · (1 + k1θ² + k2θ⁴ + k3θ⁶ + k4θ⁸)
    x  = cx + fx · (u − cx)/f'x · θd/r     # same for y
    ```

    - **Valid pixels**: the source coordinate must lie inside the frame and inside a circle centred on the principal point with radius `0.99 × min(cx, W−1−cx, cy, H−1−cy)`. This lens's image circle is essentially inscribed in the frame height, so undistorting the whole frame leaves black borders at the top, bottom and sides.
    - **Crop**: `balance = 0` takes the largest centred all-valid rectangle; `balance = 1` uses the full frame and keeps the black border; values in between interpolate linearly. The crop is then scaled back to `source_size`, so the exported shape matches the raw frames.
    - **The two intrinsics slots are not interchangeable**: 640×480 and 1920×1080 are different crops, so `fx` / `cx` cannot be scaled per axis. Only a 4:3 capture can reuse the 640×480 intrinsics by scaling; a 16:9 capture must use the 1080p slot, otherwise the recording is flagged with a size mismatch and recording is refused while correction is on.
    - **Intrinsic source**: `fisheye_calibration_sources` in the same recording says whether each side is `per_unit` (calibrated on this gripper) or `model_default` (uncalibrated, model-level reference intrinsics).
    - **In Foxglove / Rerun**: the file also carries a `/camera/{side}/wrist/calibration` channel (`foxglove.CameraCalibration`, with the model reported as `kannala_brandt`), and both tools render the undistorted view directly; for your own code the JSON above is simpler.

??? question "How do I rectify the wrist fisheye, crop the black border and save it with OpenCV?"

    The script below reads the calibration and the wrist video from an `.xhe.mcap`, decodes one frame, undistorts and crops it with the same recipe the device uses, and saves a PNG. It has been run against 0.5.x `.xhe.mcap` files (1920×1080, both sides).

    ```bash
    pip install numpy opencv-python-headless mcap
    python xhe_fisheye.py EP-xxxx.xhe.mcap --side left --frame 5 -o left.png
    ```

    ```python
    #!/usr/bin/env python3
    """Read the wrist fisheye calibration from an .xhe.mcap, decode one frame,
    undistort it with the device's own recipe, crop the black border and save it.

    Dependencies: pip install numpy opencv-python-headless mcap
    Usage: python xhe_fisheye.py EP-xxxx.xhe.mcap --side left --frame 0 -o out.png
    """
    import argparse, json, os, tempfile
    import numpy as np
    import cv2


    # --- 1. Calibration from the xhe.mcap metadata -------------------------------
    def read_calibration(mcap_path, side):
        from mcap.reader import make_reader
        topic = f"/camera/{side}/fisheye/h264"
        with open(mcap_path, "rb") as f:
            for md in make_reader(f).iter_metadata():
                if md.name != "xhe.capture":
                    continue
                episode = json.loads(md.metadata["taccap.recording"])
                cameras = json.loads(episode["xumi.camera_calibration.v1"])["cameras"]
                if topic in cameras:
                    return cameras[topic]
        raise SystemExit(f"no calibration for {topic} in {mcap_path}")


    # --- 2. Wrist H.264 stream to a temp file, decoded by OpenCV ------------------
    def varint(buf, i):
        value = shift = 0
        while True:
            byte = buf[i]; i += 1
            value |= (byte & 0x7F) << shift
            if not byte & 0x80:
                return value, i
            shift += 7


    def compressed_video_payload(buf):
        """foxglove.CompressedVideo: field 3 = data (bytes). Only that field is needed."""
        i = 0
        while i < len(buf):
            key, i = varint(buf, i)
            field, wire = key >> 3, key & 7
            if wire == 2:
                length, i = varint(buf, i)
                value = buf[i:i + length]; i += length
                if field == 3:
                    return value
            elif wire == 0:
                _, i = varint(buf, i)
            elif wire == 5:
                i += 4
            elif wire == 1:
                i += 8
            else:
                break
        return None


    def read_frame(mcap_path, side, index):
        from mcap.reader import make_reader
        topic = f"/camera/{side}/wrist/video"
        with tempfile.NamedTemporaryFile(suffix=".h264", delete=False) as tmp:
            path = tmp.name
        try:
            with open(mcap_path, "rb") as f, open(path, "wb") as out:
                for _, _, msg in make_reader(f).iter_messages(topics=[topic]):
                    payload = compressed_video_payload(msg.data)
                    if payload:
                        out.write(payload)
            cap = cv2.VideoCapture(path)
            frame = None
            for i in range(index + 1):
                ok, frame = cap.read()
                if not ok:
                    raise SystemExit(f"decode failed: {path} has only {i} frames")
            cap.release()
            return frame
        finally:
            os.unlink(path)


    # --- 3. Undistort with the device's recipe -----------------------------------
    def undistort_maps(cal):
        """Returns (map1, map2, K, K'), the same geometry as the device's map builder."""
        width, height = cal["source_size"]
        K = np.array(cal["projection"]["camera_matrix"], np.float64)
        D = np.array(cal["projection"]["distortion_coefficients"], np.float64).reshape(-1, 1)
        recipe = cal["rectify_config"]
        balance = float(recipe.get("balance", 0.0))
        alpha = 1.0 - 0.5 * float(recipe.get("edge_compression", 0.0))

        # balance interpolates between 1.0 (natural focal) and 0.70 (wide); principal point fixed
        focal = 1.0 + balance * (0.70 - 1.0)
        K_new = K.copy()
        K_new[0, 0] *= focal
        K_new[1, 1] *= focal

        if alpha == 1.0:                      # usual case: standard pinhole projection
            m1, m2 = cv2.fisheye.initUndistortRectifyMap(
                K, D, np.eye(3), K_new, (width, height), cv2.CV_32FC1)
        else:                                 # edge compression: theta = atan(alpha*r)/alpha
            xs, ys = np.meshgrid(np.arange(width, dtype=np.float64),
                                 np.arange(height, dtype=np.float64))
            nx = (xs - K_new[0, 2]) / K_new[0, 0]
            ny = (ys - K_new[1, 2]) / K_new[1, 1]
            r = np.hypot(nx, ny)
            theta = np.arctan(alpha * r) / alpha
            t2 = theta * theta
            k1, k2, k3, k4 = D.ravel()
            theta_d = theta * (1 + k1 * t2 + (k2 * t2 + (k3 * t2 + k4 * t2) * t2) * t2)
            scale = np.where(r > 1e-12, theta_d / np.maximum(r, 1e-12), 1.0)
            m1 = (K[0, 2] + K[0, 0] * nx * scale).astype(np.float32)
            m2 = (K[1, 2] + K[1, 1] * ny * scale).astype(np.float32)
        return m1, m2, K, K_new


    def valid_mask(cal, K, K_new, alpha):
        """Device rule: source inside the frame and inside 0.99x the shortest edge distance."""
        width, height = cal["source_size"]
        D = np.array(cal["projection"]["distortion_coefficients"], np.float64).ravel()
        xs, ys = np.meshgrid(np.arange(width, dtype=np.float64),
                             np.arange(height, dtype=np.float64))
        nx = (xs - K_new[0, 2]) / K_new[0, 0]
        ny = (ys - K_new[1, 2]) / K_new[1, 1]
        r = np.hypot(nx, ny)
        theta = np.arctan(alpha * r) / alpha
        t2 = theta * theta
        theta_d = theta * (1 + D[0] * t2 + (D[1] * t2 + (D[2] * t2 + D[3] * t2) * t2) * t2)
        scale = np.where(r > 1e-12, theta_d / np.maximum(r, 1e-12), 1.0)
        sx = K[0, 2] + K[0, 0] * nx * scale
        sy = K[1, 2] + K[1, 1] * ny * scale
        ok = (sx >= 0) & (sy >= 0) & (sx <= width - 1) & (sy <= height - 1)
        radius = 0.99 * min(K[0, 2], width - 1 - K[0, 2], K[1, 2], height - 1 - K[1, 2])
        if radius > 0:
            ok &= (sx - K[0, 2]) ** 2 + (sy - K[1, 2]) ** 2 <= radius * radius
        return ok


    def half_up(value):
        """Match the device: round half away from zero (Python round is banker's)."""
        return int(np.floor(value + 0.5))


    def crop_roi(ok, balance, low=0.05, iterations=24):
        """Largest centred all-valid rectangle (bisection), then interpolate to full frame by balance."""
        height, width = ok.shape
        integral = np.zeros((height + 1, width + 1), np.int64)
        integral[1:, 1:] = np.cumsum(np.cumsum(~ok, axis=0), axis=1)

        def centered(scale):
            w = int(np.clip(half_up(width * scale), 1, width))
            h = int(np.clip(half_up(height * scale), 1, height))
            left, top = (width - w) // 2, (height - h) // 2
            return left, top, left + w, top + h

        high = 1.0
        for _ in range(iterations):
            middle = (low + high) / 2
            l, t, r, b = centered(middle)
            if integral[b, r] - integral[t, r] - integral[b, l] + integral[t, l] == 0:
                low = middle
            else:
                high = middle
        vl, vt, vr, vb = centered(low)
        b_ = float(np.clip(balance, 0.0, 1.0))
        l = half_up(vl * (1 - b_)); t = half_up(vt * (1 - b_))
        r = half_up(vr + (width - vr) * b_); b = half_up(vb + (height - vb) * b_)
        l = max(0, min(l, width - 1)); t = max(0, min(t, height - 1))
        r = max(l + 1, min(r, width)); b = max(t + 1, min(b, height))
        return l, t, r - l, b - t


    def process(image, cal):
        width, height = cal["source_size"]
        m1, m2, K, K_new = undistort_maps(cal)
        alpha = 1.0 - 0.5 * float(cal["rectify_config"].get("edge_compression", 0.0))
        full = cv2.remap(image, m1, m2, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        l, t, w, h = crop_roi(valid_mask(cal, K, K_new, alpha),
                              float(cal["rectify_config"].get("balance", 0.0)))
        crop = full[t:t + h, l:l + w]
        # Same as the device export: scale the crop back to the capture size, keeping the shape
        return cv2.resize(crop, (width, height), interpolation=cv2.INTER_LINEAR), (l, t, w, h)


    def main():
        ap = argparse.ArgumentParser()
        ap.add_argument("mcap")
        ap.add_argument("--side", default="left", choices=["left", "right"])
        ap.add_argument("--frame", type=int, default=0)
        ap.add_argument("-o", "--out", default="rectified.png")
        args = ap.parse_args()

        cal = read_calibration(args.mcap, args.side)
        print("calibration:", json.dumps(cal["projection"], ensure_ascii=False))
        print("recipe     :", json.dumps(cal["rectify_config"], ensure_ascii=False))
        image = read_frame(args.mcap, args.side, args.frame)
        print("input      :", image.shape)
        out, roi = process(image, cal)
        cv2.imwrite(args.out, out)
        print(f"crop roi   : left={roi[0]} top={roi[1]} {roi[2]}x{roi[3]}")
        print("saved      :", args.out, out.shape)


    if __name__ == "__main__":
        main()
    ```

    Output (a 1920×1080 sample):

    ```text
    input      : (1080, 1920, 3)
    crop roi   : left=121 top=68 1678x944
    saved      : left.png (1080, 1920, 3)
    ```

    - **Same size as the raw frame**: the crop is scaled back to `source_size` so it drops straight into an existing training pipeline; delete the `cv2.resize` line to keep the bare crop instead.
    - **If you already have a frame as an image**: drop `read_frame` and use `cv2.imread`; the undistort and crop parts stay as they are.
    - **Do not run it on a file with `rectified: true`**: those pixels are already rectified, and a second pass over-undistorts.
    - **Do not move `cx` to centre the image**: undistortion is around the principal point; a principal point off the frame centre is normal, and shifting it back introduces a tilt.
    - **No extra FFmpeg / PyAV needed**: OpenCV decodes the H.264 with its bundled decoder.
    - **Long recordings use temp disk**: the script writes the whole wrist stream to a temporary file before decoding, so it needs about as much space as the recording. To inspect only the opening frames, `break` out of the `iter_messages` loop after a packet count.

??? question "Where do the tactile intrinsics / rectification parameters come from?"
    They are fixed by the sensor model and available with the dataset; nothing is calibrated on site. The reference image is each episode's first frame of the `rectify` stream, and at export it is geometrically rectified in the orientation chosen for the project (700 × 400 by default, or 400 × 700 with a further 90° counterclockwise). Recording always keeps the raw image; rectification happens only at export. See [Wrist fisheye rectification](../backpack/system.md#undistort) and [Export formats](../backpack/projects-export.md#lerobot).

??? question "Do I need to calibrate the tracker-to-gripper-tip extrinsics myself?"
    No. There is one built-in transform per side, applied straight to the tip while sampling. You can check it yourself:

    ```bash
    python -m lerobot.robots.taccap_gripper.check_tracker --side right
    ```

    It prints `raw` (the tracker's own pose) and `ee` (the tip pose) at 10Hz. **Pivot check**: rest the midpoint of the two fingers on a fixed point and turn the handle; `ee xyz` should barely move while `raw xyz` changes widely — if not, the tracker is mounted wrong. See [Pico4U tracker self-check](../pc/calibration.md).

??? question "Which extrinsics come with the exported data?"
    The Backpack Kit's exported LeRobot dataset carries `meta/taccap_extrinsics.json`, recorded **per episode**:

    - `tracker_bindings`: which tracker is bound to which side;
    - `tracker_to_ee`: the tracker-to-tip transform actually used for the episode (one per side, with a version number);
    - `gripper_open_rad`: each gripper's full opening travel read at the start of recording, used to normalize the encoder readings;
    - if the episode's data comes from an earlier export rule, there are also `legacy_extrinsics` / `legacy_world_pose` flags and a warning.

    `meta/xumi_collection_devices.json` additionally records which device set and which version exported each recording. See [Export formats](../backpack/projects-export.md#lerobot).

??? question "How do I get the headset stereo cameras' intrinsics and extrinsics?"
    XTac UMI XR delivers them along with the camera parameters, referenced to **the headset body (head pose)**, not to the SDK's calibration reference frame:

    - Extrinsics: the SDK's native extrinsics are left-multiplied by a fixed `T_H_I` before being sent to the collection side; the main field `cameraExtrinsics` is already the head pose extrinsics (`cameraExtrinsicsReferenceFrame=native_pico_head_pose`), so **the receiving side must not multiply by `T_H_I` again**; the SDK's original values are in `cameraExtrinsicsSdk`.
    - Intrinsics: computed for each reopened capture from the per-eye width and height and the FOV requested at that time.
    - Only `640x480` (default), `1024x768` and `1280x960` are supported, all 4:3; any other value, or a first frame whose size disagrees, is an error, with no silent resampling.

    Developer Kit parameters are in [Optional: head camera](../pc/recording.md#56).

## Accuracy and verification {#accuracy}

??? question "What is the nominal accuracy?"
    | Metric | Nominal |
    |---|---|
    | Positioning | < 3mm |
    | Multi-device time sync | 5ms |
    | Visuotactile force accuracy / deformation accuracy | 0.2N / 0.1mm |
    | Headset pose streaming | [XTac UMI XR](../common/pico4.md#pico-app) sends the headset pose to the collection unit |
    | Tactile video and gripper IMU | XHE records tactile video at 60fps and the gripper IMU at 100Hz. Through the SDK, gripper firmware 1.3.1 can report accelerometer and gyroscope at up to 1125Hz, magnetometer up to 100Hz |

    Source: [Technical specifications](specs.md#tracking). These are system specifications, not a per-unit factory report; real accuracy depends on tracker field of view, mounting and site lighting. The checks below are ones you can run yourself.

??? question "How do I verify that the pose chain is accurate?"
    Three levels, from cheapest to most thorough:

    1. **Stillness for drift**: leave the gripper on the table without moving it; the pose on the monitor page or in Rerun should fluctuate at the millimetre level, not wander steadily.
    2. **Pivot check**: rest the midpoint of the two fingers on a fixed point and turn; `ee xyz` should barely move (see [Pico4U tracker self-check](../pc/calibration.md)). This one catches wrong mounting, reversed bindings and a wrong transform at once.
    3. **Trajectory review**: in Rerun, `--display_data=true` draws the gripper as a triad at `tcp.*` with a trail; lying flat, the triad should read X forward / Y left / Z up. See [The pose view during collection](../common/coordinates.md#world-view).

??? question "How do I verify that a dataset itself is complete?"
    - **Developer Kit**: `lerobot-check-dataset --repo-id <org>/<name>` checks that `meta/` is complete, the episode count agrees, parquet row counts and indices are contiguous, and there are no NaNs; video frame counts must match exactly, and missing frames raise an error. Run it before uploading or sharing. See [Checking the data](../pc/dataset.md#62).
    - **Developer Kit visualization**: open it locally with [`xense-lerobot-viewer`](https://github.com/XenseRobotics-AI/xense-lerobot-viewer); its Doctor panel runs 13 read-only checks on each dataset (metadata, timing, actions, video and more) and can replay against the 3D URDF for comparison.
    - **Backpack Kit**: a quality check runs automatically on stopping and marks the episode "data suspect" if any of these hits (too short, a camera channel with zero frames, tracking lost for more than 20%, a missing tactile rectification recipe, a frame rate below nominal for more than 5%), see [After stopping](../backpack/monitor-record.md#record-stop); there is also a [precheck](../backpack/projects-export.md#export) before export.

??? question "How do I check that the gripper opening reading is correct?"
    Closed, `gripper.pos` should read about 0; fully open, it reaches 1.0. If fully open clearly falls short of 1.0, that unit is badly calibrated and needs recalibrating; on the Developer Kit, the collection program refuses to connect to a gripper that was never calibrated. See [Confirm it took effect](../pc/calibration.md#413).

    This is **travel (opening) calibration**, a different thing from the fisheye intrinsics above: an uncalibrated fisheye falls back to reference intrinsics and recording still works, while an uncalibrated opening makes `gripper.pos` untrustworthy on the Backpack Kit and blocks recording entirely on the Developer Kit.

??? question "How valuable is tactile data for training? Does a grasp that touches nothing hurt?"
    Tactile is the core modality of this collection system. In a grasp that touches nothing the tactile image shows no contact deformation, so the frame carries almost no information and is of little value; while collecting, watch the tactile image in the preview to confirm the grasp makes real contact, see [Collection standards](../pc/recording.md#practice). Raw tactile resolution is 640 × 480 at up to 120Hz, and it is rectified according to the project settings at export.

## Export and upload {#export}

??? question "What formats can the Backpack Kit export?"
    XHE projects can download a ZIP or upload original `.xhe.mcap` files by task. V1 projects can export **LeRobotDataset v3.0** (`meta/` + `data/` + `videos/`, 30fps) and **Training MCAP** (`.train.mcap`, aligned to 30Hz). New projects default to XHE. Choose V1 when creating a project that feeds a Training MCAP or LeRobot workflow. See [Export formats](../backpack/projects-export.md#formats).

??? question "Where can data be uploaded to?"
    Download an archive to a tablet / computer, or upload to ModelScope, S3, Tencent Cloud COS, FTP / FTPS or NFS; STS supports MCAP only. Before uploading, the file list is shown, and the transfer starts only after you confirm. See [Upload to remote](../backpack/projects-export.md#upload).

??? question "Why is disk space not freed after uploading?"
    Local files are kept by default. To free space you have to **archive** separately (tick "Automatically archive after upload" when uploading, or archive by hand later). Archiving deletes the raw files, after which the recording cannot be replayed, re-exported or downloaded as raw MCAP. See [Archive](../backpack/projects-export.md#archive).

??? question "Why does it ask for a re-export after an upgrade?"
    The first export after upgrading to Collector 0.5.0 rebuilds the old export cache. In earlier releases, 0.4.6 changed the pose origin and left-hand convention, and 0.4.7 changed to selecting each camera's nearest frame independently and interpolating pose and opening at the frame time. Re-export recordings whose source files are still available. See [Export version notes](../backpack/troubleshooting.md#export).

??? question "Can Backpack Kit and Developer Kit data be merged for training?"
    Yes. Both are LeRobotDataset v3, and the same tools read either. But camera key names and field layout differ, so compare each side's `meta/info.json` before merging; for the Backpack Kit also use `tcp_frame_convention` (currently `mirrored-v1`) to tell the left- and right-hand conventions apart. See [How the two differ](editions.md).

??? question "How large is one dataset?"
    An exported Backpack Kit LeRobot dataset is about **0.5GB per hour**, set mainly by the project's "Export quality" (High quality / Standard / Compact, chosen when the project is created and not changeable afterwards). See [LeRobot dataset size](../backpack/troubleshooting.md#export). The Developer Kit has separate [storage planning](../pc/dataset.md#storage-planning).

??? question "How is data delivered on the Developer Kit?"
    Recordings live locally under `$HF_LEROBOT_HOME`; uploading is both an off-site backup and the delivery:

    ```bash
    lerobot-push-dataset-to-hub \
        --repo-id <your_org>/<your_dataset> \
        --dataset-path ~/.cache/huggingface/lerobot/<your_org>/<your_dataset>
    ```

    Optional `--private`, `--upload-large-folder` and `--no-videos`; run `hf auth login` before uploading, and run `lerobot-check-dataset` once. See [Pushing to the Hugging Face Hub and backup](../pc/dataset.md#64).

??? question "How does a raw recording differ from an exported MCAP?"
    XHE writes `.xhe.mcap` directly, retains native stream rates and sensor readings, and opens in Foxglove. V1 exports `.train.mcap` aligned to 30Hz, with images corrected according to project settings. Legacy V1 engineering mode also supports downloading individual source recordings for analysis. See [MCAP](../backpack/projects-export.md#mcap).

## Replay {#replay}

??? question "Can I watch a recording on the console without downloading it?"
    Yes. In Collector 0.5.0, once an XHE recording is finalized, click Playback on its row on the backpack console's Project page. Archived recordings cannot be played in the console. For the playback controls, and why playback cannot run alongside live preview or an export, see [Playback](../backpack/projects-export.md#playback).

??? question "On the Developer Kit, how do I watch while recording, and review afterwards?"
    - **While recording**: `--display_data=true` opens Rerun for the live views, the scalar panel and the `/world` 3D view (the gripper's trail covers about 3 seconds).
    - **After recording**: open it locally with `xense-lerobot-viewer`; the video and telemetry timelines are synced, and 3D URDF replay supports TacCap collection grippers, treating the recorded pose as the end-effector TCP by default.
    - **Online**: once uploaded to the Hub, browse episode by episode with the LeRobot Dataset Visualizer.
    - See [Replay and visualization](../pc/dataset.md#replay).

??? question "Can `lerobot-replay` play recorded actions back onto real hardware?"
    **Not with XTac UMI's gripper types.** `lerobot-replay` calls the robot's `send_action()` step by step, and `send_action()` on `taccap_gripper` / `bi_taccap_gripper` / `xtac_umi_g1` is a no-op: the collection grippers are passive demonstration devices whose motors are not commanded by the program, and the opening is moved mechanically by hand. Replaying these datasets therefore neither drives the gripper nor raises an error.

    To execute recorded actions on real hardware, implement a `send_action()` adapter on **your own robot** (or a follower gripper with your own control mapping), then point `lerobot-replay` at that robot type.

??? question "The 3D trajectory does not match the video on replay?"
    First confirm that the video and the data are from the same episode (switch episodes in the viewer), then that the dataset has not been edited (`lerobot-edit-dataset` re-encodes the video). Pose jumps usually mean a tracker was lost (on the Developer Kit, also that XR was restarted) during recording; see [Pose anomalies on the monitor page](../backpack/troubleshooting.md#tracker).
