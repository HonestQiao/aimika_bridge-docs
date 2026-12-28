#!/usr/bin/env python3
"""AI 米卡贪吃蛇：64×32 格大地图 + 128×64 蓝光 OLED 跟随窗口。

地图每格 6×6 像素，屏幕窗口显示 21×9 格（顶部 10 像素作状态栏）。
- 启动界面：上下键选 PLAY / PLAY WITH IMU / DEMO，OK 确认；`--demo` 可跳过启动界面直达自动演示
- 移动：NV1 五向键上/下/左/右，方向缓冲到下一格生效，禁止直接 180° 掉头
- 全图：Play 中按 AN3（RA1 扩展键，SDK 键名 `an3`）切换全图鸟瞰（64×32 格按 2×2 像素铺满 128×64），全图预览等效暂停，再按 AN3 继续；Demo 或游戏结束画面按 AN3 返回启动界面
- OK 键用于启动界面确认与结束画面重开，游戏进行中不触发任何操作
- PLAY 只用五向键；PLAY WITH IMU 为五向键 + 倾斜控向（进入时采静置基准，相对倾角超过约 5.7° 即生效，按键优先）；DEMO 自动演示
- 玩法：吃普通食物加 10 分并长 2 节，每 5 个出现限时奖励食物加 50 分并长 3 节；
  撞墙或撞到自身扣一条命（共 3 条），最高分保存在 EEPROM

运行（SW2 拨上位 UART）：
    python code/24_snake.py                       # 真板：自动找串口，460800 波特率（画面更流畅）
    python code/24_snake.py --mute                # 静音模式：同时关闭声音与震动
    python code/24_snake.py --baud 115200         # 使用默认 115200 波特率
    python code/24_snake.py --demo --mute         # 自动演示，按任意方向键接管（静音）
    python code/24_snake.py --sim --shots <目录>   # 无板子：导出 3 张蓝光模拟图
"""

import argparse
import collections
import os
import random
import select
import signal
import time

from PIL import Image

from aimika_bridge import Aimika_bridge
import aimika_bridge.client as _client
from aimika_bridge.protocol import Protocol
from aimika_bridge.transport import SerialLink

MAP_W, MAP_H = 64, 32            # 地图格数，面积约为一屏（21×9）的 10 倍
CELL = 6                         # 每格像素
WIN_W, WIN_H = 21, 9             # 窗口可见格数：126×54 像素
HUD_H = 10                       # 顶部状态栏高度
OX = (128 - WIN_W * CELL) // 2   # 迷宫在屏幕上的水平偏移：1
OY = HUD_H                       # 迷宫起点 y：10
EEPROM_HI = 0x0102               # 最高分在 24C128 中的保存地址（与吃豆人 0x0100 错开）
LIVES = 3
BONUS_EVERY = 5                  # 每吃 5 个普通食物出一个限时奖励
BONUS_SEC = 12.0

DIRS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
OPPOSITE = {"up": "down", "down": "up", "left": "right", "right": "left"}

# 倾斜控制：以进入 Play 时的静止姿态为基准，x 轴控左右、y 轴控上下（真板实测 y 轴方向相反，已翻转）
TILT_ON = 0.10          # 触发阈值 g（约 5.7°）
TILT_OFF = 0.06         # 释放阈值 g（约 3.4°，迟滞防抖）
TILT_LPF = 0.65         # 一阶低通系数
TILT_INTERVAL = 0.03    # I2C 采样间隔 秒
TILT_KEY_LOCK = 0.45    # 按键按下后屏蔽倾斜 秒

FONT_3X5 = {
    "0": ("111", "101", "101", "101", "111"),
    "1": ("010", "110", "010", "010", "111"),
    "2": ("111", "001", "111", "100", "111"),
    "3": ("111", "001", "111", "001", "111"),
    "4": ("101", "101", "111", "001", "001"),
    "5": ("111", "100", "111", "001", "111"),
    "6": ("111", "100", "111", "101", "111"),
    "7": ("111", "001", "010", "010", "010"),
    "8": ("111", "101", "111", "101", "111"),
    "9": ("111", "101", "111", "001", "111"),
    "A": ("010", "101", "111", "101", "101"),
    "D": ("110", "101", "101", "101", "110"),
    "E": ("111", "100", "110", "100", "111"),
    "H": ("101", "101", "111", "101", "101"),
    "I": ("111", "010", "010", "010", "111"),
    "K": ("101", "101", "110", "101", "101"),
    "L": ("100", "100", "100", "100", "111"),
    "M": ("101", "111", "111", "101", "101"),
    "N": ("110", "101", "101", "101", "101"),
    "O": ("111", "101", "101", "101", "111"),
    "P": ("110", "101", "110", "100", "100"),
    "R": ("110", "101", "110", "101", "101"),
    "S": ("111", "100", "111", "001", "111"),
    "T": ("111", "010", "010", "010", "010"),
    "U": ("101", "101", "101", "101", "111"),
    "V": ("101", "101", "101", "101", "010"),
    "W": ("101", "101", "111", "111", "101"),
    "Y": ("101", "101", "010", "010", "010"),
    ">": ("100", "010", "001", "010", "100"),
}


def draw_font(d, text, x, y, scale: int = 1) -> None:
    for ch in text:
        pat = FONT_3X5.get(ch)
        if pat:
            for ry, row in enumerate(pat):
                for rx, bit in enumerate(row):
                    if bit == "1":
                        d.rectangle((x + rx * scale, y + ry * scale,
                                     x + (rx + 1) * scale - 1, y + (ry + 1) * scale - 1), fill=255)
        x += 4 * scale


def build_map():
    """开阔场地 + 对称障碍块：通道至少 3 格宽，蛇能顺畅转弯；返回 (墙集合, 可走格集合)。"""
    walls = set()
    for x in range(MAP_W):
        walls.add((x, 0))
        walls.add((x, MAP_H - 1))
    for y in range(MAP_H):
        walls.add((0, y))
        walls.add((MAP_W - 1, y))
    blocks = [
        (12, 17, 6, 8), (44, 49, 6, 8),
        (12, 17, 23, 25), (44, 49, 23, 25),
        (29, 34, 10, 11), (29, 34, 20, 21),
        (6, 8, 14, 17), (54, 56, 14, 17),
    ]
    for x0, x1, y0, y1 in blocks:
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                walls.add((x, y))
    free = {(x, y) for y in range(MAP_H) for x in range(MAP_W)} - walls
    return walls, free


def blue_preview(oled_img, scale: int = 4):
    """把 1-bit 画布按实拍蓝光 OLED 配色导出：亮字 #47C1D2，暗底 #060A16，最近邻不抗锯齿。"""
    img = oled_img.convert("RGB")
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            px[x, y] = (71, 193, 210) if px[x, y][0] > 127 else (6, 10, 22)
    return img.resize((img.width * scale, img.height * scale), Image.Resampling.NEAREST)


class TiltControl:
    """加速度计倾斜控制：进入 Play 时采基准，相对倾角超过死区才输出方向，带迟滞与低通。"""

    def __init__(self, imu):
        self.imu = imu
        self.base = None
        self.filt = None
        self.dir = None
        self.lock_until = 0.0
        self.last_t = 0.0

    def calibrate(self, samples: int = 15) -> bool:
        try:
            xs, ys = [], []
            for _ in range(samples):
                a = self.imu.read()["accel"]
                xs.append(a["x"])
                ys.append(a["y"])
                time.sleep(0.01)
            self.base = (sum(xs) / len(xs), sum(ys) / len(ys))
            self.filt = self.base
            self.dir = None
            self.lock_until = 0.0
            self.last_t = 0.0
            return True
        except Exception:
            self.base = None
            return False

    def lock(self) -> None:
        self.lock_until = time.monotonic() + TILT_KEY_LOCK
        self.dir = None

    def direction(self) -> str | None:
        if self.base is None or time.monotonic() < self.lock_until:
            return None
        now = time.monotonic()
        if now - self.last_t < TILT_INTERVAL:
            return self.dir
        self.last_t = now
        try:
            a = self.imu.read()["accel"]
        except Exception:
            return None
        self.filt = (self.filt[0] + TILT_LPF * (a["x"] - self.filt[0]),
                     self.filt[1] + TILT_LPF * (a["y"] - self.filt[1]))
        dx = self.filt[0] - self.base[0]
        dy = self.filt[1] - self.base[1]
        thr = TILT_OFF if self.dir else TILT_ON
        ax, ay = abs(dx), abs(dy)
        if ax < thr and ay < thr:
            self.dir = None
            return None
        if ax >= ay:
            self.dir = "right" if dx > 0 else "left"
        else:
            self.dir = "down" if dy > 0 else "up"   # 真板 y 轴正向对应屏幕下方
        return self.dir


class SnakeGame:
    def __init__(self, board, mute: bool = False):
        self.b = board
        self.mute = mute               # True 时同时禁止发声与震动
        self.walls, self.free = build_map()
        self.hi = self._load_hi()
        self.reset()

    # ---------- 掉电记忆 ----------
    def _load_hi(self) -> int:
        try:
            r = self.b.eeprom.read(EEPROM_HI, 2)
            v = (r[0] << 8) | r[1]
            return v if v < 100000 else 0
        except Exception:
            return 0

    def _save_hi(self) -> None:
        try:
            self.b.eeprom.write(EEPROM_HI, bytes(((self.hi >> 8) & 0xFF, self.hi & 0xFF)))
        except Exception:
            pass

    # ---------- 状态 ----------
    def reset(self) -> None:
        self.score = 0
        self.lives = LIVES
        self.over = False
        self.birdseye = False
        self.restart()

    def restart(self) -> None:
        head = (32, 16)
        self.snake = [head, (31, 16), (30, 16), (29, 16)]
        self.dir, self.pending = "right", None
        self.grow = 0
        self.eaten = 0
        self.food = None
        self.bonus = None
        self.bonus_until = 0.0
        self.blink = 0
        self.move_t = 0.0
        self.spawn_food()

    def spawn_food(self) -> None:
        occupied = set(self.snake) | self.walls
        if self.food:
            occupied.add(self.food)
        if self.bonus:
            occupied.add(self.bonus)
        pool = self.free - occupied
        if pool:
            self.food = random.choice(tuple(pool))

    def _sfx(self, hz: int, ms: int) -> None:
        if not self.mute:
            try:
                self.b.board.tone(2, hz, ms)
            except Exception:
                pass

    def _vibrate(self, ms: int) -> None:
        if not self.mute:
            try:
                self.b.motor.run(ms)
            except Exception:
                pass

    # ---------- 逻辑 ----------
    def _interval(self) -> float:
        return max(0.075, 0.165 - 0.004 * (self.score // 50))

    def update(self, dt: float, keys: dict, auto: bool = False) -> None:
        self.blink += 1
        now = time.time()

        if self.over or self.birdseye:
            return

        if self.bonus and now >= self.bonus_until:
            self.bonus = None
            self.spawn_food()

        # 方向缓冲：两格之间只应用一次，且不允许直接掉头
        if auto:
            want = self._ai_dir()
            if want and want != OPPOSITE[self.dir]:
                self.pending = want
        else:
            for name in ("up", "down", "left", "right"):
                if keys.get(name) and name != OPPOSITE[self.dir]:
                    self.pending = name
                    break

        self.move_t -= dt
        if self.move_t > 0:
            return
        self.move_t = self._interval()

        if self.pending and self.pending != OPPOSITE[self.dir]:
            self.dir = self.pending
            self.pending = None

        dx, dy = DIRS[self.dir]
        hx, hy = self.snake[0]
        head = (hx + dx, hy + dy)
        # 本步尾格会空出（除非正在增长），因此允许追自己的尾巴
        body = set(self.snake) if self.grow > 0 else set(self.snake[:-1])
        if head in self.walls or not (0 <= head[0] < MAP_W and 0 <= head[1] < MAP_H) or head in body:
            self._crash()
            return

        self.snake.insert(0, head)
        if self.bonus and head == self.bonus:
            self.score += 50
            self.grow += 3
            self.bonus = None
            self.bonus_until = 0.0
            self._sfx(2300, 100)
            self._vibrate(60)
        elif self.food and head == self.food:
            self.score += 10
            self.eaten += 1
            self.grow += 2
            self.food = None
            self.spawn_food()
            self._sfx(1700 + (self.blink % 2) * 250, 20)
            if self.eaten % BONUS_EVERY == 0:
                occupied = set(self.snake) | self.walls | ({self.food} if self.food else set())
                pool = self.free - occupied
                if pool:
                    self.bonus = random.choice(tuple(pool))
                    self.bonus_until = now + BONUS_SEC
                    self._sfx(2000, 60)
        elif self.grow > 0:
            self.grow -= 1
        else:
            self.snake.pop()

    def _crash(self) -> None:
        self.lives -= 1
        self._vibrate(250)
        self._sfx(300, 180)
        if self.lives <= 0:
            self.over = True
            if self.score > self.hi:
                self.hi = self.score
                self._save_hi()
        else:
            self.restart()

    def _ai_dir(self) -> str:
        """自动演示：BFS 找食物，沿最短路走，同时避开墙与蛇身。"""
        head = self.snake[0]
        target = self.bonus or self.food
        if not target:
            return self.dir
        blocked = set(self.snake[:-1])
        # 从食物反向算距离场，选出离食物最近的下一步
        dist = {target: 0}
        q = collections.deque([target])
        while q:
            cur = q.popleft()
            for dx, dy in DIRS.values():
                nxt = (cur[0] + dx, cur[1] + dy)
                if nxt in dist or nxt in blocked or nxt in self.walls:
                    continue
                dist[nxt] = dist[cur] + 1
                q.append(nxt)
        best, best_cost = self.dir, 1e9
        for name, (dx, dy) in DIRS.items():
            nxt = (head[0] + dx, head[1] + dy)
            if nxt in self.walls or nxt in blocked:
                continue
            cost = dist.get(nxt, 999)
            if name == OPPOSITE[self.dir]:
                cost += 3
            if cost < best_cost:
                best_cost, best = cost, name
        return best

    # ---------- 绘制 ----------
    def camera(self):
        """窗口按整格步进：不跟动时只有蛇与食物变化，SDK 只重发少数几页。"""
        world_w, world_h = MAP_W * CELL, MAP_H * CELL
        view_w, view_h = WIN_W * CELL, WIN_H * CELL
        hx, hy = self.snake[0]
        cx = max(0, min(round((hx * CELL + CELL // 2 - view_w / 2) / CELL) * CELL, world_w - view_w))
        cy = max(0, min(round((hy * CELL + CELL // 2 - view_h / 2) / CELL) * CELL, world_h - view_h))
        return cx, cy

    def draw(self) -> None:
        o = self.b.oled
        o.clear()
        if self.birdseye:
            self._draw_birdseye(o.draw)
        else:
            self._draw_world(o.draw)
            self._draw_food_hints(o.draw)
            self._draw_hud(o.draw)
            if self.over:
                self._draw_over(o.draw)
        o.show()

    def _draw_menu(self, d, choice: int) -> None:
        draw_font(d, "SNAKE", 44, 4, scale=2)
        d.line((16, 18, 111, 18), fill=255)
        for i, name in enumerate(("PLAY", "PLAY WITH IMU", "DEMO")):
            y = 24 + i * 10
            if i == choice:
                draw_font(d, ">", 12, y)
                d.rectangle((24, y - 2, 104, y + 6), outline=255)
            else:
                d.rectangle((24, y - 2, 104, y + 6), fill=0)
            draw_font(d, name, 24 + (80 - len(name) * 4) // 2 + 2, y)
        draw_font(d, "HI " + str(self.hi), 44, 54)

    def _draw_hud(self, d) -> None:
        d.rectangle((0, 0, 127, HUD_H - 1), fill=0)
        d.line((0, HUD_H - 1, 127, HUD_H - 1), fill=255)
        draw_font(d, str(self.score), 2, 2)
        draw_font(d, "L" + str(len(self.snake)), 52, 2)
        for i in range(max(0, self.lives)):
            d.ellipse((105 + i * 7, 2, 109 + i * 7, 6), fill=255)

    def _draw_over(self, d) -> None:
        d.rectangle((28, 24, 99, 46), fill=0)
        d.rectangle((28, 24, 99, 46), outline=255)
        draw_font(d, "OVER", 40, 28)
        draw_font(d, str(self.score), 40, 36)

    def _draw_world(self, d) -> None:
        cx, cy = self.camera()
        x0, y0 = cx // CELL, cy // CELL
        view_x0, view_y0 = OX, OY
        view_x1, view_y1 = OX + WIN_W * CELL - 1, OY + WIN_H * CELL - 1
        for ty in range(y0 - 1, y0 + WIN_H + 2):
            for tx in range(x0 - 1, x0 + WIN_W + 2):
                sx = OX + tx * CELL - cx
                sy = OY + ty * CELL - cy
                if sx + CELL <= view_x0 or sx > view_x1 or sy + CELL <= view_y0 or sy > view_y1:
                    continue
                if (tx, ty) in self.walls:
                    d.rectangle((sx, sy, sx + CELL - 1, sy + CELL - 1), fill=255)
                elif self.food == (tx, ty):
                    d.rectangle((sx + 2, sy + 2, sx + 3, sy + 3), fill=255)
                elif self.bonus == (tx, ty) and (self.blink // 3) % 2 == 0:
                    d.rectangle((sx + 1, sy + 1, sx + 4, sy + 4), outline=255)
                    d.rectangle((sx + 2, sy + 2, sx + 3, sy + 3), fill=255)

        # 相邻节之间补连接带，让蛇身连成一条；从尾到头绘制，蛇头带眼点
        for i in range(len(self.snake) - 1):
            ax, ay = self.snake[i]
            bx, by = self.snake[i + 1]
            sx, sy = OX + ax * CELL - cx, OY + ay * CELL - cy
            dx, dy = bx - ax, by - ay
            if dx == 1:
                d.rectangle((sx + 4, sy + 2, sx + 5, sy + 3), fill=255)
            elif dx == -1:
                d.rectangle((sx, sy + 2, sx + 1, sy + 3), fill=255)
            elif dy == 1:
                d.rectangle((sx + 2, sy + 4, sx + 3, sy + 5), fill=255)
            elif dy == -1:
                d.rectangle((sx + 2, sy, sx + 3, sy + 1), fill=255)
        for i in range(len(self.snake) - 1, -1, -1):
            tx, ty = self.snake[i]
            sx, sy = OX + tx * CELL - cx, OY + ty * CELL - cy
            if sx + CELL <= view_x0 or sx > view_x1 or sy + CELL <= view_y0 or sy > view_y1:
                continue
            if i == 0:
                d.rectangle((sx + 1, sy + 1, sx + 5, sy + 5), fill=255)
                dx, dy = DIRS[self.dir]
                d.point((sx + 3 + dx, sy + 3 + dy), fill=0)
            elif i == len(self.snake) - 1:
                d.rectangle((sx + 2, sy + 2, sx + 3, sy + 3), fill=255)
            else:
                d.rectangle((sx + 1, sy + 1, sx + 4, sy + 4), fill=255)

    def _draw_food_hints(self, d) -> None:
        """食物在跟随窗口外时，在窗口四角用闪动点指示大致方向（先清黑底，压在墙上也能看清）。"""
        if (self.blink // 4) % 2:
            return
        cx, cy = self.camera()
        vx, vy = cx // CELL, cy // CELL
        hx, hy = self.snake[0]
        corners = set()
        for food in (self.food, self.bonus):
            if not food:
                continue
            fx, fy = food
            if vx <= fx < vx + WIN_W and vy <= fy < vy + WIN_H:
                continue                        # 已在窗口内可见，无需提示
            corners.add(("L" if fx < hx else "R") + ("T" if fy < hy else "B"))
        x0, y0 = OX + 1, OY + 1
        x1, y1 = OX + WIN_W * CELL - 4, OY + WIN_H * CELL - 4
        pos = {"LT": (x0, y0), "RT": (x1, y0), "LB": (x0, y1), "RB": (x1, y1)}
        for c in corners:
            x, y = pos[c]
            d.rectangle((x - 1, y - 1, x + 3, y + 3), fill=0)
            d.rectangle((x, y, x + 2, y + 2), fill=255)

    def _draw_birdseye(self, d) -> None:
        for x, y in self.walls:
            d.rectangle((x * 2, y * 2, x * 2 + 1, y * 2 + 1), fill=255)
        if self.food:
            x, y = self.food
            d.rectangle((x * 2, y * 2, x * 2 + 1, y * 2 + 1), fill=255)
        if self.bonus and (self.blink // 3) % 2 == 0:
            x, y = self.bonus
            d.rectangle((x * 2, y * 2, x * 2 + 1, y * 2 + 1), outline=255)
        for x, y in self.snake[1:]:
            d.rectangle((x * 2, y * 2, x * 2 + 1, y * 2 + 1), fill=255)
        hx, hy = self.snake[0]
        d.rectangle((hx * 2 - 1, hy * 2 - 1, hx * 2 + 2, hy * 2 + 2), fill=0)
        d.rectangle((hx * 2 - 1, hy * 2 - 1, hx * 2 + 2, hy * 2 + 2), outline=255)
        d.rectangle((hx * 2, hy * 2, hx * 2 + 1, hy * 2 + 1), fill=255)


def _select_read(s, size: int, deadline: float) -> bytes:
    """不修改 pyserial timeout 属性直接读底层字节，避免 termios 重配打断发送中的帧。"""
    while time.monotonic() < deadline:
        left = deadline - time.monotonic()
        r, _, _ = select.select([s.fileno()], [], [], max(0.0, left))
        if not r:
            return b""
        data = os.read(s.fileno(), size)
        if data:
            return data
    return b""


def _echo_ok(port: str, baud: int) -> bool:
    """用固定 timeout 的裸串口做一次 ECHO 探测（只发一条，带前导换行清残行）。"""
    import serial

    s = serial.Serial(port, baud, timeout=0.5)
    try:
        time.sleep(0.2)
        s.reset_input_buffer()
        s.write(b"\nECHO pb\n")
        buf = bytearray()
        deadline = time.monotonic() + 0.6
        while time.monotonic() < deadline:
            buf += _select_read(s, 256, deadline)
            if b"\n" in buf:
                return b"OK pb" in bytes(buf)
        return False
    finally:
        s.close()


def _find_current_baud(port: str) -> int:
    """静默单发探测板子当前波特率（避免错波特率连发字节触发固件重同步）。"""
    for cb in (115200, 460800, 230400, 57600):
        if _echo_ok(port, cb):
            return cb
    raise RuntimeError("串口 " + port + " 上找不到 AI 米卡，请检查 SW2 是否拨在上位 UART、USB 线是否插好")


def _raw_switch_baud(port: str, cur_baud: int, new_baud: int) -> None:
    """切波特率并确认收到 OK（固件先回 OK 再切速）；失败时保持线路安静后重试。"""
    import serial

    last_buf = b""
    for _ in range(5):
        s = serial.Serial(port, cur_baud, timeout=0.5)
        try:
            time.sleep(0.25)
            s.reset_input_buffer()
            s.write(b"BAUD %d\n" % new_baud)
            buf = bytearray()
            deadline = time.monotonic() + 0.8
            while time.monotonic() < deadline and b"\n" not in buf:
                buf += _select_read(s, 256, deadline)
            last_buf = bytes(buf)
            if b"OK" in buf[:6]:
                time.sleep(0.45)
        finally:
            s.close()
        if b"OK" in last_buf[:6]:
            time.sleep(0.2)
            return
        time.sleep(0.3)
    raise RuntimeError(f"BAUD 切到 {new_baud} 失败，最后收到: {last_buf!r}")


class FastLink(SerialLink):
    """固定串口 timeout 的链路：用 select + os.read 收字节，绝不动态改 pyserial 的 timeout 属性。"""

    def __init__(self, port: str, baud: int):
        super().__init__(port, baud)
        self._buf = bytearray()

    def open(self) -> None:
        super().open()
        self._s.timeout = 0.5

    def reset_input(self) -> None:
        self._buf.clear()
        super().reset_input()

    def _fill(self, deadline: float) -> bool:
        while time.monotonic() < deadline:
            left = deadline - time.monotonic()
            r, _, _ = select.select([self._s.fileno()], [], [], max(0, left))
            if not r:
                return False
            chunk = os.read(self._s.fileno(), 4096)
            if chunk:
                self._buf.extend(chunk)
                return True
        return False

    def read_line(self, timeout: float) -> bytes | None:
        deadline = time.monotonic() + max(0.0, timeout)
        while True:
            i = self._buf.find(b"\n")
            if i >= 0:
                line = bytes(self._buf[:i + 1])
                del self._buf[:i + 1]
                return line
            if not self._fill(deadline):
                return None

    def read(self, n: int, timeout: float) -> bytes:
        deadline = time.monotonic() + max(0.0, timeout)
        while len(self._buf) < n:
            if not self._fill(deadline):
                break
        out = bytes(self._buf[:n])
        del self._buf[:len(out)]
        return out


class GameBoard(Aimika_bridge):
    """使用 FastLink 的客户端；其余设备接口（oled / buttons / eeprom / motor）与 SDK 完全一致。"""

    def connect(self):
        if self._simulate or self.board is not None:
            return super().connect()
        link = FastLink(self._pick_port(), self._baud)
        link.open()
        time.sleep(0.15)
        proto = Protocol(link, timeout=self._timeout)
        proto.sync(timeout=0.6, attempts=3)
        board = _client.Bridge(proto)
        info = board.hello()
        self.board, self.proto, self.info = board, proto, info
        self.port = link.port
        self.oled = _client.Oled(board)
        self.led = _client.Led(board)
        self.buttons = _client.Buttons(board)
        self.buzzer = _client.Audio(board, 1, _client.BUZZER_HZ)
        self.speaker = _client.Audio(board, 2, _client.SPEAKER_HZ)
        self.motor = _client.Motor(board)
        self.ir = _client.Ir(board)
        self.sht40 = _client.Sht40(board)
        self.tcn75 = _client.Tcn75(board)
        self.light = _client.Light(board)
        self.imu = _client.Imu(board)
        self.power = _client.Power(board)
        self.rtc = _client.Rtc(board)
        self.eeprom = _client.Eeprom(board)
        self.adc = _client.Adc(board)
        self._handshake_baud = self._baud
        return self


def open_game_board(port: str | None, baud: int, simulate: bool):
    """以指定波特率连接 SDK，返回 (board, 运行波特率)。非模拟模式退出时由 restore_board_baud 恢复 115200。"""
    if simulate:
        return GameBoard(simulate=True).connect(), 115200
    real_port = port
    if not real_port:
        from aimika_bridge.transport import find_aimika_bridge_port
        real_port = find_aimika_bridge_port()
    cur_baud = _find_current_baud(real_port)
    if cur_baud != baud:
        _raw_switch_baud(real_port, cur_baud, baud)
    time.sleep(0.2)
    return GameBoard(port=real_port, baud=baud).connect(), cur_baud


def restore_board_baud(board, port: str | None) -> None:
    """退出时关闭连接并把板子恢复到默认 115200，供串口助手 / CLI / MCP 直接使用。"""
    real_port = getattr(board, "port", None) or port
    try:
        board.close()
    except Exception:
        pass
    if real_port:
        time.sleep(0.2)
        cur = _find_current_baud(real_port)
        if cur != 115200:
            _raw_switch_baud(real_port, cur, 115200)
            time.sleep(0.2)
        time.sleep(0.2)


def _edge(keys: dict, prev: dict, name: str) -> bool:
    """按键上升沿检测：按住不重复触发。"""
    now = bool(keys.get(name))
    hit = now and not prev[name]
    prev[name] = now
    return hit


def export_shots(game: SnakeGame, folder: str) -> None:
    os.makedirs(folder, exist_ok=True)

    def snap(name):
        game.draw()
        blue_preview(game.b.oled.screen.to_image()).save(os.path.join(folder, name))

    # 1. 启动界面
    game.hi = 320
    o = game.b.oled
    o.clear()
    game._draw_menu(o.draw, 0)
    blue_preview(o.screen.to_image()).save(os.path.join(folder, "24-02_menu.png"))

    # 2. 跟随窗口：蛇身、食物、墙同框
    game.reset()
    game.score, game.lives = 180, 3
    game.snake = [(30, 15), (29, 15), (28, 15), (27, 15), (26, 15), (26, 14), (26, 13)]
    game.dir, game.food, game.bonus = "right", (34, 15), (32, 12)
    game.bonus_until = time.time() + 10
    game.blink = 1
    snap("24-01_follow.png")

    # 3. 全图鸟瞰
    game.birdseye = True
    snap("24-03_birdseye.png")



def main() -> None:
    ap = argparse.ArgumentParser(description="AI 米卡贪吃蛇（64×32 大地图 + 跟随窗口）")
    ap.add_argument("--port", help="串口路径，默认自动发现")
    ap.add_argument("--baud", type=int, default=460800, help="运行波特率（默认 460800，退出自动恢复 115200）")
    ap.add_argument("--mute", "--no-sound", dest="mute", action="store_true",
                    help="静音模式：同时关闭所有声音与震动")
    ap.add_argument("--demo", action="store_true", help="跳过启动界面，直接进入自动演示")
    ap.add_argument("--sim", action="store_true", help="使用模拟器，不连真板")
    ap.add_argument("--shots", help="导出 3 张蓝光模拟预览图到指定目录后退出")
    args = ap.parse_args()

    def _on_sig(signum, frame):
        raise KeyboardInterrupt()
    signal.signal(signal.SIGTERM, _on_sig)
    signal.signal(signal.SIGINT, _on_sig)

    b, _run_baud = open_game_board(args.port, args.baud, args.sim)
    game = SnakeGame(b, mute=args.mute)
    tilt = None                      # 选中 PLAY WITH IMU 后才创建
    try:
        if args.shots:
            export_shots(game, args.shots)
            print("已导出 3 张预览图到", args.shots)
            return
        tip = ("自动演示：AN3 返回启动界面，方向键接管，Ctrl+C 退出" if args.demo else
               "上下选 Play / Play with IMU / Demo，OK 确认；Play 中 AN3 切全图预览，Ctrl+C 退出")
        print("贪吃蛇开始：" + tip + ("（已静音）" if args.mute else ""))
        mode = "demo" if args.demo else "menu"
        choice = 0
        game.reset()
        prev = {k: False for k in ("up", "down", "left", "right", "ok", "an3")}
        last = time.time()
        while True:
            now = time.time()
            dt = min(0.1, now - last)
            last = now
            keys = b.buttons.state()
            up = _edge(keys, prev, "up")
            down = _edge(keys, prev, "down")
            left = _edge(keys, prev, "left")
            right = _edge(keys, prev, "right")
            ok = _edge(keys, prev, "ok")
            an3 = _edge(keys, prev, "an3")
            any_dir = up or down or left or right

            if mode == "menu":
                if up:
                    choice = (choice - 1) % 3
                elif down:
                    choice = (choice + 1) % 3
                if ok:
                    game.reset()
                    tilt = None
                    if choice == 0:
                        mode = "play"
                    elif choice == 1:
                        mode = "play"
                        tilt = TiltControl(b.imu)
                        print("倾斜基准采样中，保持板子静止…")
                        tilt.calibrate()
                    else:
                        mode = "demo"
                o = game.b.oled
                o.clear()
                game._draw_menu(o.draw, choice)
                o.show()
                time.sleep(0.03)
                continue

            if mode == "demo":
                if an3:
                    game.reset()
                    mode = "menu"
                    tilt = None
                    continue
                if any_dir:
                    game.reset()
                    mode = "play"
                    tilt = None
                    continue
                if game.over:
                    game.reset()
                    continue
                game.update(dt, {}, auto=True)
                game.draw()
                time.sleep(0.02)
                continue

            # Play 模式
            if game.birdseye:
                if tilt:
                    tilt.lock()
                if an3:
                    game.birdseye = False
                    game.draw()
                    time.sleep(0.03)
                    continue
                game.update(dt, keys)      # 全图预览等效暂停，OK 不触发
                game.draw()
                time.sleep(0.03)
                continue

            if an3:
                game.birdseye = True
                game.draw()
                time.sleep(0.03)
                continue

            if game.over:
                game.draw()
                if an3:
                    game.reset()
                    mode = "menu"
                    tilt = None
                elif ok or any_dir:
                    game.reset()
                time.sleep(0.05)
                continue

            drive = keys
            if tilt:
                if any(keys.get(d) for d in DIRS):
                    tilt.lock()
                else:
                    td = tilt.direction()
                    if td:
                        drive = dict(keys)
                        drive[td] = True
            game.update(dt, drive)
            game.draw()
            time.sleep(0.01)
    except KeyboardInterrupt:
        print("\n已退出游戏")
    finally:
        restore_board_baud(b, args.port)


if __name__ == "__main__":
    main()
