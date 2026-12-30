# 03 命令行操作

> 让AI米卡成为AI时代第一快全功能的小小开发板

不写代码，一条命令玩转板子。所有命令都支持 `--json`，方便脚本和 AI 代理使用。

## 安装

SDK 已发布到 PyPI，可直接用 pip 安装（当前版本 1.2.0）：

**macOS / Linux**

```bash
python3 -m venv .venv          # 创建虚拟环境（只需一次，推荐）
source .venv/bin/activate      # 激活：提示符前出现 (.venv)
pip install aimika-bridge      # 需要 MCP 时改用 pip install "aimika-bridge[mcp]"
aimika_bridge --version        # 应显示 aimika_bridge 1.2.0
```

**Windows（PowerShell）**

```powershell
py -m venv .venv               # 创建虚拟环境（只需一次，推荐）
.\.venv\Scripts\Activate.ps1   # 激活：提示符前出现 (.venv)
pip install aimika-bridge      # 需要 MCP 时改用 pip install "aimika-bridge[mcp]"
aimika_bridge --version
```

> 不想用虚拟环境，也可直接 `pip install aimika-bridge`（或用 `pipx install aimika-bridge` 只装命令行工具）。国内下载慢可加镜像源：`pip install -i https://pypi.tuna.tsinghua.edu.cn/simple aimika-bridge`。PyPI 项目页：<https://pypi.org/project/aimika-bridge/>。
>
> 需要修改源码或离线安装时，可克隆 SDK 仓库后在目录内执行 `pip install -e .`（或 `pip install -e ".[mcp]"`），仓库地址：<https://github.com/HonestQiao/aimika_bridge-sdk> ｜ <https://gitee.com/honestqiao/aimika_bridge-sdk>；也可从仓库 Release 下载 wheel 本地安装。
>
> `.venv` 就是上面 `python3 -m venv .venv`（Windows 为 `py -m venv .venv`）创建的虚拟环境，把依赖装在项目目录内、不污染系统 Python。只需创建一次；每次新开终端都要先激活，看到提示符前的 `(.venv)` 即为成功，此后所有示例直接写 `python ...`、`aimika_bridge ...` 即可；用 `deactivate` 退出。
>
> Windows 若激活时提示"禁止运行脚本"，可改用 CMD 执行 `.venv\Scripts\activate.bat`，或在 PowerShell 先运行 `Set-ExecutionPolicy -Scope Process RemoteSigned` 再激活。
> 完整使用文档：<https://github.com/HonestQiao/aimika_bridge-docs> ｜ <https://gitee.com/honestqiao/aimika_bridge-docs>

## 全局选项

| 选项 | 作用 |
| --- | --- |
| `-h`, `--help` | 显示帮助并退出（见下方"随时查帮助"） |
| `--version` | 显示版本号，如 `aimika_bridge 1.2.0` |
| `--port PORT` | 指定串口；默认模式下可省略（自动发现 MCP2221），也可用环境变量 `AIMIKA_BRIDGE_PORT` |
| `--baud BAUD` | 波特率，默认 115200；动画可试 460800 |
| `--sim` | 不接板子，用模拟器 |
| `--json` | 输出 JSON，方便脚本与 AI 解析 |

端口名因机而异：macOS 形如 `/dev/cu.usbmodem142101`，Windows 形如 `COM3`。这些全局选项放在子命令前后都行。

### 随时查帮助：-h

记不住参数不必翻文档，任何一层加 `-h`（或 `--help`）就能看到内置说明：

```bash
aimika_bridge -h          # 顶层：列出所有命令和全局选项
aimika_bridge oled -h     # 看 oled 的全部参数
aimika_bridge play -h     # 看 play 的全部参数
```

每个子命令都有自己的 `-h`，输出里含该命令的用法、每个参数的含义和默认值——这是最权威、不会过时的参数来源。

## doctor 自检

```bash
aimika_bridge doctor
```

逐项检查环境、串口、连接、固件、延迟、器件，全通过返回 0，否则返回 1。实测输出：

```
[OK] Python：3.14.6
[OK] pyserial：3.5
[OK] Pillow：13.0.0
[OK] 字体：Hiragino Sans GB 16px（中文）
[OK] 串口：找到 AI 米卡（MCP2221，VID:PID=04D8:00DD）
[OK] 连接：/dev/cu.usbmodem14201，找到时波特率 115200
[OK] 固件：aimika_bridge v1.2.0，协议 1
[OK] 启动模式：默认启动（直接运行）
[OK] I2C 器件：9 个：10,38,3C,44,49,50,57,6B,6F
[OK] 延迟：往返中位 2.84 ms（最大 3.04）
[OK] 复位记录：POR BOR；第 1 次启动
SDK 不随包附带固件；到固件仓库 https://github.com/HonestQiao/aimika_bridge-firmware 获取 aimika_bridge_v1.2.0.hex（SNAP 烧录）或 aimika_bridge_v1.2.0_app.hex（Type-C 串口烧录），或看文档 https://github.com/HonestQiao/aimika_bridge-docs
结论：一切正常
```

> SDK 不随包附带 hex，最后一行固件提示只在连接真板时出现（`--sim` 不打印）。

![图 03-01 doctor 自检终端输出（早期 v1.1.0 实测截图，尚无固件提示行）](assets/03-01_cli_doctor.png)

## info 板子信息

```bash
aimika_bridge info
```

示例输出（经 bootloader 启动时）：

```
固件：aimika_bridge v1.2.0（协议 1）
启动模式：经 bootloader 启动（主界面显示 BL）
串口：/dev/cu.usbmodem14201 @ 115200
运行时间：179.0 秒
I2C 器件：9 个：10,38,3C,44,49,50,57,6B,6F
复位原因：POR BOR（第 1 次启动）
```

`--json` 输出中的 `boot` 字段取值：`"bootloader"`（经引导块启动）、`"direct"`（默认直接启动）；旧固件不返回 `boot=` 时为 `null`。对应固件 `HELLO` 应答中的 `boot=BOOTLOADER` / `boot=DIRECT`。

## 命令速查

| 命令 | 作用 |
| --- | --- |
| `doctor` | 自检 |
| `info` | 固件版本、启动模式、运行时间、器件、复位原因 |
| `ping [-n 50]` | 往返延迟 |
| `led on\|off\|blink [ms]\|<0-100>` | LED |
| `oled text 你好 [--x N --y N --size N] [--snapshot a.png]` | 显示文字 |
| `oled image 图片.png [--no-dither]` | 显示图片 |
| `oled clear \| fill \| contrast <0-255> \| invert \| on \| off` | 屏幕控制 |
| `beep [Hz] [ms] [--dev speaker\|buzzer]` | 响一声 |
| `play 小星星 [--dev speaker] [--wait]` | 放曲子（歌名 / RTTTL / .rtttl 文件） |
| `songs` | 列出自带曲目 |
| `keys` / `keys wait [名字] [--timeout 秒]` | 按键 |
| `motor [ms]` / `motor 0` | 马达 |
| `ir [--timeout 5]` | 收红外（NEC） |
| `sensors` | 温湿度、板温、加速度、陀螺、电源、时钟、ADC |
| `light [--keep-on]` / `light --off` | 光感、接近 |
| `rtc` / `rtc --set` | 板上时钟 / 按电脑时间对时 |
| `raw HELLO` | 直接发固件命令 |

## 参数逐条说明

先把参数分成三类，看表就不慌：

- **位置参数**：紧跟命令、不带横杠，如 `oled text 你好` 里的 `text` 和 `你好`。方括号 `[...]` 表示可省略。
- **可选参数**：带横杠，如 `--size 24`、`--timeout 5`；`--dev speaker|buzzer` 表示从这里选一个。
- **全局参数**：上面表格里的 `--port / --baud / --sim / --json`，每条命令都能用，放命令前后都行。

不带参数直接敲命令（如 `aimika_bridge led`、`aimika_bridge oled`）会打印该命令的用法提示，不会误操作。

### 各命令参数

| 命令 | 位置参数 | 可选参数（默认值） |
| --- | --- | --- |
| `doctor` | 无 | `-n 次数`（30）：延迟测几次 |
| `info` | 无 | 无 |
| `ping` | 无 | `-n 次数`（50）：往返测几次 |
| `led` | `on\|off\|blink\|<0-100>`：动作；`blink` 后可跟周期毫秒 | 无（周期默认 1000 ms） |
| `oled` | `text 文字` / `image 图片` / `clear` / `fill` / `contrast [值]` / `invert [off]` / `on` / `off` | `--x N`（0）`--y N`（0）坐标；`--size N`（16）字高像素；`--width/--height N` 图片缩放；`--no-dither` 图片不抖动；`--snapshot 文件.png` 存预览图 |
| `beep` | `[Hz] [ms]`：频率、时长 | `--dev speaker\|buzzer`（speaker）选器件；`--wait` 等响完再退出 |
| `play` | `曲目`：歌名 / RTTTL 文本 / `.rtttl` 文件（必填） | `--dev speaker\|buzzer`（speaker）；`--wait` 等放完；`--key N`（0）整体移调半音数 |
| `songs` | 无 | 无 |
| `keys` | `[名字]`：`wait` 时等待指定键，不写等任意键 | `--timeout 秒`（不限时）；`--release` 等松开而非等按下 |
| `motor` | `[毫秒]`（1000）：震动时长，`0` = 停 | 无 |
| `ir` | 无 | `--timeout 秒`（5）：采集时长 |
| `raw` | `固件命令...`（必填，可多词）：如 `raw HELLO` | `--timeout 秒`（固件默认）：等应答超时 |
| `sensors` | 无 | `-n/--imu 次数`（10）：加速度平均几次 |
| `light` | 无 | `--off` 关测量；`--keep-on` 读完不关（默认读完就关，免得红外 LED 一直亮） |
| `rtc` | 无 | `--set` 按电脑时间对时（不写则只读） |

几点容易踩的坑：

- `play` 的曲目是**必填**位置参数，不写会报错；`beep` 的两个位置参数都可省略，时长默认 200 ms，频率默认扬声器 2000 Hz、蜂鸣器 1000 Hz。
- `beep` 默认走扬声器、`play` 默认也走扬声器；想用蜂鸣器都要显式写 `--dev buzzer`。
- `led` 的 `<0-100>` 是亮度百分比，`blink` 后面的数字才是周期毫秒——两者别混。
- `raw` 是给高级用户的"直通口"，直接把后面的词拼成一条固件命令发出去，普通功能用上面的专用命令即可。

## 三个例子

```bash
aimika_bridge --sim oled text "你好 米卡" --snapshot a.png   # 无板子，渲染存图
aimika_bridge --json info                                     # 脚本友好的 JSON
aimika_bridge --json sensors                                  # 一次读全部传感器
```

实测 `sensors` 的 JSON 片段：

```json
{"ok": true, "sensors": {"sht40": {"temp_c": 17.78, "humidity": 63.5},
 "tcn75": {"temp_c": 18.0}, "imu": {"accel": {"x": 0.0292, ...}}}}
```

## 遇到问题

| 现象 | 处理 |
| --- | --- |
| doctor 报"固件版本太旧" | 板子不是本项目固件，按 02 重烧 |
| 找不到串口 | 检查 Type-C 供电与线、**SW2 是否拨上位 `UART`**；自动发现只认板载 MCP2221 |
| 提示串口被占用 | 关掉长稳测试、串口助手、MPLAB 串口窗口等 |
| 连了多块板子 | 用 `--port` 显式指定 |

## 小结

命令行与后面的 Python / MCP / Skill 共用同一套 SDK 核心，只是调用方式不同。
