# 18 MCP 服务器

> 让AI米卡成为AI时代第一快全功能的小小开发板

把板子能力暴露给 AI 代理——38 个 MCP 工具，stdio 传输。智能体无需写代码就能调用板子。

## 什么是 MCP

MCP（Model Context Protocol）让 AI 客户端把外部能力当作"工具"调用。aimika_bridge 的 MCP 服务器把板子的 OLED、声音、按键、传感器、时钟、EEPROM、I2C/ADC 与固件原始命令等封装成 38 个工具，与命令行能力一一对应。

## 安装与配置

MCP 是可选依赖，核心 SDK 不受影响。在 03 篇激活的虚拟环境中、SDK 源码目录下执行：

```bash
pip install -e ".[mcp]"
```

安装后即可取得本机 `aimika_bridge-mcp` 的路径：

- **macOS / Linux**：`which aimika_bridge-mcp`，形如 `/路径/to/aimika_bridge-sdk/.venv/bin/aimika_bridge-mcp`
- **Windows（PowerShell）**：`(Get-Command aimika_bridge-mcp).Source` 或 `where aimika_bridge-mcp`，形如 `C:\...\aimika_bridge-sdk\.venv\Scripts\aimika_bridge-mcp.exe`

客户端配置（`mcpServers` 段），配套示例 `code/18_mcp_config.json`：

**macOS / Linux**

```json
{
  "mcpServers": {
    "aimika_bridge": {
      "command": "/你的路径/aimika_bridge-sdk/.venv/bin/aimika_bridge-mcp"
    }
  }
}
```

**Windows**（JSON 里的反斜杠要写成 `\\`，或用正斜杠 `/`）

```json
{
  "mcpServers": {
    "aimika_bridge": {
      "command": "C:\\Users\\你的用户名\\aimika_bridge-sdk\\.venv\\Scripts\\aimika_bridge-mcp.exe"
    }
  }
}
```

把上面查询结果填入 `command`。无板子演示：启动时加环境变量 `AIMIKA_BRIDGE_SIM=1`。

## 38 个工具

| 分组 | 工具 |
| --- | --- |
| 状态与自检 | `board_info`、`doctor`、`ping`、`rx_counters`、`board_reset` |
| 传感器、时钟与总线 | `read_sensors`、`temperature_humidity`、`read_light`、`light_close`、`imu_calibrate`、`power_detail`、`adc_read`、`rtc_now`、`rtc_set`、`eeprom_read`、`eeprom_write`、`i2c_scan`、`i2c_transfer` |
| OLED 显示 | `oled_text`、`oled_image`、`oled_clear`、`oled_contrast`、`oled_invert`、`oled_display`、`show_env_panel`、`show_temperature_humidity` |
| LED、声音与马达 | `led`、`set_led`、`beep`、`play_song`、`motor_run`、`stop_all` |
| 输入 | `read_buttons`、`buttons_wait`、`buttons_events`、`read_ir` |
| 其他 | `raw_command`、`list_songs` |

其中 `read_light`、`show_env_panel` 读完光照后会立即关闭测量，避免红外 LED 持续脉冲。

## 验证

验证脚本在 SDK 仓库的 `tools/` 下，进入 SDK 目录后执行：

```bash
cd aimika_bridge-sdk
python tools/verify_mcp.py            # 模拟器：列工具 + 逐个调用
python tools/verify_mcp.py --real     # 真板
```

实测（模拟器）：32/32 通过，覆盖 31 个只读/显示类工具（32 次调用）；未测发声、震动、写 EEPROM、对时、软复位、图片显示 7 个工具。

> 图片占位：MCP 客户端调用截图（待补拍，放入 `assets/mcp_client.png`）。

## 用户怎么用：一句话就够了

用户不需要知道 MCP 是什么，也不需要记住任何工具名或参数。把板子接好后，直接说需求即可：

> **你**：米卡现在连上了吗？把温度、湿度、亮度用中文显示到屏幕上。
>
> **AI**：板子已在线（固件 v1.2.0、协议 1）。
> 温度 17.5 C / 湿度 69.9 % / 亮度 128，已中文显示到 OLED。

大模型自行判断"先看板子在不在 → 一次读取温湿度与光照 → 中文上屏 → 回报"，把工具选择、参数填写、调用顺序全部包办。上面这句回报中的数值来自真实板子的一次实测；换时间或光照条件，读数会随之变化。

## 开发者参考：协议层实际返回（非用户操作）

以下是智能体内部调用的真实返回，供排查与二次开发核对，**用户无需手写，也无需记忆**。这些 JSON 来自真板上的多次独立实测，并非同一次会话的连续记录：

```text
board_info      → {"fw": "1.2.0", "proto": 1, "boot": "bootloader", "devices": [16, 56, 60, 68, 73, 80, 87, 107, 111], "port": "/dev/cu.usbmodem14201", "simulate": false, ...}
show_env_panel  → {"temp_c": 17.54, "humidity": 69.9, "light": {"data0": 128, "data1": 18, "prox": 1}, "shown_on_oled": true}
eeprom_write    → {"addr": 4096, "bytes": 4}
eeprom_read     → {"addr": 4096, "data_hex": "deadbeef"}
ping {"n": 5}   → {"min": 3.34, "median": 3.45, "max": 4.06, "n": 5}
```

验证脚本的真实输出（节选，模拟器模式）：

```text
=== MCP 客户端验证（模拟器模式）===
服务器: aimika_bridge v1.2.0
工具列表（38 个）:
  - board_info: 板子信息：固件版本、协议、启动模式（bootloader/direct）、运行时间、器件地址、复位原因。
  - show_env_panel: 一次读取温度、湿度、光照，并用中文三行显示到 OLED...
  ...
逐项调用:
  [OK] board_info({}) -> {"fw": "1.2.0", "proto": 1, ...}
  [OK] show_env_panel({}) -> {"temp_c": 23.5, "humidity": 45.0, ...}
  ...
结果: 32/32 通过
```

## 常见问题

| 现象 | 处理 |
| --- | --- |
| 客户端连不上 MCP | 检查 command 路径是否正确、是否装了 `[mcp]` 可选依赖 |
| 调用报串口占用 | 同一时刻只能一个客户端连板子；MCP 首次调用后会保持串口连接，切到 CLI 前先停止 MCP 客户端，或关掉其他占用串口的程序 |
| 想无板子演示 | 启动服务器时加 `AIMIKA_BRIDGE_SIM=1` |

## 小结

MCP 把板子能力标准化成工具，AI 客户端按工具名调用即可，与 CLI、SDK 共用同一套核心。
