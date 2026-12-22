# 08 震动

> 让AI米卡成为AI时代第一快全功能的小小开发板

一条命令让板子震动，讲清时限与安全注意。

> 提示：震动功能请在合适的时间与场合使用，避免打扰他人。

## 准备

默认串口，板子上电即可。震动马达在板载。
前提：**SW2 拨上位（`UART`）**，Type-C 串口才通（见 01 篇约定）。

## 动手

配套代码：`code/08_motor.py`

```python
from aimika_bridge import Aimika_bridge

with Aimika_bridge() as b:
    b.motor.run(500)          # 震动 500ms，最多 2000ms，到点自动停
    with b.motor.on():        # 一直震，离开 with 自动停
        ...
```

命令行等价写法：

```bash
aimika_bridge motor 500
aimika_bridge motor 0        # 停
```

## 到点自动停

`run(ms)` 有上限 2000ms，到点固件自动停，不会一直震。`with b.motor.on()` 退出时自动停。若需要立即停，用 `b.motor.stop()` 或 `b.stop_all()`。

## 现象说明

震动是机械反馈，手感明显。请在合适的时间与场合自行验证。

> 图片占位：马达震动演示实照（待补拍，放入 `assets/motor_demo.jpg`）。

## 常见问题

| 现象 | 处理 |
| --- | --- |
| 震动不停 | `b.motor.stop()` 或 `b.stop_all()` |
| 上电后在震 | 复位后所有输出默认关闭；若持续震，检查是否有残留程序 |
| 超过 2000ms | 命令有上限，超出会被截断 |

## 小结

震动是输出类功能里最"物理"的一个。与 LED、声音一样，都由固件执行、API 统一。
