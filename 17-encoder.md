# 17 旋转编码器与双串口模式

> 让AI米卡成为AI时代第一快全功能的小小开发板

这是唯一需要额外串口的功能——因为编码器与 USB 串口共用引脚。把最容易困惑的"为什么有两种串口模式"在这里一次讲透。

## 共用关系

板上 **RB6/RB7 一对引脚被 USB 串口（MCP2221）和旋转编码器经 SW2 物理复用**，二者不能同时占用。v1.0.0 用一个固件支持两种场景：**上电时按住/不按住 RA7 选择一次，运行中不切换**。

## 两种模式

| 模式 | 进入方式 | 串口通道 | 引脚 | SW2 | 编码器 |
| --- | --- | --- | --- | --- | --- |
| **USB**（默认） | 开机不按任何键 | EUSART1 → MCP2221 → Type-C | RB7=TX / RB6=RX | 拨上位 UART | 不可用（引脚被串口占用） |
| **J6** | **按住 RA7 开机** | EUSART2 → J6 外接 USB2TTL | RC6=TX / RC7=RX | 拨下位编码器 | 可用（RB7=A相 / RB6=B相） |

RA7 是编码器按压键，与五向键"上"共用。按住它开机即声明"已把 SW2 拨到编码器、J6 已接好 USB2TTL"——这是显式的配置约定，不需要额外开关或存储。

> 图片占位：J6 的 TX1/RX1 引脚位置实照（待补拍，放入 `assets/j6_pins.jpg`）；J6 与 USB2TTL 接线示意。

## 开机状态屏

上电 OLED 立即显示当前配置（全英文，5 行）：

```
AIMIKA_BRIDGE        AIMIKA_BRIDGE
FW 1.0.0  P1         FW 1.0.0  P1
UART USB 115200      UART J6 115200
SW2 ↑ UART           SW2 ↓ ENCODER
ENC  OFF             ENC  READY
   （USB 模式）           （J6 模式）
```

`P1` = 协议版本 1；`↑`/`↓` 指示 SW2 拨位。

> 图片占位：USB / J6 两种状态屏实照。

## J6 接线

J6 是 mikroBus 插座，供电为 **3.3V**（MCU VDD），**不要用 5V TTL 电平**：

| USB2TTL | J6 引脚 | 网络 |
| --- | --- | --- |
| TXD | pin 3 | RC7_RX1 |
| RXD | pin 4 | RC6_TX1 |
| GND | pin 8 | GND（必须共地） |

接线步骤：SW2 拨下位 → 按住 RA7 → 上电开机 → 松开 RA7 → USB2TTL 接入电脑（115200 8N1）→ 发 `HELLO` 应看到 `mode=J6`。

串口参数用 `--port` 显式指定（macOS 形如 `/dev/cu.SLAB_USBtoUART`，Windows 形如 `COM3`）。

## 读编码器

编码器仅在 J6 模式有效（USB 模式下 RB6/RB7 是串口，计数恒为 0）。SDK 未封装编码器读数，用 raw 命令：

```bash
aimika_bridge raw ENC       # OK ENC <n>，读累计步数
aimika_bridge raw ENC R     # 读并清零，n 是清零前的值
```

配套代码：`code/17_encoder.py`（演示如何用 `b.board.command("ENC")` 调用）。

正负对应两个旋转方向。方向取决于实际接线，可先 `ENC R` 清零，再手动转一格观察符号来标定。

> 说明：请在已接好 J6 的条件下自行验证。

## 常见问题

| 现象 | 处理 |
| --- | --- |
| 两口都不回话 | SW2 拨到编码器却没按 RA7 开机——按住 RA7 重新上电 |
| ENC 恒为 0 | 处于 USB 模式，RB6/RB7 被串口占用 |
| J6 口不回话 | 确认 USB2TTL 是 3.3V 电平、已共地、用 `--port` 指定该口 |
| 方向反了 | 接线决定符号，用 `ENC R` 清零后转一格看符号 |

## 小结

除编码器外，所有功能都用默认串口；只有编码器需要 J6 模式 + 额外 USB2TTL + 显式 `--port`。
