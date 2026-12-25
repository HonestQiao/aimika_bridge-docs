# 05 LED 控制

> 让AI米卡成为AI时代第一快全功能的小小开发板

最简单的输出，建立"下命令 → 看现象"的直觉。默认串口即可，无需任何额外硬件。

## 准备

装好 SDK、板子经 Type-C 上电（默认 USB 模式）。无需 `--port`。
前提：**SW2 拨上位（`UART`）**，Type-C 串口才通（见 01 篇约定）。

## 动手

配套代码：`code/05_led.py`

```python
from aimika_bridge import Aimika_bridge

with Aimika_bridge() as b:
    b.led.on()          # 亮
    b.led.off()         # 灭
    b.led.level(0.5)    # 半亮
    b.led.blink(500)    # 每 500ms 闪 50ms
```

亮度参数：`on()` 最亮，`level(1.0)` 最暗、`level(0.0)` 最亮（PWM 占空比反向），`off()` 熄灭。

命令行等价写法：

```bash
aimika_bridge led on
aimika_bridge led 50         # 亮度 0–100
aimika_bridge led blink 500
aimika_bridge led off
```

## 验证现象

实跑 `code/05_led.py` 输出：

```
LED：亮 → 半亮 → 灭 → 闪烁
完成
```

> 图片占位：LED 亮/灭现象实照（待补拍，放入 `assets/led_demo.jpg`）。

## 常见问题

| 现象 | 处理 |
| --- | --- |
| LED 不亮 | 确认板子已上电、固件是 v1.0.0；跑 `aimika_bridge doctor` 自检 |
| 亮度方向反了 | `level()` 是占空比反向，0 最亮、1 最暗 |
| 退出后 LED 还亮 | 程序里调 `b.led.off()`，或 `b.stop_all()` 停掉所有输出 |

## 小结

LED 是最小闭环：一条命令、肉眼可见的反馈。后面的功能都照这个模式——读/写接口、看现象。
