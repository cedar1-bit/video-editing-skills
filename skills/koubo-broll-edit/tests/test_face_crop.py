#!/usr/bin/env python3
"""右下圆窗人像取景的回归测试：头顶不能被切，远景时头占直径约六成。

用法：python3 tests/test_face_crop.py   （只用标准库，不需要 OpenCV）
脸的位置用输出画幅 1080×1920 的像素表示：cx、cy 是人脸检测框中心，w、h 是框宽高。
"""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import face_track as ft  # noqa: E402

W, H = 1080, 1920
# 2026-12-02 实测的近景口播（人离镜头很近）：检测框上沿 y=658，头发顶约 y=510
CLOSE = {'cx': 521.0, 'cy': 1105.0, 'w': 595.0, 'h': 894.0}
FAR = {'cx': 540.0, 'cy': 900.0, 'w': 300.0, 'h': 450.0}


class CircleCropTests(unittest.TestCase):
    def test_close_face_keeps_head_top(self) -> None:
        box = ft.circle_box(CLOSE, W, H)
        x, y, s = box
        self.assertLessEqual(s, W)
        self.assertLess(y, 510, '圆窗上沿必须在头发顶（约 y=510）上方')
        ok, note = ft.check_circle(box, CLOSE)
        self.assertTrue(ok, note)

    def test_old_formula_box_is_rejected(self) -> None:
        # 旧公式在这条片上算出的取景，头顶被切
        ok, note = ft.check_circle([21, 753, 1000], CLOSE)
        self.assertFalse(ok)
        self.assertIn('头顶被切', note)

    def test_default_box_rejected_for_close_face(self) -> None:
        ok, _ = ft.check_circle([120, 480, 840], CLOSE)
        self.assertFalse(ok)

    def test_far_face_head_about_sixty_percent(self) -> None:
        box = ft.circle_box(FAR, W, H)
        x, y, s = box
        top, chin = ft.head_span(FAR)
        self.assertAlmostEqual((chin - top) / s, ft.HEAD_FRAC, delta=0.03)
        self.assertGreaterEqual(top - y, ft.HEADROOM * s - 1)
        self.assertLessEqual(chin, y + s)
        ok, note = ft.check_circle(box, FAR)
        self.assertTrue(ok, note)

    def test_box_stays_inside_frame(self) -> None:
        edge = {'cx': 60.0, 'cy': 300.0, 'w': 280.0, 'h': 420.0}
        x, y, s = ft.circle_box(edge, W, H)
        self.assertGreaterEqual(x, 0)
        self.assertGreaterEqual(y, 0)
        self.assertLessEqual(x + s, W)
        self.assertLessEqual(y + s, H)


if __name__ == '__main__':
    unittest.main(verbosity=2)
