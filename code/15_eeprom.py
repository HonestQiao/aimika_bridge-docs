"""EEPROM 读写

对应文章：第 15 篇 EEPROM
运行：
    python 15_eeprom.py --sim                 # 模拟器，不碰硬件
    python 15_eeprom.py --port <串口>          # 真板（默认串口可不填 --port）
"""
from __future__ import annotations

import argparse
import time
from aimika_bridge import Aimika_bridge


def main() -> None:
    p = argparse.ArgumentParser(description="EEPROM 读写")
    p.add_argument("--port", help="串口（默认模式下可省略，自动发现）")
    p.add_argument("--sim", action="store_true", help="模拟器模式，不碰硬件")
    args = p.parse_args()

    with Aimika_bridge(args.port, simulate=args.sim).connect() as b:
        data = b"aimika_bridge"
        b.eeprom.write(0x0000, data)
        back = b.eeprom.read(0x0000, len(data))
        print("写入:", data)
        print("读回:", back)
        print("一致:", back == data)
        # 顺带上屏
        b.oled.clear().text(f"EEPROM {'OK' if back == data else 'FAIL'}", 0, 24, 16).show()
        print("已显示到 OLED")

if __name__ == "__main__":
    main()
