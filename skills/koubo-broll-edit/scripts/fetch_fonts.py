#!/usr/bin/env python3
"""从官方开源字体仓库下载并校验两款 SIL OFL 1.1 字体（得意黑、思源黑体 Bold）。

字体文件体积较大未纳入 Git 仓库，首次使用运行本脚本从官方开源发布地址拉取，
下载后逐个核对 SHA-256，不一致会删掉并报错。
只用 Python 标准库，macOS / Windows / Linux 通用。

用法：python3 scripts/fetch_fonts.py
"""
from __future__ import annotations

import hashlib
import os
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FONT_DIR = ROOT / 'assets' / 'fonts'

FONTS = {
    'SmileySans-Oblique.otf': {
        'sha256': '139b5dcbe70d6d52de85a62d148784c6af4bd161e38fdb62ba0c1e7e5065fca6',
        'url': 'https://github.com/atelier-anchor/smiley-sans/releases/download/v2.0.0/smiley-sans-v2.0.0.zip',
        'archive_member': 'SmileySans-Oblique.otf',
    },
    'NotoSansCJKsc-Bold.otf': {
        'sha256': 'b5f0d1a190a7f9b43c310a8850630af12553df32c4c050543f9059732d9b4c0a',
        'url': 'https://raw.githubusercontent.com/notofonts/noto-cjk/Sans2.004/Sans/OTF/SimplifiedChinese/NotoSansCJKsc-Bold.otf',
        'archive_member': None,
    },
}


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def _download_to_temp(url: str, dest_dir: Path, prefix: str) -> Path:
    fd, tmp_name = tempfile.mkstemp(prefix=prefix, dir=str(dest_dir))
    tmp = Path(tmp_name)
    try:
        with urllib.request.urlopen(url, timeout=120) as resp, os.fdopen(fd, 'wb') as out:
            while True:
                chunk = resp.read(1 << 20)
                if not chunk:
                    break
                out.write(chunk)
    except Exception:
        if tmp.exists():
            tmp.unlink()
        raise
    return tmp


def _extract_member_safe(zip_path: Path, member_basename: str, dest_dir: Path) -> Path:
    """仅按 basename 匹配目标字体文件并流式写出到排他临时文件，防范 zip slip。"""
    fd, tmp_name = tempfile.mkstemp(prefix='.part-', dir=str(dest_dir))
    tmp = Path(tmp_name)
    fd_owned = True
    try:
        with zipfile.ZipFile(zip_path, 'r') as zf:
            matched = None
            for info in zf.infolist():
                if info.is_dir():
                    continue
                # 拒绝 zip 内的符号链接条目（Unix S_IFLNK = 0o120000）
                if ((info.external_attr >> 16) & 0o170000) == 0o120000:
                    continue
                if Path(info.filename).name == member_basename:
                    matched = info
                    break
            if matched is None:
                raise FileNotFoundError(f'压缩包中未找到 {member_basename}')
            with zf.open(matched, 'r') as src:
                fd_owned = False
                with os.fdopen(fd, 'wb') as out:
                    while True:
                        chunk = src.read(1 << 20)
                        if not chunk:
                            break
                        out.write(chunk)
    except Exception:
        if fd_owned:
            os.close(fd)
        if tmp.exists():
            tmp.unlink()
        raise
    return tmp


def fetch(name: str, spec: dict[str, str | None]) -> bool:
    expected = str(spec['sha256'])
    url = str(spec['url'])
    archive_member = spec.get('archive_member')

    target = FONT_DIR / name
    if target.is_symlink():
        print(f'[FAIL] {name} 是软链接，为安全不读取也不覆盖，请删掉这个链接后重试')
        return False
    if target.is_file() and sha256_of(target) == expected:
        print(f'[OK]   {name} 已存在，校验通过')
        return True

    print(f'[下载] {name} ← {url}')
    tmp: Path | None = None
    zip_tmp: Path | None = None
    try:
        if archive_member:
            zip_tmp = _download_to_temp(url, FONT_DIR, prefix='.zip-')
            tmp = _extract_member_safe(zip_tmp, archive_member, FONT_DIR)
        else:
            tmp = _download_to_temp(url, FONT_DIR, prefix='.part-')
    except Exception as exc:  # 网络失败、超时、404、解压失败都走这里
        if tmp is not None and tmp.exists():
            tmp.unlink()
        print(f'[FAIL] {name} 下载或提取失败：{exc}')
        return False
    finally:
        if zip_tmp is not None and zip_tmp.exists():
            zip_tmp.unlink()

    actual = sha256_of(tmp)
    if actual != expected:
        tmp.unlink()
        print(f'[FAIL] {name} 校验不一致，已删除下载文件（期望 {expected}，实际 {actual}）')
        return False

    tmp.replace(target)
    print(f'[OK]   {name} 下载完成，SHA-256 校验通过')
    return True


def main() -> int:
    for p in (FONT_DIR.parent, FONT_DIR):
        if p.is_symlink():
            print(f'[FAIL] {p} 是软链接，为安全不往里写字体')
            return 1
    FONT_DIR.mkdir(exist_ok=True)
    results = [fetch(name, spec) for name, spec in FONTS.items()]
    if all(results):
        print('字体已就绪，可以运行 python3 scripts/doctor.py')
        return 0
    print('有字体没装好。请检查网络后重试，或按 assets/fonts/SOURCES.md 中的官方开源仓库地址手动下载这两个 .otf 放进 assets/fonts/，再重新运行本脚本校验。')
    return 1


if __name__ == '__main__':
    sys.exit(main())
