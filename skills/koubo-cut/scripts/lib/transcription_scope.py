#!/usr/bin/env python3
"""转录边界：单个明确输入、片目录内输出、拒绝链接和覆盖；不扫描目录。"""
from pathlib import Path
import os
import stat
import sys
from urllib.parse import urlsplit

AUDIO_EXT = {'.mp3', '.wav', '.m4a', '.aac', '.ogg', '.flac', '.mp4', '.mov'}
VIDEO_EXT = AUDIO_EXT | {'.mkv', '.webm', '.avi'}

def checked(raw):
    if not raw or any(ord(c) < 32 for c in raw) or '..' in Path(raw).parts:
        raise ValueError('路径含空值、控制字符或上级跳转')
    p = Path(os.path.abspath(Path(raw).expanduser()))
    cur = Path(p.anchor)
    for part in p.parts[1:]:
        cur = cur / part
        if cur.is_symlink():
            if str(cur) in {'/tmp', '/var', '/etc'} and str(cur.resolve()) == '/private' + str(cur):
                continue
            raise ValueError('路径包含符号链接')
    return p.resolve()

def media(raw, extensions):
    p = checked(raw)
    if p.suffix.lower() not in extensions or not p.is_file() or not stat.S_ISREG(p.stat().st_mode):
        raise ValueError('输入必须是明确指定的普通音视频文件')
    return p

def output(raw, root=None):
    p = checked(raw)
    if p == Path(p.anchor) or p == Path.home().resolve():
        raise ValueError('输出不能使用系统根目录或用户主目录')
    if root is not None:
        try: p.relative_to(root)
        except ValueError: raise ValueError('输出必须位于本次输入所在文件夹内')
    if p.exists() and not p.is_dir():
        raise ValueError('输出位置不是文件夹')
    return p

def pipeline(video, base):
    v = media(video, VIDEO_EXT)
    out = output(base, v.parent)
    if out == v.parent:
        raise ValueError('请使用源片文件夹内的独立输出子目录')
    out.mkdir(parents=True, exist_ok=True, mode=0o700)
    checked(str(out))
    # 排他创建：重跑须使用新目录，保留之前的转录和审核结果。
    transcript = out / '1_转录'
    transcript.mkdir(mode=0o700)
    return transcript

def audio_scope(audio, out):
    if audio.startswith(('http://', 'https://')):
        u = urlsplit(audio)
        if u.scheme != 'https' or not u.hostname or u.username or u.password or u.fragment:
            raise ValueError('远程音频只接受用户明确授权的 HTTPS 地址，不接受内嵌凭据')
        target = output(out)
    else:
        a = media(audio, AUDIO_EXT)
        if a.stat().st_size > 104857600:
            raise ValueError('音频超过本流程的 100 MB 上限')
        target = output(out, a.parent)
    target.mkdir(parents=True, exist_ok=True, mode=0o700)
    checked(str(target))
    result = target / 'volcengine_v3_result.json'
    if os.path.lexists(result):
        raise ValueError('已有转录结果或符号链接，请换新输出目录')
    return target

def publish(source, out):
    src = checked(source)
    target = output(out)
    # 持有真实输出目录句柄；排他创建最终结果，目标已存在时拒绝覆盖。
    fd = os.open(target, os.O_RDONLY | getattr(os, 'O_DIRECTORY', 0) | getattr(os, 'O_NOFOLLOW', 0))
    try:
        os.link(src, 'volcengine_v3_result.json', dst_dir_fd=fd, follow_symlinks=False)
    finally:
        os.close(fd)

if __name__ == '__main__':
    try:
        command, a, b = sys.argv[1:]
        if command == 'pipeline': pipeline(a, b)
        elif command == 'audio': audio_scope(a, b)
        elif command == 'publish': publish(a, b)
        else: raise ValueError('未知路径校验操作')
    except (ValueError, OSError) as exc:
        print('路径检查未通过：' + str(exc), file=sys.stderr)
        raise SystemExit(1)

