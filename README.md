# Panda Lab · 机械臂遥操作

本地 MuJoCo 仿真，使用 Franka Panda 七轴模型。浏览器显示全景、俯视、侧视和实时腕部相机。网页、实体手柄与外部程序共用一套速度控制指令。仅仿真，不连接硬件机械臂。

## 启动

下载并解压 [PandaLab.zip](https://github.com/tailong-wu/panda-lab/releases/latest)，或用有仓库访问权限的账号克隆项目。

```sh
git clone https://github.com/tailong-wu/panda-lab.git
cd panda-lab
```

在安装了 [uv](https://docs.astral.sh/uv/) 的 Mac 上双击 `启动.command`，打开 [控制台](http://127.0.0.1:8765/)。首次启动使用 uv 准备 Python 3.12 和依赖，需要联网或已有本机缓存。保持服务终端开启，按 Control+C 停止。如果已有该服务，启动器会打开现有页面。

也可以在本目录运行以下命令，浏览器打开同一地址。网页三维模型和脚本已随项目提供，无需 npm 即可使用。

```sh
uv run --python 3.12 --with-requirements requirements.txt server.py
```

没有 uv 时，在 Python 3.12 虚拟环境中执行 `python -m pip install -r requirements.txt`，然后执行 `python server.py`。需要支持 WebGL 2 的浏览器。多个页面共享同一仿真。

## 操作

默认进入「微波炉取物」。点击「自动演示」从头跑当前任务。手动操作会立即接管当前姿态，点击圆箭头重置。拖动全景转动相机，滚轮缩放。俯视图上方始终表示前进。腕部相机会随手腕旋转。

将手柄通过 USB 或蓝牙连到电脑。点击页面，再按任意手柄按钮。右上角显示连接状态。页面选用浏览器报告的第一个标准映射手柄。未识别时可以在桌面 Chrome 里打开本地地址，或直接拖动虚拟摇杆、长按升降按钮。

| 动作 | 标准手柄 | 键盘 |
| --- | --- | --- |
| 平移 | 左摇杆 | W A S D |
| 抬腕、压腕和左右偏航 | 右摇杆 | 方向键 |
| 上升、下降 | RT、LT | E、Q |
| 开合夹爪 | A 或 × | 空格 |
| 按住降至 22% 速度 | LB 或 L1 | Shift |
| 轮换视角 | X 或 □ | V |
| 分步辅助对准、取出 | RB 或 R1 | F |
| 重置 | Start | R |

- **方块搬运**　橙块放绿区，蓝块放黄区。观察腕部十字线和偏移提示，移到方块上方，降至 22 mm 后夹紧。确认显示「已夹住」，升至 100 mm 以上，横移到目标区，下降到约 25 mm 后松开。两块都稳定落在对应区域才算完成。
- **微波炉取物**　点击左下角辅助按钮，或用 RB / R1 / F。每一步都可以手动接管。
  1. 按 RB 对准把手，等动作停止后按 A 夹紧。向右推右摇杆直到炉门打开 70° 以上，松开摇杆，按 A 放开把手。此时完成 1 / 2。
  2. 按 RB 绕开炉门并对准橙罐。等机械臂停稳，按 A 夹紧，确认显示「已夹住橙罐」。
  3. 按 RB 将橙罐提起、移出炉腔并降到绿色圆圈上方。等机械臂停稳后再按 A 松开。橙罐直立放稳才算 2 / 2。
  4. 全手动操作时，保持俯仰 90°，夹取把手高度约 120 mm。开门后先抽出夹爪，再退到门板前方并回正偏航。罐身夹取高度约 88 mm，提至 128 mm，从门板右侧退出，到达绿圈上方降至约 63 mm 再松开。辅助仅在初始位置、刚松开把手或夹稳炉内橙罐时提供。
- 俯仰为 0° 时夹爪朝下，90° 时水平。角度读数为指令值，高度和夹爪开度为仿真测量值。受关节、接触和活动范围限制，实际姿态可能滞后于指令。卡住时沿原方向退回或按 R 重试。

## Computer Use 实验

将[可复制的操作提示词](COMPUTER_USE.md)交给能访问本机浏览器的新会话，即可测试通过画面与控制面板取物。

## 给程序或智能体的手柄接口

服务只监听本机。运行 `python3 pad_example.py` 可以独立完成橙块抓放，脚本会先重置场景。示例用固定时长控制和等待，实际闭环可按状态反馈持续更新输入。内置演示采用预设末端轨迹，不依赖模型服务，也没有接入 Skydive。

```sh
curl http://127.0.0.1:8765/api/state
curl -H 'Content-Type: application/json' http://127.0.0.1:8765/api/pad \
  -d '{"axes":[-0.5,0,0,0,0],"ms":500}'
```

第二条命令让夹爪向左移动约 60 mm。POST 返回收到指令当下的状态。WebSocket `ws://127.0.0.1:8765/ws` 使用相同 JSON 控制包，约 50 Hz 推送状态。

| 字段 | 含义 |
| --- | --- |
| `axes` | 五个连续量，顺序为右、前、上、抬腕、右偏航，取值 −1 到 1。负值反向。全速依次为 240、240、180 mm/s 和 95、95 °/s。夹持炉门时输入沿圆弧投影。 |
| `ms` | 有效时长 10 到 2000 ms，默认 160 ms，取整到 10 ms。新包覆盖上一个包，超时停止移动，保留当前开合状态。 |
| `grip` | 可省略，或使用 `"open"`、`"close"`、`"toggle"`。单独发开合指令会将速度归零。 |
| `op` | 默认 `"pad"`。也可发送 `{"op":"stop"}` 或 `{"op":"reset","scene":"oven"}`。将 reset 换为 demo 可演示。场景可用 blocks 和 oven。发送 `{"op":"assist"}` 等同按 RB。 |

状态中的 `tcp` 为夹指中心世界坐标，单位米。`target` 前三位为目标坐标，后两位为俯仰、偏航角度。`width` 为双指间距毫米数。`held` 表示双指接触物体，`done` 表示各子目标是否达成。方块任务中，向右对应世界 +Y、向前为 −X。炉门任务中，向右为 +X、向前为 +Y。向上均为 +Z。`joints` 为七个关节的弧度值。`bodies` 依次为 link0 至 link7、手掌、两指，最后是橙块与蓝块，或炉门与橙罐。每项顺序为 x、y、z、qw、qx、qy、qz。方块任务的两块目标中心分别为 (0.36, 0.135) 和 (0.56, 0.135) 米。

取物场景额外返回橙罐中心 `can` 与桌面目标中心 `goal`，单位米。`assist` 为当前可用的辅助动作（handle、align、extract 或 null），`assisting` 表示正在辅助。夹爪夹着橙罐退出炉腔后，`extracted` 为 true。`done` 依次表示开门和放稳。夹起但尚未松开、推倒或掉落在目标外均不算完成。

## 实现与复测

- `sim.py` 在独立的 MuJoCo 数据上计算阻尼最小二乘逆运动学，驱动关节位置伺服。物理步长 2 ms，控制周期 10 ms。抓取由指垫碰撞和摩擦实现，开门使用铰链。辅助轨迹控制末端目标，不直接写入方块、橙罐或门的位姿。
- 在已安装依赖的环境执行 `python -m unittest discover -s tests -v`，覆盖实际提起两块方块、炉门取物、分步辅助取物、手柄开门、接管、超时与边界检查。
- `src/` 为前端源码，`static/` 包含打包脚本、画面、样式及模型。改动 JS 后可执行 `npm ci && npm run build`。手柄读取使用 [Gamepad API](https://developer.mozilla.org/en-US/docs/Web/API/Gamepad_API/Using_the_Gamepad_API)。
- 参考 [Embodied Momo 的演示](https://www.xiaohongshu.com/explore/6b20af66000000000c00c488) 独立实现。模型来自 [MuJoCo Menagerie 的 Franka Emika Panda](https://github.com/google-deepmind/mujoco_menagerie/tree/main/franka_emika_panda)，适配了夹爪驱动、重力补偿和末端坐标，显示网格转换为独立二进制。保留的授权见 `model/LICENSE`。Three.js 和 Lucide 的授权分别见 `static/THREE-LICENSE`、`static/LUCIDE-LICENSE`。
