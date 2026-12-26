# 01 系列导读与总览

> 让AI米卡成为AI时代第一快全功能的小小开发板

aimika_bridge 把一块 AI 米卡开发板变成"能被 Python、命令行和 AI 直接调用的全功能小开发板"：OLED、声音、按键、传感器、红外、编码器都能从电脑端一句话驱动。本套文档带你从开箱走到 AI 调用。

## 这套文档能带你做到什么

- **三分钟上手**：装好 SDK，一条命令读温湿度、一行 Python 把数据显示到屏幕。
- **全外设可用**：LED、按键、蜂鸣器、扬声器、马达、OLED、温湿度、IMU、电源、时钟、存储、红外、编码器。
- **AI 直接控制**：把能力暴露成 MCP 工具，让智能体按 Skill 自主调用。

## 你会需要什么

| 类别 | 必需 | 可选 |
| --- | --- | --- |
| 硬件 | AI 米卡开发板、Type-C 线、电脑 | MPLAB SNAP（烧录）、J6 用 USB2TTL（编码器） |
| 软件 | Python ≥ 3.9 | 模拟器模式无需任何硬件 |

![图 01-01 系统全貌：AI 米卡、Type-C 串口与开机状态屏](assets/01-01_board_overview.jpg)

## 阅读路径

```
烧录固件（02）→ 命令行（03）→ Python SDK（04）
    → 基础控制（05–09）→ 传感器（10–16）→ AI 玩法（18–19）
```

- 只想快速试：直接读 03、04，用 `--sim` 模拟器，无需硬件。
- 要让板子跑起来：先读 02 烧录。
- 要用编码器：单独读 17（需用 J6 额外串口）。

## 三个约定

1. **SW2 拨位前提**：上电前把 SW2 拨到**上位（`UART` 一侧）**，Type-C 板载串口才通。拨到下位（`ENC`）时 RB6/RB7 让给编码器，Type-C 串口不通——这不是固件问题。只有玩编码器时才拨下位并按住 RA7 开机记住 ENC 走 J6 口（按住 AN2 开机切回并记住 UART；见 17 篇）。
2. **默认串口**：除编码器外，所有功能都走板载 MCP2221（USB 模式），不写 `--port` 即可。
3. **无板子也能玩**：所有示例都支持 `--sim`，先仿真再上真板。

![图 01-02 SW2 拨上位 UART 特写（拨片朝上，对应「串行口」）](assets/01-02_sw2_uart.jpg)

## 资源

- 固件仓库：GitHub <https://github.com/HonestQiao/aimika_bridge-firmware> ｜ Gitee <https://gitee.com/honestqiao/aimika_bridge-firmware>
- SDK 仓库：GitHub <https://github.com/HonestQiao/aimika_bridge-sdk> ｜ Gitee <https://gitee.com/honestqiao/aimika_bridge-sdk>
- 文档仓库：GitHub <https://github.com/HonestQiao/aimika_bridge-docs> ｜ Gitee <https://gitee.com/honestqiao/aimika_bridge-docs>
- 实践分享帖：<https://forum.eepw.com.cn/thread/402951/1>
