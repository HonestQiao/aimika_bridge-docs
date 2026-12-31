# aimika_bridge 使用文档

> 让AI米卡成为AI时代第一快全功能的小小开发板

aimika_bridge 是威芯米 AI 米卡（PIC18F27Q10 / CN2710）上的串口桥接固件与配套 Python SDK。
本套文档带你从开箱到 AI 调用，覆盖烧录、命令行、Python、传感器与 MCP / Skill。

- 文档仓库（本仓库）：GitHub <https://github.com/HonestQiao/aimika_bridge-docs> ｜ Gitee <https://gitee.com/honestqiao/aimika_bridge-docs>

## 文档目录

| 编号 | 文档 | 内容 | 配套代码 |
| --- | --- | --- | --- |
| 01 | [系列导读与总览](01-overview.md) | 阅读路径、准备工作、资源索引 | — |
| 02 | [烧录固件](02-flashing.md) | SNAP 接线与二次复位、Type-C 串口烧录（引导块 + `flash_app.py`，按 AN1 进入烧录）、主界面验证 | — |
| 03 | [命令行操作](03-cli.md) | 15 条命令、doctor 自检、JSON 输出 | — |
| 04 | [Python SDK 快速上手](04-sdk-quickstart.md) | 导入、实例化、串口选择、模拟器、带边框温湿度牌实例 | `code/04_sdk_quickstart.py`、`code/04_weather_badge.py` |
| 05 | [LED 控制](05-led.md) | 亮灭、亮度、闪烁 | `code/05_led.py` |
| 06 | [按键读取](06-buttons.md) | 状态、等待、边沿事件 | `code/06_buttons.py` |
| 07 | [发声](07-sound.md) | 蜂鸣器、扬声器、内置曲目 | `code/07_sound.py` |
| 08 | [震动](08-motor.md) | 马达震动 | `code/08_motor.py` |
| 09 | [OLED 显示与 Bad Apple](09-oled.md) | 文字、图形、动画、mp4 声画同播 | `code/09_oled_badapple.py`、`code/09_mp4_play.py` |
| 10 | [温湿度 SHT40](10-temp-humidity.md) | 温度、湿度、上屏 | `code/10_temp_humidity.py` |
| 11 | [板温与光照](11-temp-light.md) | TCN75、RPR-0521RS | `code/11_board_temp_light.py` |
| 12 | [IMU 加速度与陀螺](12-imu.md) | 三轴、校零 | `code/12_imu.py` |
| 13 | [电源电压与 ADC](13-power-adc.md) | PAC1954、ADC | `code/13_power_adc.py` |
| 14 | [RTC 板载时钟](14-rtc.md) | 读时间、对时 | `code/14_rtc.py` |
| 15 | [EEPROM 读写](15-eeprom.md) | 掉电保持存储 | `code/15_eeprom.py` |
| 16 | [红外遥控接收](16-ir.md) | NEC 解码、两类遥控器 | `code/16_ir.py` |
| 17 | [旋转编码器](17-encoder.md) | J6 模式、ENC 命令、双串口 | `code/17_encoder.py` |
| 18 | [MCP 服务器](18-mcp.md) | 38 个工具、客户端配置 | `code/18_mcp_config.json` |
| 19 | [Skill](19-skill.md) | 38 项能力、无 MCP 可独立运行、安装地址 | `code/19_skill_snippet.py` |

另附两篇游戏扩展脚本：`code/21_pacman.py`（吃豆人）、`code/24_snake.py`（贪吃蛇），均自带启动菜单、跟随窗口与可选 IMU 倾斜控向，可直接运行。

## 通用约定

- 版本口径：固件 `v1.2.0`、协议 `1`、SDK `1.2.0`。
- 端口：除编码器篇外，所有功能都走**默认串口**（板载 MCP2221、USB 模式），不写 `--port` 即可。
- 跨平台：命令同时给 macOS 与 Windows 写法，端口名因机而异（macOS 形如 `/dev/cu.usbmodem142101`，Windows 形如 `COM3`）。
- 无板子：所有示例都支持 `--sim` 模拟器模式，读数为模拟值。
- 代码：`code/` 目录每个文件与对应文档编号一致，可直接运行。

## 图片说明

`assets/` 已放入：系统全貌（`01-01`）、SW2 特写（`01-02`）、SNAP 接线（`02-01`）、旧版状态屏示意（`02-02`）、doctor 与 CLI 实拍（`03-01`～`03-03`）、SDK 与温湿度牌实拍（`04-01`、`04-02`），以及 Bad Apple 预览（`bad_apple_128x64_preview.png`、`bad_apple_preview.mp4`、`builtin_apple_preview.png`）。

05～19 各篇正文中的图片占位（LED、按键、发声、马达、OLED、传感器、RTC、EEPROM、红外、J6 引脚、MCP 客户端、Skill 对话等）仍待补拍，补好后放入 `assets/` 并在对应文档中替换占位行。

## 相关链接

### aimika-bootloader 仓库

- GitHub：<https://github.com/HonestQiao/aimika-bootloader>
- Gitee：<https://gitee.com/honestqiao/aimika-bootloader>
- 说明：通用引导块 v1.0.0（`aimika_bootloader_v1.0.0.hex`，SNAP 首次烧录，之后可经 Type-C 串口更新应用）

### aimika_bridge-firmware 仓库

- GitHub：<https://github.com/HonestQiao/aimika_bridge-firmware>
- Gitee：<https://gitee.com/honestqiao/aimika_bridge-firmware>
- 说明：固件 v1.2.0，协议 1；含 SNAP 版 `aimika_bridge_v1.2.0.hex` 与串口版 `aimika_bridge_v1.2.0_app.hex`

### aimika_bridge-sdk 仓库

- GitHub：<https://github.com/HonestQiao/aimika_bridge-sdk>
- Gitee：<https://gitee.com/honestqiao/aimika_bridge-sdk>
- 说明：Python SDK 与命令行工具，当前版本 1.2.0（含 MCP 服务器与 Skill）

### aimika_bridge-docs 仓库（本仓库）

- GitHub：<https://github.com/HonestQiao/aimika_bridge-docs>
- Gitee：<https://gitee.com/honestqiao/aimika_bridge-docs>
- 说明：19 篇使用文档与配套示例代码，入口 `README.md`，重点看 `02-flashing.md`、`03-cli.md`、`04-sdk-quickstart.md`

### aimika-flasher 仓库

- GitHub：<https://github.com/HonestQiao/aimika-flasher>
- Gitee：<https://gitee.com/honestqiao/aimika-flasher>
- 说明：Electron 图形化烧录工具 v1.0.0，支持 Windows / macOS / Linux，兼容 MPLAB SNAP 与 Type-C 串口烧录

### 其他资料

- 实践分享帖：<https://forum.eepw.com.cn/thread/402951/1>
