# 11 板温与光照

> 让AI米卡成为AI时代第一快全功能的小小开发板

板温 TCN75 与光照/接近传感器 RPR-0521RS，原示例就一起读，这里合并成一篇。

## 准备

默认串口，板子上电即可。
前提：**SW2 拨上位（`UART`）**，Type-C 串口才通（见 01 篇约定）。

## 动手

配套代码：`code/11_board_temp_light.py`

```python
from aimika_bridge import Aimika_bridge

with Aimika_bridge() as b:
    print(f"板温：{b.tcn75.read():.1f} °C")
    light = b.light.read()
    print("光照/接近（原始计数）:", light)
    # 顺带上屏
    b.oled.clear().text(f"TCN75 {b.tcn75.read():.1f}C", 0, 8, 16) \
     .text(f"LIGHT {light['data0']}", 0, 36, 16).show()
    print("已显示到 OLED")
    b.light.close()      # 关掉接近检测的红外脉冲
```

命令行：`aimika_bridge sensors`（板温）、`aimika_bridge light`（光照）。

## 实测输出

```
板温：18.0 °C
光照/接近（原始计数）: {'data0': 4, 'data1': 0, 'prox': 1}
比亮暗看 data0 即可
已显示到 OLED
```

## 关于原始计数

`b.light.read()` 返回：

| 字段 | 含义 |
| --- | --- |
| `data0` | 可见光 + 红外 |
| `data1` | 红外 |
| `prox` | 接近检测 |

厂家没有给"计数 → 勒克斯"的换算，所以 SDK 只给原始值。比较亮暗用 `data0` 就够。接近检测的红外 LED 会打脉冲，不用时调 `b.light.close()` 关掉。

> 图片占位：板温与光照读数上屏实照（待补拍，放入 `assets/light_oled.jpg`）。

## 常见问题

| 现象 | 处理 |
| --- | --- |
| 光照值很小 | 当前环境暗；`data0` 是原始计数，不是勒克斯 |
| 想关红外脉冲 | `b.light.close()`，或 CLI `aimika_bridge light --off` |
| 板温 vs 气温 | 板温是芯片温度，不等于环境气温 |

## 小结

板温看芯片状态，光照看原始计数。两者都不需要外部接线。
