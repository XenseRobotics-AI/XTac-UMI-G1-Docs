# 常见问题

五类高频问题：坐标系、内外参、精度验证、导出上传、回放。每条给结论和出处，细节在链接的页面里。两种配置（[背包版](../backpack/index.md) / [PC 版](../pc/index.md)）不同的地方分开写。

## 坐标系 {#frames}

??? question "世界坐标系怎么定义的？原点在哪？"
    右手系、重力对齐，由头显建立：

    | 轴 | 方向 |
    |---|---|
    | 原点 | 建立（或重置）那一刻头显所在的位置 |
    | X | 前，沿头显前部相机安装面法线 |
    | Y | 左 |
    | Z | 上 |

    - **背包版**：每次开始录制时，头显以当下位置为原点、按重力方向重新建立世界系；每条录制各有自己的世界系，重启 XR 不影响数据。
    - **PC 版**：XR 启动那一刻建立并冻结，**重启 XR 会重新建系**，同一数据集采集期间不要重启。

    详见[世界坐标系](../common/coordinates.md#world)。

??? question "为什么两条录制的位姿数值对不上？"
    - **背包版**：导出时以每条录制第 0 帧的头显位置为原点、该帧水平朝向为 X 轴，去掉平移与偏航（俯仰、侧倾保留）。Pico 复位坐标系只归零朝向和高度，水平位置会残留几厘米到几十厘米，逐条归零后同一数据集起点才一致。「双爪」模式不录头显位姿，不做这个变换。见[导出数据的原点](../common/coordinates.md#episode-origin)。
    - **PC 版**：直接用世界系，**没有**逐集归零；开录前重启过 XR，前后两集就会整体错开，只能当作新数据集。

??? question "位姿的 6D 旋转 `r1..r6` 是什么？"
    旋转矩阵 R（世界 ← 本体）的**前两列**，按列取：`r1..r3` 是本体 X 轴、`r4..r6` 是本体 Y 轴在世界系下的方向，第三列是两者的叉积，可自行算回。

    背包版导出的左手 TCP 在 `mirrored-v1` 下绕自身 X 轴转了 180°，所以相比同轴约定 **`r4..r6` 反号、`r1..r3` 不变**。`tcp.*` 与 `head.*` 同一取法。见[每帧记录内容](../pc/recording.md#53)与[导出格式](../backpack/projects-export.md#lerobot)。

??? question "`tcp.*` 和 `head.*` 分别是什么？在同一个世界系吗？"
    - **`tcp.*`**：夹爪末端（两指中点）位姿，由追踪器位姿经内置的追踪器→末端变换换算得到。PC 版数据集不落追踪器原始位姿（Rerun 里的 `tracker pose` 仅供查看）；背包版原始 MCAP 记录头显与追踪器位姿，导出的才是换算后的 `tcp.*`。夹爪本体坐标系、末端定义与追踪器安装位置以 [XTac-UMI-Description](https://github.com/XenseRobotics-AI/xtac-umi-description) 的 URDF / MJCF 为准；要改换算关系见 [RobotConfig](../pc/recording.md#robotconfig)。
    - **`head.*`**：头显位姿，经同一套 Pico→world 变换映射进同一个世界系，布局也相同。它同时是观测和动作，策略可以像命令夹爪一样命令头部朝向。

## 内外参 {#calibration}

??? question "腕部鱼眼相机的内参在哪？没标定过能用吗？"
    内参存在**每只夹爪自己的 flash** 里。没标定过时 SDK 回退到内置参考内参并告警，矫正不会失败，但只适合看画面；要在矫正图上按像素测量，先给这台写入标定。

    - 读：`g.calibration.resolve_fisheye()` 返回 `(cal, is_reference, reason)`；`read_intrinsics.py` 只读导出。
    - 写：`fisheye_cal.py set-fisheye right --from-npz cam.npz`（从夹爪加 `--follower`）。
    - PC 版录制时 `--robot.wrist_undistort=true` 用本夹爪内参在写入前矫正，回退参考内参时会告警并记进 `meta/hardware.json`。见[鱼眼矫正](../pc/recording.md#57)。

    参数在文件里怎么存、怎么用 OpenCV 重建，见下面两条。

??? question "去畸变参数在 `.xhe.mcap` 里是怎么存的？每个字段什么意思？"
    文件级 metadata 记录 `xhe.capture` → 键 `taccap.recording` → `xumi.camera_calibration.v1`，按 topic 分相机；腕部是 `/camera/{left|right}/fisheye/h264`。实际内容（1920×1080 样本，数值截断）：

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
    | `source_size` | 文件里腕部原始画面的宽高 |
    | `rectified` | 像素是否**已经**矫正过。`false` 是原始鱼眼；`true` 时不要再矫一遍 |
    | `rectify_enabled` | 开录时冻结的导出开关：导出时是否去畸变 |
    | `rectify_config` | 去畸变配方，与像素是否已矫正无关，离线也能据此重建重映射表 |
    | `fx` / `fy` | 焦距（像素），基准是 `calibrated_width × calibrated_height` |
    | `cx` / `cy` | 主点（像素），同一基准 |
    | `k1`–`k4` | Kannala-Brandt 径向畸变系数，作用于入射角 θ，**与分辨率无关**、不参与缩放 |
    | `calibrated_width` / `calibrated_height` | 这 8 个内参的标定分辨率：640×480（VGA 槽）或 1920×1080（固件 1.3.1 起的 1080p 槽） |
    | `balance` | 取景 0–1：0 = 自然焦距 + 裁到无黑边；1 = 0.70 宽视野 + 保留全幅黑边 |
    | `edge_compression` | 边缘压缩 0–1：0 = 标准直线投影；1 = 边缘渐进压缩，视野更大、拉伸更少 |
    | `projection` | 文件里像素的几何；原始鱼眼时是 `opencv_fisheye` 的 K 与 D，已换算到 `source_size` |

    8 个内参由产测工具写进夹爪 flash，xhe 只是把开录时读到的那份连同标定分辨率记下来，所以没有设备的机器也能重建同一张表。设备用的就是 OpenCV 鱼眼（Kannala-Brandt）模型：

    ```text
    f' = f × (1 − 0.30 · balance)          # balance 0 → 自然焦距；1 → 0.70 宽视野
    α  = 1 − 0.50 · edge_compression       # 0 → 标准直线投影；1 → atan 的边缘压缩
    r  = |((u − cx)/f'x, (v − cy)/f'y)|    # 去畸变图上的像素 (u, v)
    θ  = atan(α · r) / α
    θd = θ · (1 + k1θ² + k2θ⁴ + k3θ⁶ + k4θ⁸)
    x  = cx + fx · (u − cx)/f'x · θd/r     # y 同理
    ```

    - **有效像素**：源坐标在画幅内，且在光心为圆心、半径 `0.99 × min(cx, W−1−cx, cy, H−1−cy)` 的圆内。这套镜头成像圆基本内切于画幅高度，按整幅去畸变会在四周留黑边。
    - **裁边**：`balance = 0` 取最大居中全有效矩形，`balance = 1` 用整幅留黑边，中间线性插值；裁完缩回 `source_size`，形状与原始帧一致。
    - **两档内参不能互换**：640×480 与 1920×1080 是不同取景，`fx` / `cx` 不能按轴分别缩放；4:3 采集才能缩放复用 640×480 内参，16:9 必须用 1080p 槽，否则记录标记尺寸不匹配、开矫正时拒绝开录。
    - **内参来源**：`fisheye_calibration_sources` 注明每侧是 `per_unit`（本台标定）还是 `model_default`（机型级参考内参）。
    - **Foxglove / Rerun**：`/camera/{side}/wrist/calibration` 通道（`foxglove.CameraCalibration`，模型写作 `kannala_brandt`）可直接画去畸变画面。

??? question "怎么用 OpenCV 自己把腕部鱼眼矫正、裁掉黑边再保存？"
    读标定和腕部视频，解出一帧，按设备配方去畸变、裁边、保存。已在 0.5.x 的 `.xhe.mcap`（1920×1080，左右两侧）上跑通。

    ```bash
    pip install numpy opencv-python-headless mcap
    python xhe_fisheye.py EP-xxxx.xhe.mcap --side left --frame 300 -o left.png            # 单帧
    python xhe_fisheye.py EP-xxxx.xhe.mcap --side left --frame 0 --count 90 -o left.mp4  # 连续 90 帧存 mp4
    python xhe_fisheye.py EP-xxxx.xhe.mcap --side left --frame 300 --no-resize -o crop.png  # 只裁边、不缩回原尺寸
    python xhe_fisheye.py EP-xxxx.xhe.mcap --side left --verify                           # 与 cv2.fisheye 对拍
    ```

    ```python
    #!/usr/bin/env python3
    # 从 .xhe.mcap 取腕部鱼眼标定与视频，按设备同一几何去畸变、裁边，保存单帧 / 多帧 / mp4。
    # 依赖：pip install numpy opencv-python-headless mcap
    # 用法：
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
                            raise SystemExit('rectified=true：像素已矫正，不要再去畸变')
                        return cal
        raise SystemExit(f'{path} 里没有 {key} 的标定')


    def varint(buf, i):
        value = shift = 0
        while True:
            byte = buf[i]; i += 1
            value |= (byte & 0x7F) << shift
            if not byte & 0x80:
                return value, i
            shift += 7


    def video_payload(buf):
        # foxglove.CompressedVideo：只取 field 3（H.264 数据）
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
        # 码流写临时文件后用 OpenCV 解码，只解到 start+count 帧就停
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
                    raise SystemExit(f'解码在第 {index} 帧失败（录制不足 {start + count} 帧？）')
                if index >= start:
                    yield index, frame
            cap.release()
        finally:
            os.unlink(stream)


    def crop_roi(valid, balance):
        # 最大居中全有效矩形（二分 24 次），再按 balance 向全幅插值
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
        # 与设备 build_fisheye_undistort_map 同一几何；返回重映射表、有效掩码、裁剪窗口等
        w, h = cal['source_size']
        recipe = cal['rectify_config']
        K = np.array(cal['projection']['camera_matrix'], np.float64)
        D = np.array(cal['projection']['distortion_coefficients'], np.float64)
        balance = float(np.clip(recipe.get('balance', 0.0), 0.0, 1.0))
        alpha = 1.0 - 0.5 * float(np.clip(recipe.get('edge_compression', 0.0), 0.0, 1.0))

        Kn = K.copy()
        Kn[0, 0] *= 1.0 - 0.30 * balance   # balance 0 自然焦距，1 为 0.70 宽视野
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
        map_x = np.where(valid, sx, -2.0).astype(np.float32)   # -2：无有效源，remap 出黑
        map_y = np.where(valid, sy, -2.0).astype(np.float32)
        return dict(map_x=map_x, map_y=map_y, valid=valid, K=K, Kn=Kn, D=D, alpha=alpha,
                    balance=balance, size=(w, h), roi=crop_roi(valid, balance))


    def verify(m):
        # 与 OpenCV 自带实现对拍（仅标准直线投影 edge_compression=0 时可比）
        if abs(m['alpha'] - 1.0) > 1e-9:
            print('edge_compression != 0：OpenCV 无对应实现，跳过对拍'); return
        rx, ry = cv2.fisheye.initUndistortRectifyMap(m['K'], m['D'], np.eye(3), m['Kn'], m['size'], cv2.CV_32FC1)
        err = np.hypot(m['map_x'] - rx, m['map_y'] - ry)[m['valid']]
        print(f'对拍 cv2.fisheye：有效像素 {err.size}，最大误差 {err.max():.4f} px，平均 {err.mean():.5f} px')


    def process(frame, m, resize):
        full = cv2.remap(frame, m['map_x'], m['map_y'], cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        l, t, cw, ch = m['roi']
        crop = full[t:t + ch, l:l + cw]
        return cv2.resize(crop, m['size'], interpolation=cv2.INTER_LINEAR) if resize else crop


    def main():
        ap = argparse.ArgumentParser()
        ap.add_argument('mcap')
        ap.add_argument('--side', default='left', choices=['left', 'right'])
        ap.add_argument('--frame', type=int, default=0, help='起始帧序号')
        ap.add_argument('--count', type=int, default=1, help='连续处理的帧数')
        ap.add_argument('--no-resize', action='store_true', help='保存裁剪后的原始尺寸，不缩回采集尺寸')
        ap.add_argument('--verify', action='store_true', help='与 cv2.fisheye 对拍后退出')
        ap.add_argument('-o', '--out', default='rectified.png', help='.png / .mp4 / 目录')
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

    输出：

    ```text
    source_size: (1920, 1080) balance: 0.0 alpha: 1.0 crop roi: (104, 58, 1711, 963)
    saved: left.png output shape: (1080, 1920, 3)
    ```

    - 输出与原始帧同尺寸（裁完缩回）；只想看裁边效果，把 `return` 里的 `cv2.resize` 去掉、直接返回裁剪结果。
    - 已有单帧图片时删掉 `read_frame`，改用 `cv2.imread`。
    - `rectified: true` 的文件不要再跑；也不要为了让画面居中改 `cx`。
    - 长录制会把整条码流写到临时文件（占用与录制相当），只看开头几帧可在循环里提前 `break`。

??? question "触觉的内参 / 矫正参数从哪来？"
    由传感器型号决定，不需要现场标定：参考图是每个 episode 的第一帧 `rectify` 流，导出时按项目所选方向做几何矫正（默认 700×400，可逆时针 90° 得 400×700）。录制保存原始画面，矫正只在导出时做。见[腕部鱼眼矫正](../backpack/system.md#undistort)与[导出格式](../backpack/projects-export.md#lerobot)。

??? question "追踪器到夹爪末端的外参要自己标吗？"
    不用，左右各一套内置变换。自检：

    ```bash
    python -m lerobot.robots.taccap_gripper.check_tracker --side right
    ```

    以 10Hz 打印 `raw`（追踪器自身位姿）与 `ee`（末端位姿）。**支点检查**：两指中点抵住固定点转动握柄，`ee xyz` 应基本不动、`raw xyz` 大幅变化，否则追踪器装错了。见[追踪器自检](../pc/calibration.md)。

??? question "导出数据里带了哪些外参？"
    背包版 LeRobot 数据集附 `meta/taccap_extrinsics.json`，**逐集**记录 `tracker_bindings`（哪只追踪器绑在哪侧）、`tracker_to_ee`（当集使用的追踪器→末端变换，含版本号）、`gripper_open_rad`（开录时每只夹爪的满开行程，用于归一化编码器读数）；更早规则导出的数据另有 `legacy_extrinsics` / `legacy_world_pose` 标记。`meta/xumi_collection_devices.json` 记录每条数据由哪套设备、哪个版本导出。见[导出格式](../backpack/projects-export.md#lerobot)。

??? question "头显双目相机的内参和外参怎么拿？"
    XTac UMI XR 随相机参数一起下发，参考系是**头显本体（head pose）**：

    - 外参：主字段 `cameraExtrinsics` 已是 head pose 外参（`cameraExtrinsicsReferenceFrame=native_pico_head_pose`），**接收端不要再乘 `T_H_I`**；SDK 原值在 `cameraExtrinsicsSdk`。
    - 内参：每次重开捕获时按单眼宽高与 FOV 计算。
    - 分辨率只有 `640x480`（默认）、`1024x768`、`1280x960` 三档，都是 4:3；填别的或首帧尺寸不符直接报错。

    PC 版参数见[可选：头显相机](../pc/recording.md#56)。

## 精度与验证 {#accuracy}

??? question "标称精度多少？怎么验证位姿链路？"
    | 指标 | 标称 |
    |---|---|
    | 空间定位 | < 3mm |
    | 多设备时间同步 | 5ms |
    | 视触觉合力精度 / 变形场精度 | 0.2N / 0.1mm |
    | 头显位姿上报 | 由 [XTac UMI XR](../common/pico4.md#pico-app) 发送至采集单元 |
    | 触觉与夹爪 IMU | XHE 记录触觉 60fps、夹爪 IMU 100Hz；固件 1.3.1 经 SDK 可把 IMU 加速度与角速度提到最高 1125Hz，磁力计最高 100Hz |

    这是系统规格，不是逐台出厂报告；实际精度受追踪器视野、安装与现场光照影响。自己验证三步：

    1. **静止看漂移**：夹爪放桌上不动，位姿应在毫米级波动、不持续游走。
    2. **支点检查**：两指中点抵住固定点转动，`ee xyz` 基本不动，可同时抓出装错、绑定反了和变换用错。
    3. **轨迹复核**：`--display_data=true` 下夹爪以三轴画在 `tcp.*` 处并拖尾；平放时应是 X 前 / Y 左 / Z 上。见[采集时的位姿视图](../common/coordinates.md#world-view)。

    出处：[技术参数](specs.md#tracking)。

??? question "怎么验证数据集本身是完整的？"
    - **PC 版**：`lerobot-check-dataset --repo-id <org>/<name>` 检查 `meta/` 齐全、集数一致、parquet 行数与索引连续、无 NaN；视频帧数严格相等。上传或共用前先跑一遍。见[数据校验](../pc/dataset.md#62)。
    - **PC 版可视化**：[`xense-lerobot-viewer`](https://github.com/XenseRobotics-AI/xense-lerobot-viewer) 的 Doctor 面板做 13 项只读检查，并可 3D URDF 回放对照。
    - **背包版**：停录自动质检，命中即标「数据可疑」（时长过短、某路零帧、追踪失效超 20%、触觉配方缺失、帧率偏低超 5%），导出前还有[预检](../backpack/projects-export.md#export)。见[停止后](../backpack/monitor-record.md#record-stop)。

??? question "夹爪开度读数对不对怎么查？"
    闭合时 `gripper.pos` 约为 0，张开到 1.0。张到底明显够不到 1.0 就是没标好，重新标定；PC 版没标过的夹爪直接拒绝连接。见[确认标定生效](../pc/calibration.md#413)。

    这是**开合行程标定**，与鱼眼内参是两件事：鱼眼没标定会回退参考内参照常采集，开合没标定则读数不可信或拒绝连接。

??? question "触觉数据在训练里有多大价值？空抓会不会影响？"
    触觉是核心模态。空抓时触觉图没有接触形变，这一帧几乎不提供信息；采集时看预览确认抓取有真实接触，见[采集规范](../pc/recording.md#practice)。触觉原始 640×480、最高 120Hz，导出时按项目设置矫正。

## 导出与上传 {#export}

??? question "背包版能导出什么、传到哪？"
    - **格式**：XHE 项目按任务下载 ZIP 或上传原始 `.xhe.mcap`；V1 项目导出 **LeRobotDataset v3.0**（`meta/` + `data/` + `videos/`，30fps）或 **Training MCAP**（`.train.mcap`，30Hz 对齐）。新建项目默认 XHE，下游要 LeRobot 或 Training MCAP 时建项目请选 V1。见[导出格式](../backpack/projects-export.md#formats)。
    - **去向**：下载压缩包到平板 / 电脑，或上传到 ModelScope、S3、腾讯云 COS、FTP / FTPS、NFS（STS 仅 MCAP）。上传前列出文件清单，确认后才开始。见[上传到远端](../backpack/projects-export.md#upload)。

??? question "上传完为什么磁盘没释放？"
    默认保留本地文件。要释放空间得另外**归档**（上传时勾「上传完成后自动归档」，或事后手动归档）；归档后原始文件已删，不能回放、重新导出或下载原始 MCAP。见[归档](../backpack/projects-export.md#archive)。

??? question "升级后为什么提示重新导出？"
    0.5.0 升级后首次导出会重建旧缓存。历史变化：0.4.6 改了位姿原点与左手约定，0.4.7 改为各路相机各取最近帧、位姿与开合度按帧时刻插值。仍保留原始文件的录制可按[导出版本说明](../backpack/troubleshooting.md#export)重新导出。

??? question "背包版和 PC 版的数据能合并训练吗？"
    能，两边都是 LeRobotDataset v3。但相机键名与字段布局不同，合并前对照各自的 `meta/info.json`；背包版还要用 `tcp_frame_convention`（当前 `mirrored-v1`）区分左右手约定。见[两种配置的差别](editions.md)。

??? question "一份数据集有多大？"
    背包版 LeRobot 数据集约 **0.5GB / 小时**，主要由「导出质量」决定（高质量 / 标准 / 紧凑，建项目时选定、之后不能改）。见[LeRobot 数据集体积](../backpack/troubleshooting.md#export)。PC 版见[存储规划](../pc/dataset.md#storage-planning)。

??? question "PC 版怎么交付数据？"
    录在 `$HF_LEROBOT_HOME` 下，上传即异地备份：

    ```bash
    lerobot-push-dataset-to-hub \
        --repo-id <your_org>/<your_dataset> \
        --dataset-path ~/.cache/huggingface/lerobot/<your_org>/<your_dataset>
    ```

    可选 `--private`、`--upload-large-folder`、`--no-videos`；上传前 `hf auth login` 并跑一遍 `lerobot-check-dataset`。见[上传与备份](../pc/dataset.md#64)。

??? question "原始录制和导出的 MCAP 有什么区别？"
    XHE 直接写 `.xhe.mcap`，保留原生采集频率与传感器读数，可用 Foxglove 打开；V1 导出的 `.train.mcap` 按 30Hz 对齐、图像按项目设置矫正。旧版 V1 的工程模式还能下载单条原始录制用于分析。见[MCAP](../backpack/projects-export.md#mcap)。

## 回放 {#replay}

??? question "录完怎么看？"
    - **背包版**：XHE 录制封存后在控制台「项目」页点条目「回放」；已归档的不能回放。回放与实时预览、导出互斥，见[回放](../backpack/projects-export.md#playback)。
    - **PC 版录的时候**：`--display_data=true` 开 Rerun，实时看画面、标量和 `/world` 3D 轨迹（拖尾约 3 秒）。
    - **PC 版录完**：`xense-lerobot-viewer` 本地打开，视频与遥测时间轴同步，3D URDF 回放默认把位姿当作末端 TCP；也可上传后用 LeRobot Dataset Visualizer 在线看。见[回放与可视化](../pc/dataset.md#replay)。

??? question "能用 `lerobot-replay` 把录的动作重新播放到真机上吗？"
    **对 XTac UMI 的夹爪类型不行**：`taccap_gripper` / `bi_taccap_gripper` / `xtac_umi_g1` 的 `send_action()` 是空实现——数采夹爪是被动示范设备，电机不由程序命令，开合由人手动带动。所以回放这些数据集不会驱动夹爪，也不会报错。

    要在真机上执行，需要在**你自己的机器人**上实现 `send_action()` 适配，再让 `lerobot-replay` 指向该机器人类型。

??? question "回放的 3D 轨迹和视频对不上？"
    先确认是同一集（viewer 里按集切换），再确认数据集没被编辑过（`lerobot-edit-dataset` 会重新编码视频）。位姿跳变多半是追踪器丢失（PC 版还可能采集中重启过 XR），见[监控页位姿异常](../backpack/troubleshooting.md#tracker)。
