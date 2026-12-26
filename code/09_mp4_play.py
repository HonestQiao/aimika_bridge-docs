"""第 9 篇扩展：把任意 mp4 的画质与声音一起送到 AI 米卡。

画面：ffmpeg 抽帧 → 128×64 1-bit → 460800 高速推 OLED（OLEDFRAME）。
声音：ffmpeg 抽音轨 → 短时 FFT 提主旋律 → 量化成固件 MELODY 音符表，
      由板子 SP1 蜂鸣器或 SP2 扬声器自主播放，与推帧并行。

固件音符表：每音符 4 字节 = uint16 频率 Hz（0=休止）+ uint16 时长 ms，小端，
每段最多 256 音符；新 MELODY 会打断上一段，所以按 2.5 秒分段、等上一段播完再发。

用法：
    python3 code/09_mp4_play.py --dry-run assets/bad_apple_preview.mp4
    python3 code/09_mp4_play.py assets/bad_apple_preview.mp4
    python3 code/09_mp4_play.py --dev 1 "/path/to/视频.mp4"      # 低音更完整（蜂鸣器 30Hz 起）
    python3 code/09_mp4_play.py --seconds 15 --fps 12 视频.mp4    # 只播前 15 秒
    python3 code/09_mp4_play.py --no-audio 视频.mp4               # 只播画面

依赖：ffmpeg、numpy、Pillow、pyserial（SDK 虚拟环境即可）。
"""
from __future__ import annotations

import argparse
import math
import os
import struct
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "sdk" / "src"))
from aimika_bridge.consts import OLED_HEIGHT, OLED_WIDTH  # noqa: E402
from aimika_bridge.render import frame_to_image, pack  # noqa: E402

W, H = OLED_WIDTH, OLED_HEIGHT
FRAME_BYTES = 1024
SAMPLE_RATE = 22050
FFT_N = 1024
HOP = 512
BLOCK_SEC = 2.5
MAX_NOTES = 200          # 固件上限 256，留余量
OVERDUE_SEC = 0.35       # 画面落后超过此值即跳帧，保证声画同步


def video_frames(path: str, fps: int, seconds: float | None, threshold: int):
    """按 fps 抽帧并打包成 1024 字节页格式，产出 (时间秒, 帧数据)。"""
    cmd = ["ffmpeg", "-v", "error", "-i", path, "-an",
           "-vf", f"fps={fps},scale={W}:{H}:flags=area,format=gray"]
    if seconds is not None:
        cmd += ["-t", f"{seconds:.3f}"]
    cmd += ["-f", "rawvideo", "-pix_fmt", "gray", "-"]
    raw = subprocess.run(cmd, check=True, capture_output=True).stdout
    size = W * H
    n = len(raw) // size
    return [(i / fps, pack(bytes((255 if v >= threshold else 0) for v in raw[i * size:(i + 1) * size])))
            for i in range(n)]


def audio_pcm(path: str, seconds: float | None) -> np.ndarray:
    """抽单声道 f32le PCM，22050 Hz。"""
    cmd = ["ffmpeg", "-v", "error", "-i", path, "-vn",
           "-ac", "1", "-ar", str(SAMPLE_RATE), "-f", "f32le"]
    if seconds is not None:
        cmd += ["-t", f"{seconds:.3f}"]
    cmd += ["-"]
    raw = subprocess.run(cmd, check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype="<f4")


def _midi_to_hz(midi: int) -> float:
    return 440.0 * (2.0 ** ((midi - 69) / 12.0))


def _hz_to_midi(hz: float) -> int:
    return int(round(69.0 + 12.0 * math.log2(hz / 440.0)))


def pcm_to_notes(pcm: np.ndarray, dev: int, min_gain: float):
    """短时 FFT 提主频 → 半音量化 → 合并连续同音高，返回 [(hz, ms), ...]。"""
    if len(pcm) < FFT_N:
        return []
    win = np.hanning(FFT_N)
    rms_all = float(np.sqrt(np.mean(pcm ** 2)))
    floor = max(0.005, rms_all * min_gain)
    lo_hz = 30 if dev == 1 else 490
    freqs = np.fft.rfftfreq(FFT_N, 1.0 / SAMPLE_RATE)
    lo_bin = max(1, int(lo_hz / (SAMPLE_RATE / FFT_N)))
    hi_bin = min(len(freqs) - 2, int(10000 / (SAMPLE_RATE / FFT_N)))

    raw = []
    for start in range(0, len(pcm) - FFT_N, HOP):
        seg = pcm[start:start + FFT_N]
        if float(np.sqrt(np.mean(seg ** 2))) < floor:
            raw.append((0, 0))                       # 休止
            continue
        spec = np.abs(np.fft.rfft(seg * win))
        k = lo_bin + int(np.argmax(spec[lo_bin:hi_bin + 1]))
        # 抛物线插值细化峰值
        a, b, c = spec[k - 1], spec[k], spec[k + 1]
        denom = a - 2 * b + c
        delta = 0.5 * (a - c) / denom if abs(denom) > 1e-9 else 0.0
        f = freqs[k] + delta * (SAMPLE_RATE / FFT_N)
        midi = _hz_to_midi(max(lo_hz, min(10000.0, f)))
        raw.append((midi, int(round(HOP * 1000.0 / SAMPLE_RATE))))

    notes = []
    for midi, ms in raw:
        if notes and notes[-1][0] == midi:
            prev_hz, prev_ms = notes[-1]
            notes[-1] = (prev_hz, prev_ms + ms)
        else:
            hz = 0 if midi == 0 else int(round(_midi_to_hz(midi)))
            notes.append((hz, ms))
    return [(hz, max(15, min(ms, 65535))) for hz, ms in notes if ms >= 15]


def note_bytes(notes) -> bytes:
    return b"".join(struct.pack("<HH", hz & 0xFFFF, ms & 0xFFFF) for hz, ms in notes)


def split_blocks(notes, block_sec: float = BLOCK_SEC, max_notes: int = MAX_NOTES):
    """按时间切成若干段，每段 ≤2.5s 且 ≤200 音符，返回 [(结束秒, 音符表字节, 音符数)]。"""
    blocks, cur, acc = [], [], 0
    for hz, ms in notes:
        if cur and (acc + ms > block_sec * 1000 or len(cur) >= max_notes):
            blocks.append((acc / 1000.0, note_bytes(cur), len(cur)))
            cur, acc = [], 0
        cur.append((hz, ms))
        acc += ms
    if cur:
        blocks.append((acc / 1000.0, note_bytes(cur), len(cur)))
    return blocks


def _open_serial(port: str, baud: int, timeout: float = 2.0):
    import serial
    return serial.Serial(port, baudrate=baud, timeout=timeout, write_timeout=30.0)


def _drain_ok(ser, limit: float = 2.0) -> str:
    """读到一行应答全文；超时返回空串。"""
    deadline = time.monotonic() + limit
    buf = bytearray()
    while time.monotonic() < deadline:
        ch = ser.read(1)
        if not ch:
            continue
        buf += ch
        if ch == b"\n":
            return bytes(buf).decode("ascii", "replace").strip()
    return ""


def _send(ser, line: bytes, payload: bytes = b"", expect_ok: bool = True) -> str:
    ser.write(line + payload)
    r = _drain_ok(ser)
    if expect_ok and not (r == "OK" or r.startswith("OK ")):
        raise RuntimeError(f"命令 {line.strip()!r} 未收到 OK：{r!r}")
    return r


def play(frames, blocks, args) -> None:
    """460800 单串口：音频段播完即发下一段，画面按 wall clock 独立推进。

    两者共用起点 t0，但不再互相等待整段：音频取决于固件 MELODY 播放进度，
    画面取决于视频时间戳；每轮循环先查音频、再推一帧，单次阻塞 ≤ 一帧时间。
    """
    ser = _open_serial(args.port, 115200, timeout=0.5)
    try:
        time.sleep(0.2)
        ser.reset_input_buffer()
        _send(ser, b"BAUD %d\n" % args.baud)
        time.sleep(0.4)
    finally:
        ser.close()

    ser = _open_serial(args.port, args.baud, timeout=2.0)
    t0 = time.monotonic()
    fi = bi = 0
    sent = skipped = 0
    audio_active = False
    next_poll = 0.0
    n_frames, n_blocks = len(frames), len(blocks)
    try:
        time.sleep(0.2)
        ser.reset_input_buffer()
        while True:
            now = time.monotonic()
            # 音频优先：上一段播完立刻发下一段，绝不因画面进度延后
            if args.audio and now >= next_poll and (bi < n_blocks or audio_active):
                if not audio_active:
                    dur, notes, count = blocks[bi]
                    _send(ser, b"MELODY %d *%d\n" % (args.dev, len(notes)), notes)
                    audio_active = True
                    bi += 1
                    next_poll = now + 0.15
                    print(f"旋律段 {bi}/{n_blocks}：{count} 音符 / {dur:.2f}s，画面 {sent} 帧", flush=True)
                else:
                    r = _send(ser, b"MELODY\n", expect_ok=False)
                    if r.startswith("OK done=1"):
                        audio_active = False
                        next_poll = now
                    else:
                        next_poll = now + 0.06
            # 画面按视频时间戳独立推进，落后过多即跳帧
            if args.video and fi < n_frames:
                ft, frame = frames[fi]
                target = t0 + ft
                if now > target + OVERDUE_SEC:
                    skipped += 1
                    fi += 1
                    continue
                if target > now:
                    time.sleep(min(0.01, target - now))
                    continue
                _send(ser, b"OLEDFRAME *%d\n" % FRAME_BYTES, frame)
                sent += 1
                fi += 1
                continue
            if (not args.video or fi >= n_frames) and (
                    not args.audio or (bi >= n_blocks and not audio_active)):
                break
            time.sleep(0.005)
    finally:
        try:
            _send(ser, b"TONE 0\n", expect_ok=False)
            _send(ser, b"OLEDCLR\n", expect_ok=False)
            _send(ser, b"BAUD 115200\n", expect_ok=False)
            time.sleep(0.3)
        except Exception:
            pass
        ser.close()
    print(f"完成：{sent} 帧、{len(blocks)} 段旋律、跳过 {skipped} 帧", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description="mp4 声画同步送到 AI 米卡（画面 OLED + 板子旋律）")
    ap.add_argument("mp4", help="mp4 文件路径")
    ap.add_argument("--port", default=None, help="串口；默认自动发现板载 MCP2221")
    ap.add_argument("--baud", type=int, default=460800, help="播放波特率，默认 460800")
    ap.add_argument("--fps", type=int, default=12, help="抽帧率，默认 12（460800 下约 14fps 可跟上）")
    ap.add_argument("--dev", type=int, choices=(1, 2), default=2,
                    help="发声器件：1=蜂鸣器 SP1（30Hz 起，低音完整），2=扬声器 SP2（默认，490Hz 起）")
    ap.add_argument("--threshold", type=int, default=100, help="画面二值化阈值 0–255，默认 100")
    ap.add_argument("--min-gain", type=float, default=0.08, help="音符提取最低能量（相对全局 RMS），默认 0.08")
    ap.add_argument("--seconds", type=float, default=None, help="只处理前 N 秒")
    ap.add_argument("--no-audio", dest="audio", action="store_false", help="只播画面")
    ap.add_argument("--no-video", dest="video", action="store_false", help="只播声音")
    ap.add_argument("--dry-run", action="store_true", help="只抽帧与生成音符表，不连串口、不发声")
    ap.add_argument("--preview", default=None, help="把首帧另存为 PNG 预览（不旋转）")
    args = ap.parse_args()
    if not Path(args.mp4).is_file():
        ap.error(f"找不到 mp4：{args.mp4}")
    if not args.audio and not args.video:
        ap.error("--no-audio 与 --no-video 不能同时使用")

    t0 = time.monotonic()
    frames = video_frames(args.mp4, args.fps, args.seconds, args.threshold) if args.video else []
    notes = pcm_to_notes(audio_pcm(args.mp4, args.seconds), args.dev, args.min_gain) if args.audio else []
    blocks = split_blocks(notes)
    print(f"素材：{args.mp4}")
    print(f"画面：{len(frames)} 帧 @ {args.fps}fps（{len(frames) / args.fps:.2f}s）")
    print(f"声音：{len(notes)} 音符 / {len(blocks)} 段，SP{args.dev}，总时长 "
          f"{sum(n[1] for n in notes) / 1000:.2f}s")
    print(f"准备耗时：{time.monotonic() - t0:.2f}s")
    if args.preview and frames:
        frame_to_image(frames[0][1]).save(args.preview)
        print(f"首帧预览：{args.preview}")
    if args.dry_run:
        print("dry-run：未连接串口、未发声")
        return

    if args.port is None:
        from aimika_bridge.transport import find_aimika_bridge_port
        args.port = find_aimika_bridge_port()
        if not args.port:
            ap.error("没有找到 AI 米卡串口，请用 --port 指定")
    play(frames, blocks, args)


if __name__ == "__main__":
    main()
