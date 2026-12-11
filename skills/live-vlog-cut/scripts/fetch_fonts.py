#!/usr/bin/env python3
"""从官方开源字体仓库下载并校验两款 SIL OFL 1.1 字体（得意黑、思源黑体 Bold）。

字体二进制不随包附带。本脚本只从官方开源上游仓库的固定版本地址下载，
下载后逐个核对预置 SHA-256，校验不一致即删除并报错。
仅使用 Python 标准库，macOS / Windows / Linux 通用。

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

# 官方开源上游固定版本来源（逐项绑定版本与期望 SHA-256）
FONTS = {
    'SmileySans-Oblique.otf': {
        'sha256': '139b5dcbe70d6d52de85a62d148784c6af4bd161e38fdb62ba0c1e7e5065fca6',
        'url': 'https://github.com/atelier-anchor/smiley-sans/releases/download/v2.0.0/smiley-sans-v2.0.0.zip',
        'archive': 'zip',
    },
    'NotoSansCJKsc-Bold.otf': {
        'sha256': 'b5f0d1a190a7f9b43c310a8850630af12553df32c4c050543f9059732d9b4c0a',
        'url': 'https://raw.githubusercontent.com/notofonts/noto-cjk/Sans2.004/Sans/OTF/SimplifiedChinese/NotoSansCJKsc-Bold.otf',
        'archive': None,
    },
}


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def _download_to_temp(url: str, directory: Path, prefix: str = '.part-') -> Path:
    """下载到排他创建的私有临时文件（O_EXCL），失败自动清理。"""
    fd, tmp_name = tempfile.mkstemp(prefix=prefix, dir=str(directory))
    tmp = Path(tmp_name)
    fd_open = True
    try:
        with urllib.request.urlopen(url, timeout=120) as resp:
            with os.fdopen(fd, 'wb') as out:
                fd_open = False
                while True:
                    chunk = resp.read(1 << 20)
                    if not chunk:
                        break
                    out.write(chunk)
    except Exception:
        if fd_open:
            os.close(fd)
        if tmp.exists():
            tmp.unlink()
        raise
    return tmp


def _extract_from_zip(zip_path: Path, basename: str, directory: Path) -> Path:
    """从 zip 归档中按 basename 安全提取单个文件到排他临时文件，防 Zip Slip。"""
    fd, out_name = tempfile.mkstemp(prefix='.part-otf-', dir=str(directory))
    out_path = Path(out_name)
    fd_open = True
    try:
        with zipfile.ZipFile(zip_path, 'r') as zf:
            matched = [
                info for info in zf.infolist()
                if not info.is_dir() and Path(info.filename).name == basename
            ]
            if not matched:
                raise FileNotFoundError(f'归档中未找到 {basename}')
            entry = matched[0]
            with zf.open(entry, 'r') as src, os.fdopen(fd, 'wb') as dst:
                fd_open = False
                while True:
                    chunk = src.read(1 << 20)
                    if not chunk:
                        break
                    dst.write(chunk)
    except Exception:
        if fd_open:
            os.close(fd)
        if out_path.exists():
            out_path.unlink()
        raise
    return out_path


def fetch(name: str, spec: dict[str, str | None]) -> bool:
    expected = str(spec['sha256'])
    url = str(spec['url'])
    archive = spec.get('archive')

    target = FONT_DIR / name
    if target.is_symlink():
        print(f'[FAIL] {name} 是软链接，为安全不读取也不覆盖，请删掉这个链接后重试')
        return False
    if target.is_file() and sha256_of(target) == expected:
        print(f'[OK]   {name} 已存在，校验通过')
        return True

    print(f'[下载] {name} ← {url}')
    dl_tmp: Path | None = None
    font_tmp: Path | None = None
    try:
        dl_tmp = _download_to_temp(url, FONT_DIR)
        if archive == 'zip':
            font_tmp = _extract_from_zip(dl_tmp, name, FONT_DIR)
            dl_tmp.unlink(missing_ok=True)
            dl_tmp = None
        else:
            font_tmp = dl_tmp
            dl_tmp = None
    except Exception as exc:  # 网络失败、超时、404、归档缺失都走这里
        if dl_tmp and dl_tmp.exists():
            dl_tmp.unlink()
        if font_tmp and font_tmp.exists():
            font_tmp.unlink()
        print(f'[FAIL] {name} 下载或提取失败：{exc}')
        return False

    actual = sha256_of(font_tmp)
    if actual != expected:
        font_tmp.unlink()
        print(f'[FAIL] {name} 校验不一致，已删除下载文件（期望 {expected}，实际 {actual}）')
        return False

    font_tmp.replace(target)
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
    print(
        '有字体没装好。网络不通时，可从官方开源仓库手动获取：\n'
        '  - SmileySans-Oblique.otf: https://github.com/atelier-anchor/smiley-sans/releases/tag/v2.0.0\n'
        '  - NotoSansCJKsc-Bold.otf: https://github.com/notofonts/noto-cjk/releases/tag/Sans2.004\n'
        '将两个 .otf 放进 assets/fonts/ 后重新运行本脚本校验。'
    )
    return 1


if __name__ == '__main__':
    sys.exit(main())
