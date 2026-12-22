# 15 EEPROM 读写

> 让AI米卡成为AI时代第一快全功能的小小开发板

板载 16KB EEPROM，掉电保持。严格说是存储而非传感器，但属于板载资源，一并介绍。

## 准备

默认串口，板子上电即可。
前提：**SW2 拨上位（`UART`）**，Type-C 串口才通（见 01 篇约定）。

## 动手

配套代码：`code/15_eeprom.py`

```python
from aimika_bridge import Aimika_bridge

with Aimika_bridge() as b:
    data = b"aimika_bridge"
    b.eeprom.write(0x0000, data)
    back = b.eeprom.read(0x0000, len(data))
    print("写入:", data)
    print("读回:", back)
    print("一致:", back == data)
    # 顺带上屏
    b.oled.clear().text(f"EEPROM {'OK' if back == data else 'FAIL'}", 0, 24, 16).show()
    print("已显示到 OLED")
```

## 实测输出

```
写入: b'aimika_bridge'
读回: b'aimika_bridge'
一致: True
已显示到 OLED
```

> 图片占位：EEPROM 读写终端输出截图（待补拍，放入 `assets/eeprom_terminal.png`）。

## 掉电保持验证

写入后断电重上电，再 `b.eeprom.read(0x0000, len(data))`，数据仍在——这就是 EEPROM 与 SRAM 的区别。

## 常见问题

| 现象 | 处理 |
| --- | --- |
| 读回不一致 | 检查地址是否越界；16KB 空间地址范围 0x0000–0x3FFF |
| 与 SRAM 的区别 | EEPROM 掉电保持，SRAM 掉电丢失 |
| 想存大块数据 | 分批写，注意单次长度限制 |

## 小结

EEPROM 适合存配置、校准值等需要掉电保持的小数据。
