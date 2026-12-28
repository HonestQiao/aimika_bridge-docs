#!/usr/bin/env python3
"""AI 米卡吃豆人：64×32 格大地图 + 128×64 蓝光 OLED 跟随窗口。

地图每格 6×6 像素，屏幕窗口显示 21×9 格（顶部 10 像素作状态栏）。
- 启动界面：上下键选 PLAY / PLAY WITH IMU / DEMO，OK 确认；`--demo` 可跳过启动界面直达自动演示
- 移动：NV1 五向键上/下/左/右（到格中心自动转向，也支持随时掉头）
- 全图：Play 中按 AN3（RA1 扩展键，SDK 键名 `an3`）切换全图鸟瞰（64×32 格按 2×2 像素铺满 128×64），全图预览等效暂停，再按 AN3 继续；Demo 或游戏结束画面按 AN3 返回启动界面
- OK 键用于启动界面确认与结束画面重开，游戏进行中不触发任何操作
- PLAY 只用五向键；PLAY WITH IMU 为五向键 + 倾斜控向（进入时采静置基准，相对倾角超过约 5.7° 即生效，按键优先）；DEMO 自动演示
- 玩法：吃豆、吃能量豆反吃幽灵、四个分区各自清完有加分并升级加速；最高分发保存在 EEPROM

运行（SW2 拨上位 UART）：
    python code/21_pacman.py                       # 真板：自动找串口，460800 波特率（画面更流畅）
    python code/21_pacman.py --mute                # 静音模式：同时关闭声音与震动
    python code/21_pacman.py --baud 115200         # 使用默认 115200 波特率
    python code/21_pacman.py --demo --mute         # 自动试玩演示，按任意方向键接管（静音）
    python code/21_pacman.py --sim --shots <目录>   # 无板子：导出 4 张蓝光模拟图
"""

import argparse
import collections
import math
import os
import random
import signal
import time

from PIL import Image

from aimika_bridge import Aimika_bridge
import aimika_bridge.client as _client
from aimika_bridge.protocol import Protocol
from aimika_bridge.transport import SerialLink
import os
import select

MAP_W, MAP_H = 64, 32            # 地图格数，面积约为一屏（21×9）的 10 倍
CELL = 6                         # 每格像素
WIN_W, WIN_H = 21, 9             # 窗口可见格数：126×54 像素
HUD_H = 10                       # 顶部状态栏高度
OX = (128 - WIN_W * CELL) // 2   # 迷宫在屏幕上的水平偏移：1
OY = HUD_H                       # 迷宫起点 y：10
ZONES = [(0, 0, 32, 16), (32, 0, 64, 16), (0, 16, 32, 32), (32, 16, 64, 32)]
EEPROM_HI = 0x0100               # 最高分在 24C128 中的保存地址

DIRS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
GHOST_HOME = (MAP_W // 2, MAP_H // 2)

# 倾斜控制：以进入 Play 时的静止姿态为基准，x 轴控左右、y 轴控上下（真板实测 y 轴方向相反，已翻转）
TILT_ON = 0.10          # 触发阈值 g（约 5.7°）
TILT_OFF = 0.06         # 释放阈值 g（约 3.4°，迟滞防抖）
TILT_LPF = 0.65         # 一阶低通系数
TILT_INTERVAL = 0.03    # I2C 采样间隔 秒
TILT_KEY_LOCK = 0.45    # 按键按下后屏蔽倾斜 秒


def _mirror(bmp):
    return tuple(row[::-1] for row in bmp)


def _rot_cw(bmp):
    n = len(bmp)
    return tuple("".join(bmp[n - 1 - c][r] for c in range(n)) for r in range(n))


# 7×7 像素精灵：手工字模，小屏比矢量扇形清晰得多
_PAC_R_OPEN = (
    ".#####.",
    "#######",
    "####...",
    "###....",
    "####...",
    "#######",
    ".#####.",
)
_PAC_R_CLOSE = (
    "..###..",
    ".#####.",
    "#######",
    "#######",
    "#######",
    ".#####.",
    "..###..",
)
PAC_BMP = {
    "right": (_PAC_R_OPEN, _PAC_R_CLOSE),
    "down": (_rot_cw(_PAC_R_OPEN), _rot_cw(_PAC_R_CLOSE)),
    "left": (_mirror(_PAC_R_OPEN), _mirror(_PAC_R_CLOSE)),
    "up": (_rot_cw(_rot_cw(_rot_cw(_PAC_R_OPEN))), _rot_cw(_rot_cw(_rot_cw(_PAC_R_CLOSE)))),
}
GHOST_BMP = (
    ("..###..", ".#####.", "#######", "##.#.##", "#######", "#######", "#.#.#.#"),
    ("..###..", ".#####.", "#######", "##.#.##", "#######", "#######", "##.#.##"),
)
GHOST_FRIGHT_BMP = (
    "..###..", ".#...#.", "#.....#", "#.....#", "#.....#", "#.....#", "#.#.#.#",
)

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
    "O": ("111", "101", "101", "101", "111"),
    "V": ("101", "101", "101", "101", "010"),
    "E": ("111", "100", "110", "100", "111"),
    "R": ("110", "101", "110", "101", "101"),
    "P": ("110", "101", "110", "100", "100"),
    "A": ("010", "101", "111", "101", "101"),
    "U": ("101", "101", "101", "101", "111"),
    "S": ("111", "100", "111", "001", "111"),
    "C": ("111", "100", "100", "100", "111"),
    "M": ("101", "111", "111", "101", "101"),
    "N": ("110", "101", "101", "101", "101"),
    "D": ("110", "101", "101", "101", "110"),
    "L": ("100", "100", "100", "100", "111"),
    "Y": ("101", "101", "010", "010", "010"),
    "H": ("101", "101", "111", "101", "101"),
    "I": ("111", "010", "010", "010", "111"),
    "T": ("111", "010", "010", "010", "010"),
    "W": ("101", "101", "111", "111", "101"),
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


def draw_bmp(d, bmp, cx: int, cy: int, value: int = 255) -> None:
    x0, y0 = round(cx) - len(bmp[0]) // 2, round(cy) - len(bmp) // 2
    for ry, row in enumerate(bmp):
        for rx, ch in enumerate(row):
            if ch == "#":
                d.point((x0 + rx, y0 + ry), fill=value)


def build_map(seed: int = 20261224):
    """走廊式迷宫（通道 1 格宽、墙 1 格厚）：奇数房间 DFS + 15% 内墙打环，保证豆子全可达。

    返回 (行字符串列表, 出生点, 豆子集合, 能量豆集合)。
    """
    rng = random.Random(seed)
    g = [["#"] * MAP_W for _ in range(MAP_H)]
    xs = list(range(1, MAP_W - 1, 2))   # 1,3,...,61
    ys = list(range(1, MAP_H - 1, 2))   # 1,3,...,29

    start = (xs[0], ys[0])
    seen = {start}
    stack = [start]
    g[start[1]][start[0]] = "."
    while stack:
        x, y = stack[-1]
        nbs = []
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx * 2, y + dy * 2
            if nx in xs and ny in ys and (nx, ny) not in seen:
                nbs.append((nx, ny, x + dx, y + dy))
        if not nbs:
            stack.pop()
            continue
        nx, ny, wx, wy = rng.choice(nbs)
        g[wy][wx] = g[ny][nx] = "."
        seen.add((nx, ny))
        stack.append((nx, ny))

    # 打通部分内墙形成环路，避免死胡同被幽灵堵死
    for y in range(2, MAP_H - 2, 2):
        for x in range(1, MAP_W - 1, 2):
            if rng.random() < 0.15:
                g[y][x] = "."
    for y in range(1, MAP_H - 1, 2):
        for x in range(2, MAP_W - 2, 2):
            if rng.random() < 0.15:
                g[y][x] = "."

    # 左右边缘中部传送隧道（整行贯通）
    for x in range(MAP_W):
        g[15][x] = "."

    # 中心鬼屋与出生点周围留开阔地
    for yy in range(13, 18):
        for xx in range(28, 36):
            g[yy][xx] = "."
    spawn = (31, 27)
    for yy in range(spawn[1] - 1, spawn[1] + 2):
        for xx in range(spawn[0] - 2, spawn[0] + 3):
            g[yy][xx] = "."

    dots, powers = set(), set()
    for y in range(1, MAP_H - 1):
        for x in range(1, MAP_W - 1):
            if g[y][x] != "#" and math.hypot(x - spawn[0], y - spawn[1]) >= 3:
                dots.add((x, y))

    for px, py in ((xs[0], ys[0]), (xs[-1], ys[0]), (xs[0], ys[-1]), (xs[-1], ys[-1])):
        dots.discard((px, py))
        powers.add((px, py))
    return ["".join(row) for row in g], spawn, dots, powers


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


class PacmanGame:
    def __init__(self, board, mute: bool = False):
        self.b = board
        self.mute = mute               # True 时同时禁止发声与震动
        self.grid, self.spawn, self.dots, self.powers = build_map()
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
        self.lives = 3
        self.level = 1
        self.over = False
        self.birdseye = False
        self.restart()

    def restart(self) -> None:
        self.grid, self.spawn, self.dots, self.powers = build_map()
        self.done_zones = set()
        self.level = 1
        self.blink = 0
        self.place_player()
        self.respawn_ghosts()

    def place_player(self) -> None:
        self.px = self.spawn[0] * CELL + CELL // 2
        self.py = self.spawn[1] * CELL + CELL // 2
        self.dir = "left"
        self.want = None
        self.invuln_until = time.time() + 1.5
        self.fright_until = 0.0

    def respawn_ghosts(self) -> None:
        hx, hy = GHOST_HOME
        self.ghosts = [(hx - 2, hy - 1), (hx + 2, hy - 1), (hx - 1, hy), (hx + 1, hy)]
        self.ghost_move_t = 0.0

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

    # ---------- 地图与寻路 ----------
    def tile(self, tx: int, ty: int) -> str:
        tx %= MAP_W
        if 0 <= ty < MAP_H:
            return self.grid[ty][tx]
        return "#"

    def can_go(self, tx: int, ty: int, d: str) -> bool:
        dx, dy = DIRS[d]
        ny = ty + dy
        if not (0 <= ny < MAP_H):
            return False
        return self.tile((tx + dx) % MAP_W, ny) != "#"

    def _bfs(self, start, targets=None) -> dict:
        """从 start 出发的距离场；targets 给定时提前到全部触达即停。"""
        dist = {start: 0}
        q = collections.deque([start])
        remaining = set(targets) if targets is not None else None
        while q:
            cur = q.popleft()
            if remaining is not None:
                remaining.discard(cur)
                if not remaining:
                    break
            x, y = cur
            for dx, dy in DIRS.values():
                nx, ny = (x + dx) % MAP_W, y + dy
                if 0 <= ny < MAP_H and (nx, ny) not in dist and self.tile(nx, ny) != "#":
                    dist[(nx, ny)] = dist[cur] + 1
                    q.append((nx, ny))
        return dist

    # ---------- 逻辑 ----------
    def update(self, dt: float, keys: dict, auto: bool = False) -> None:
        self.blink += 1
        now = time.time()

        if self.over or self.birdseye:
            return

        if auto:
            self.want = self._ai_dir()

        for name in ("up", "down", "left", "right"):
            if keys.get(name):
                self.want = name
                break

        tx, ty = int(self.px // CELL), int(self.py // CELL)
        cx, cy = tx * CELL + CELL // 2, ty * CELL + CELL // 2
        dx, dy = DIRS[self.dir]
        speed = 34 + 4 * self.level
        step = speed * dt

        if self.want and self.want != self.dir:
            wx, wy = DIRS[self.want]
            if (wx, wy) == (-dx, -dy):
                self.dir = self.want
                self.want = None
            elif abs(self.px - cx) <= 2 and abs(self.py - cy) <= 2 and self.can_go(tx, ty, self.want):
                self.px, self.py = float(cx), float(cy)
                self.dir = self.want
                self.want = None
        elif self.want == self.dir:
            self.want = None

        dx, dy = DIRS[self.dir]
        npx, npy = self.px + dx * step, self.py + dy * step
        look_x, look_y = npx + dx * 3, npy + dy * 3
        ltx, lty = int(look_x // CELL), int(look_y // CELL)
        if not (0 <= lty < MAP_H) or self.tile(ltx, lty) == "#":
            self.px, self.py = float(tx * CELL + CELL // 2), float(ty * CELL + CELL // 2)
        else:
            self.px, self.py = npx, npy

        world_w = MAP_W * CELL
        if self.px < 0:
            self.px += world_w
        elif self.px >= world_w:
            self.px -= world_w

        ptx, pty = int(self.px // CELL) % MAP_W, int(self.py // CELL)
        if (ptx, pty) in self.dots:
            self.dots.discard((ptx, pty))
            self.score += 10
            self._sfx(1700 + (self.blink % 2) * 250, 18)
        elif (ptx, pty) in self.powers:
            self.powers.discard((ptx, pty))
            self.score += 50
            self.fright_until = now + 8.0
            self._sfx(600, 120)
            self._vibrate(60)

        self._check_zones()
        if self.over:
            return

        fright = now < self.fright_until
        interval = max(0.11, 0.22 - 0.02 * (self.level - 1)) * (0.65 if fright else 1.0)
        self.ghost_move_t -= dt
        if self.ghost_move_t <= 0:
            self.ghost_move_t = interval
            field = self._bfs((ptx, pty))
            new_ghosts = []
            for gx, gy in self.ghosts:
                nbs = []
                for dx, dy in DIRS.values():
                    nx, ny = (gx + dx) % MAP_W, gy + dy
                    if 0 <= ny < MAP_H and self.tile(nx, ny) != "#":
                        nbs.append((nx, ny))
                if not nbs:
                    new_ghosts.append((gx, gy))
                    continue
                if fright:
                    gx2, gy2 = max(nbs, key=lambda p: field.get(p, 999) + random.random() * 2)
                else:
                    best = min(field.get(p, 999) for p in nbs)
                    gx2, gy2 = random.choice([p for p in nbs if field.get(p, 999) == best])
                new_ghosts.append((gx2, gy2))
            self.ghosts = new_ghosts

        if now < self.invuln_until:
            return
        for i, (gx, gy) in enumerate(self.ghosts):
            dist = math.hypot(self.px - (gx * CELL + CELL // 2), self.py - (gy * CELL + CELL // 2))
            if dist < 5:
                if fright:
                    self.score += 200
                    self._sfx(2200, 120)
                    self.ghosts[i] = GHOST_HOME
                else:
                    self.lives -= 1
                    self._vibrate(250)
                    self._sfx(300, 200)
                    if self.lives <= 0:
                        self.over = True
                        if self.score > self.hi:
                            self.hi = self.score
                            self._save_hi()
                    else:
                        self.place_player()
                break

    def _ai_dir(self) -> str:
        """自动试玩：朝最近的豆子走，避开离幽灵太近的格子。"""
        ptx, pty = int(self.px // CELL) % MAP_W, int(self.py // CELL)
        ghost_set = set(self.ghosts)
        targets = self.powers or self.dots
        if not targets:
            return self.dir
        # 取曼哈顿距离最近的几个目标做 BFS
        near = sorted(targets, key=lambda p: abs(p[0] - ptx) + abs(p[1] - pty))[:3]
        dist = self._bfs((ptx, pty), near)
        best_d, best_cost = self.dir, 1e9
        for name, (dx, dy) in DIRS.items():
            nx, ny = (ptx + dx) % MAP_W, pty + dy
            if not (0 <= ny < MAP_H) or self.tile(nx, ny) == "#":
                continue
            cost = dist.get((nx, ny), 400)
            gdist = min(abs(nx - gx) + abs(ny - gy) for gx, gy in ghost_set)
            if gdist <= 3 and not (time.time() < self.fright_until):
                cost += (4 - gdist) * 25
            if (nx, ny) in targets:
                cost -= 4
            if name != self.dir:
                cost += 1.5
            if cost < best_cost:
                best_cost, best_d = cost, name
        return best_d

    def _check_zones(self) -> None:
        if not self.dots and not self.powers:
            self.level += 1
            self.score += 1000
            self._sfx(2600, 150)
            self.place_player()
            self.respawn_ghosts()
            return
        for z in range(len(ZONES)):
            if z in self.done_zones:
                continue
            x0, y0, x1, y1 = ZONES[z]
            left = sum(1 for x, y in self.dots if x0 <= x < x1 and y0 <= y < y1)
            left += sum(1 for x, y in self.powers if x0 <= x < x1 and y0 <= y < y1)
            if left == 0:
                self.done_zones.add(z)
                self.score += 300
                self.level += 1
                self._sfx(2400, 120)
                self._vibrate(80)

    # ---------- 绘制 ----------
    def camera(self):
        world_w, world_h = MAP_W * CELL, MAP_H * CELL
        view_w, view_h = WIN_W * CELL, WIN_H * CELL
        # 窗口按整格步进：不跟动时只有角色/豆子变化，SDK 只重发少数几页，实测帧率更高
        cx = max(0, min(round((self.px - view_w / 2) / CELL) * CELL, world_w - view_w))
        cy = max(0, min(round((self.py - view_h / 2) / CELL) * CELL, world_h - view_h))
        return cx, cy

    def draw(self) -> None:
        o = self.b.oled
        o.clear()
        if self.birdseye:
            self._draw_birdseye(o.draw)
        else:
            self._draw_world(o.draw)
            self._draw_hud(o.draw)
            if self.over:
                self._draw_over(o.draw)
        o.show()

    def _draw_menu(self, d, choice: int) -> None:
        """启动界面：标题、三选一、EEPROM 最高分。"""
        draw_font(d, "PACMAN", 40, 4, scale=2)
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
        for z in range(4):
            x = 68 + z * 7
            if z in self.done_zones:
                d.rectangle((x, 2, x + 4, 6), fill=255)
            else:
                d.rectangle((x, 2, x + 4, 6), outline=255)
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
        for ty in range(y0 - 1, y0 + WIN_H + 2):
            for tx in range(x0 - 1, x0 + WIN_W + 2):
                sx = OX + tx * CELL - cx
                sy = OY + ty * CELL - cy
                if sx + CELL < OX or sx >= OX + WIN_W * CELL or sy + CELL < OY or sy >= OY + WIN_H * CELL:
                    continue
                ch = self.grid[ty][tx % MAP_W] if 0 <= ty < MAP_H else "#"
                if ch == "#":
                    d.rectangle((sx, sy, sx + CELL - 1, sy + CELL - 1), fill=255)
                elif (tx % MAP_W, ty) in self.dots:
                    d.rectangle((sx + 2, sy + 2, sx + 3, sy + 3), fill=255)
                elif (tx % MAP_W, ty) in self.powers and (self.blink // 3) % 2 == 0:
                    d.rectangle((sx + 1, sy + 1, sx + 4, sy + 4), fill=255)

        fright = time.time() < self.fright_until
        for gx, gy in self.ghosts:
            gx_px = gx * CELL + CELL // 2 - cx + OX
            gy_px = gy * CELL + CELL // 2 - cy + OY
            if not (OX - 4 <= gx_px <= OX + WIN_W * CELL + 4 and OY <= gy_px <= OY + WIN_H * CELL):
                continue
            self._sprite_ghost(d, gx_px, gy_px, fright)

        px = round(self.px - cx + OX)
        py = round(self.py - cy + OY)
        self._sprite_pacman(d, px, py)

    def _sprite_pacman(self, d, px: float, py: float) -> None:
        px, py = round(px), round(py)
        d.rectangle((px - 4, py - 4, px + 4, py + 4), fill=0)
        bmp = PAC_BMP.get(self.dir, PAC_BMP["right"])[(self.blink // 3) % 2]
        draw_bmp(d, bmp, px, py)

    def _sprite_ghost(self, d, x: float, y: float, fright: bool) -> None:
        x, y = round(x), round(y)
        d.rectangle((x - 4, y - 4, x + 4, y + 4), fill=0)
        if fright:
            bmp = GHOST_FRIGHT_BMP if (self.blink // 4) % 2 == 0 else GHOST_BMP[self.blink % 2]
        else:
            bmp = GHOST_BMP[(self.blink // 3) % 2]
        draw_bmp(d, bmp, x, y)

    def _draw_birdseye(self, d) -> None:
        for y in range(MAP_H):
            for x in range(MAP_W):
                if self.grid[y][x] == "#":
                    d.rectangle((x * 2, y * 2, x * 2 + 1, y * 2 + 1), fill=255)
                elif (x, y) in self.dots:
                    d.point((x * 2, y * 2 + 1), fill=255)
        for x, y in self.powers:
            d.rectangle((x * 2, y * 2, x * 2 + 1, y * 2 + 1), fill=255)
        for gx, gy in self.ghosts:
            d.point((gx * 2, gy * 2), fill=255)
        ptx, pty = int(self.px // CELL) % MAP_W, int(self.py // CELL)
        d.rectangle((ptx * 2 - 3, pty * 2 - 3, ptx * 2 + 4, pty * 2 + 4), fill=0)
        d.rectangle((ptx * 2 - 2, pty * 2 - 2, ptx * 2 + 3, pty * 2 + 3), outline=255)
        d.rectangle((ptx * 2 - 1, pty * 2 - 1, ptx * 2 + 1, pty * 2 + 1), fill=255)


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
        time.sleep(0.2)                    # 开串口后先静默，避开固件 30ms 重同步窗口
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
    """切波特率并确认收到 OK（固件先回 OK 再切速）；失败时保持线路安静后重试，最终仍失败则抛错。"""
    import serial

    last_buf = b""
    for _ in range(5):
        s = serial.Serial(port, cur_baud, timeout=0.5)
        try:
            time.sleep(0.25)               # 开串口后先静默，避开固件 30ms 重同步窗口
            s.reset_input_buffer()
            s.write(b"BAUD %d\n" % new_baud)
            buf = bytearray()
            deadline = time.monotonic() + 0.8
            while time.monotonic() < deadline and b"\n" not in buf:
                buf += _select_read(s, 256, deadline)
            last_buf = bytes(buf)
            if b"OK" in buf[:6]:
                time.sleep(0.45)           # 固件回 OK 后才切速，等切稳再关
        finally:
            s.close()
        if b"OK" in last_buf[:6]:
            time.sleep(0.2)
            return
        time.sleep(0.3)                    # 失败时给足线路安静时间让固件退出重同步
    raise RuntimeError(f"BAUD 切到 {new_baud} 失败，最后收到: {last_buf!r}")


class FastLink(SerialLink):
    """固定串口 timeout 的链路：用 select + os.read 收字节，绝不动态改 pyserial 的 timeout 属性。

    pyserial 每次修改 timeout 都会触发 termios 端口重配；SDK 默认 read_line 在写完数据后马上改 timeout，
    会把仍在发送缓冲里的字节截成错帧（460800 下表现为 ERR 7 rx fault / 应答撕裂）。
    """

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
        time.sleep(0.15)           # 开串口后保持线路安静，避免首次字节触发固件重同步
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


def export_shots(game: PacmanGame, folder: str) -> None:
    os.makedirs(folder, exist_ok=True)

    def snap(name):
        game.draw()
        blue_preview(game.b.oled.screen.to_image()).save(os.path.join(folder, name))

    # 1. 跟随窗口
    game.birdseye, game.over = False, False
    game.score, game.done_zones = 320, {3}
    game.px, game.py, game.dir, game.blink = 27 * CELL + 3, 15 * CELL + 3, "right", 1
    game.ghosts = [(22, 15), (31, 15), (34, 15), (37, 15)]
    snap("21-01_follow_window.png")

    # 2. 边界钳制（左上角）
    game.done_zones, game.score = set(), 410
    game.ghosts = [(12, 3), (15, 3), (18, 5), (21, 5)]
    game.px, game.py, game.dir = 1 * CELL + 3, 1 * CELL + 3, "right"
    snap("21-02_edge_boundary.png")

    # 3. 能量豆反吃
    game.px, game.py = 31 * CELL + 3, 15 * CELL + 3
    game.fright_until = time.time() + 8
    game.score = 860
    game.ghosts = [(25, 15), (28, 15), (34, 15), (37, 15)]
    snap("21-03_power_mode.png")

    # 4. 全图鸟瞰
    game.fright_until, game.birdseye = 0, True
    snap("21-04_birdseye.png")

    # 5. 启动界面（PLAY 选中）
    game.birdseye = False
    game.hi = 350
    o = game.b.oled
    o.clear()
    game._draw_menu(o.draw, 0)
    blue_preview(o.screen.to_image()).save(os.path.join(folder, "21-08_start_menu.png"))


def main() -> None:
    ap = argparse.ArgumentParser(description="AI 米卡吃豆人（64×32 大地图 + 跟随窗口）")
    ap.add_argument("--port", help="串口路径，默认自动发现")
    ap.add_argument("--baud", type=int, default=460800, help="运行波特率（默认 460800，退出自动恢复 115200）")
    ap.add_argument("--mute", "--no-sound", dest="mute", action="store_true",
                    help="静音模式：同时关闭所有声音与震动")
    ap.add_argument("--demo", action="store_true", help="跳过启动界面，直接进入自动演示")
    ap.add_argument("--sim", action="store_true", help="使用模拟器，不连真板")
    ap.add_argument("--shots", help="导出 5 张蓝光模拟预览图到指定目录后退出")
    args = ap.parse_args()

    # 退出信号统一转成 KeyboardInterrupt，保证 finally 把波特率恢复回 115200
    def _on_sig(signum, frame):
        raise KeyboardInterrupt()
    signal.signal(signal.SIGTERM, _on_sig)
    signal.signal(signal.SIGINT, _on_sig)

    b, _run_baud = open_game_board(args.port, args.baud, args.sim)
    game = PacmanGame(b, mute=args.mute)
    tilt = None                      # 选中 PLAY WITH IMU 后才创建
    try:
        if args.shots:
            export_shots(game, args.shots)
            print("已导出 5 张预览图到", args.shots)
            return
        tip = ("自动演示：AN3 返回启动界面，方向键接管，Ctrl+C 退出" if args.demo else
               "上下选 Play / Play with IMU / Demo，OK 确认；Play 中 AN3 切全图预览，Ctrl+C 退出")
        print("吃豆人开始：" + tip + ("（已静音）" if args.mute else ""))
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
