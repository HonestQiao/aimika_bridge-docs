# 04 Python SDK 快速上手

> 让AI米卡成为AI时代第一快全功能的小小开发板

从 `import` 到第一个动作，讲清串口怎么选、核心 API 长什么样。

## 安装

SDK 已发布到 PyPI，一条 pip 命令即可安装（当前版本 1.2.0）。依赖只有 `pyserial` 和 `Pillow`（MCP 为可选依赖）。

**macOS / Linux**

```bash
python3 -m venv .venv          # 创建虚拟环境（只需一次，推荐）
source .venv/bin/activate      # 激活：提示符前出现 (.venv)
pip install aimika-bridge
```

**Windows（PowerShell）**

```powershell
py -m venv .venv               # 创建虚拟环境（只需一次，推荐）
.\.venv\Scripts\Activate.ps1   # 若提示禁止运行脚本，见 03 篇说明
pip install aimika-bridge
```

> 不想用虚拟环境，也可直接 `pip install aimika-bridge`；国内下载慢可加镜像源 `-i https://pypi.tuna.tsinghua.edu.cn/simple`。PyPI 项目页：<https://pypi.org/project/aimika-bridge/>。
>
> 源码开发或离线安装：克隆 SDK 仓库后执行 `pip install -e .`，或用 Release 中的 wheel 执行 `pip install aimika_bridge-1.2.0-py3-none-any.whl`。仓库：<https://github.com/HonestQiao/aimika_bridge-sdk> ｜ <https://gitee.com/honestqiao/aimika_bridge-sdk>。
>
> `.venv` 是上面 `python3 -m venv .venv`（Windows 为 `py -m venv .venv`）创建的虚拟环境，把依赖装在项目目录内、不污染系统 Python。激活后所有示例直接写 `python ...`；用 `deactivate` 退出。详见 03 篇。
>
> 本文档配套的 `code/` 示例在 docs 仓库中；运行示例时先克隆 docs 仓库，在其根目录激活装好 SDK 的虚拟环境，再执行 `python code/xxx.py`。
>
> 完整使用文档：<https://github.com/HonestQiao/aimika_bridge-docs> ｜ <https://gitee.com/honestqiao/aimika_bridge-docs>

## 导入与实例化

```python
from aimika_bridge import Aimika_bridge

# 方式一：分步连接
b = Aimika_bridge().connect()
...
b.close()

# 方式二：上下文管理器（推荐，自动释放串口）
with Aimika_bridge() as b:
    print(b.info)
```

## 串口怎么选

三种方式，按优先级：

| 方式 | 写法 | 说明 |
| --- | --- | --- |
| 构造参数 | `Aimika_bridge("/dev/cu.usbmodem142101")` | 最高优先级；示例的 `--port` 最终走这条 |
| 环境变量 | `AIMIKA_BRIDGE_PORT=/dev/cu.SLAB_USBtoUART` | 不改代码时指定 |
| 自动发现 | `Aimika_bridge()` | 按 VID:PID `04D8:00DD` 找板载 MCP2221，默认模式直接用 |

**默认读取什么串口**：什么都不传时，SDK 扫描所有串口找 VID:PID `04D8:00DD` 的设备——正是板载 MCP2221，对应默认 USB 模式。找到一块直接用；找到多块会报错要求显式指定；一块都没有提示检查 USB 线和电源，还要确认 **SW2 拨在上位 `UART`**——拨到下位时 Type-C 串口不通，自动发现找不到板子。

可用 `Aimika_bridge.ports()` 列出所有串口及识别结果。端口名因机而异：macOS 形如 `/dev/cu.usbmodem142101`，Windows 形如 `COM3`。

> **编码器例外**：编码器与 USB 串口共用 RB6/RB7，需要 J6 模式（按住 RA7 开机记住 ENC，按住 AN2 开机切回并记住 UART；SW2 仍须拨下位编码器），串口改走 J6 的 USB2TTL，须显式指定端口。详见 17 篇。

## 第一个例子

配套代码：`code/04_sdk_quickstart.py`

```python
from aimika_bridge import Aimika_bridge

with Aimika_bridge() as b:
    print("板子信息:", b.info)
    print("温度: %.2f °C, 湿度: %.1f %%RH" % (b.temperature(), b.humidity()))
    b.oled.clear().text("Hello AI米卡", 0, 24, 16).show()
```

真板实测输出（v1.2.0 起 `b.info` 新增 `boot` 字段）：

```
板子信息: {'fw': '1.2.0', 'proto': 1, 'baud': 115200, 'up_ms': 179039, 'devices': [...], 'boot': 'bootloader'}
温度: 17.80 °C, 湿度: 63.5 %RH
已显示到 OLED
```

`b.info['boot']` 为 `'bootloader'`（经引导块启动，主界面显示 `BL`）或 `'direct'`（直接启动）。

![图 04-01 OLED 显示「Hello AI米卡」](assets/04-01_sdk_oled.jpg)

## 核心 API 全景

所有功能都从 `b` 出发，无需直接发串口命令：

| 接口 | 用途 | 示例 |
| --- | --- | --- |
| `b.oled` | 屏幕 | `b.oled.text("你好",0,0,16).show()` |
| `b.led` | LED | `b.led.on()` |
| `b.buzzer` / `b.speaker` | 声音 | `b.speaker.play("小星星")` |
| `b.motor` | 马达 | `b.motor.run(300)` |
| `b.buttons` | 按键 | `b.buttons.state()` |
| `b.imu` / `b.sht40` / `b.tcn75` / `b.light` | 传感器 | `b.sht40.read()` |
| `b.power` / `b.adc` | 电源与 ADC | `b.power.volts()` |
| `b.rtc` / `b.eeprom` | 时钟与存储 | `b.rtc.now()` |
| `b.ir` | 红外 | `b.ir.wait()` |
| `b.sensors()` | 一口气读全部 | `b.sensors()` |

## 实例：带边框的温湿度牌

把传感器读数与屏幕排版组合成一个循环刷新应用。配套代码：`code/04_weather_badge.py`。

```bash
python code/04_weather_badge.py                # 真板：默认串口自动发现，每 2 秒刷新
python code/04_weather_badge.py --port <串口>    # 真板：显式指定串口
python code/04_weather_badge.py --sim --once     # 模拟器：刷新一次并导出预览图
```

```python
import time
from aimika_bridge import Aimika_bridge

with Aimika_bridge() as b:
    while True:
        t, h = b.sht40.read()
        d = b.oled.clear().draw           # 每轮先清屏，避免数字变化留残影
        d.rectangle((0, 0, 127, 63), outline=255)
        d.text((10, 10), f"TEMP {t:.1f}C", fill=255)
        d.text((10, 30), f"HUMI {h:.0f}%", fill=255)
        b.oled.show()
        time.sleep(2)
```

涉及三个接口：`b.sht40.read()` 读数、`b.oled.draw` 排版（Pillow `ImageDraw`，128×64 灰度画布）、`b.oled.show()` 送屏。`--sim --once` 使用模拟器读数，并调用 `b.oled.save()` 导出 4 倍预览 PNG：

```
温度 23.5 °C，湿度 45 %RH，已刷新 OLED
已保存预览图: 04_weather_badge.png
```

![图 04-02 带边框的温湿度牌（OLED 实拍）](assets/04-02_weather_badge.jpg)

## 没有板子也能玩

```python
b = Aimika_bridge(simulate=True).connect()
```

模拟器的读数是模拟值，但所有 API 都能跑，适合先熟悉接口。

## 遇到问题

| 现象 | 处理 |
| --- | --- |
| 连接失败 | 检查供电、线、串口是否被占用 |
| 找不到串口 | 确认 **SW2 拨上位**；默认只认 MCP2221；其他 USB2TTL 需显式 `--port` |
| J6 模式不回话 | J6 口必须显式指定串口，不能用自动发现 |
| 波特率异常 | SDK 握手时会自动遍历波特率找到固件实际使用的那档 |

## 小结

接口统一，换调用方式（CLI / MCP / Skill）不动业务逻辑——这是这套 SDK 的设计核心。
