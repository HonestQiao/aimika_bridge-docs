# 14 RTC 板载时钟

> 让AI米卡成为AI时代第一快全功能的小小开发板

板上 RTC 有纽扣电池供电，掉电也走时。默认串口即可。

## 准备

板子上电，默认 USB 模式。首次使用需对时。
前提：**SW2 拨上位（`UART`）**，Type-C 串口才通（见 01 篇约定）。

## 动手

配套代码：`code/14_rtc.py`

```python
from aimika_bridge import Aimika_bridge

with Aimika_bridge() as b:
    now = b.rtc.now()
    print("当前时间:", now)
    # 顺带上屏
    b.oled.clear().text(now.strftime("%H:%M:%S"), 20, 24, 24).show()
    print("已显示到 OLED")
    b.rtc.set()          # 不给参数就按电脑时间对时
```

命令行：

```bash
aimika_bridge rtc           # 读时间
aimika_bridge rtc --set     # 按电脑时间对时
```

## 实测输出

```
当前时间: 2026-02-15 09:51:58
已显示到 OLED
```

> 图片占位：时钟上屏实照（待补拍，放入 `assets/rtc_oled.jpg`）。

## 对时

`b.rtc.set()` 不给参数时按电脑当前时间对时。板子有纽扣电池，对时一次后掉电也继续走。

## 常见问题

| 现象 | 处理 |
| --- | --- |
| 时间不对 | 首次使用调 `b.rtc.set()` 对时 |
| 掉电后时间丢 | 检查纽扣电池是否装好 |
| 想设指定时间 | `b.rtc.set()` 可按需要传参数，见 SDK 文档 |

## 小结

RTC 是"读一个数 + 一次对时"的简单功能，适合给带时间戳的实测数据用。
