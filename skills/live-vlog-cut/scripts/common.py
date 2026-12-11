#!/usr/bin/env python3
"""共用小工具：ffprobe 读尺寸和时长、HEIC 照片读取、打码。prepare.py 调用；路径检查在 safe_io.py。"""

from __future__ import annotations

from pathlib import Path
import json
import os
import subprocess
import sys

from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]

if sys.platform == 'darwin':
    for p in ('/opt/homebrew/bin', '/usr/local/bin'):
        if Path(p).is_dir() and p not in os.environ.get('PATH', '').split(os.pathsep):
            os.environ['PATH'] = p + os.pathsep + os.environ.get('PATH', '')

FPS = 30
W, H = 1080, 1920
IMG_EXT = {'.jpg', '.jpeg', '.png', '.webp', '.heic'}

def run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, check=True, capture_output=True, text=True)


def video_rotation(stream: dict) -> int:
    """读视频流里的旋转标记（手机拍摄常见 ±90°），没有就返回 0。"""
    for sd in stream.get('side_data_list') or []:
        if 'rotation' in sd:
            return int(float(sd['rotation']))
    rot = (stream.get('tags') or {}).get('rotate')
    return int(float(rot)) if rot else 0


def ffprobe_wh(p: Path, autorotate: bool = True) -> tuple[int, int]:
    """返回 ffmpeg 抽帧后实际得到的画面尺寸。
    手机竖拍视频常存成 1920×1080 再带一个 ±90° 旋转标记，ffmpeg 抽帧时会自动转正，
    所以这里按旋转标记交换宽高，裁切窗才和抽出来的帧对得上。autorotate=False 时按原始方向。"""
    info = json.loads(run([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0',
        '-show_entries', 'stream=width,height:stream_side_data=rotation:stream_tags=rotate',
        '-of', 'json', str(p),
    ]).stdout or '{}')
    streams = info.get('streams') or []
    if not streams or not streams[0].get('width') or not streams[0].get('height'):
        raise SystemExit(f'读不到视频画面尺寸：{p}')
    w, h = int(streams[0]['width']), int(streams[0]['height'])
    if autorotate and video_rotation(streams[0]) % 180 != 0:
        w, h = h, w
    return w, h


def ffprobe_duration(p: Path) -> float:
    out = run([
        'ffprobe', '-v', 'error', '-show_entries', 'format=duration',
        '-of', 'csv=p=0', str(p),
    ]).stdout.strip()
    return float(out)



def open_image_rgb(src: Path, cache_dir: Path, name_stem: str) -> Image.Image:
    """cache_dir 是本次运行独占的临时目录，HEIC 转出的 JPG 放这里。"""
    if src.suffix.lower() == '.heic':
        if sys.platform != 'darwin':
            raise SystemExit(f'非 macOS 系统请先将 HEIC 转为 JPG/PNG：{src}')
        tmp_jpg = cache_dir / f'{name_stem}_heic.jpg'
        if not tmp_jpg.exists():
            run(['sips', '-s', 'format', 'jpeg', str(src), '--out', str(tmp_jpg)])
        return Image.open(tmp_jpg).convert('RGB')
    return Image.open(src).convert('RGB')


def apply_blurs(im: Image.Image, blurs: list[list[int]]) -> Image.Image:
    if not blurs:
        return im
    out = im.copy()
    sw, sh = out.size
    for b in blurs:
        x0 = max(0, min(sw, int(b[0])))
        y0 = max(0, min(sh, int(b[1])))
        x1 = max(x0, min(sw, int(b[2])))
        y1 = max(y0, min(sh, int(b[3])))
        if x1 > x0 and y1 > y0:
            patch = out.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(18))
            out.paste(patch, (x0, y0))
    return out

