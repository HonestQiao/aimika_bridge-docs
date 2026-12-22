# 09 OLED 显示与 Bad Apple

> 让AI米卡成为AI时代第一快全功能的小小开发板

屏幕显示总纲，也是本系列最好玩的一篇——把 128×64 小屏玩出图形界面和动画。后面所有传感器数据都能复用这里的显示方法。

## 屏幕与坐标

128×64 单色 OLED，坐标原点左上，(0,0) 到 (127,63)。

## 文字

```python
b.oled.text("第一行", 0, 0, size=16)     # x, y, 字高
b.oled.show()                            # 送到屏幕
b.oled.clear().show()
b.oled.contrast(0x7F)                    # 0–255
b.oled.invert(True)
b.oled.off()
```

中文显示：SDK 自动找系统字体，`size` 是字高像素。`show()` 之后画面留在屏上，程序退出也不会消失。

> 图片占位：OLED 中文显示实照（待补拍，放入 `assets/oled_text.jpg`）。

## 图形界面显示

Pillow 在电脑端排版，整帧送到屏幕——什么都能画：

```python
b.oled.rect(0, 0, 127, 20, outline=1)              # 矩形
b.oled.line([(0, 30), (60, 40), (127, 30)])        # 折线
b.oled.pixel(64, 32)                               # 点
b.oled.draw.ellipse((90, 40, 120, 60), fill=255)   # 直接用 Pillow ImageDraw
b.oled.image("图片.png")                            # 贴图，自动缩放与二值化
b.oled.show()
```

`show()` 只发变化的页；变动超过 4 页自动发整帧。用 Pillow 的 `ImageDraw` 可以画圆、弧、多边形，做仪表盘、图标、进度条式的图形界面。

**帧率**：115200 波特下整帧约 0.14 秒（约 7fps）；高速动画用下面 Bad Apple 的独立通道可到约 14fps。

## Bad Apple 动画

整帧接口 `OLEDFRAME *1024`：一帧 = 128×64 单色 = 1024 字节（8 页 × 128 列）。

配套代码：`code/09_oled_badapple.py`。高速播放走 SDK 的 `play_frames()`——一条与常规连接/协议层隔离的独立裸串口通道，默认 460800，播完自动切回 115200，不让板子滞留高速率。

视频素材下载（原版，约 32 MB）：

- 仓库页面：<https://github.com/bad-apple-lab/Bad-Apple/blob/main/badapple.mp4>
- 直接下载：<https://raw.githubusercontent.com/bad-apple-lab/Bad-Apple/main/badapple.mp4>

```bash
# 先看预览，不碰硬件
python 09_oled_badapple.py --sim --preview --video badapple.mp4   # 导出 GIF
# 真板播放，默认 460800 高速
python 09_oled_badapple.py --video badapple.mp4
# 想用默认波特率
python 09_oled_badapple.py --video badapple.mp4 --baud 115200
# 没有视频源时用内置程序化苹果剪影动画
python 09_oled_badapple.py
```

在 Python 里直接调用：

```python
from aimika_bridge import play_frames
from aimika_bridge.render import pack
from PIL import Image, ImageDraw

# 造 3 帧：一个从左到右移动的白点，每帧先转成 128×64 单色、再 pack 成 1024 字节
frames = []
for x in range(0, 128, 40):
    img = Image.new("L", (128, 64), 0)
    ImageDraw.Draw(img).ellipse((x, 24, x + 16, 40), fill=255)
    frames.append(pack(img.point(lambda v: 255 if v >= 100 else 0).tobytes()))

play_frames(frames)              # 默认 460800，播完自动切回 115200
```

`pack()` 把 128×64 的 0/1 像素压成页格式的 1024 字节；`play_frames()` 逐帧推送。

实测：145 帧全部推送，460800 下 13.2fps，播完正确切回 115200。经典黑白剪影在 128×64 上轮廓清晰可辨。

> 图片占位：Bad Apple 在 OLED 上的实拍（待补拍，放入 `assets/bad_apple_oled.jpg`）。现有 `assets/bad_apple_preview.mp4` 是模拟 OLED 效果的放大预览，可作参考。

## 常见问题

| 现象 | 处理 |
| --- | --- |
| 中文显示乱码 | 确认系统有中文字体；`size` 太小会糊，建议 ≥16 |
| 动画卡顿 | 用 `play_frames()` 默认 460800 通道，约 14fps |
| 播完板子不回话 | 老版本可能滞留高速率；`play_frames()` 会自动切回 115200 |
| 图片太大贴不上 | `image()` 会自动等比缩小到 128×64 |

## 小结

OLED 是所有传感器数据的出口。学会文字、图形、贴图、动画，后面每篇传感器都能顺带演示上屏。
