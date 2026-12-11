#!/usr/bin/env python3
"""素材总览：用户只给一个文件夹时，先把里面的口播、字幕、花絮视频和照片认出来，
并给每条花絮视频出一张带秒数的接触表，方便 AI 看画面挑片段、定起止秒。

用法：
    python3 scripts/peek.py <素材文件夹> [--out <输出文件夹>] [--frames 8] [--overwrite]

输出：
    <输出文件夹>/素材总览.md        文件清单＋角色猜测（口播 / 字幕 / 花絮 / 照片）
    <输出文件夹>/sheets/*.jpg       每条视频一张接触表，照片合成一张缩略图总表
只读素材，不改动原文件；文件夹里的软链接不跟随、不读取，单独列出。
输出只写进本 Skill 的 outputs/ 下面：先写进本次独占的临时目录，做完整体发布；
不写 --out 时自动用一个新文件夹名，写了 --out 且已有旧总览时要 --overwrite 才替换。
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
import safe_io  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FONT = ROOT / 'assets' / 'fonts' / 'NotoSansCJKsc-Bold.otf'
VIDEO_EXT = {'.mp4', '.mov', '.m4v', '.mkv', '.avi', '.webm'}
IMG_EXT = {'.jpg', '.jpeg', '.png', '.webp', '.heic'}
SKIP_DIRS = {'outputs', 'work', 'node_modules', '素材总览'}
THUMB_H = 300  # 接触表里每格的高度


def font(size: int):
    try:
        return ImageFont.truetype(str(FONT), size)
    except OSError:
        return ImageFont.load_default()


def probe(p: Path) -> dict:
    """读时长、画面尺寸、有没有声音；读不到时返回空字段，不让整份总览失败。"""
    try:
        out = subprocess.run(
            ['ffprobe', '-v', 'error', '-show_entries',
             'format=duration:stream=codec_type,width,height:stream_side_data=rotation:stream_tags=rotate',
             '-of', 'json', str(p)],
            capture_output=True, text=True, check=True,
        ).stdout
        data = json.loads(out)
    except (subprocess.CalledProcessError, json.JSONDecodeError, FileNotFoundError):
        return {'dur': 0.0, 'audio': False, 'w': 0, 'h': 0, 'rot': 0}
    streams = data.get('streams', [])
    v = next((s for s in streams if s.get('codec_type') == 'video'), {})
    rot = 0
    for sd in v.get('side_data_list') or []:
        if 'rotation' in sd:
            rot = int(float(sd['rotation']))
    if not rot and (v.get('tags') or {}).get('rotate'):
        rot = int(float(v['tags']['rotate']))
    w, h = int(v.get('width') or 0), int(v.get('height') or 0)
    if rot % 180 != 0:
        w, h = h, w  # 和 ffmpeg 抽帧一样按旋转标记转正
    return {
        'dur': float(data.get('format', {}).get('duration') or 0.0),
        'audio': any(s.get('codec_type') == 'audio' for s in streams),
        'w': w, 'h': h, 'rot': rot,
    }


def grab(p: Path, t: float) -> Image.Image | None:
    """抽一帧（ffmpeg 会按手机拍摄方向自动转正）。"""
    try:
        raw = subprocess.run(
            ['ffmpeg', '-v', 'error', '-ss', f'{t:.2f}', '-i', str(p), '-frames:v', '1',
             '-vf', f'scale=-2:{THUMB_H}', '-f', 'image2pipe', '-vcodec', 'mjpeg', '-'],
            capture_output=True, check=True,
        ).stdout
    except subprocess.CalledProcessError:
        return None
    if not raw:
        return None
    return Image.open(BytesIO(raw)).convert('RGB')


def label(im: Image.Image, text: str, size: int = 22) -> None:
    d = ImageDraw.Draw(im)
    f = font(size)
    box = d.textbbox((0, 0), text, font=f)
    d.rectangle((0, 0, box[2] + 14, box[3] + 10), fill=(0, 0, 0))
    d.text((7, 4), text, font=f, fill=(255, 212, 0))


def grid(tiles: list[Image.Image], cols: int, title: str) -> Image.Image:
    tw = max(t.width for t in tiles)
    th = max(t.height for t in tiles)
    rows = (len(tiles) + cols - 1) // cols
    head = 48
    sheet = Image.new('RGB', (cols * tw + (cols + 1) * 6, head + rows * th + (rows + 1) * 6), (20, 22, 30))
    ImageDraw.Draw(sheet).text((10, 8), title, font=font(26), fill=(255, 255, 255))
    for i, t in enumerate(tiles):
        r, c = divmod(i, cols)
        sheet.paste(t, (6 + c * (tw + 6), head + 6 + r * (th + 6)))
    return sheet


def video_sheet(p: Path, info: dict, n: int, out: Path) -> tuple[Path | None, str]:
    dur = info['dur']
    if dur <= 0:
        return None, '读不到时长'
    times = [dur * (i + 0.5) / n for i in range(n)]
    tiles = []
    for t in times:
        im = grab(p, t)
        if im is None:
            continue
        label(im, f'{t:.1f}s')
        tiles.append(im)
    if not tiles:
        return None, '抽不出画面'
    orient = '竖' if tiles[0].height > tiles[0].width else '横'
    cols = 4 if orient == '横' else min(n, 8)
    sheet = grid(tiles, cols, f'{p.name}  ·  {dur:.1f} 秒  ·  {orient}屏')
    sheet.save(out, quality=85)
    return out, orient


def open_photo(p: Path, cache: Path, idx: int) -> Image.Image:
    """HEIC 在 Mac 上用系统自带的 sips 转一份 JPG 再读，和 prepare.py 的做法一致。"""
    if p.suffix.lower() == '.heic':
        if sys.platform != 'darwin':
            raise OSError('非 Mac 打不开 HEIC')
        cache.mkdir(exist_ok=True)  # cache 在本次独占的临时目录里
        jpg = cache / f'P{idx}.jpg'
        if not jpg.exists():
            subprocess.run(['sips', '-s', 'format', 'jpeg', str(p), '--out', str(jpg)],
                           capture_output=True, check=True)
        p = jpg
    return ImageOps.exif_transpose(Image.open(p)).convert('RGB')


def photo_sheet(photos: list[Path], out: Path) -> list[str]:
    tiles, bad = [], []
    for i, p in enumerate(photos, 1):
        try:
            im = open_photo(p, out.parent / '_heic', i)
        except Exception:  # noqa: BLE001  打不开的格式单独列出，不让整份总览失败
            bad.append(p.name)
            continue
        im.thumbnail((THUMB_H * 2, THUMB_H))
        label(im, f'P{i} {p.name}', 18)
        tiles.append(im)
    if tiles:
        grid(tiles, 4, f'照片 {len(tiles)} 张').save(out, quality=85)
    return bad


def main() -> None:
    ap = argparse.ArgumentParser(description='素材总览：认出口播、字幕、花絮，并给每条视频出接触表')
    ap.add_argument('folder', help='素材文件夹')
    ap.add_argument('--out', help='输出文件夹（默认 outputs/素材总览-<文件夹名>）')
    ap.add_argument('--frames', type=int, default=8, help='每条视频抽几帧（默认 8）')
    ap.add_argument('--overwrite', action='store_true', help='--out 已有旧总览时替换（须用户确认）')
    args = ap.parse_args()

    raw = Path(args.folder).expanduser()
    if raw.is_symlink() or not raw.is_dir():
        sys.exit(f'找不到文件夹（不能是软链接）：{raw}')
    src = raw.resolve(strict=True)

    # 输出：不写 --out 就在 outputs/ 下挑一个还没用过的名字；写了且已存在，要 --overwrite
    base = safe_io.outputs_real()
    if args.out:
        target = safe_io.assert_inside(Path(os.path.abspath(Path(args.out).expanduser())), base, '输出目录')
        if target.parent != base:
            safe_io.safe_out_dir(target.parent)
    else:
        target = base / f'素材总览-{src.name}'
        k = 2
        while target.exists() or target.is_symlink():
            target = base / f'素材总览-{src.name}-{k}'
            k += 1
    if target == base:
        sys.exit('输出目录不能是 outputs 本身')
    stage = safe_io.new_stage_dir(target.parent, '.peek-')
    try:
        md = build(src, stage, args.frames)
        safe_io.publish_dir(stage, target, args.overwrite)
    finally:
        safe_io.remove_stage(stage, target.parent)
    print(f'已写出：{target / md}')


def build(src: Path, out: Path, n_frames: int) -> str:
    """把总览和接触表写进 out（本次独占的临时目录），返回总览文件名。"""
    sheets = out / 'sheets'
    sheets.mkdir()

    files, links = safe_io.iter_material_files(src, SKIP_DIRS)
    videos = [p for p in files if p.suffix.lower() in VIDEO_EXT]
    photos = [p for p in files if p.suffix.lower() in IMG_EXT]
    subs = [p for p in files if p.suffix.lower() == '.srt' or p.name.endswith('cut_words.json')]

    infos = {p: probe(p) for p in videos}
    # 口播猜测：和字幕同名的视频优先；没有就取带声音、最长的那条
    sub_stems = {s.name[:-len('cut_words.json')].rstrip('._-') if s.name.endswith('cut_words.json') else s.stem
                 for s in subs}
    talk = next((v for v in videos if v.stem in sub_stems), None)
    if talk is None:
        voiced = [v for v in videos if infos[v]['audio']]
        talk = max(voiced, key=lambda v: infos[v]['dur'], default=None)

    rel = lambda p: str(p.relative_to(src))  # noqa: E731
    lines = [f'# 素材总览 · {src.name}', '', f'素材文件夹：`{src}`', '']
    lines += ['## 猜测（请和用户确认）', '']
    lines.append(f'- 口播视频：{"`" + rel(talk) + "`" if talk else "没认出来，问用户"}')
    lines.append(f'- 字幕／词级时间：{"、".join("`" + rel(s) + "`" for s in subs) if subs else "没有，只能按秒数写锚点"}')
    lines.append(f'- 花絮视频：{len([v for v in videos if v != talk])} 条；照片：{len(photos)} 张')
    lines += ['', '## 视频', '', '| 文件 | 时长 | 尺寸 | 有声音 | 接触表 |', '|---|---|---|---|---|']
    for v in videos:
        info = infos[v]
        tag = '（口播）' if v == talk else ''
        if v == talk:
            sheet_txt = '口播不出接触表，横屏时看 prepare.py 生成的 work/track_sheet.jpg'
        else:
            sp, why = video_sheet(v, info, n_frames, sheets / f'V{videos.index(v) + 1}-{v.stem}.jpg')
            sheet_txt = f'`sheets/{sp.name}`' if sp else why
        if info['rot'] % 180 != 0 and v != talk:
            sheet_txt += f'；带 {info["rot"]}° 旋转标记，接触表里画面若横躺，卡片写 `"autorotate": false`'
        lines.append(f'| `{rel(v)}`{tag} | {info["dur"]:.1f} 秒 | {info["w"]}×{info["h"]} | '
                     f'{"有" if info["audio"] else "无"} | {sheet_txt} |')
    if photos:
        bad = photo_sheet(photos, sheets / '照片总表.jpg')
        lines += ['', '## 照片', '', '缩略图总表：`sheets/照片总表.jpg`（P1、P2… 和下表序号对应）', '']
        lines += [f'- P{i} `{rel(p)}`' for i, p in enumerate(photos, 1)]
        if bad:
            lines += ['', f'打不开的照片（非 Mac 上的 HEIC 或文件损坏，请让用户导出成 JPG）：{"、".join(bad)}']
    others = [p for p in files if p not in videos and p not in photos and p not in subs]
    if others:
        lines += ['', '## 其他文件（没有用到）', ''] + [f'- `{rel(p)}`' for p in others[:30]]
    if links:
        lines += ['', '## 跳过的软链接（为安全不读取，要用请把原文件复制进素材文件夹）', '']
        lines += [f'- `{rel(p)}`' for p in links[:30]]
    lines += ['', '接触表左上角的黄字是这一帧在原视频里的秒数，挑片段时把起点写进 `cards[].t`。', '']

    md = out / '素材总览.md'
    safe_io.write_text_atomic(md, '\n'.join(lines), overwrite=False)
    print('\n'.join(lines))
    return md.name


if __name__ == '__main__':
    main()
