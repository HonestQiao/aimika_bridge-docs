# 06 按键读取

> 让AI米卡成为AI时代第一快全功能的小小开发板

输入的第一步，学会"读此刻"和"等按键"。六键布局，无需额外硬件。

## 准备

默认串口，板子上电即可。
前提：**SW2 拨上位（`UART`）**，Type-C 串口才通（见 01 篇约定）。

## 按键布局

`up` `down` `left` `right` `ok` 是五向键；`an3` 是 AN3（RA1）扩展按键，普通输入，不会复位（硬件复位键是 AN1 / RE3/MCLR）。

## 动手

配套代码：`code/06_buttons.py`

```python
from aimika_bridge import Aimika_bridge

with Aimika_bridge() as b:
    print(b.buttons.state())       # 此刻每个键的布尔状态
    print(b.buttons.pressed())     # 此刻按着的键
    key = b.buttons.wait(timeout=5)         # 等任意键按下
    key = b.buttons.wait(("left", "right"), timeout=10)  # 等指定键
    b.buttons.wait_release("ok")            # 等松开
    print(b.buttons.events())      # 自上次读取以来的按下/松开事件
```

命令行等价写法：

```bash
aimika_bridge keys
aimika_bridge keys wait ok --timeout 5
```

## 边沿锁存的价值

`events()` 返回自上次读取以来发生过的 `[("ok", "press"), ("ok", "release")]`——固件在按键边沿到来时锁存，很快的一下也不会漏。轮询 `state()` 可能错过瞬时按键，而 `events()` 不会。

## 验证现象

实跑 `code/06_buttons.py`（无人按键时）：

```
当前按键: {'up': False, 'down': False, 'left': False, 'right': False, 'ok': False, 'an3': False}
按下任意键（5 秒内）...
按下的键: None
最近事件: []
```

> 图片占位：按键操作实照（待补拍，放入 `assets/buttons_demo.jpg`）。

## 常见问题

| 现象 | 处理 |
| --- | --- |
| `wait()` 返回 None | 超时内没按键，属正常；检查 timeout 是否太短 |
| `an3` 键按了会复位？ | 不会，它是 AN3（RA1）普通按键；真正复位按 AN1（RE3/MCLR） |
| 快速按一下读不到 | 用 `events()` 而非轮询 `state()` |

## 小结

按键是输入的基础。后面的"等待按键 → 触发动作"组合都基于 `wait()` / `events()`。
