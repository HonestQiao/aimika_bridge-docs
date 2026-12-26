# 02 烧录固件

> 让AI米卡成为AI时代第一快全功能的小小开发板

让板子跑上 aimika_bridge v1.1.0。SDK 随包附带发布版 hex，多数情况无需自己编译。

## 什么情况需要烧录

- 板子上不是本项目固件（例如出厂 demo）；
- 想升级到新版本；
- 自己改了固件源码。

## 准备

| 项目 | 说明 |
| --- | --- |
| 烧录器 | MPLAB SNAP（ICSP） |
| 固件 | `aimika_bridge_v1.1.0.hex`（SDK 包内 `firmware/` 或固件仓库） |
| 供电 | 板子先经 Type-C 上电——**SNAP 不供电** |

## 硬件接线

ICSP 接口 **J4↔J5 1–5 顺序直连**（一一对应，不交叉）。

![图 02-01 SNAP 接线实照（J4↔J5 1–5 顺序直连）](assets/02-01_snap_wiring.jpg)

## 烧录四步

标准流程是**读 ID → 烧录 → 再烧一次（作为 SNAP 二次复位）→ 读回校验**。

器件 PIC18F27Q10，读器件 ID 应为 `0x7100`，LVP 编程。

用仓库脚本（macOS，需本机装有 MPLAB IPE）：

```bash
./flash.sh                          # 用仓库内 firmware/aimika_bridge_v1.1.0.hex
./flash.sh /路径/to/其它.hex         # 指定 hex
```

Windows 用户：用 MPLAB IPE 图形界面，选 PIC18F27Q10、导入 hex、Program，再 Program 一次作为复位。

## 二次复位为什么不能省

SNAP 经 ICSP 的 MCLR 线接管复位，烧录结束释放后芯片可能仍钳在复位态，须再次烧录才能从复位向量执行。跳过这一步，程序可能"烧进去了但不跑"。

## 验证现象

烧好后上电，OLED 立即显示开机状态屏（全英文，5 行）：

```
AIMIKA_BRIDGE
FW 1.1.0  P1
UART USB 115200
SW2 ↑ UART
ENC  OFF
```

`P1` = 协议版本 1；`↑` = SW2 拨上位（UART 默认模式）。看到这五行即烧录成功。

**关于引脚复用**：RB6/RB7 一对引脚同时是 ICSP 烧录口（PGD/PGC）、默认串口和编码器，三者共用（经 100Ω 电阻）。烧录时由 SNAP 接管；实测串口程序打开、甚至在播放视频时烧录也能正常完成。SW2 拨位只决定运行时用串口还是编码器，不影响烧录。

![图 02-02 USB 模式开机状态屏（5 行英文）](assets/02-02_oled_status_usb.jpg)

## 常见问题

| 现象 | 处理 |
| --- | --- |
| 读不到器件 ID | 检查 J4↔J5 是否 1–5 顺序直连、板子是否已 Type-C 上电 |
| 校验失败 | 重插 SNAP、换 USB 口，确认 hex 文件 md5 为 `e25bfac29ea75b83b8740ad8424781e7` |
| 烧完不跑 | 没做二次复位——再烧一次 |
| 找不到 ipecmd.sh | 用环境变量 `IPE` 指向本机 MPLAB IPE 的路径 |
