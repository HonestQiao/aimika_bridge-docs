# 03 命令行操作

> 让AI米卡成为AI时代第一快全功能的小小开发板

不写代码，一条命令玩转板子。所有命令都支持 `--json`，方便脚本和 AI 代理使用。

## 安装

SDK 以源码方式安装，GitHub 与 Gitee 均可，任选其一（国内推荐 Gitee）：

**macOS / Linux**

```bash
git clone https://github.com/HonestQiao/aimika_bridge-sdk.git
# 或国内镜像：git clone https://gitee.com/honestqiao/aimika_bridge-sdk.git
cd aimika_bridge-sdk
python3 -m venv .venv          # 创建虚拟环境（只需一次）
source .venv/bin/activate      # 激活：提示符前出现 (.venv)
pip install -e .               # 需要 MCP 时改用 pip install -e ".[mcp]"
aimika_bridge --version        # 应显示 1.0.0
```

**Windows（PowerShell）**

```powershell
git clone https://github.com/HonestQiao/aimika_bridge-sdk.git
# 或国内镜像：git clone https://gitee.com/honestqiao/aimika_bridge-sdk.git
cd aimika_bridge-sdk
py -m venv .venv               # 创建虚拟环境（只需一次）
.\.venv\Scripts\Activate.ps1   # 激活：提示符前出现 (.venv)
pip install -e .               # 需要 MCP 时改用 pip install -e ".[mcp]"
aimika_bridge --version
```

> `.venv` 就是上面 `python3 -m venv .venv`（Windows 为 `py -m venv .venv`）创建的虚拟环境，把依赖装在项目目录内、不污染系统 Python。只需创建一次；每次新开终端都要先激活，看到提示符前的 `(.venv)` 即为成功，此后所有示例直接写 `python ...`、`aimika_bridge ...` 即可；用 `deactivate` 退出。
>
> Windows 若激活时提示"禁止运行脚本"，可改用 CMD 执行 `.venv\Scripts\activate.bat`，或在 PowerShell 先运行 `Set-ExecutionPolicy -Scope Process RemoteSigned` 再激活。
> 完整使用文档：<https://github.com/HonestQiao/aimika_bridge-docs> ｜ <https://gitee.com/honestqiao/aimika_bridge-docs>

## 全局选项

| 选项 | 作用 |
| --- | --- |
| `--port PORT` | 指定串口；默认模式下可省略（自动发现 MCP2221） |
| `--baud BAUD` | 波特率，默认 115200 |
| `--sim` | 不接板子，用模拟器 |
| `--json` | 输出 JSON |

端口名因机而异：macOS 形如 `/dev/cu.usbmodem142101`，Windows 形如 `COM3`。

## doctor 自检

```bash
aimika_bridge doctor
```

逐项检查环境、串口、连接、固件、延迟、器件，全通过返回 0，否则返回 1。实测输出：

```
[OK] Python：3.14.6
[OK] pyserial：3.5
[OK] Pillow：12.0.0
[OK] 字体：Hiragino Sans GB 16px（中文）
[OK] 串口：找到 AI 米卡（MCP2221，VID:PID=04D8:00DD）
[OK] 固件：aimika_bridge v1.0.0，协议 1
[OK] 延迟：往返中位 3.08 ms
[OK] 复位记录：BOR；第 2 次启动
结论：一切正常
```

> 图片占位：doctor 终端输出截图（待补拍，放入 `assets/cli_doctor.png`）。

## 命令速查

| 命令 | 作用 |
| --- | --- |
| `doctor` | 自检 |
| `info` | 固件版本、运行时间、器件、复位原因 |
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
| 找不到串口 | 检查 Type-C 供电与线；自动发现只认板载 MCP2221 |
| 提示串口被占用 | 关掉长稳测试、串口助手、MPLAB 串口窗口等 |
| 连了多块板子 | 用 `--port` 显式指定 |

## 小结

命令行与后面的 Python / MCP / Skill 共用同一套 SDK 核心，只是调用方式不同。
