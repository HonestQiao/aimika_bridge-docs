# 02 烧录固件

> 让AI米卡成为AI时代第一快全功能的小小开发板

让板子跑上 aimika_bridge v1.2.0。发布版 hex 统一由固件仓库提供（SDK 不随包附带固件），多数情况无需自己编译。

## 什么情况需要烧录

- 板子上不是本项目固件（例如出厂 demo）；
- 想升级到新版本；
- 自己改了固件源码。

## 准备

| 项目 | 说明 |
| --- | --- |
| 烧录器 | MPLAB SNAP（ICSP） |
| 固件 | `aimika_bridge_v1.2.0.hex`（固件仓库 `firmware/`） |
| 供电 | 板子先经 Type-C 上电——**SNAP 不供电** |

## 硬件接线

ICSP 接口 **J4↔J5 1–5 顺序直连**（一一对应，不交叉）。

![图 02-01 SNAP 接线实照（J4↔J5 1–5 顺序直连）](assets/02-01_snap_wiring.jpg)

## 烧录四步

标准流程是**读 ID → 烧录 → 再烧一次（作为 SNAP 二次复位）→ 读回校验**。

器件 PIC18F27Q10，读器件 ID 应为 `0x7100`，LVP 编程。

用仓库脚本（macOS，需本机装有 MPLAB IPE）：

```bash
./flash.sh firmware/aimika_bridge_v1.2.0.hex   # 用仓库内默认固件
./flash.sh /路径/to/其它.hex                    # 指定 hex
# 不带参数运行会显示帮助
```

Windows 用户：用 MPLAB IPE 图形界面，选 PIC18F27Q10、导入 hex、Program，再 Program 一次作为复位。

若未插 SNAP（或驱动异常），第 1 步读 ID 会输出 `Programmer not found. (rc=9)`，脚本随即提示"未检测到 MPLAB SNAP 编程器"并中止（退出码 9），不会继续执行后面三步。任何一步失败同样会立即中止并给出 rc。

## 串口烧录（可选）

若不想每次更新都接 SNAP，可先经 SNAP 烧入一次引导块，之后应用固件只走 Type-C：

1. 按 [aimika-bootloader](https://github.com/HonestQiao/aimika-bootloader) 的说明，用 SNAP 烧入 `aimika_bootloader_v1.0.0.hex`（引导块位于 `0x0000–0x07FF`，`WRTB=ON` 写保护）。
2. 用串口工具烧入串口版应用 hex `aimika_bridge_v1.2.0_app.hex`（`-mcodeoffset=0x800`，从 `0x0800` 起）：

```bash
python3 /路径/to/aimika-bootloader/flash_app.py --hex firmware/aimika_bridge_v1.2.0_app.hex
```

运行后按提示按一下板子上的 **AN1 复位键**即可进入烧录（不依赖应用实现 `RESET` 命令）。串口烧录工具见 bootloader 仓库（固件仓库根目录也带同一份 `flash_app.py`），编译说明见固件仓库 README；整片更新约 18 秒，不接触引导块与配置字。

引导块每次复位（含上电、按 AN1 与 `RESET` 命令重启）会先在串口输出一行启动横幅 `aimika_bootloader v<版本>`，随后才进入 250 ms 同步窗口；该横幅不影响 `flash_app.py` 握手。应用区中的 `0x1000–0x15FF` 为保留扇区，引导块与烧录工具统一跳过，编译应用时不得占用该区间。烧录完成后主界面顶栏 `AIMIKA_BRIDGE` 右上角（版本号左侧）显示 `BL`，即可确认本次是经引导块启动；直接启动（未经过引导块）时不显示该标记。

> 应用的 `RESET` 命令是可选能力：不实现也能按 AN1 烧录。仅当应用已明确实现该命令时，才可改用 `flash_app.py --reset --hex firmware/aimika_bridge_v1.2.0_app.hex`，由工具发送 ASCII `RESET` 触发软件复位（免按键）。

注意两份应用 hex 不能混用：SNAP 必须烧 `aimika_bridge_v1.2.0.hex`（`0x0000` 起）；串口必须烧 `aimika_bridge_v1.2.0_app.hex`（`0x0800` 起）。SNAP 的批量擦除会抹掉引导块，若已启用 Type-C 烧录，请不要再用 SNAP 更新应用。

## 二次复位（可选）

SNAP 经 ICSP 的 MCLR 线接管复位，烧录结束释放后芯片可能仍钳在复位态，须再次烧录才能从复位向量执行。跳过这一步，程序可能"烧进去了但不跑"。

## 验证现象

烧好后上电，OLED 先播放约 2 秒启动画面，随后进入卡片式主界面：

- 顶栏：小图标、`AIMIKA_BRIDGE`、右上角 `BL`（仅经引导块启动时显示）与 3×5 小号版本号 `1.2.0`
- 左卡片：反白 `USB`（或 `J6`）模式徽章
- 右卡片：连接方式（`TYPE-C` 或 `TX-C6 RX-C7`）与 `115200 BPS`
- 底栏：SW2 拨位（`↑ UART` / `↓ ENC`）与电池状态区（`USB PWR` / `BAT xx%`）

看到主界面即烧录成功；串口发 `HELLO` 应回 `OK AIMIKA_BRIDGE fw=1.2.0 proto=1 ... mode=USB boot=DIRECT`（经引导块启动时为 `boot=BOOTLOADER`）。

**关于引脚复用**：RB6/RB7 一对引脚同时是 ICSP 烧录口（PGD/PGC）、默认串口和编码器，三者共用（经 100Ω 电阻）。烧录时由 SNAP 接管；实测串口程序打开、甚至在播放视频时烧录也能正常完成。SW2 拨位只决定运行时用串口还是编码器，不影响烧录。

![图 02-02 USB 模式开机界面（旧版 5 行状态屏示意，当前为卡片式主界面）](assets/02-02_oled_status_usb.jpg)

## 常见问题

| 现象 | 处理 |
| --- | --- |
| 读不到器件 ID | 检查 J4↔J5 是否 1–5 顺序直连、板子是否已 Type-C 上电 |
| 校验失败 | 重插 SNAP、换 USB 口，确认 hex 文件 md5 为 `07be2618dc906fb138c5a73915be83a4` |
| 烧完不跑 | 没做二次复位——再烧一次 |
| 找不到 ipecmd.sh | 用环境变量 `IPE` 指向本机 MPLAB IPE 的路径 |
| 提示 `Programmer not found. (rc=9)` | 未检测到 MPLAB SNAP：检查 USB 连接/驱动（拔插一次），脚本已自动中止，不会空跑后续步骤 |
| 经引导块启动但顶栏没有 `BL` | 确认烧的是 `aimika_bridge_v1.2.0_app.hex`；SNAP 烧 `aimika_bridge_v1.2.0.hex` 会整片擦除并抹掉引导块，需重新烧入引导块 |
| `flash_app.py` 提示等待 AN1 超时 | 60 秒内未检测到复位握手：确认板子已连接、SW2 拨上位 UART、引导块已烧入，重新运行并按一下 AN1；若应用实现了 `RESET` 命令，可改用 `--reset` |
