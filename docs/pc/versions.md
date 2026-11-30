# 版本与升级

序列号和版本号都是示例，以实际读到的为准。完整变更见 [CHANGELOG](https://github.com/XenseRobotics-AI/xense-taccap-lerobot/blob/main/CHANGELOG.md)。

## 必须升级到最新版本 {#required}

!!! warning "采集前先把各项都升到下表版本，这不是可选项"
    固件带[命令集 V2.1](#v21) 才支持行程标定，SDK 0.5.1 附带的镜像修掉了[已知缺陷](#ota-when)，三者齐了 `gripper.pos` 归一化才成立。主夹爪缺标定或固件过低会被拒绝连接；其它不配套组合照常落盘，但数据对不上。

| 组件 | 最低要求 | 怎么查 |
|---|---|---|
| `xense-taccap-lerobot` | `0.5.1+xtac.0.1.6` | `pip show lerobot` 或看 `pyproject.toml` |
| `xense.taccap` SDK | **0.5.1** | `python -c "import xense.taccap as t; print(t.__version__)"` |
| 夹爪固件 | 主、从夹爪 **≥ 1.3.1**（随 SDK 0.5.1 附带） | 跑 [`calibrate.py`](calibration.md#41) 或[直接读](#check-versions) |
| 每台 leader 的编码器标定 | 零点 + 行程上限已写入 flash | [夹爪标定](calibration.md#41) |
| Pico OS（头显系统） | **≥ 5.15.8** | 头显 设置 → 通用 → 关于；见 [Pico4 头显与追踪器](../common/pico4.md) |
| XTac UMI XR（头显应用） | **≥ 0.4.6** | 在头显应用库查看；见[安装 XTac UMI XR](../common/pico4.md#pico-app) |
| XenseVR PC Service | ≥ v0.2.0，装机直接用 v0.2.1 | `dpkg -s xensevr-pc-service` 的 `Version` |

顺序（升级不产生标定值，标定放最后）：

```mermaid
flowchart LR
    A[拉仓库 + 子模块] --> B[重新编译 xense.taccap] --> C[刷固件 OTA] --> D[每台 leader 标定]
```

对应[仓库与子模块更新](#repo-update) → [固件 OTA](#ota) → [夹爪标定](calibration.md#41)。

- 已采数据不用重采；与新数据混用前确认两批 `gripper.pos` 刻度一致。
- 升级后重做环境验证、设备自检和一条短 episode 校验。

## 版本兼容基线

主机硬件要求见[采集主机配置要求](install.md#host-spec)。

| 组件 | 支持范围 / 约束 | 已验证基线 |
|---|---|---|
| 操作系统 / 架构 | Ubuntu 22.04 / 24.04，amd64 | 22.04.5 / 24.04.4，x86_64 |
| Linux 内核 | 不构成约束 | 6.8 / 6.14 / 7.0 |
| NVIDIA 驱动 | ≥ 570.144 | 570.144 / 580.126.09 / 595.71.05 |
| Python | ≥ 3.12（`conda_environment.yaml` 固定 `python=3.12`） | 3.12.13 |
| PyTorch | `torch>=2.2.1,<2.11.0`;`torchvision>=0.21.0,<0.26.0` | 2.10.0 / 0.25.0 |
| `torchcodec` | `>=0.2.1,<0.11.0`，`setup_env.sh` 按当前 torch 自动对齐 | 0.10.0 |
| PyAV | `av>=15.0.0,<16.0.0`，安装脚本固定 15.1.0 | 15.1.0 |
| `rerun-sdk` | `>=0.24.0,<0.27.0` | 0.26.2 |
| `opencv-python` | `==4.12.0.88` | 4.12.0.88 |
| NumPy | `>=1.26.4` | 2.2.6 |
| `xense-taccap-lerobot` | 基于 lerobot 0.5.1，版本号 `0.5.1+xtac.0.1.6` | `v0.1.6` |
| `xense.taccap` SDK | 与主仓库子模块 `third_party/taccap-gripper` 配套 | 0.5.1（tag `v0.5.1`） |
| 夹爪固件 | 主、从夹爪 ≥ 1.3.1 | 主、从夹爪均为 1.3.1，命令集 V2.11，随 SDK 0.5.1 提供，以 `firmware/manifest.json` 为准 |
| `xensesdk` | 由安装脚本提供 | 2.1.2 |
| XenseVR PC Service(`.deb`) | ≥ v0.2.0（v0.2.0 起转发[头显相机](recording.md#56)帧） | v0.2.1 |
| `xensevr_pc_service_sdk` | 在主仓库内，链接 `.deb` 的 C SDK | 0.2.1，版本号取自 `.deb` |

`.deb`（`/opt/apps/roboticsservice/SDK`）是 Pico4 C SDK 唯一来源，`--install` 不重编它，停在 v0.2.0 会拿旧 SDK 编绑定。

## 三套编号：V2.1 是命令集，不是固件版本 {#v21}

| 编号 | 当前值 | 是什么 |
|---|---|---|
| 帧格式 | `V1.8` | 字节怎么打包成帧，极少变动 |
| **命令集** | **`V2.11`**（固件 1.3.1）；行程标定最低要求为 `V2.1` | 固件实现的命令。行程标定的 `EncoderMaxCal` 由 V2.1 引入（V2.0 鱼眼标定，V1.9 LED 与私有电机参数） |
| 固件构建号 | leader ≥ 1.2.0 / follower ≥ 1.1.0 | 具体镜像，是门槛不是等号：更高的号（如 leader 1.2.2）同样支持 V2.1 |

够用不等于没缺陷，见[我需要刷吗](#ota-when)。

## 如何查版本 {#check-versions}

固件版本不在 SN 里，需 `GetVersion` 读取；下面同时打出 SDK 版本：

```bash
python - <<'EOF'
import xense.taccap as t
from xense.taccap import scan_grippers, LeaderGripper, Cmd
print("xense.taccap", t.__version__, "(需要 >= 0.5.1)")
for ep in scan_grippers():
    g = LeaderGripper(mcu_device=ep.mcu_device)   # 只读版本,主从夹爪通用
    ack = g.transport.send_cmd(Cmd.GetVersion, b"", 500)
    print(f"  {ep.firmware_sn}  {ep.side.name:5}  fw={ack.data[0]}.{ack.data[1]}.{ack.data[2]}")
EOF
```

刷固件前的输出（两只主夹爪，旧版 `fw` 1.2.5，刷完应为 1.3.1）：

```text
xense.taccap 0.5.1 (需要 >= 0.5.1)
  TCGU01A28Z0023m  Left   fw=1.2.5
  TCGU01A28Z0024m  Right  fw=1.2.5
```

- 主从夹爪都用 `LeaderGripper` 打开；`FollowerGripper` 会拒绝固件低于 1.2.5 的从夹爪。
- 只传 `mcu_device`、`normalize_position` 保持默认 `False`，未标定也能读。
- ACK 第 4 字节 `build` 恒为 0，按 `MAJOR.MINOR.PATCH` 三段比较。

其余组件：

```bash
python - <<'EOF'
import importlib.metadata as M
for p in ("lerobot", "taccap-gripper", "xensesdk", "torch", "torchvision",
          "torchcodec", "av", "rerun-sdk", "opencv-python", "numpy"):
    try:
        print(f"{p:16} {M.version(p)}")
    except M.PackageNotFoundError:
        print(f"{p:16} 未安装")
EOF
nvidia-smi --query-gpu=driver_version,name --format=csv,noheader      # 需 >= 570.144
dpkg -s xensevr-pc-service 2>/dev/null | grep -E '^(Package|Version|Architecture):'
python -c "import xensevr_pc_service_sdk as xrt; print('pico camera API:', hasattr(xrt, 'has_pico_camera_frame'))"
```

`pip show xensevr-pc-service-sdk` 显示构建时从 `dpkg` 读到的 `.deb` 版本；头显相机接口看 `has_pico_camera_frame`；夹爪 SN 与角色见[自检](quickstart.md#self-check)。

## 更新要点 {#whats-new}

拉到任一新版本后都**必须重跑 `./setup_env.sh --install`**，见[仓库与子模块更新](#repo-update)。

### 0.1.6 {#whats-new-016}

2026-11-25 发布。配套的 `lerobot-xense` 版本为 0.5.1，两个数采仓库均更新 SDK 子模块至 0.5.1。

- 夹爪 SDK 升到 **0.5.1**，附带固件升到主夹爪 / 从夹爪 **1.3.1**，请[刷固件](#ota)。1.3.1 为腕部相机的 640×480 与 1920×1080 各存一份鱼眼内参；SDK 按固件能力自动适配，在 1.2.7 / 1.2.17 上照常运行。SDK 自身的变化见 [SDK · 从旧版本迁移](../sdk/index.md#migrate)。
- **视触觉画面方向修正**：以前驱动用转置把竖版画面转成横版，转置等于顺时针转 90° 再左右翻转，所以 PC 版录的视触觉图与背包版左右镜像（接触点、剪切方向都反了）。现在改为顺时针旋转 90°，与背包版一致。新旧录制的视触觉画面方向不同，不要混进同一个数据集；旧数据集的视触觉帧左右翻转一次即与新版一致。
- 从夹爪（`--robot.role=follower`）可以录制：开口度改为读电机状态并按设备自己的行程标定换算，与 SDK 的 `g.position()` 一致；只读，不使能电机。
- 1920×1080 腕部相机可以打开：先请求 MJPEG 再设分辨率与帧率，`--robot.wrist_camera_width=1920 --robot.wrist_camera_height=1080` 不再报 `failed to set fps=30`。
- 新型号视触觉模组（序列号带角色后缀，如 `GSPS01A29Z0023m`）和序列号末位为大写 `S` 的腕部相机能被识别。
- 从夹爪固件 1.2.17 在收发重叠时会把上行帧重发一次；在已改进控制串口硬件的从夹爪上两份都完整到达，旧 SDK 两份都收下，控制器会被多推一步。0.4.6 丢弃这份重复帧，推送模式下状态帧回到 100Hz。

### 0.1.5 {#whats-new-015}

- 合并数据集（`lerobot-edit-dataset` 的 merge / `aggregate_datasets`）不再把纯视频数据集的定长列（`action`、`observation.state`）写成变长列。此前合并结果与自己的 `info.json` 不一致，且不报错；之前合并过的数据集重新合并即可恢复。录制不受影响。

### 0.1.4 {#whats-new-014}

- 夹爪 SDK 升到 0.4.5，附带固件升到主夹爪 **1.2.7** / 从夹爪 **1.2.17**，请[刷固件](#ota)。
- 新固件把 IMU / 编码器的设备时间戳改为 1MHz 时基，旧的主机软件不认。先升级到数采 0.1.4（SDK 0.4.5）再刷固件；录制只用主机时间，数据格式不变。

### 0.1.3 {#whats-new-013}

!!! warning "头显的数据集字段改名，与旧数据不兼容"
    头显相机键 `left_head` / `right_head` 改为 `head_left` / `head_right`（`videos/` 下的目录随之改名），头部位姿维度 `head_camera.*` 改为 `head.*`，数值与含义不变，与背包版导出一致。读数据集的下游代码要同步改用新名字。`--robot.head_camera_*` 配置参数不进数据集，名字不变。

- 夹爪 SDK 升到 0.4.4，附带固件不变（主夹爪 1.2.6 / 从夹爪 1.2.16）。新增视触觉与全链路检查示例，见 [SDK 示例](../sdk/index.md#tactile)。
- Docker 镜像内附第三方许可证声明（0.1.2 起）。

### 0.1.1 {#whats-new-011}

- 夹爪 SDK 升到 0.4.3，附带固件主夹爪 1.2.6（不变）/ 从夹爪 1.2.16。
- 从夹爪力位控制（`ForcePositionController`）跟随连续目标更平顺：跟踪延迟多约 10–15ms；目标仍在移动时被挡住，进入 `HOLDING_FORCE` 晚约 150ms。只用主夹爪采集不受影响。

### 0.1.0 {#whats-new-010}

- **带不带头显由 `--robot.type` 决定**：双夹爪新增 `xtac_umi_g1`（录头显双目与头部位姿），`bi_taccap_gripper` 不录头显；`--robot.enable_head_camera` 与类型矛盾时报错，见[录制](recording.md#52)。
- 夹爪 SDK 升到 0.4.1，附带固件主夹爪 1.2.6 / 从夹爪 1.2.14。
- 不再落盘 `meta/runtimes/`；`meta/info.json` 新增 `collection_stack`，标明录制软件，见[数据集](dataset.md#61)。
- `lerobot-check-dataset` 视频帧数严格相等：少帧报错、多帧告警；编辑数据集重新编码沿用采集时的编码器。
- Docker 镜像支持在容器内语音播报。
- 仓库、子模块与镜像地址迁到 `XenseRobotics-AI` 组织。

## 仓库与子模块更新 {#repo-update}

客户数采仓库 `xense-taccap-lerobot` 0.1.6 和 `lerobot-xense` 0.5.1 均使用 SDK 子模块 0.5.1。更新任一数采仓库后，在该仓库运行 `git fetch --tags --force` 和 `git submodule update`，随后在对应数采环境重新安装 SDK。以下是 `xense-taccap-lerobot` 的升级命令：

```bash
git fetch --tags --force
git checkout v0.1.6
git submodule update --init --recursive --progress
./setup_env.sh --install     # 对齐依赖并重编 xense.taccap
git submodule status         # 子模块应对应 v0.5.1
```

!!! warning "拉完子模块必须重新编译 `xense.taccap`"
    `git submodule update` 只更新文件、不重新编译，之后 `import xense.taccap` 会报 `AttributeError: module 'xense.taccap._taccap_native' has no attribute 'GripperAutoCalConfig'` 一类错误。SDK 版本号不变（如 0.4.1）也可能含 C++ 改动，每次都要重跑 `./setup_env.sh --install`，或只重建 SDK（不需 sudo）：

    ```bash
    cd ~/xense-taccap-lerobot
    LIBRARY_PATH="${CONDA_PREFIX}/lib" \
      uv pip install -e third_party/taccap-gripper --no-deps --no-build-isolation
    python -c "import xense.taccap as t; print(t.__version__)"
    ```

<span id="submodule-ssh"></span>

!!! warning "子模块地址是 SSH 形式"
    没配 GitHub SSH key 的机器，克隆或更新前先[改走 HTTPS](install.md#22)。能正常更新的机器不必处理，**也不要执行 `git submodule sync`**，否则会切回 SSH。[Docker 路径](install.md#docker)不受影响。

## 固件 OTA 升级 {#ota}

### 我需要刷吗 {#ota-when}

任一条成立就刷：

- [`calibrate.py`](calibration.md#41) 报 `needs command set >= V2.1` 退出；
- 主夹爪连不上，报错提示先做 OTA；
- 固件低于 1.3.1（见[从夹爪固件版本表](../follower/firmware.md#check-version)）：配套要求主、从夹爪 ≥ 1.3.1，旧固件有已知缺陷。

不换主板、不擦固件，刷一次即可。

### 怎么刷

!!! warning "先升级 SDK，再刷固件"
    - 镜像随 SDK 走：先把子模块升到 SDK 0.5.1，用它刷写与校验，才能刷到 1.3.1；绝不要用低于 0.1.7 的 SDK 刷。
    - 先安装配套 SDK 再更新固件。主夹爪固件 1.2.7 起，IMU 与编码器设备时间戳改用 1MHz 时基，约 71 分钟回绕。字段格式不变，但语义改变。自行解析设备时间戳的程序也要更新。
    - 镜像版本以 `firmware/manifest.json` 里的 `version` 为准，不要从 SDK 版本号推。

镜像在 `third_party/taccap-gripper/firmware/`，只留当前发布版，文件名带版本号，各镜像与版本见同目录 `manifest.json`：

```bash
python -c "import json;m=json.load(open('third_party/taccap-gripper/firmware/manifest.json'));[print(i['file'],i['version']) for i in m['images'].values()]"
```

| 镜像 | 适用角色 |
|---|---|
| `tc-gu-01-master-1.3.1.bin` | 主夹爪（SN 末位 `m`） |
| `tc-gu-01-slave-1.3.1.bin` | 从夹爪（SN 末位 `s`） |

按角色选，不按左右手：`TCGU01A28Z0023m` 末位 `m`，用主夹爪镜像；一套设备两只常都是主夹爪。

```bash
# 1. 确认每只夹爪的角色
python -c "from xense.taccap import scan_grippers
for g in scan_grippers(): print(g.firmware_sn, '->', 'master' if g.firmware_sn.endswith('m') else 'slave')"

# 2. 刷写:插着的每只夹爪各刷自己角色的镜像
python third_party/taccap-gripper/python/examples/ota_update.py --all

# 3. 断电重插后,按"如何查版本"的脚本读回实际刷上的版本
```

第 3 步用[如何查版本](#check-versions)的脚本确认此次升级后的固件为 1.3.1。升级保留电机参数、电机型号和夹爪配置。旧设备保留原有 640×480 标定，使用 1920×1080 前须完成对应鱼眼标定。[检查开合标定](calibration.md#41)，如缺失则完成标定。

- 镜像名按给的路径、SDK 根目录、SDK `firmware/` 依次解析，任意目录可运行，连设备前就检查。
- `--target-version` 通常不用写：只给校验日志和分区元数据打标记，脚本按 CRC32 在 `manifest.json` 里查出版本号，它不认识的镜像才需指定。
- 约 1 秒写完，重启约 1–3 秒；新固件先写备用分区，校验通过才替换，传输失败不会刷坏。

其它写法：

- 只插一只主夹爪（或从夹爪）时只写角色：`ota_update.py master` / `ota_update.py slave`。
- 同角色多只里刷一只，在角色后加左右：`ota_update.py master left` / `ota_update.py slave right`（SDK 0.5.0 起）；也可以写镜像文件名加左右或 SN：`ota_update.py tc-gu-01-master-1.3.1.bin left`。

!!! danger "刷错角色会导致夹爪无法启动，需返厂恢复"
    `ota_update.py` 按 CRC32 比对 `manifest.json` 识别镜像，角色不符直接拒绝，`--force` 才能强制；手工编译的镜像带提示放行。升级期间不要断电或拔线。

!!! danger "刷完必须断电重插一次"
    这是升级流程的一步，不是排障手段。

    - OTA 完成后的软复位无法让 USB 转串口芯片断电。完成下列断电重启前，即使设备显示正常也可能丢失状态帧。
    - 等夹爪重启完成再断电重插：主夹爪拔插 USB 线；从夹爪拔下 24V 电源线，等约 2 秒插回，USB 线不用拔（主控板和电机都由 24V 供电）。
