"""Skill 核心动作示例

对应文章：第 19 篇 Skill
运行：
    python 19_skill_snippet.py --sim                 # 模拟器，不碰硬件
    python 19_skill_snippet.py --port <串口>          # 真板（默认串口可不填 --port）
"""
from __future__ import annotations

import argparse
import time
from aimika_bridge import Aimika_bridge


def main() -> None:
    p = argparse.ArgumentParser(description="Skill 核心动作示例")
    p.add_argument("--port", help="串口（默认模式下可省略，自动发现）")
    p.add_argument("--sim", action="store_true", help="模拟器模式，不碰硬件")
    args = p.parse_args()

    with Aimika_bridge(args.port, simulate=args.sim).connect() as b:
        # Skill 的核心动作：读温度、湿度、亮度 → 中文上屏 → 回报
        # 与 MCP 工具 show_env_panel 同一套逻辑
        t, h = b.sht40.read()
        try:
            light = b.light.read()
            b.oled.clear().text(f"温度 {t:.1f} C", 0, 2, 16) \
                          .text(f"湿度 {h:.0f} %", 0, 22, 16) \
                          .text(f"亮度 {light['data0']}", 0, 42, 16).show()
        finally:
            b.light.close()
        print(f"温度 {t:.1f} C / 湿度 {h:.0f} % / 亮度 {light['data0']}，已中文显示到 OLED")

if __name__ == "__main__":
    main()
