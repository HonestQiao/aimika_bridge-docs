# 12 IMU 加速度与陀螺

> 让AI米卡成为AI时代第一快全功能的小小开发板

板载 IMU，读三轴加速度与三轴角速度。默认串口即可。

## 准备

板子上电，默认 USB 模式。
前提：**SW2 拨上位（`UART`）**，Type-C 串口才通（见 01 篇约定）。

## 动手

配套代码：`code/12_imu.py`

```python
from aimika_bridge import Aimika_bridge

with Aimika_bridge() as b:
    d = b.imu.read()
    print("加速度(g):", d["accel"])
    print("陀螺(°/s):", d["gyro"])
    b.imu.calibrate()            # 板子静置时校陀螺零偏
    print(b.imu.temperature())   # 芯片内部温度，只看相对变化
    # 顺带上屏
    a = d["accel"]
    b.oled.clear().text(f"X {a['x']:.2f}", 0, 6, 16) \
     .text(f"Y {a['y']:.2f}", 0, 24, 16) \
     .text(f"Z {a['z']:.2f}", 0, 42, 16).show()
    print("已显示到 OLED")
```

命令行：`aimika_bridge sensors`。

## 实测输出

```
加速度(g): {'x': 0.029296875, 'y': 0.0732421875, 'z': -0.955078125}
陀螺(°/s): {'x': -3.1328125, 'y': -6.6796875, 'z': -0.109375}
已显示到 OLED
```

加速度单位 g，陀螺单位 °/s。z 轴加速度约 -0.95g 是板子平放时重力方向。

> 图片占位：IMU 三轴上屏实照（待补拍，放入 `assets/imu_oled.jpg`）。

## 校零

陀螺静置时读数若不为 0（如实测的 -3 / -6 °/s），调 `b.imu.calibrate()` 校准零偏——校准时保持板子静止。

## 常见问题

| 现象 | 处理 |
| --- | --- |
| 陀螺静置不为 0 | 零偏，调 `b.imu.calibrate()` |
| 加速度 z ≈ -1g | 板子平放时的重力，正常 |
| 芯片温度准吗 | 只看相对变化，不是环境温度 |

## 小结

IMU 返回两个字典（accel / gyro），校零后读数更可靠。
