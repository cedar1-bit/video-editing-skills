#!/usr/bin/env python3
"""读写边界的负向测试：越界路径、软链接、覆盖旧结果都要被拦下；正常路径照常通过。

用法：python3 tests/test_safe_io.py   （只用标准库，不渲染、不调 ffmpeg）
测试只在系统临时目录和本 Skill 的 outputs/ 下用随机名建文件夹，结束后删掉。
"""

from __future__ import annotations

from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import safe_io  # noqa: E402


def run_py(script: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(ROOT / 'scripts' / script), *args],
                          capture_output=True, text=True, cwd=str(ROOT))


class MaterialReadTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix='safeio-test-')).resolve()
        self.folder = self.tmp / 'footage'
        self.folder.mkdir()
        (self.folder / 'a.jpg').write_bytes(b'x')
        (self.folder / 'sub').mkdir()
        (self.folder / 'sub' / 'b.jpg').write_bytes(b'x')
        self.outside = self.tmp / 'secret.txt'
        self.outside.write_text('secret')
        self.proj_dir = self.tmp / 'proj'
        self.proj_dir.mkdir()
        self.proj = self.proj_dir / 'project.json'
        self.proj.write_text('{}')
        self.roots = safe_io.material_roots(self.proj, str(self.folder))

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp)

    def test_relative_inside_ok(self) -> None:
        self.assertEqual(safe_io.safe_input('a.jpg', self.roots), self.folder / 'a.jpg')
        self.assertEqual(safe_io.safe_input('sub/b.jpg', self.roots), self.folder / 'sub' / 'b.jpg')

    def test_absolute_inside_ok(self) -> None:
        self.assertEqual(safe_io.safe_input(str(self.folder / 'a.jpg'), self.roots), self.folder / 'a.jpg')

    def test_dotdot_escape_rejected(self) -> None:
        with self.assertRaises(SystemExit):
            safe_io.safe_input('../secret.txt', self.roots)
        with self.assertRaises(SystemExit):
            safe_io.safe_input('sub/../../secret.txt', self.roots)

    def test_absolute_outside_rejected(self) -> None:
        with self.assertRaises(SystemExit):
            safe_io.safe_input(str(self.outside), self.roots)
        with self.assertRaises(SystemExit):
            safe_io.safe_input('/etc/hosts', self.roots)

    def test_symlink_file_rejected(self) -> None:
        os.symlink(self.outside, self.folder / 'link.jpg')
        with self.assertRaises(SystemExit):
            safe_io.safe_input('link.jpg', self.roots)

    def test_symlink_dir_rejected(self) -> None:
        os.symlink(self.tmp, self.folder / 'linkdir')
        with self.assertRaises(SystemExit):
            safe_io.safe_input('linkdir/secret.txt', self.roots)

    def test_symlinked_folder_rejected(self) -> None:
        os.symlink(self.folder, self.tmp / 'folder-link')
        with self.assertRaises(SystemExit):
            safe_io.material_roots(self.proj, str(self.tmp / 'folder-link'))

    def test_listing_skips_symlinks(self) -> None:
        os.symlink(self.outside, self.folder / 'link.jpg')
        os.symlink(self.tmp, self.folder / 'linkdir')
        files, links = safe_io.iter_material_files(self.folder, set())
        self.assertEqual(files, [self.folder / 'a.jpg', self.folder / 'sub' / 'b.jpg'])
        self.assertEqual({p.name for p in links}, {'link.jpg', 'linkdir'})

    def test_prepare_rejects_outside_material(self) -> None:
        bad = {'folder': str(self.folder), 'music': {'file': str(self.outside)},
               'segments': [{'type': 'card', 'src': 'a.jpg'}]}
        if "proj.get('cut')" in (ROOT / 'scripts' / 'prepare.py').read_text(encoding='utf-8'):
            bad = {'folder': str(self.folder), 'cut': str(self.outside), 'cards': []}
        self.proj.write_text(json.dumps(bad))
        out = ROOT / 'outputs' / f'_safeio-test-{os.getpid()}'
        try:
            r = run_py('prepare.py', '--project', str(self.proj), '--out', str(out))
            self.assertNotEqual(r.returncode, 0)
            self.assertIn('素材文件夹', r.stderr + r.stdout)
            self.assertFalse((out / 'plan.json').exists())
        finally:
            for d in (out, out.parent / f'{out.name}-el'):
                if d.exists() and not d.is_symlink():
                    shutil.rmtree(d)


class OutputWriteTests(unittest.TestCase):
    def setUp(self) -> None:
        self.base = safe_io.outputs_real()
        self.name = f'_safeio-test-{os.getpid()}'
        self.out = self.base / self.name
        self.tmp = Path(tempfile.mkdtemp(prefix='safeio-test-')).resolve()

    def tearDown(self) -> None:
        for p in (self.out, self.base / f'{self.name}-link'):
            if p.is_symlink():
                p.unlink()
            elif p.exists():
                shutil.rmtree(p)
        shutil.rmtree(self.tmp)

    def test_out_must_be_inside_outputs(self) -> None:
        with self.assertRaises(SystemExit):
            safe_io.safe_out_dir(self.tmp / 'x')
        with self.assertRaises(SystemExit):
            safe_io.safe_out_dir(self.base)
        with self.assertRaises(SystemExit):
            safe_io.safe_out_dir(self.base / '..' / 'x')

    def test_out_symlink_rejected(self) -> None:
        os.symlink(self.tmp, self.base / f'{self.name}-link')
        with self.assertRaises(SystemExit):
            safe_io.safe_out_dir(self.base / f'{self.name}-link')
        with self.assertRaises(SystemExit):
            safe_io.safe_out_dir(self.base / f'{self.name}-link' / 'deeper')

    def test_existing_results_need_overwrite(self) -> None:
        out = safe_io.safe_out_dir(self.out)
        safe_io.write_text_atomic(out / 'plan.json', '{"v": 1}', overwrite=False)
        with self.assertRaises(SystemExit):
            safe_io.refuse_existing(out, ['plan.json'], overwrite=False)
        with self.assertRaises(SystemExit):
            safe_io.write_text_atomic(out / 'plan.json', '{"v": 2}', overwrite=False)
        self.assertEqual((out / 'plan.json').read_text(), '{"v": 1}')
        safe_io.refuse_existing(out, ['plan.json'], overwrite=True)
        safe_io.write_text_atomic(out / 'plan.json', '{"v": 2}', overwrite=True)
        self.assertEqual((out / 'plan.json').read_text(), '{"v": 2}')

    def test_symlink_target_never_followed(self) -> None:
        out = safe_io.safe_out_dir(self.out)
        victim = self.tmp / 'victim.txt'
        victim.write_text('keep')
        os.symlink(victim, out / 'mix.wav')
        for ow in (False, True):
            with self.assertRaises(SystemExit):
                safe_io.write_text_atomic(out / 'mix.wav', 'evil', overwrite=ow)
            with self.assertRaises(SystemExit):
                safe_io.refuse_existing(out, ['mix.wav'], overwrite=ow)
        self.assertEqual(victim.read_text(), 'keep')

    def test_publish_dir_keeps_old_without_overwrite(self) -> None:
        out = safe_io.safe_out_dir(self.out)
        (out / 'assets').mkdir()
        (out / 'assets' / 'old.jpg').write_text('old')
        stage = safe_io.new_stage_dir(out, '.prep-')
        (stage / 'assets').mkdir()
        (stage / 'assets' / 'new.jpg').write_text('new')
        with self.assertRaises(SystemExit):
            safe_io.publish_dir(stage / 'assets', out / 'assets', overwrite=False)
        self.assertTrue((out / 'assets' / 'old.jpg').exists())
        safe_io.publish_dir(stage / 'assets', out / 'assets', overwrite=True)
        self.assertEqual(sorted(p.name for p in (out / 'assets').iterdir()), ['new.jpg'])
        safe_io.remove_stage(stage, out)
        self.assertFalse(stage.exists())

    def test_overwrite_refuses_old_dir_with_symlink(self) -> None:
        out = safe_io.safe_out_dir(self.out)
        (out / 'work').mkdir()
        os.symlink(self.tmp, out / 'work' / 'escape')
        stage = safe_io.new_stage_dir(out, '.prep-')
        (stage / 'work').mkdir()
        with self.assertRaises(SystemExit):
            safe_io.publish_dir(stage / 'work', out / 'work', overwrite=True)
        self.assertTrue(self.tmp.exists())
        safe_io.remove_stage(stage, out)

    def test_stage_dir_is_private(self) -> None:
        out = safe_io.safe_out_dir(self.out)
        stage = safe_io.new_stage_dir(out, '.prep-')
        self.assertEqual(stage.stat().st_mode & 0o777, 0o700)
        safe_io.remove_stage(stage, out)


if __name__ == '__main__':
    unittest.main(verbosity=2)
