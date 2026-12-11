#!/usr/bin/env python3
"""读写边界（各脚本共用）。

读：素材只从用户确认的素材文件夹（project.json 的 folder）和 project.json 所在文件夹里读；
    用 `..` 越出这些文件夹、绝对路径指到别处、文件夹以下任何一段是软链接，都在读取前拒绝。
写：所有产物只写进本 Skill 的 outputs/<本次目录>/；中间产物先写进本次运行独占的临时目录
    （mkdtemp：随机名、0700 权限），全部做完再整体发布；目标位置已有旧成果时默认停下，
    只有用户确认后显式传 --overwrite 才替换。目标是软链接时一律拒绝。
"""

from __future__ import annotations

from pathlib import Path
import os
import shutil
import stat
import tempfile

ROOT = Path(__file__).resolve().parents[1]
OUTPUTS_ROOT = ROOT / 'outputs'


def _check_text(raw: str, label: str) -> str:
    s = str(raw or '')
    if not s or '\x00' in s:
        raise SystemExit(f'{label}不合法：{raw!r}')
    return s


def _under(p: Path, root: Path) -> Path | None:
    try:
        return p.relative_to(root)
    except ValueError:
        return None


def _rel_to_root(c: Path, root_real: Path) -> Path | None:
    """c（已 normpath 的绝对路径）相对 root_real 的部分；c 用别名写法（如 /tmp 对 /private/tmp）时也认。"""
    rel = _under(c, root_real)
    if rel is not None:
        return rel
    for a in c.parents:
        if os.path.lexists(a) and Path(os.path.realpath(a)) == root_real:
            return c.relative_to(a)
    return None


def _walk_no_symlink(root_real: Path, rel: Path, label: str) -> Path:
    """从 root_real 往下逐段检查，任何一段是软链接就拒绝。"""
    if '..' in rel.parts:
        raise SystemExit(f'{label}路径里不能有 ..：{rel}')
    cur = root_real
    for part in rel.parts:
        cur = cur / part
        if cur.is_symlink():
            raise SystemExit(f'{label}不允许是软链接（或经过软链接）：{cur}')
    return cur


def _real_dir(raw: Path, label: str) -> Path:
    p = Path(os.path.abspath(raw.expanduser()))
    if p.is_symlink():
        raise SystemExit(f'{label}不能是软链接：{p}')
    if not p.is_dir():
        raise SystemExit(f'找不到{label}：{p}')
    return p.resolve(strict=True)


# ---------------- 读：素材范围 ----------------

def material_roots(proj_path: Path, folder: str | None) -> list[Path]:
    """本次允许读取的素材文件夹：project.json 里的 folder（写了才有）和 project.json 所在文件夹。"""
    roots: list[Path] = []
    if folder:
        f_dir = Path(_check_text(folder, '素材文件夹')).expanduser()
        if not f_dir.is_absolute():
            f_dir = proj_path.parent / f_dir
        roots.append(_real_dir(f_dir, '素材文件夹（folder）'))
    roots.append(_real_dir(proj_path.parent, 'project.json 所在文件夹'))
    uniq: list[Path] = []
    for r in roots:
        if r not in uniq:
            uniq.append(r)
    return uniq


def safe_input(raw: str, roots: list[Path], label: str = '素材') -> Path:
    """把 project.json 里写的素材路径解析成允许范围内的真实文件；越界、经过软链接、不是普通文件都拒绝。"""
    s = _check_text(raw, f'{label}路径')
    p = Path(s).expanduser()
    allowed = '、'.join(str(r) for r in roots)
    if p.is_absolute():
        c = Path(os.path.normpath(p))
        pairs = [(r, _rel_to_root(c, r)) for r in roots]
        if all(rel is None for _, rel in pairs):
            raise SystemExit(f'{label}不在本次确认的素材文件夹里（只允许 {allowed}）：{s}')
    else:
        pairs = [(r, _under(Path(os.path.normpath(r / p)), r)) for r in roots]
        if all(rel is None for _, rel in pairs):
            raise SystemExit(f'{label}路径越出了素材文件夹（只允许 {allowed}）：{s}')
    for r, rel in pairs:
        if rel is None:
            continue
        cur = _walk_no_symlink(r, rel, label)
        if not os.path.lexists(cur):
            continue
        if not stat.S_ISREG(os.lstat(cur).st_mode):
            raise SystemExit(f'{label}不是普通文件：{cur}')
        real = cur.resolve(strict=True)
        if _under(real, r) is None:
            raise SystemExit(f'{label}越出本次确认的素材文件夹：{real}')
        return real
    raise SystemExit(f'在本次确认的素材文件夹里找不到{label}：{s}（只在 {allowed} 里找）')


def iter_material_files(folder: Path, skip_dirs: set[str]) -> tuple[list[Path], list[Path]]:
    """列出文件夹里的普通文件（不跟随软链接）；返回（文件，跳过的软链接）。"""
    files: list[Path] = []
    links: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(folder, followlinks=False):
        d = Path(dirpath)
        keep = []
        for name in sorted(dirnames):
            sub = d / name
            if sub.is_symlink():
                links.append(sub)
            elif not (name in skip_dirs or name.startswith('.')):
                keep.append(name)
        dirnames[:] = keep
        for name in sorted(filenames):
            if name.startswith('.'):
                continue
            f = d / name
            if f.is_symlink():
                links.append(f)
            elif stat.S_ISREG(os.lstat(f).st_mode):
                files.append(f)
    return sorted(files), sorted(links)


# ---------------- 写：输出目录 ----------------

def outputs_real(create: bool = True) -> Path:
    if create and not os.path.lexists(OUTPUTS_ROOT):
        OUTPUTS_ROOT.mkdir()
    if OUTPUTS_ROOT.is_symlink() or not OUTPUTS_ROOT.is_dir():
        raise SystemExit(f'outputs 目录不能是软链接：{OUTPUTS_ROOT}')
    return OUTPUTS_ROOT.resolve(strict=True)


def safe_out_dir(raw: str | Path, create: bool = True) -> Path:
    """输出目录必须在本 Skill 的 outputs/ 下面、不能就是 outputs/ 本身，outputs/ 以下不能有软链接。"""
    s = _check_text(str(raw), '输出目录')
    base = outputs_real(create)
    p = Path(os.path.normpath(os.path.abspath(Path(s).expanduser())))
    rel = _rel_to_root(p, base)
    if rel is None or not rel.parts:
        raise SystemExit(f'输出目录必须是 {base} 下的专属子目录，当前为：{p}')
    cur = _walk_no_symlink(base, rel, '输出目录')
    walk = base
    for part in rel.parts:
        walk = walk / part
        if os.path.lexists(walk) and not walk.is_dir():
            raise SystemExit(f'输出目录路径上有同名文件：{walk}')
        if create and not os.path.lexists(walk):
            walk.mkdir()
    if not create and not cur.is_dir():
        raise SystemExit(f'找不到输出目录：{cur}')
    return cur


def assert_inside(target: Path, base: Path, label: str) -> Path:
    """target 必须落在 base 里面，且 base 以下每一段都不是软链接。"""
    base_real = base.resolve(strict=True)
    t = Path(os.path.normpath(os.path.abspath(target)))
    rel = _rel_to_root(t, base_real)
    if rel is None:
        raise SystemExit(f'{label}越出允许目录（{base_real}）：{t}')
    return _walk_no_symlink(base_real, rel, label)


def refuse_existing(out: Path, names: list[str], overwrite: bool) -> None:
    """out 里已有这些旧成果时，没有 --overwrite 就停下，不替换。"""
    found = [n for n in names if os.path.lexists(out / n)]
    for n in found:
        if (out / n).is_symlink():
            raise SystemExit(f'目标位置是软链接，拒绝写入：{out / n}')
    if found and not overwrite:
        raise SystemExit(
            f'{out} 里已有上次的结果（{"、".join(found)}），为避免覆盖已停止。'
            f'请换一个新的输出目录，或在用户确认可以替换后加 --overwrite 重跑。'
        )


def new_stage_dir(parent: Path, prefix: str) -> Path:
    """本次运行独占的临时目录（mkdtemp：随机名、0700 权限、重名就换）。"""
    return Path(tempfile.mkdtemp(prefix=prefix, dir=str(parent)))


def assert_no_symlinks_tree(path: Path, label: str) -> None:
    if path.is_symlink():
        raise SystemExit(f'{label}是软链接，拒绝处理：{path}')
    if not path.is_dir():
        return
    for dirpath, dirnames, filenames in os.walk(path, followlinks=False):
        for name in dirnames + filenames:
            if (Path(dirpath) / name).is_symlink():
                raise SystemExit(f'{label}里有软链接，拒绝处理：{Path(dirpath) / name}')


def remove_stage(stage: Path, parent: Path) -> None:
    """删掉本次运行自己建的临时目录（只删 parent 里、不是软链接的目录；rmtree 不跟随软链接）。"""
    if not os.path.lexists(stage) or stage.is_symlink():
        return
    if stage.parent.resolve() != parent.resolve():
        raise SystemExit(f'临时目录位置异常，未删除：{stage}')
    shutil.rmtree(stage)


def publish_file(tmp: Path, target: Path, overwrite: bool) -> None:
    """把临时文件发布到目标位置：没有旧文件时用硬链接排他创建；替换旧文件需要 overwrite。"""
    if target.is_symlink():
        raise SystemExit(f'目标位置是软链接，拒绝写入：{target}')
    if overwrite:
        if os.path.lexists(target) and not target.is_file():
            raise SystemExit(f'目标位置不是普通文件，拒绝替换：{target}')
        os.replace(tmp, target)  # rename 不跟随目标处的软链接
        return
    try:
        os.link(tmp, target)  # 目标已存在就直接失败，没有先查后写的空档
    except FileExistsError:
        raise SystemExit(f'{target} 已存在，为避免覆盖已停止；用户确认后加 --overwrite 才替换')
    except OSError:
        # 个别文件系统不支持硬链接时退回 rename（rename 同样不跟随软链接）
        if os.path.lexists(target):
            raise SystemExit(f'{target} 已存在，为避免覆盖已停止；用户确认后加 --overwrite 才替换')
        os.replace(tmp, target)
        return
    os.unlink(tmp)


def write_bytes_atomic(target: Path, data: bytes, overwrite: bool) -> None:
    """排他创建私有临时文件（mkstemp：O_EXCL）写完，再原子发布到目标位置。"""
    fd, tmp_name = tempfile.mkstemp(prefix='.tmp-', dir=str(target.parent))
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(data)
        publish_file(tmp, target, overwrite)
    finally:
        if os.path.lexists(tmp) and not tmp.is_symlink():
            tmp.unlink()


def write_text_atomic(target: Path, text: str, overwrite: bool) -> None:
    write_bytes_atomic(target, text.encode('utf-8'), overwrite)


def publish_dir(staged: Path, target: Path, overwrite: bool) -> None:
    """把临时目录整体换到目标位置；已有旧目录时需要 overwrite，先确认旧目录里没有软链接再删。"""
    if target.is_symlink():
        raise SystemExit(f'目标位置是软链接，拒绝写入：{target}')
    if os.path.lexists(target):
        if not overwrite:
            raise SystemExit(f'{target} 已存在，为避免覆盖已停止；用户确认后加 --overwrite 才替换')
        if not target.is_dir():
            raise SystemExit(f'目标位置不是文件夹，拒绝替换：{target}')
        assert_no_symlinks_tree(target, '旧目录')
        trash = Path(tempfile.mkdtemp(prefix='.old-', dir=str(target.parent)))
        os.rename(target, trash / 'old')
        os.rename(staged, target)
        shutil.rmtree(trash)
        return
    os.rename(staged, target)  # 目标不存在；万一被抢先建成非空目录，rename 会失败而不是覆盖


def copy_into(src: Path, dst_dir: Path, name: str) -> Path:
    """把已核验的素材复制一份进本次的临时目录（目标排他创建、不跟随软链接）。"""
    dst = dst_dir / name
    fd = os.open(dst, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_NOFOLLOW', 0), 0o600)
    with os.fdopen(fd, 'wb') as out, open(src, 'rb') as f:
        shutil.copyfileobj(f, out, 1 << 20)
    return dst


def read_in_out(out: Path, name: str, label: str) -> Path:
    """读 out 里的中间文件：必须在 out 里、不是软链接、是普通文件。"""
    p = assert_inside(out / name, out, label)
    if not os.path.lexists(p) or not stat.S_ISREG(os.lstat(p).st_mode):
        raise SystemExit(f'找不到{label}：{p}')
    return p
