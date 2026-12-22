# 07 发声

> 让AI米卡成为AI时代第一快全功能的小小开发板

两条发声通道——蜂鸣器与扬声器，把板子变成能唱歌的小开发板。

前提：**SW2 拨上位（`UART`）**，Type-C 串口才通（见 01 篇约定）。

> 提示：声音功能请在合适的时间与场合使用，避免打扰他人。

## 两路硬件

| 通道 | 器件 | 频率范围 | 注意事项 |
| --- | --- | --- | --- |
| 蜂鸣器 | SP1 | 30 Hz – 10 kHz | 单音、提示音 |
| 扬声器 | SP2 | 490 Hz – 10 kHz | 占空比封顶 10%，低于 490 Hz 自动抬高八度 |

## 动手

配套代码：`code/07_sound.py`

```python
from aimika_bridge import Aimika_bridge

with Aimika_bridge() as b:
    b.buzzer.beep(1000, 200)             # 蜂鸣器：1000Hz 响 200ms
    with b.buzzer.tone(440):             # 一直响，离开 with 自动停
        ...
    b.speaker.tone(880, 300)             # 扬声器单音
    b.speaker.play("欢乐颂")              # 自带曲目：小星星、两只老虎、欢乐颂、生日歌
    b.speaker.play("my:d=4,o=5,b=120:c,d,e,f,g,2", semitones=-2)  # 一段 RTTTL
    b.buzzer.melody([(880, 100), (0, 50), (988, 100)])  # 频率/毫秒表，0 是休止
    b.speaker.wait()                     # 等放完
    b.speaker.stop()
```

命令行等价写法：

```bash
aimika_bridge beep 1000 200
aimika_bridge play 小星星
aimika_bridge songs
```

## 旋律由固件逐音符播放

`play()` 把音符表交给固件，固件自己逐音符播放，电脑这边可以去做别的事。要等待时用 `b.speaker.wait()`。

## 一键停止

```python
b.stop_all()      # 停掉所有声音、马达和闪灯
```

程序退出前调一下最稳妥。

> 图片占位：OLED 声音联动演示实照（待补拍，放入 `assets/sound_demo.jpg`）。

## 常见问题

| 现象 | 处理 |
| --- | --- |
| 扬声器低音没声音 | 低于 490 Hz 会自动抬高八度，属正常 |
| 旋律卡顿 | 固件逐音符播放，电脑端无需实时参与 |
| 声音停不下来 | `b.stop_all()` 或 `b.speaker.stop()` |

## 小结

蜂鸣器适合提示音，扬声器适合旋律。两者都由固件驱动，API 统一。
