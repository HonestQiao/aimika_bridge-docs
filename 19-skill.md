# 19 Skill

> 让AI米卡成为AI时代第一快全功能的小小开发板

Skill 让智能体加载后就能独立完成"读传感器 → 上屏 → 回报"，无需用户逐步指导——这是 AI 米卡的完整闭环。

## Skill 与 MCP 的关系

- **MCP** 提供工具（13 个能力）；
- **Skill** 教智能体何时、按什么顺序调用这些工具。

以 `aimika_bridge-sensor-display` 为例：智能体加载后知道"用户说'把温湿度显示到屏幕上'时，调 `board_info` → `show_temperature_humidity` → 回报读数"。

## 前置条件

1. MCP 服务器 `aimika_bridge` 已在客户端配置中（见 18 篇）；
2. 板子在线、串口空闲（同一时刻只能一个客户端连）；
3. 无板子时可用模拟器模式。

## 执行链

核心动作走 MCP 工具 `show_temperature_humidity`，与 CLI、SDK 共用同一套核心：

1. `board_info` 确认板子在线、固件版本、是否模拟器；
2. `show_temperature_humidity` 一步完成"读 SHT40 + 分行显示到 OLED"，返回 `{temp_c, humidity, shown_on_oled}`；
3. 把读数用中文回报用户，并说明"已显示到 OLED"。

可选追加：`read_sensors` 读全部传感器、`oled_text` 显示自定义文字。

配套代码示例：`code/19_skill_snippet.py`，实测输出：

```
温度 17.8 °C / 湿度 63 %RH，已显示到 OLED
```

> 图片占位：Skill 完成闭环的对话截图（待补拍，放入 `assets/skill_dialog.png`）。

## 无 MCP 客户端时的备选

直接用 CLI：

```bash
aimika_bridge sensors
aimika_bridge oled text "温度 25.0C"
```

## 验证标准

- 智能体无需用户逐步指导即可完成：判断在线 → 读温湿度 → 上屏 → 回报；
- 回报里含具体数值（如 `18.7°C / 48.4%RH`）与"已显示到 OLED"确认；
- 全程不触发声音/震动；串口用毕即释放。

## 拓展：写自己的 Skill

照这个模式：描述触发场景 → 前置约束 → 执行步骤（调用哪些工具）→ 备选路径 → 验证标准。核心动作复用 MCP 工具，Skill 只负责编排。

## 小结

Skill 是 AI 米卡的"最后一公里"——把工具能力变成智能体能自主完成的任务。MCP + Skill 一起，才让"AI 直接控制板子"真正落地。
