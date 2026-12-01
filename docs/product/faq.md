# 常见问题

客户最常问的五类问题：坐标系怎么定义、内外参从哪来、数据精度怎么验证、数据怎么导出上传、录好的数据怎么回放。每条给出结论和出处，细节在链接的页面里。

两种配置（[背包版](../backpack/index.md) / [PC 版](../pc/index.md)）用同一套夹爪与头显，传感器一侧的定义相同；下面凡是两版不一样的地方都分开写。

## 坐标系 {#frames}

??? question "世界坐标系怎么定义的？原点在哪？"
    右手系、重力对齐，由头显建立：

    | 轴 | 方向 |
    |---|---|
    | 原点 | 建立（或重置）那一刻头显所在的位置 |
    | X | 前，沿头显前部相机安装面法线 |
    | Y | 左 |
    | Z | 上 |

    - **背包版**：每次按下开始录制，头显以这一帧为准按重力方向重置，每条录制各有自己的世界系，重启 XR 不影响数据。
    - **PC 版**：XR 启动那一刻建立并冻结；**重启 XR 会重新建系**，原点和方向都变，同一数据集采集期间不要重启。

    详见[世界坐标系](../common/coordinates.md#world)。

??? question "为什么两条录制的位姿数值对不上？"
    两版原因不同：

    - **背包版**：0.4.6 起，导出的状态与动作以**每条录制第 0 帧的头显位置**为原点、第 0 帧头显的水平朝向为 X 轴，去掉平移和偏航（俯仰、侧倾保留）。这是有意为之——Pico 复位坐标系时只归零朝向和高度，水平位置会残留几厘米到几十厘米；每条各自归零后，同一数据集内起点才一致。「双爪」模式不录头显位姿，不做这个变换。见[导出数据的原点](../common/coordinates.md#episode-origin)。
    - **PC 版**：直接用上面的世界系，**没有**逐集归零。开录前重启过 XR，前后两集的位姿就会整体错开，只能当作新数据集处理。

??? question "位姿的 6D 旋转 `r1..r6` 是什么？"
    旋转矩阵 R（世界 ← 本体）的**前两列**，按列取：

    - `r1..r3` = 第一列 = 本体 X 轴在世界系下的方向；
    - `r4..r6` = 第二列 = 本体 Y 轴；
    - 第三列是前两列的叉积，可自行算回。

    背包版导出的左手 TCP 在 `mirrored-v1` 约定下绕自身 X 轴转了 180°，所以相比同轴约定 **`r4..r6` 反号、`r1..r3` 不变**。`tcp.*` 与 `head.*` 同一取法。见[每帧记录内容](../pc/recording.md#53)与[导出格式](../backpack/projects-export.md#lerobot)。

??? question "`tcp.*` 指的是哪个点？和追踪器位姿是什么关系？"
    `tcp.*` 是**夹爪末端**（两指中点）在世界系下的位姿，由追踪器位姿经内置的追踪器→末端变换换算得到。PC 版数据集里不落追踪器原始位姿（Rerun 面板里的 `tracker pose` 仅供查看）；背包版的原始 MCAP 记录头显与追踪器的位姿，导出数据集里才是换算后的 `tcp.*`。夹爪本体坐标系、末端定义与追踪器安装位置以 [XTac-UMI-Description](https://github.com/XenseRobotics-AI/XTac-UMI-Description) 的 URDF / MJCF 为准；要改换算关系见 [RobotConfig](../pc/recording.md#robotconfig)。

??? question "`head.*` 在哪个坐标系？和 `tcp.*` 是同一个世界系吗？"
    是。头显的 Pico 位姿经追踪器同一套 Pico→world 变换映射进 `tcp.*` 所在的世界系，位置与 6D 旋转布局也相同。因此 `head.*` 同时是观测和动作——策略可以像命令夹爪一样命令头部朝向。

## 内外参 {#calibration}

??? question "腕部鱼眼相机的内参在哪？没标定过能用吗？"
    内参存在**每只夹爪自己的 flash** 里。没标定过的夹爪，SDK 自动改用一组内置的参考内参并打印告警，矫正不会失败，但只适合看画面——在矫正图上按像素测量请先给这台夹爪写入标定。

    - 读内参：SDK 里 `g.calibration.resolve_fisheye()` 返回 `(cal, is_reference, reason)`；脚本 `read_intrinsics.py` 只读导出。
    - 写内参：`fisheye_cal.py set-fisheye right --from-npz cam.npz`（从夹爪加 `--follower`）。
    - PC 版录制时 `--robot.wrist_undistort=true` 会用本夹爪 flash 里的内参在写入前矫正；回退到参考内参时会告警，并记进 `meta/hardware.json`。见[鱼眼矫正](../pc/recording.md#57)。

    字段逐个含义、以及可直接运行的 OpenCV 示例，见下面两条问答。

??? question "去畸变参数在 `.xhe.mcap` 里是怎么存的？每个字段什么意思？"

    存在文件级 metadata 记录 `xhe.capture` 的 `taccap.recording` 里，键为 `xumi.camera_calibration.v1`，按 topic 分相机；腕部是 `/camera/{left|right}/fisheye/h264`。下面是从一个 1920×1080 的包里取出的实际内容（数值有截断）：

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

    | 字段 | 含义 |
    |---|---|
    | `source_size` | 这份文件里腕部原始画面的宽高 |
    | `rectified` | 文件里的像素是否**已经**矫正过。`false` 是原始鱼眼；`true` 时不要再矫一遍 |
    | `rectify_enabled` | 开录时冻结的导出开关：导出时是否去畸变 |
    | `rectify_config` | 去畸变配方。与像素是否已矫正无关，离线也能据此重建重映射表 |
    | `fx` / `fy` | 焦距（像素），量纲基准是 `calibrated_width × calibrated_height` |
    | `cx` / `cy` | 主点（像素），同一基准 |
    | `k1`–`k4` | Kannala-Brandt 径向畸变系数，作用于入射角 θ，**与分辨率无关**，不参与缩放 |
    | `calibrated_width` / `calibrated_height` | 这 8 个内参的标定分辨率：640×480（VGA 槽）或 1920×1080（固件 1.3.1 起的 1080p 槽） |
    | `balance` | 取景，0–1。0 = 自然焦距 + 裁到无黑边；1 = 0.70 宽视野 + 保留全幅黑边 |
    | `edge_compression` | 边缘压缩，0–1。0 = 标准直线投影；1 = 边缘渐进压缩，视野更大、拉伸更少 |
    | `projection` | 这份文件里像素的几何。原始鱼眼时是 `opencv_fisheye` 的 K 与 D，已换算到 `source_size` |

    这 8 个内参由产测工具写进每只夹爪的 flash；xhe 只是把开录时读到的那一份连同标定分辨率一起记下来，所以导出的包在没有设备的机器上也能重建同一张去畸变表。

    设备重建投影用的就是 OpenCV 鱼眼（Kannala-Brandt）模型：

    ```text
    f' = f × (1 − 0.30 · balance)          # balance 0 → 自然焦距；1 → 0.70 宽视野
    α  = 1 − 0.50 · edge_compression       # 0 → 标准直线投影；1 → atan 的边缘压缩
    r  = |((u − cx)/f'x, (v − cy)/f'y)|    # 去畸变图上的像素 (u, v)
    θ  = atan(α · r) / α
    θd = θ · (1 + k1θ² + k2θ⁴ + k3θ⁶ + k4θ⁸)
    x  = cx + fx · (u − cx)/f'x · θd/r     # y 同理
    ```

    - **有效像素**：源坐标落在画幅内，且在光心为圆心、半径 `0.99 × min(cx, W−1−cx, cy, H−1−cy)` 的圆内。这套镜头的成像圆基本内切于画幅高度，直接按整幅去畸变会在上下和左右留下黑边。
    - **裁边**：`balance = 0` 取最大的居中全有效矩形；`balance = 1` 用整幅、保留黑边；中间值线性插值。裁完再缩回 `source_size`，所以导出的形状与原始帧一致。
    - **两档内参不能互换**：640×480 与 1920×1080 是不同取景，`fx` / `cx` 不能按宽高分别缩放。只有同为 4:3 的采集才能按比例缩放使用 640×480 内参；16:9 采集必须用 1080p 槽，否则记录里会标记尺寸不匹配、且开矫正时拒绝开录。
    - **内参来源**：同一条录制的 `fisheye_calibration_sources` 写明每侧是 `per_unit`（本台标定）还是 `model_default`（未标定，用机型级参考内参）。
    - **用 Foxglove / Rerun 看**：文件里另有 `/camera/{side}/wrist/calibration` 通道（`foxglove.CameraCalibration`，模型写作 `kannala_brandt`），这两个工具能直接画出去畸变画面；自己写代码处理时读上面这段 JSON 更省事。

??? question "怎么用 OpenCV 自己把腕部鱼眼矫正、裁掉黑边再保存？"

    下面这段脚本从 `.xhe.mcap` 取标定和腕部视频，解出一帧，按设备同一套配方去畸变、裁边，保存成 PNG。已在 0.5.x 的 `.xhe.mcap`（1920×1080，左右两侧）上跑通。

    ```bash
    pip install numpy opencv-python-headless mcap
    python xhe_fisheye.py EP-xxxx.xhe.mcap --side left --frame 5 -o left.png
    ```

    ```python
    #!/usr/bin/env python3
    """从 .xhe.mcap 取腕部鱼眼标定，解码一帧，按设备同一套配方去畸变、裁掉黑边后保存。

    依赖：pip install numpy opencv-python-headless mcap
    用法：python xhe_fisheye.py EP-xxxx.xhe.mcap --side left --frame 0 -o out.png
    """
    import argparse, json, os, tempfile
    import numpy as np
    import cv2


    # ── 1. 从 xhe.mcap 的元数据里取标定 ─────────────────────────────────────────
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
        raise SystemExit(f"{mcap_path} 里没有 {topic} 的标定")


    # ── 2. 把腕部 H.264 码流写到临时文件，用 OpenCV 解出第 N 帧 ────────────────
    def varint(buf, i):
        value = shift = 0
        while True:
            byte = buf[i]; i += 1
            value |= (byte & 0x7F) << shift
            if not byte & 0x80:
                return value, i
            shift += 7


    def compressed_video_payload(buf):
        """foxglove.CompressedVideo：field 3 = data(bytes)。只取这一个字段。"""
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
                    raise SystemExit(f"解码失败：{path} 只有 {i} 帧")
            cap.release()
            return frame
        finally:
            os.unlink(path)


    # ── 3. 按设备配方去畸变 ─────────────────────────────────────────────────────
    def undistort_maps(cal):
        """返回 (map1, map2, K, K')，与设备 build_fisheye_undistort_map 的几何一致。"""
        width, height = cal["source_size"]
        K = np.array(cal["projection"]["camera_matrix"], np.float64)
        D = np.array(cal["projection"]["distortion_coefficients"], np.float64).reshape(-1, 1)
        recipe = cal["rectify_config"]
        balance = float(recipe.get("balance", 0.0))
        alpha = 1.0 - 0.5 * float(recipe.get("edge_compression", 0.0))

        # balance 在 1.0（自然焦距）与 0.70（宽视野）之间线性插值；光心不动
        focal = 1.0 + balance * (0.70 - 1.0)
        K_new = K.copy()
        K_new[0, 0] *= focal
        K_new[1, 1] *= focal

        if alpha == 1.0:                      # 常见情况：标准直线投影
            m1, m2 = cv2.fisheye.initUndistortRectifyMap(
                K, D, np.eye(3), K_new, (width, height), cv2.CV_32FC1)
        else:                                 # 边缘压缩：theta = atan(alpha*r)/alpha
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
        """设备判定：源坐标在画幅内，且落在光心 0.99×最小边距的圆内。"""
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
        """与设备一致：四舍五入，.5 远离零（Python 的 round 是银行家舍入）。"""
        return int(np.floor(value + 0.5))


    def crop_roi(ok, balance, low=0.05, iterations=24):
        """最大居中全有效矩形（二分），再按 balance 向全幅插值。"""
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
        # 与设备导出一致：裁完再缩回采集尺寸，下游 shape 不变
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

    输出（1920×1080 的样本）：

    ```text
    input      : (1080, 1920, 3)
    crop roi   : left=121 top=68 1678x944
    saved      : left.png (1080, 1920, 3)
    ```

    - **输出与原始帧同尺寸**：裁边后缩回 `source_size`，方便直接替换进训练管线。只想看裁边效果，把 `cv2.resize` 那一行去掉。
    - **手里已有单帧图片**：删掉 `read_frame`，改用 `cv2.imread` 即可，去畸变与裁边部分不用动。
    - **`rectified: true` 的文件不要再跑**：像素已经矫正过，再矫一次会过度去畸变。
    - **不要为了让画面居中改 `cx`**：去畸变绕主点，主点偏离画幅中心是正常的；挪回图心反而引入倾斜。
    - **不需要额外装 FFmpeg / PyAV**：H.264 由 OpenCV 自带的解码器解。
    - **长录制注意临时占用**：脚本会把整条腕部码流先写到临时文件再解码，占用与录制体积相当。只看开头几帧时，在 `iter_messages` 循环里按包数提前 `break` 即可。

??? question "触觉的内参 / 矫正参数从哪来？"
    由传感器型号决定，随数据集一起可用，不需要现场标定：参考图是每个 episode 的第一帧 `rectify` 流，导出时按项目所选方向做几何矫正（默认 700 × 400，可逆时针 90° 得 400 × 700）。录制始终保存原始画面，矫正只在导出时做。见[腕部鱼眼矫正](../backpack/system.md#undistort)与[导出格式](../backpack/projects-export.md#lerobot)。

??? question "追踪器到夹爪末端的外参要自己标吗？"
    不用。左右各一套内置变换，采样时直接换算到末端。可以自检：

    ```bash
    python -m lerobot.robots.taccap_gripper.check_tracker --side right
    ```

    以 10Hz 打印 `raw`（追踪器自身位姿）与 `ee`（末端位姿）。**支点检查**：两指中点抵住一个固定点转动握柄，`ee xyz` 应基本不动、`raw xyz` 大幅变化；否则追踪器装错了。见[追踪器自检](../pc/calibration.md)。

??? question "导出数据里带了哪些外参？"
    背包版导出的 LeRobot 数据集附带 `meta/taccap_extrinsics.json`，**逐集**记录：

    - `tracker_bindings`：哪只追踪器绑在哪一侧；
    - `tracker_to_ee`：当集实际使用的追踪器→末端变换（左右各一套，含版本号）；
    - `gripper_open_rad`：开录时读取的每只夹爪满开行程，用于把编码器读数归一化；
    - 若该集数据来自更早的导出规则，另有 `legacy_extrinsics` / `legacy_world_pose` 标记与告警。

    另有 `meta/xumi_collection_devices.json` 记录每条数据由哪套设备、哪个版本导出。见[导出格式](../backpack/projects-export.md#lerobot)。

??? question "头显双目相机的内参和外参怎么拿？"
    XTac UMI XR 随相机参数一起下发，参考系是**头显本体（head pose）**，不是 SDK 的标定参考系：

    - 外参：SDK 原生外参先左乘固定的 `T_H_I` 再发给采集端，主字段 `cameraExtrinsics` 已是 head pose 外参（`cameraExtrinsicsReferenceFrame=native_pico_head_pose`），**接收端不要再乘一次 `T_H_I`**；SDK 原值放在 `cameraExtrinsicsSdk`。
    - 内参：每次重开捕获时按本次请求的单眼宽高与 FOV 计算。
    - 支持的分辨率只有 `640x480`（默认）、`1024x768`、`1280x960` 三档，都是 4:3；填别的或首帧尺寸不符会直接报错，不会悄悄重采样。

    PC 版参数见[可选：头显相机](../pc/recording.md#56)。

## 精度与验证 {#accuracy}

??? question "标称精度是多少？"
    | 指标 | 标称 |
    |---|---|
    | 空间定位 | < 3mm |
    | 多设备时间同步 | 5ms |
    | 视触觉合力精度 / 变形场精度 | 0.2N / 0.1mm |
    | 头显位姿上报 | 由 [XTac UMI XR](../common/pico4.md#pico-app) 发送至采集单元 |
    | 触觉与夹爪 IMU | XHE 记录触觉图像 60fps、夹爪 IMU 100Hz；夹爪固件 1.3.1 通过 SDK 可把 IMU 加速度与角速度提到最高 1125Hz，磁力计最高 100Hz |

    出处：[技术参数](specs.md#tracking)。这些是系统规格，不是逐台出厂报告；实际精度受追踪器视野、安装和现场光照影响，下面几条是能自己跑的验证。

??? question "怎么验证位姿链路是准的？"
    三个层次，从便宜到彻底：

    1. **静止看漂移**：夹爪放在桌上不动，监控页或 Rerun 里的位姿应在毫米级波动，不持续游走。
    2. **支点检查**：两指中点抵住固定点转动，`ee xyz` 基本不动（见[追踪器自检](../pc/calibration.md)）。这一条能同时抓到装错、绑定反了和变换用错。
    3. **轨迹复核**：Rerun 里开 `--display_data=true`，夹爪以三轴画在 `tcp.*` 处并拖尾；平放时三轴应是 X 前 / Y 左 / Z 上。见[采集时的位姿视图](../common/coordinates.md#world-view)。

??? question "怎么验证数据集本身是完整的？"
    - **PC 版**：`lerobot-check-dataset --repo-id <org>/<name>` 检查 `meta/` 是否齐全、集数是否一致、parquet 行数与索引是否连续、有没有 NaN；视频帧数严格相等，少帧报错。上传共用之前先跑一遍。见[数据校验](../pc/dataset.md#62)。
    - **PC 版可视化**：用 [`xense-lerobot-viewer`](https://github.com/XenseRobotics-AI/xense-lerobot-viewer) 本地打开，它的 Doctor 面板对每份数据集做 13 项只读检查（元数据、时序、动作、视频等），并可 3D URDF 回放对照。
    - **背包版**：停录时自动质检，命中任一项标「数据可疑」（时长过短、某路相机零帧、追踪失效超过 20%、触觉矫正配方缺失、帧率偏低超过 5%），见[停止后](../backpack/monitor-record.md#record-stop)；导出前还有一道[预检](../backpack/projects-export.md#export)。

??? question "夹爪开度读数对不对怎么查？"
    闭合时 `gripper.pos` 应约为 0，张开时到 1.0。张到底明显够不到 1.0 就是这台没标好，重新标定；PC 版没标过的夹爪采集程序直接拒绝连接。见[确认标定生效](../pc/calibration.md#413)。

    这里说的是**开合行程标定**，和上面鱼眼内参是两件事：鱼眼没标定会回退到参考内参、照常采集，开合没标定则开度读数不可信（背包版）或直接拒绝连接（PC 版）。

??? question "触觉数据在训练里有多大价值？空抓会不会影响？"
    触觉是这套采集系统的核心模态。空抓时触觉图没有接触形变，这一帧基本不提供信息，价值很低；采集时看预览里的触觉图确认抓取有真实接触，见[采集规范](../pc/recording.md#practice)。触觉原始分辨率 640 × 480、最高 120Hz，导出时按项目设置矫正。

## 导出与上传 {#export}

??? question "背包版能导出什么格式？"
    XHE 项目可按任务下载 ZIP 或上传原始 `.xhe.mcap`。V1 项目可导出 **LeRobotDataset v3.0**（`meta/` + `data/` + `videos/`，30fps）和 **Training MCAP**（`.train.mcap`，按 30Hz 对齐）。新建项目默认 XHE。下游需要 Training MCAP 或 LeRobot 时，创建项目请选择 V1。见[导出格式](../backpack/projects-export.md#formats)。

??? question "能传到哪些地方？"
    下载压缩包到平板 / 电脑，或上传到：ModelScope、S3、腾讯云 COS、FTP / FTPS、NFS；STS 仅支持 MCAP。上传前列出文件清单，确认后才开始。见[上传到远端](../backpack/projects-export.md#upload)。

??? question "上传完为什么磁盘没释放？"
    默认保留本地文件。要释放空间得另外**归档**（上传时勾「上传完成后自动归档」，或事后手动归档）。归档会删掉原始文件，之后不能回放、不能重新导出、不能下载原始 MCAP。见[归档](../backpack/projects-export.md#archive)。

??? question "升级后为什么提示重新导出？"
    Collector 0.5.0 升级后，首次导出会重建旧导出缓存。历史版本中，0.4.6 改了位姿原点与左手约定，0.4.7 改成各路相机分别取最近帧并按帧时刻插值位姿及开合度。对仍保留原始文件的录制，可按[导出版本说明](../backpack/troubleshooting.md#export)重新导出。

??? question "背包版和 PC 版的数据能合并训练吗？"
    可以，两边都是 LeRobotDataset v3，同一套工具都能读。但相机键名与字段布局不同，合并前对照各自的 `meta/info.json`；背包版还要用 `tcp_frame_convention`（当前 `mirrored-v1`）区分左右手约定。见[两种配置的差别](editions.md)。

??? question "一份数据集有多大？"
    背包版导出的 LeRobot 数据集约 **0.5GB / 小时**，主要由项目的「导出质量」决定（高质量 / 标准 / 紧凑，建项目时选定、之后不能改）。见[LeRobot 数据集体积](../backpack/troubleshooting.md#export)。PC 版另有[存储规划](../pc/dataset.md#storage-planning)。

??? question "PC 版怎么交付数据？"
    本地录在 `$HF_LEROBOT_HOME` 下，上传即异地备份加交付：

    ```bash
    lerobot-push-dataset-to-hub \
        --repo-id <your_org>/<your_dataset> \
        --dataset-path ~/.cache/huggingface/lerobot/<your_org>/<your_dataset>
    ```

    可选 `--private`、`--upload-large-folder`、`--no-videos`；上传前先 `hf auth login`，并跑一遍 `lerobot-check-dataset`。见[上传与备份](../pc/dataset.md#64)。

??? question "原始录制和导出的 MCAP 有什么区别？"
    XHE 直接写入 `.xhe.mcap`，保留原生采集频率与传感器读数，可用 Foxglove 打开。V1 导出的 `.train.mcap` 按 30Hz 对齐，图像按项目设置矫正。旧版 V1 的工程模式还支持下载单条原始录制用于分析。见[MCAP](../backpack/projects-export.md#mcap)。

## 回放 {#replay}

??? question "录完不下载，能直接在控制台看吗？"
    能。Collector 0.5.0 的 XHE 录制封存后，在背包控制台「项目」页点击对应条目的「回放」。已归档的条目无法在控制台回放。播放操作，以及与实时预览、导出不能同时进行的限制，见[回放](../backpack/projects-export.md#playback)。

??? question "PC 版录的时候怎么看？录完怎么回看？"
    - **录的时候**：`--display_data=true` 开 Rerun，实时看各路画面、标量面板和 `/world` 3D 视图（夹爪轨迹拖尾约 3 秒）。
    - **录完**：`xense-lerobot-viewer` 本地打开，视频与遥测时间轴同步；3D URDF 回放支持 TacCap 数采夹爪，默认把录下的位姿当作末端 TCP。
    - **在线**：上传 Hub 后用 LeRobot Dataset Visualizer 逐集看。
    - 见[回放与可视化](../pc/dataset.md#replay)。

??? question "能用 `lerobot-replay` 把录的动作重新播放到真机上吗？"
    **对 XTac UMI 的夹爪类型不行**。`lerobot-replay` 会逐步调用机器人的 `send_action()`，而 `taccap_gripper` / `bi_taccap_gripper` / `xtac_umi_g1` 的 `send_action()` 是空实现——数采夹爪是被动的示范设备，电机不由程序命令，夹爪开合靠人手机械带动。所以回放这些数据集不会驱动夹爪，也不会报错。

    要在真机上执行录下的动作，需要在**你自己的机器人**上实现 `send_action()` 适配（或从夹爪加自建控制映射），再让 `lerobot-replay` 指向该机器人类型。

??? question "回放的 3D 轨迹和视频对不上？"
    先确认用的是同一集的视频与数据（viewer 里按集切换）；再确认数据集没有被编辑过（`lerobot-edit-dataset` 会重新编码视频）。位姿跳变多半是追踪器丢失（PC 版还可能是采集中重启过 XR），见[监控页位姿异常](../backpack/troubleshooting.md#tracker)。
