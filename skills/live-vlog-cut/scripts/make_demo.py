#!/usr/bin/env python3
"""生成内置演示素材：6 张示意「现场照片」、2 段示意视频、1 首 120 拍/分的合成鼓点配乐。

全部由代码画出来（Pillow 画图、ffmpeg 生成视频、标准库合成音频），没有真人、没有第三方版权。
用法：python3 scripts/make_demo.py [--overwrite]   然后按 README 跑 examples/demo/project.json
只写 examples/demo/media/：先生成到同级的独占临时目录，再整体换上；已有素材时要 --overwrite 才重新生成。
"""

from __future__ import annotations

from array import array
from pathlib import Path
import argparse
import math
import os
import random
import subprocess
import sys
import wave

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import safe_io  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
MEDIA = ROOT / 'examples' / 'demo' / 'media'
FONT_BOLD = ROOT / 'assets' / 'fonts' / 'NotoSansCJKsc-Bold.otf'

if sys.platform == 'darwin':
    for p in ('/opt/homebrew/bin', '/usr/local/bin'):
        if Path(p).is_dir() and p not in os.environ.get('PATH', '').split(os.pathsep):
            os.environ['PATH'] = p + os.pathsep + os.environ.get('PATH', '')

# 每张图的底色和人物颜色（只是示意，不代表任何真实场景）
PALETTES = [
    ('#1E3A5F', '#F2C14E', '#3D6B99'),
    ('#3B2F4A', '#FF8A5B', '#6B5B8A'),
    ('#14463A', '#F2C14E', '#2E7D67'),
    ('#4A3524', '#FFD27F', '#8A6A4A'),
    ('#233041', '#7FD1FF', '#46607F'),
    ('#3A1F2B', '#FFB0A0', '#7A4A5B'),
]


def label_font(size: int):
    try:
        return ImageFont.truetype(str(FONT_BOLD), size)
    except OSError:
        return ImageFont.load_default()


def gradient(w: int, h: int, top: str, bottom: str) -> Image.Image:
    t = tuple(int(top[i:i + 2], 16) for i in (1, 3, 5))
    b = tuple(int(bottom[i:i + 2], 16) for i in (1, 3, 5))
    im = Image.new('RGB', (w, h))
    d = ImageDraw.Draw(im)
    for y in range(h):
        k = y / max(1, h - 1)
        d.line([(0, y), (w, y)], fill=tuple(int(t[c] + (b[c] - t[c]) * k) for c in range(3)))
    return im


def scene(idx: int, dst: Path, w: int = 1600, h: int = 1200) -> None:
    """一张示意现场：渐变墙面、一块亮屏、一张长桌和几位剪影。"""
    bg, accent, people = PALETTES[idx % len(PALETTES)]
    rnd = random.Random(idx)
    im = gradient(w, h, bg, '#0B0F16')
    d = ImageDraw.Draw(im)
    sx = rnd.randint(int(w * 0.15), int(w * 0.45))
    d.rounded_rectangle((sx, int(h * 0.12), sx + int(w * 0.42), int(h * 0.45)), radius=18,
                        fill='#0D1522', outline=accent, width=8)
    for k in range(4):
        y = int(h * 0.18) + k * int(h * 0.06)
        d.rounded_rectangle((sx + 40, y, sx + 40 + rnd.randint(int(w * 0.12), int(w * 0.32)), y + int(h * 0.025)),
                            radius=8, fill=accent if k == 0 else '#33415C')
    d.rectangle((0, int(h * 0.72), w, h), fill='#1A1F29')
    n = rnd.randint(4, 6)
    for i in range(n):
        x = int(w * (0.08 + i * 0.84 / n)) + rnd.randint(-20, 20)
        r = int(h * 0.07)
        col = people if i % 2 == 0 else accent
        d.ellipse((x, int(h * 0.50), x + 2 * r, int(h * 0.50) + 2 * r), fill=col)
        d.rounded_rectangle((x - 20, int(h * 0.50) + 2 * r + 10, x + 2 * r + 20, h), radius=50, fill=col)
    d.text((40, 30), f'DEMO SCENE {idx + 1}', font=label_font(36), fill='#C8D0DC')
    im.save(dst, quality=92)


def clip(dst: Path, color: str, accent: str, w: int, h: int, dur: float) -> None:
    """一段示意视频：底色上一个亮块来回移动，保证每帧都在变。"""
    subprocess.run([
        'ffmpeg', '-v', 'error', '-y',
        '-f', 'lavfi', '-i', f'color=c={color}:s={w}x{h}:r=30:d={dur}',
        '-f', 'lavfi', '-i', f'color=c={accent}:s={w // 4}x{h // 4}:r=30:d={dur}',
        '-filter_complex',
        f"[0:v][1:v]overlay=x='(W-w)/2+(W-w)/2*sin(t*2.2)':y='(H-h)/2+(H-h)/3*cos(t*1.7)'[v]",
        '-map', '[v]', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-t', str(dur), str(dst),
    ], check=True)


def beat_track(dst: Path, bpm: float = 120.0, dur: float = 16.0, sr: int = 44100) -> None:
    """合成一首鼓点清楚的配乐：每拍底鼓、反拍镲、四拍一换的和弦铺底。"""
    n = int(dur * sr)
    spb = 60.0 / bpm
    out = array('h', [0]) * n
    chords = [(220.0, 277.18, 329.63), (196.0, 246.94, 293.66), (174.61, 220.0, 261.63), (196.0, 246.94, 293.66)]
    rnd = random.Random(7)
    for i in range(n):
        t = i / sr
        beat = t / spb
        k = beat - math.floor(beat)
        tb = k * spb
        # 底鼓：频率从 120Hz 滑到 50Hz，快速衰减
        kick = math.sin(2 * math.pi * (50 + 70 * math.exp(-tb * 30)) * tb) * math.exp(-tb * 9)
        # 反拍镲：噪声短促衰减
        th = tb - spb / 2
        hat = (rnd.random() * 2 - 1) * math.exp(-th * 60) * 0.35 if th >= 0 else 0.0
        ch = chords[int(beat // 4) % len(chords)]
        pad = sum(math.sin(2 * math.pi * f * t) for f in ch) / 3 * 0.18
        fade = min(1.0, t / 0.05, (dur - t) / 0.5)
        v = (0.8 * kick + hat + pad) * fade
        out[i] = int(max(-1.0, min(1.0, v * 0.7)) * 32767)
    with wave.open(str(dst), 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(out.tobytes())


def main() -> None:
    ap = argparse.ArgumentParser(description='生成内置演示素材')
    ap.add_argument('--overwrite', action='store_true', help='已有演示素材时重新生成并替换')
    args = ap.parse_args()

    demo_dir = safe_io.assert_inside(MEDIA.parent, ROOT, '演示目录')
    if not demo_dir.is_dir():
        raise SystemExit(f'找不到演示目录：{demo_dir}')
    media = safe_io.assert_inside(MEDIA, demo_dir, '演示素材目录')
    if media.exists() and not args.overwrite:
        print(f'演示素材已存在：{media}（要重新生成请加 --overwrite）')
        return
    stage = safe_io.new_stage_dir(demo_dir, '.media-')
    try:
        for i in range(6):
            portrait = i in (1, 4)
            scene(i, stage / f'scene_{i + 1}.jpg', *((1080, 1440) if portrait else (1600, 1200)))
        clip(stage / 'clip_a.mp4', '0x14463A', '0xF2C14E', 1280, 720, 6.0)
        clip(stage / 'clip_b.mp4', '0x233041', '0x7FD1FF', 720, 1280, 6.0)
        beat_track(stage / 'demo_beat.wav')
        os.chmod(stage, 0o755)
        safe_io.publish_dir(stage, media, args.overwrite)
    finally:
        safe_io.remove_stage(stage, demo_dir)
    print(f'✓ 演示素材已生成：{media}')
    print('下一步：npm run cli -- build --project examples/demo/project.json --out outputs/demo --name demo-v1.mp4')


if __name__ == '__main__':
    main()
