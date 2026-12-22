"""IMU 加速度与陀螺

对应文章：第 12 篇 IMU
运行：
    python 12_imu.py --sim                 # 模拟器，不碰硬件
    python 12_imu.py --port <串口>          # 真板（默认串口可不填 --port）
"""
from __future__ import annotations

import argparse
import time
from aimika_bridge import Aimika_bridge


def main() -> None:
    p = argparse.ArgumentParser(description="IMU 加速度与陀螺")
    p.add_argument("--port", help="串口（默认模式下可省略，自动发现）")
    p.add_argument("--sim", action="store_true", help="模拟器模式，不碰硬件")
    args = p.parse_args()

    with Aimika_bridge(args.port, simulate=args.sim).connect() as b:
        d = b.imu.read()
        print("加速度(g):", d["accel"])
        print("陀螺(°/s):", d["gyro"])
        print("静置时若陀螺不为 0，可调用 b.imu.calibrate() 校零")
        # 顺带上屏
        a = d["accel"]
        b.oled.clear().text(f"X {a['x']:.2f}", 0, 6, 16) \
         .text(f"Y {a['y']:.2f}", 0, 24, 16) \
         .text(f"Z {a['z']:.2f}", 0, 42, 16).show()
        print("已显示到 OLED")

if __name__ == "__main__":
    main()
