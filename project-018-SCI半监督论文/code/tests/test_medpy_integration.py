"""原始库集成测试：本项目的封装与 medpy 0.5.2 原生调用逐项对照。

这一组测试证明「封装没有改变原始实现的行为」，与合成数据测试区分开。
"""

from __future__ import annotations

import unittest

import numpy as np
from medpy import metric
from mseg.evaluation.volume_metrics import compute_case_metrics


def cube(shape, axis, size=3, n=1):
    ref = np.zeros(shape, bool)
    pred = np.zeros(shape, bool)
    base = [slice(3, 3 + size)] * len(shape)
    ref[tuple(base)] = True
    moved = list(base)
    moved[axis] = slice(3 + n, 3 + size + n)
    pred[tuple(moved)] = True
    return pred, ref


class TestMedpyParity(unittest.TestCase):
    def test_values_match_native_calls(self):
        pred, ref = cube((8, 16, 16), axis=0)
        spacing = (10.0, 1.5, 2.0)
        m = compute_case_metrics(
            pred.astype(np.uint8), ref.astype(np.uint8), 1, spacing=spacing
        )
        native_dice = float(metric.binary.dc(pred, ref))
        native_hd95 = float(metric.binary.hd95(pred, ref, voxelspacing=spacing))
        native_asd = float(metric.binary.asd(pred, ref, voxelspacing=spacing))
        self.assertAlmostEqual(m.dice, native_dice, places=9)
        self.assertAlmostEqual(m.hd95, native_hd95, places=9)
        self.assertAlmostEqual(m.asd, native_asd, places=9)

    def test_voxel_mode_matches_no_spacing(self):
        """不传 spacing 时即 voxel units，与 medpy 原生调用一致。"""
        pred, ref = cube((6, 10, 10), axis=2)
        m = compute_case_metrics(pred.astype(np.uint8), ref.astype(np.uint8), 1)
        self.assertAlmostEqual(m.hd95, float(metric.binary.hd95(pred, ref)), places=9)

    def test_medpy_raises_on_empty_prediction(self):
        """记录原始行为：medpy 对空数组抛 RuntimeError。"""
        _, ref = cube((6, 10, 10), axis=0)
        empty = np.zeros_like(ref)
        with self.assertRaises(RuntimeError):
            metric.binary.hd95(empty, ref)

    def test_wrapper_converts_medpy_error_to_undefined(self):
        _, ref = cube((6, 10, 10), axis=0)
        empty = np.zeros_like(ref)
        m = compute_case_metrics(empty.astype(np.uint8), ref.astype(np.uint8), 1)
        self.assertIsNone(m.hd95)
        self.assertEqual(m.dice, 0.0)

    def test_asd_is_directed(self):
        """medpy 的 asd 有向：偏心且大小不同的两个体，交换 pred/ref 结果不同。"""
        pred = np.zeros((20, 20, 20), bool)
        pred[2:14, 2:14, 2:14] = True
        ref = np.zeros((20, 20, 20), bool)
        ref[8:12, 8:12, 8:12] = True
        a = float(metric.binary.asd(pred, ref))
        b = float(metric.binary.asd(ref, pred))
        self.assertGreater(abs(a - b), 1.0)
        self.assertAlmostEqual(a, 5.451881, places=4)
        self.assertAlmostEqual(b, 2.482143, places=4)


if __name__ == "__main__":
    unittest.main()
