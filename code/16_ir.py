"""红外遥控接收

对应文章：第 16 篇 红外
运行：
    python 16_ir.py --sim                 # 模拟器，不碰硬件
    python 16_ir.py --port <串口>          # 真板（默认串口可不填 --port）
"""
from __future__ import annotations

import argparse
import time
from aimika_bridge import Aimika_bridge


def main() -> None:
    p = argparse.ArgumentParser(description="红外遥控接收")
    p.add_argument("--port", help="串口（默认模式下可省略，自动发现）")
    p.add_argument("--sim", action="store_true", help="模拟器模式，不碰硬件")
    args = p.parse_args()

    with Aimika_bridge(args.port, simulate=args.sim).connect() as b:
        print("等待红外按键（5 秒）...")
        frame = b.ir.wait(timeout=5.0)
        print("收到 (地址, 命令):", frame)
        print("采集 1 秒:", b.ir.capture(seconds=1.0))
        # 顺带上屏：最后一次按键的地址/命令
        last = b.ir.capture(seconds=1.0)
        if last:
            addr, cmd, _ = last[-1]
            b.oled.clear().text(f"ADDR {addr:04X}", 0, 12, 16) \
             .text(f"CMD {cmd:02X}", 0, 40, 16).show()
        else:
            b.oled.clear().text("IR: no key", 0, 24, 16).show()
        print("已显示到 OLED")

if __name__ == "__main__":
    main()
