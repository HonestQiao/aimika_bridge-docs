# 10 温湿度 SHT40

> 让AI米卡成为AI时代第一快全功能的小小开发板

板载 SHT40 温湿度传感器，I²C 接口。默认串口即可，无需额外硬件。

## 准备

板子上电，默认 USB 模式。温湿度在板上，不用接线。
前提：**SW2 拨上位（`UART`）**，Type-C 串口才通（见 01 篇约定）。

## 动手

配套代码：`code/10_temp_humidity.py`

```python
from aimika_bridge import Aimika_bridge

with Aimika_bridge() as b:
    t, h = b.sht40.read()        # 或 b.temperature() / b.humidity()
    print(f"温度：{t:.2f} °C")
    print(f"湿度：{h:.1f} %RH")
    b.oled.clear().text(f"Temp: {t:.1f} C", 0, 8, 16) \
     .text(f"Humi: {h:.0f} %", 0, 36, 16).show()
```

命令行：`aimika_bridge sensors` 或 `aimika_bridge --json sensors`。

## 实测输出

```
温度：17.80 °C
湿度：63.5 %RH
已显示到 OLED
```

> 图片占位：温湿度上屏实照（待补拍，放入 `assets/temp_humidity_oled.jpg`）。

## 常见问题

| 现象 | 处理 |
| --- | --- |
| 读数跳变 | 刚上电等几秒稳定；SHT40 响应需要时间 |
| 单位是 °C / %RH | 固件已换算，直接读即可 |
| 想一次读全部 | 用 `b.sensors()` |

## 小结

温湿度是最常用的传感器，也是"读数据 → 上屏"这一标准套路的最佳起点。
