# 18 MCP 服务器

> 让AI米卡成为AI时代第一快全功能的小小开发板

把板子能力暴露给 AI 代理——13 个 MCP 工具，stdio 传输。智能体无需写代码就能调用板子。

## 什么是 MCP

MCP（Model Context Protocol）让 AI 客户端把外部能力当作"工具"调用。aimika_bridge 的 MCP 服务器把板子的 OLED、声音、按键、传感器等封装成 13 个工具。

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

## 13 个工具

| 分组 | 工具 |
| --- | --- |
| 状态 | `board_info` |
| 传感器 | `read_sensors`、`temperature_humidity` |
| 显示 | `oled_text`、`oled_clear`、`show_temperature_humidity` |
| 声音 | `beep`、`play_song`、`stop_all` |
| 输入 | `read_buttons`、`read_ir` |
| LED | `set_led` |
| 曲目 | `list_songs` |

## 验证

```bash
python tools/verify_mcp.py            # 模拟器：列工具 + 逐个调用
python tools/verify_mcp.py --real     # 真板
```

实测（模拟器）：10/10 通过。

> 图片占位：MCP 客户端调用截图（待补拍，放入 `assets/mcp_client.png`）。

## 一次完整调用

智能体加载 MCP 后，可这样调用：

1. `board_info` 确认板子在线、固件版本；
2. `read_sensors` 读温湿度等；
3. `show_temperature_humidity` 一步完成"读 SHT40 + 分行显示到 OLED"；
4. 把读数回报给用户。

## 常见问题

| 现象 | 处理 |
| --- | --- |
| 客户端连不上 MCP | 检查 command 路径是否正确、是否装了 `[mcp]` 可选依赖 |
| 调用报串口占用 | 同一时刻只能一个 MCP 客户端连板子，关掉其他程序 |
| 想无板子演示 | 启动服务器时加 `AIMIKA_BRIDGE_SIM=1` |

## 小结

MCP 把板子能力标准化成工具，AI 客户端按工具名调用即可，与 CLI、SDK 共用同一套核心。
