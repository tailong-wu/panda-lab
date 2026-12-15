# Panda Lab · 机械臂遥操作

用手柄、键盘或屏幕双摇杆，在浏览器里操控一台 Franka Panda 七轴机械臂。你可以在[白板上画画](#白板画画)、开门取罐、搬运方块，也可以让 Computer Use 观察同一块面板，尝试完成任务。

[下载 ZIP](https://github.com/tailong-wu/panda-lab/releases/latest/download/PandaLab.zip) · [启动](#启动) · [操作](#操作) · [Computer Use 提示词](COMPUTER_USE.md) · [控制接口](#控制接口)

![机械臂用白板笔画小猫，右侧同步显示笔尖位置和三色笔迹。](docs/whiteboard.gif)

*白板画画 · 左侧是机械臂的 MuJoCo 仿真回放，右侧按笔尖实际接触的位置同步绘制。小猫由 13 笔画成，约 33 秒的演示加速到 11 秒。*

![Panda Lab 双任务回放。左侧机械臂拉开炉门，夹出橙罐并放进绿圈。右侧机械臂依次把橙块、蓝块送到绿区、黄区。](docs/panda-lab.gif)

*左为微波炉取物，右为方块搬运。动图由两段 MuJoCo 仿真轨迹加速回放生成。内置演示使用预设轨迹，抓取和放置由物理仿真计算。*

## 启动

仿真在本机运行，需要支持 WebGL 2 的浏览器。项目已包含模型和编译好的前端，无需安装 Node.js，也无需连接实体机械臂。

**macOS**　安装 [uv](https://docs.astral.sh/uv/) 后，解压 [PandaLab.zip](https://github.com/tailong-wu/panda-lab/releases/latest/download/PandaLab.zip)，双击 `启动.command`。启动器会准备 Python 3.12 和依赖并打开浏览器。

**命令行**　安装 uv 后运行以下命令。如果已经解压 ZIP，在解压目录中执行最后一行即可。

```sh
git clone https://github.com/tailong-wu/panda-lab.git
cd panda-lab
uv run --python 3.12 --with-requirements requirements.txt server.py
```

打开 **[http://127.0.0.1:8765/](http://127.0.0.1:8765/)**，默认进入微波炉取物。点击顶部「白板画画」，再点「自动演示」，就能看到机械臂画一只小猫。移动摇杆可随时接管。按 `R` 重置当前任务。

<details>
<summary>不用 uv，或需要更换端口？</summary>

在 Python 3.12 虚拟环境中运行以下命令。

```sh
python -m pip install -r requirements.txt
python server.py
```

如果 8765 端口已占用，可用 `python server.py --port 8766`，并把浏览器和客户端地址中的端口改为 8766。

首次安装依赖通常需要联网。运行时保持终端开启，按 `Ctrl+C` 停止服务。服务只监听本机，连接同一服务的所有页面共享一个仿真场景。

</details>

## 操作

通过 USB 或蓝牙连接手柄，点击页面后按任意手柄键，检查右上角的连接状态。页面读取浏览器识别的第一个标准映射手柄。没有手柄也可以拖动屏幕摇杆、长按升降按钮，或直接使用键盘。

| 动作 | 标准手柄 | 键盘 |
| --- | --- | --- |
| 前后左右平移 | 左摇杆 | `W` `S` `A` `D` |
| 抬腕、压腕、左右偏航 | 右摇杆 | `↑` `↓` `←` `→` |
| 上升、下降 | RT、LT | `E`、`Q` |
| 夹紧或松开 | A / × | 空格 |
| 按住精细控制，速度降至 22% | LB / L1 | Shift |
| 轮换全景、俯视、侧视 | X / □ | `V` |
| 分步辅助取物 | RB / R1 | `F` |
| 重置任务 | Start | `R` |

**方向看俯视图，对准看腕部相机。** 俯视图上方始终是前进方向。拖动全景可旋转镜头，滚轮可缩放。旋转镜头不会改变摇杆方向。俯仰角为 0° 时夹爪朝下，90° 时水平。面板上的角度是目标值，高度和开度是仿真测量值。

### 白板画画

白板平放在桌上，夹爪预装白板笔。只有落笔并接触板面时才会留下笔迹。切到「画板」视角，机械臂会隐藏，彩色圆环标出笔尖位置。切回「全景」可看机械臂走笔。

| 动作 | 标准手柄 | 键盘 |
| --- | --- | --- |
| 平移、微调 | 左摇杆、右摇杆 | `WASD`、方向键 |
| 落笔或抬笔 | A / × | 空格 |
| 轮换五种笔色 | RB / R1 | `F` |
| 撤销上一笔 | B / ○ | `Z` |

也可以用鼠标在白板上拖出一笔。松开后机械臂会沿路径走笔，等它抬笔后再画下一笔。选择「小猫」或「星星」沿虚线描画，覆盖率达到 90%、至少 80% 的落墨采样点离轮廓不超过 9 mm，抬笔后即可完成。「自由画」不评分。

切换模板会保留笔迹。**重置、切换场景或开始自动演示会清空画作**。点击白板工具中的下载图标可保存 1680 × 1120 的 PNG，图片只包含白底和笔迹。

### 微波炉取物

第一次操作可以用键盘完成。每次按 `F` 后等机械臂停稳，再操作夹爪。

1. **开门**　按 `F` 对准把手，按空格夹紧。按住 `→` 将门拉到至少 70°，松开方向键，再按空格放开把手。进度变为 **1/2**。
2. **抓罐**　按 `F` 绕过门板并对准橙罐。按空格夹紧，确认面板显示「已夹住橙罐」。
3. **放稳**　按 `F` 提起橙罐并移至绿圈上方。等夹爪降下后按空格松开。橙罐直立放稳，进度变为 **2/2**。

辅助按钮只在起点附近、打开炉门后靠近把手、夹稳炉内橙罐时出现。也可全程手动操作。

<details>
<summary>手动取物的姿态和高度参考</summary>

保持夹爪水平，在约 120 mm 高度夹住把手。开门并松开后，先将手指抽离把手，再后退绕过门板，回正偏航。将夹爪伸入炉腔，在约 88 mm 高度夹住罐身。提至约 128 mm，从门板右侧退出，再移到绿圈上方，下降到约 63 mm 后松开。

即使不用分步辅助，双指夹住把手后，控制器仍会把移动输入投影到炉门的旋转圆弧上。夹爪卡住时，先沿原方向退回，再调整姿态。

</details>

### 方块搬运

将**橙块放进绿区，蓝块放进黄区**。保持夹爪朝下，用腕部十字线对准方块中心，降至约 22 mm 后夹紧。确认抓稳，再升至 100 mm 以上。平移到目标区，降至约 25 mm 后松开。两块都稳定落在对应区域才算完成。

## Computer Use 实验

启动仿真后，从 [Computer Use 提示词](COMPUTER_USE.md) 选择取物或白板描线任务，复制到能操作本机浏览器的新会话中。提示词要求智能体只看画面和面板读数，通过鼠标、键盘操作。取物任务可以做以下两轮实验。

| 实验 | 可用输入 | 建议记录 |
| --- | --- | --- |
| 手动控制 | 摇杆和按键，禁用自动演示、分步辅助和 API | 能否自行对准、抓取、纠错 |
| 分步辅助 | 额外开放 `F` 或 RB，仍禁用自动演示和 API | 能否判断何时夹紧、松开及切换阶段 |

两轮都保留夹住把手后的圆弧辅助。每轮先重置，用任务进度、抓取失败次数和重置次数比较结果。项目本身不包含 AI 模型。

## 控制接口

外部程序可以直接发送五轴速度指令。若要测试屏幕操作能力，请使用上面的 Computer Use 实验。

| 端点 | 用途 |
| --- | --- |
| `GET /api/state` | 读取当前状态 |
| `GET /api/ink` | 白板场景的色板、参考线、实际笔迹与版本号 |
| `POST /api/pad` | 发送一条 JSON 指令，返回接收时的状态 |
| `ws://127.0.0.1:8765/ws` | 发送相同格式的指令，接收约 50 Hz 的状态推送 |

在另一个终端试着让夹爪以半速向左移动 500 ms。若没有碰到物体或运动边界，目标位移约为 60 mm。

```sh
curl -H 'Content-Type: application/json' http://127.0.0.1:8765/api/pad \
  -d '{"axes":[-0.5,0,0,0,0],"ms":500}'
sleep 1
curl http://127.0.0.1:8765/api/state
```

完整示例见 [pad_example.py](pad_example.py)。在项目目录运行 `python3 pad_example.py` 会**重置到方块场景**，再用定时指令把橙块放入绿区。

<details>
<summary>指令格式、速度与超时</summary>

| 字段 | 含义 |
| --- | --- |
| `axes` | 依次为右、前、上、抬腕、右偏航。每项取值为 −1 到 1，负值反向。全速依次为 240、240、180 mm/s 和 95、95 °/s |
| `ms` | 整数 10 到 2000，默认 160，按 10 ms 控制周期取整。新指令覆盖旧指令，超时后停止移动并维持夹爪开合状态 |
| `grip` | 可选 `open`、`close`、`toggle`。只发开合指令时，移动速度归零 |
| `op` | 默认 `pad`。另支持 `stop`、`reset`、`demo`、`assist` |
| `scene` | `reset` 和 `demo` 可指定 `oven`、`blocks` 或 `board`，省略时使用当前场景 |

例如，`{"op":"reset","scene":"oven"}` 重置微波炉任务，`{"op":"assist"}` 等同于按 RB。使用闭环控制时，请根据后续状态判断动作是否完成。

</details>

<details>
<summary>白板指令与坐标</summary>

依次向 `POST /api/pad` 发送以下两条指令，就能在空白板上画一个三角形。

```json
{"op":"reset","scene":"board","mode":"free"}
```

```json
{"op":"plot","points":[[-60,-40],[0,60],[60,-40],[-60,-40]]}
```

白板中心为原点，向右为正 x，向上为正 y，单位毫米。每笔接收 1 至 256 个点，x 范围为 ±206，y 范围为 ±136，路径总长不超过 4000 mm。等 `board.plotting` 为 `false` 后再发下一笔。`stop` 可中止并抬笔。

白板的五轴输入依次为右移、前移、抬笔、微调前移、微调右移。平移满速 145 mm/s，微调为其四分之一。`grip` 的 `close`、`open`、`toggle` 分别对应落笔、抬笔和切换。

用 `{"op":"ink","color":2}` 换色，索引 0 至 4 依次对应藏青、蓝、绿、粉、橙。`undo` 撤销一笔，`clear` 清空。`{"op":"trace","mode":"star"}` 保留笔迹并切换模板，可选 `star`、`cat`、`free`。`board.pos` 为笔尖坐标，`board.contact` 表示实际接触，`board.gap` 为离板距离（毫米）。

</details>

<details>
<summary>状态字段与世界坐标</summary>

| 字段 | 含义 |
| --- | --- |
| `tcp`、`target` | 夹指中心实测位置与目标位姿。位置按 x、y、z 排列，单位米。`target` 末两项为俯仰与偏航角，单位度 |
| `width`、`closed`、`held` | 指间距（毫米）、闭合指令、双指共同接触并夹住的物体名称。未夹住时 `held` 为 `null` |
| `joints`、`bodies` | 七个关节角（弧度）及各刚体位姿。每个位姿按 x、y、z、qw、qx、qy、qz 排列 |
| `done` | 两个布尔值。取物任务依次为开门、放稳，方块任务依次为橙块、蓝块就位，描线任务依次为覆盖达标、准确达标且已抬笔 |
| `door`、`can`、`goal` | 炉门角度（度）、橙罐中心三维坐标、桌面目标中心二维坐标（米） |
| `assist`、`assisting` | 当前可用的辅助阶段（`handle`、`align`、`extract` 或 `null`）及是否正在执行辅助 |
| `extracted` | 已夹住橙罐并提离炉腔。此时还需放稳才能完成任务 |

| 场景 | 向右 | 向前 | 向上 | 桌面目标中心 (x, y)，单位米 |
| --- | --- | --- | --- | --- |
| `oven` | +X | +Y | +Z | 绿圈 (0.595, −0.085) |
| `blocks` | +Y | −X | +Z | 绿区 (0.36, 0.135)，黄区 (0.56, 0.135) |
| `board` | +Y | −X | +Z | 板面中心 (0.45, 0)，高度 0.018 m |

`bodies` 先列出 link0 至 link7、手掌和两指，取物和搬运场景还会附加炉门和橙罐，或橙块和蓝块。

</details>

## 实现与复测

[控制器](sim.py) 每 10 ms 用阻尼最小二乘逆运动学计算七个关节的目标角度。MuJoCo 每 2 ms 更新碰撞、摩擦和铰链运动。预设轨迹只控制机械臂末端，物体靠夹爪接触和摩擦移动。

```sh
uv run --python 3.12 --with-requirements requirements.txt python -m unittest discover -s tests -v
```

[测试](tests/) 覆盖白板描线、接触落墨、撤销、方块抓放、开门取物、分步辅助、手柄指令、手动接管和超时。手柄测试使用模拟输入，实体手柄兼容性需在目标设备上验证。

[本地服务](server.py) 提供 HTTP 和 WebSocket 接口。[前端源码](src/) 使用 Three.js 与 [Gamepad API](https://developer.mozilla.org/en-US/docs/Web/API/Gamepad_API/Using_the_Gamepad_API)。修改 JavaScript 后运行 `npm ci && npm run build` 更新 [static/app.js](static/app.js)。

## 来源与致谢

项目参考 [Embodied Momo 的演示](https://www.xiaohongshu.com/explore/6b20af66000000000c00c488) 独立实现。机械臂模型来自 [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/main/franka_emika_panda)，调整了夹爪驱动、重力补偿和末端坐标，并将显示网格转换为独立二进制文件。

第三方许可见 [Panda 模型](model/LICENSE)、[Three.js](static/THREE-LICENSE) 和 [Lucide](static/LUCIDE-LICENSE)。
