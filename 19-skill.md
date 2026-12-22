# 19 Skill

> 让AI米卡成为AI时代第一快全功能的小小开发板

Skill 让智能体加载后自动准备环境、覆盖与 MCP 对等的 38 项板子能力（核心默认动作是读温度、湿度、亮度并中文三行显示到 OLED），无需用户逐步指导——这是 AI 米卡的完整闭环。

## Skill 与 MCP 的关系

- **MCP** 提供工具（38 个能力）；
- **Skill** 覆盖全部 38 个能力，并规定默认动作、触发说法与回报格式。

以 `aimika-bridge-sensor-display` 为例：智能体从网址读取 `SKILL.md` 后，先自动安装 SDK、虚拟环境与 MCP 配置；此后用户说"把温度湿度亮度用中文显示到屏幕上"，智能体自行选工具、填参数、完成读数上屏与回报。

## 前置条件

把本技能的安装地址直接发给 AI 助手，由它读取 `SKILL.md` 并自动装好环境：

- GitHub：<https://raw.githubusercontent.com/HonestQiao/aimika_bridge-sdk/main/skill/SKILL.md>
- Gitee 镜像：<https://gitee.com/honestqiao/aimika_bridge-sdk/raw/main/skill/SKILL.md>

首次安装时，Skill 指导智能体自动执行包内的 `scripts/install_env.py`（智能体内部动作，用户无需手敲命令）：克隆 SDK → 创建虚拟环境 → 安装 `.[mcp]` 依赖 → 写入 MCP 配置 → 模拟器自检（详见 18 篇）。客户端提示时点「信任」并放行工具权限即可。

板子在线、串口空闲（同一时刻只能一个客户端连）；无板子时可用模拟器模式。

## Skill 的能力

与 18 篇的 38 个 MCP 工具一一对应，Skill 全部开放，并规定核心默认动作与回报格式。用户按左列说人话即可，右列既是 MCP 工具名，也是无 MCP 时 `board_cli.py` 的直接参数：

| 能替你做的事（直接说需求即可） | 幕后用哪些 MCP 能力 |
| --- | --- |
| 确认在线、固件版本、器件、自检与延迟、复位 | `board_info`、`doctor`、`ping`、`rx_counters`、`board_reset` |
| 读温度、湿度、亮度、全部传感器、IMU 校准、功耗、ADC | `show_env_panel`（核心动作，读完自动关光感测量）、`temperature_humidity`、`read_sensors`、`read_light`、`light_close`、`imu_calibrate`、`power_detail`、`adc_read` |
| OLED 中文三行显示、自定义文字、图片、对比度、反色、开关、清屏 | `show_env_panel`、`show_temperature_humidity`、`oled_text`、`oled_image`、`oled_contrast`、`oled_invert`、`oled_display`、`oled_clear` |
| LED 开关/闪烁/亮度、蜂鸣、旋律播放与移调、马达、一键停止、曲目列表 | `led`、`set_led`、`beep`、`play_song`、`motor_run`、`stop_all`、`list_songs` |
| 读按键、等待按键、按键事件、红外采集解码 | `read_buttons`、`buttons_wait`、`buttons_events`、`read_ir` |
| 时钟读写、EEPROM 读写、I2C 扫描与传输、原始命令 | `rtc_now`、`rtc_set`、`eeprom_read`、`eeprom_write`、`i2c_scan`、`i2c_transfer`、`raw_command` |

边界：不主动触发发声、震动，不改写 EEPROM、时钟，也不复位板子；仅当用户明确提出相应要求时才执行。工具清单与 18 篇一致，也可照下文「拓展」写自己的 Skill。

## 用户只需说一句话

> **你**：把温度、湿度、亮度用中文显示到屏幕上。
>
> **AI**：温度 17.5 C / 湿度 69.9 % / 亮度 128，已中文显示到 OLED

用户不需要记住任何工具名，也不需要填写参数。Skill 描述触发场景与流程，大模型据此自行选择工具、填入参数、决定调用顺序并完成回报。以上读数来自真实板子的一次实测；换时间或光照条件，读数会随之变化。

## 幕后：大模型自动做了什么

首次使用时，Skill 指导智能体执行 `scripts/install_env.py` 自动装好环境：克隆 SDK → 建 `.venv` → `pip install -e ".[mcp]"` → 合并写入 MCP 配置 → 模拟器自检通过；这一步由智能体完成，用户无需敲命令。客户端首次连接需点「信任」并放行工具权限。之后每次对话，智能体自行完成：

1. 确认板子在线、固件版本与是否模拟器；
2. 一步读取温湿度与光照，并以中文三行显示到 OLED；
3. 把读数用中文回报用户，并确认已上屏。

想看全部传感器、单独读光照或显示自定义文字，同样直接说需求即可，由大模型自行编排。协议层的工具名与 JSON 返回属于开发者参考，见 18 篇。

配套代码示例：`code/19_skill_snippet.py`（与 Skill 核心动作同一逻辑），模拟器实测输出：

```
温度 23.5 C / 湿度 45 % / 亮度 120，已中文显示到 OLED
```

> 图片占位：Skill 完成闭环的对话截图（待补拍，放入 `assets/skill_dialog.png`）。

## 串口与自动选择

Skill 本身只是一份指令，不占串口；真正占用串口的是 MCP 服务器进程（首次调用后常驻，客户端退出时释放）和 CLI 脚本（短连接，用完即释放）。两条路径的 38 项能力完全对等，可随时停用 MCP 而不影响 Skill 运行。

每次操作前先探测一次（只读，不碰板子）：

```bash
python skill/scripts/board_cli.py --probe
```

返回 `recommendation`：`mcp` → 用 MCP 工具；`mcp_or_busy`（串口已被独占）→ 优先调 MCP，若 MCP 不可用则提示用户关闭占口程序，不要启动 CLI；`cli`（MCP 未运行且串口空闲）→ 直接走 CLI 短连接。同一任务内不混用两条路径。

无 MCP 时，用 `skill/scripts/board_cli.py` 调用与 18 篇同名的任意工具，参数与返回 JSON 完全一致：

```bash
python skill/scripts/board_cli.py show_env_panel
python skill/scripts/board_cli.py oled_text --args '{"text":"你好"}'
```

## 验证标准

- 智能体无需用户逐步指导即可完成：判断在线 → 读温度、湿度、亮度 → 中文上屏 → 回报；
- 回报里含具体数值（如 `17.5 C / 69.9 % / 亮度 128`）与"已中文显示到 OLED"确认；
- 不主动触发声音/震动，用户明确要求时才执行；串口由 MCP 服务器统一管理，客户端退出时释放。

## 拓展：写自己的 Skill

照这个模式：描述触发场景 → 前置约束 → 执行步骤（调用哪些工具）→ 备选路径 → 验证标准。核心动作复用 MCP 工具，Skill 只负责编排。本技能的 `skill/` 包随 SDK 仓发布，含 `SKILL.md` 与 `scripts/`（`install_env.py` 负责环境安装、`show_env_panel.py` 为无 MCP 客户端时的 CLI 备选）。

## 小结

Skill 是 AI 米卡的"最后一公里"——把工具能力变成智能体能自主完成的任务。MCP + Skill 一起，才让"AI 直接控制板子"真正落地。
