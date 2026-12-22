# 13 电源电压与 ADC

> 让AI米卡成为AI时代第一快全功能的小小开发板

电源电压监控 PAC1954 与 ADC 采样，同属模拟量读取，合并成一篇。

## 准备

默认串口，板子上电即可。ADC 通道 0 = RA0（J1），通道 2 = RA2。
前提：**SW2 拨上位（`UART`）**，Type-C 串口才通（见 01 篇约定）。

## 动手

配套代码：`code/13_power_adc.py`

```python
from aimika_bridge import Aimika_bridge

with Aimika_bridge() as b:
    volts = b.power.volts()
    print("电源电压:", [f"{v:.3f} V" for v in volts])
    print("ADC RA0 原始:", b.adc.read(0), "电压:", round(b.adc.volts(0), 3), "V")
    # 顺带上屏：四路电源
    d = b.oled.draw
    for i, v in enumerate(volts[:4]):
        d.text((0, 6 + i * 14), f"V{i+1} {v:.2f}", fill=255)
    b.oled.show()
    print("已显示到 OLED")
```

命令行：`aimika_bridge sensors`（含电源与 ADC）。

## 实测输出

```
电源电压: ['4.735 V', '4.740 V', '0.125 V', '0.080 V']
ADC RA0 原始: 0 电压: 0.0 V
已显示到 OLED
```

`b.power.volts()` 返回四路电源电压（VBUS1–4）。`b.adc.read(ch)` 返回 0–1023 原始值，`b.adc.volts(ch)` 返回换算电压。

> 图片占位：电源电压上屏实照（待补拍，放入 `assets/power_oled.jpg`）。

## 常见问题

| 现象 | 处理 |
| --- | --- |
| ADC 原始值是 0 | 该通道没接信号；RA0 对应 J1 |
| 四路电压含义 | VBUS1–4，前两路通常是主电源 |
| 想读别的通道 | `b.adc.read(2)` 对应 RA2 |

## 小结

电源监控看四路电压，ADC 看外部模拟输入。两者都是"读一个数"的模式。
