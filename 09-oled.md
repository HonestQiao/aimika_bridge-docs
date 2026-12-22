# 09 OLED 显示与 Bad Apple

> 让AI米卡成为AI时代第一快全功能的小小开发板

屏幕显示总纲，也是本系列最好玩的一篇——把 128×64 小屏玩出文字、图形和动画。后面所有传感器数据都能复用这里的显示方法。

## 准备

板子上电，默认 USB 模式。
前提：**SW2 拨上位（`UART`）**，Type-C 串口才通（见 01 篇约定）。

## 动手

配套代码：`code/09_oled.py`（本文所有命令均在**文章根目录**执行，故路径带 `code/`）

屏幕是 128×64 单色 OLED，坐标原点左上，(0,0) 到 (127,63)。先认识最常用的四个操作，Python 与命令行一一对应：

```python
from aimika_bridge import Aimika_bridge

with Aimika_bridge() as b:
    b.oled.clear().text("你好 米卡", 0, 24, 20).show()   # text：显示文字
    b.oled.contrast(127)                                  # contrast：对比度 0–255
    b.oled.invert(True)                                   # invert：反显
    b.oled.clear().show()                                 # clear：清屏
```

命令行等价写法（与上面 Python 一一对应）：

```bash
aimika_bridge oled text "你好 米卡" --x 0 --y 24 --size 20   # text
aimika_bridge oled contrast 127                              # contrast
aimika_bridge oled invert                                    # invert
aimika_bridge oled clear                                     # clear
```

中文显示：SDK 自动找系统字体，`size` 是字高像素。`show()` 之后画面留在屏上，程序退出也不会消失；`show()` 只发变化的页，变动超过 4 页自动发整帧。

运行配套脚本看效果：

```bash
python code/09_oled.py --sim          # 模拟器，不碰硬件，末帧存 PNG
python code/09_oled.py                # 真板（默认串口）
```

> 图片占位：OLED 中文显示实照（待补拍，放入 `assets/oled_text.jpg`）。

## 玩点花样

### 画一个迷你仪表盘

把文字和图形组合起来，用 Pillow 的 `ImageDraw` 在电脑端排好版，整帧送屏——做一个带边框和进度条的温湿度面板。配套代码：`code/09_oled_panel.py`。

```python
from aimika_bridge import Aimika_bridge

with Aimika_bridge() as b:
    t, h = b.sht40.read()

    d = b.oled.draw                      # Pillow ImageDraw 对象
    d.rectangle((0, 0, 127, 63), outline=255)          # 外框
    d.text((8, 8), f"TEMP {t:.1f}C", fill=255)         # 温度
    d.text((8, 24), f"HUMI {h:.0f}%", fill=255)        # 湿度
    bar = int(h / 100 * 100)                          # 湿度进度条 0-100px
    d.rectangle((8, 44, 8 + bar, 52), fill=255)       # 填充
    d.rectangle((8, 44, 108, 52), outline=255)        # 槽边框

    b.oled.show()
```

`b.oled.draw` 返回的是 Pillow 的 `ImageDraw`，画圆、弧、多边形都行；画完 `show()` 送屏。运行：

```bash
python code/09_oled_panel.py --sim     # 模拟器，末帧存 PNG
python code/09_oled_panel.py           # 真板
```

### Bad Apple 动画

整帧接口 `OLEDFRAME *1024`：一帧 = 128×64 单色 = 1024 字节（8 页 × 128 列）。

配套代码：`code/09_oled_badapple.py`（专门的高速播放脚本）。高速播放走 SDK 的 `play_frames()`——一条与常规连接/协议层隔离的独立裸串口通道，默认 460800，播完自动切回 115200，不让板子滞留高速率。

视频素材下载（原版，约 32 MB）：

- 仓库页面：<https://github.com/bad-apple-lab/Bad-Apple/blob/main/badapple.mp4>
- 直接下载：<https://raw.githubusercontent.com/bad-apple-lab/Bad-Apple/main/badapple.mp4>

```bash
# 先看预览，不碰硬件
python code/09_oled_badapple.py --sim --preview --video badapple.mp4   # 导出 GIF
# 真板播放，默认 460800 高速
python code/09_oled_badapple.py --video badapple.mp4
# 想用默认波特率
python code/09_oled_badapple.py --video badapple.mp4 --baud 115200
# 没有视频源时用内置程序化苹果剪影动画
python code/09_oled_badapple.py
```

不依赖视频、纯用代码造帧的极简演示在 `code/09_oled_frames.py`：

```python
from aimika_bridge import play_frames
from aimika_bridge.render import pack
from PIL import Image, ImageDraw

# 造帧：一个从左到右移动的白点，每帧转成 128×64 单色、再 pack 成 1024 字节
frames = []
for x in range(0, 128, 40):
    img = Image.new("L", (128, 64), 0)
    ImageDraw.Draw(img).ellipse((x, 24, x + 16, 40), fill=255)
    frames.append(pack(img.point(lambda v: 255 if v >= 100 else 0).tobytes()))

play_frames(frames)              # 默认 460800，播完自动切回 115200
```

`pack()` 把 128×64 的 0/1 像素压成页格式的 1024 字节；`play_frames()` 逐帧推送。这里的移动白点只是演示——换成你的任意帧数据即可。运行：

```bash
python code/09_oled_frames.py               # 推 4 帧移动白点
python code/09_oled_frames.py --baud 115200 # 想用默认波特率
```

**帧率**：115200 波特下整帧约 0.14 秒（约 7fps）；Bad Apple 的独立通道默认 460800，约 14fps。经典黑白剪影在 128×64 上轮廓清晰可辨。

> 图片占位：Bad Apple 在 OLED 上的实拍（待补拍，放入 `assets/bad_apple_oled.jpg`）。现有 `assets/bad_apple_preview.mp4` 是模拟 OLED 效果的放大预览，可作参考。

## 验证现象

实跑 `code/09_oled.py --sim` 输出：

```
text：显示文字
contrast：对比度 127
invert：反显
clear：清屏
完成
```

模拟器下末尾还会存一张 `oled_preview.png`，打开就是最后一帧的画面。真板运行时，四个操作依次执行，最后停在清屏状态。

## 常见问题

| 现象 | 处理 |
| --- | --- |
| 中文显示乱码 | 确认系统有中文字体；`size` 太小会糊，建议 ≥16 |
| 动画卡顿 | 用 `play_frames()` 默认的 460800 高速通道 |
| 播完板子不回话 | 老版本可能滞留高速率；`play_frames()` 会自动切回 115200 |
| 图片太大贴不上 | `image()` 会自动等比缩小到 128×64 |

## 小结

OLED 是所有传感器数据的出口。文字与屏幕控制在 `code/09_oled.py`，迷你仪表盘在 `code/09_oled_panel.py`，逐帧演示在 `code/09_oled_frames.py`，完整动画在 `code/09_oled_badapple.py`——每段代码都有可直接运行的独立文件。后面每篇传感器都能顺带演示上屏。
