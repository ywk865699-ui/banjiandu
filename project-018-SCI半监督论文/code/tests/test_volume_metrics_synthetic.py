"""合成数据测试：三维整卷指标与空预测语义（不依赖真实数据）。"""

from __future__ import annotations

import unittest

import numpy as np
from mseg.evaluation.volume_metrics import (
    STATUS_BOTH_EMPTY,
    STATUS_EMPTY_PREDICTION,
    STATUS_EMPTY_REFERENCE,
    STATUS_OK,
    compute_case_metrics,
    validate_spacing,
)


def shift_pair(shape: tuple[int, ...], axis: int, size: int = 3, n: int = 1):
    """在指定轴上把立方体整体平移 n 个体素，返回 (pred, ref) 标签数组。"""
    ref = np.zeros(shape, np.uint8)
    pred = np.zeros(shape, np.uint8)
    base = [slice(3, 3 + size)] * len(shape)
    ref[tuple(base)] = 1
    moved = list(base)
    moved[axis] = slice(3 + n, 3 + size + n)
    pred[tuple(moved)] = 1
    return pred, ref


class TestSpacingValidation(unittest.TestCase):
    def test_length_must_match_ndim(self):
        with self.assertRaises(ValueError):
            validate_spacing((1.0, 2.0, 3.0), 2)
        with self.assertRaises(ValueError):
            validate_spacing((1.0, 2.0), 3)

    def test_scalar_broadcast(self):
        self.assertEqual(validate_spacing(2.5, 3), (2.5, 2.5, 2.5))

    def test_none_passthrough(self):
        self.assertIsNone(validate_spacing(None, 3))

    def test_reject_non_positive(self):
        with self.assertRaises(ValueError):
            validate_spacing((1.0, 0.0, 1.0), 3)


class TestSpacingAxisMapping(unittest.TestCase):
    """spacing 必须与数组轴一一对应。"""

    def test_3d_axis0_uses_first_spacing(self):
        pred, ref = shift_pair((10, 20, 30), axis=0)
        m = compute_case_metrics(pred, ref, 1, spacing=(10.0, 1.5, 2.0))
        self.assertAlmostEqual(m.hd95, 10.0, places=6)

    def test_3d_axis1_uses_second_spacing(self):
        pred, ref = shift_pair((10, 20, 30), axis=1)
        m = compute_case_metrics(pred, ref, 1, spacing=(10.0, 1.5, 2.0))
        self.assertAlmostEqual(m.hd95, 1.5, places=6)

    def test_3d_axis2_uses_third_spacing(self):
        pred, ref = shift_pair((10, 20, 30), axis=2)
        m = compute_case_metrics(pred, ref, 1, spacing=(10.0, 1.5, 2.0))
        self.assertAlmostEqual(m.hd95, 2.0, places=6)

    def test_2d_axis0_and_axis1(self):
        p0, r0 = shift_pair((20, 30), axis=0)
        m0 = compute_case_metrics(p0, r0, 1, spacing=(2.0, 3.0))
        self.assertAlmostEqual(m0.hd95, 2.0, places=6)
        p1, r1 = shift_pair((20, 30), axis=1)
        m1 = compute_case_metrics(p1, r1, 1, spacing=(2.0, 3.0))
        self.assertAlmostEqual(m1.hd95, 3.0, places=6)

    def test_3d_spacing_rejected_on_2d_array(self):
        pred, ref = shift_pair((20, 30), axis=0)
        with self.assertRaises(ValueError):
            compute_case_metrics(pred, ref, 1, spacing=(1.5, 1.5, 10.0))


class TestEmptySemantics(unittest.TestCase):
    def setUp(self):
        self.shape = (6, 12, 12)
        self.ref = np.zeros(self.shape, np.uint8)
        self.ref[2:5, 3:7, 3:7] = 1

    def test_normal_case(self):
        m = compute_case_metrics(self.ref.copy(), self.ref, 1)
        self.assertEqual(m.status, STATUS_OK)
        self.assertAlmostEqual(m.dice, 1.0, places=6)
        self.assertAlmostEqual(m.hd95, 0.0, places=6)

    def test_empty_prediction_dice_zero_distance_undefined(self):
        empty = np.zeros(self.shape, np.uint8)
        m = compute_case_metrics(empty, self.ref, 1)
        self.assertEqual(m.status, STATUS_EMPTY_PREDICTION)
        self.assertEqual(m.dice, 0.0)
        self.assertIsNone(m.hd95)
        self.assertIsNone(m.asd)
        self.assertFalse(m.has_distance)

    def test_empty_reference_all_undefined(self):
        empty = np.zeros(self.shape, np.uint8)
        m = compute_case_metrics(self.ref.copy(), empty, 1)
        self.assertEqual(m.status, STATUS_EMPTY_REFERENCE)
        self.assertIsNone(m.dice)
        self.assertIsNone(m.hd95)
        self.assertIsNone(m.asd)

    def test_both_empty(self):
        empty = np.zeros(self.shape, np.uint8)
        m = compute_case_metrics(empty, empty.copy(), 1)
        self.assertEqual(m.status, STATUS_BOTH_EMPTY)
        self.assertIsNone(m.dice)
        self.assertIsNone(m.hd95)

    def test_class_absent_in_both_is_both_empty(self):
        m = compute_case_metrics(self.ref.copy(), self.ref, 3)
        self.assertEqual(m.status, STATUS_BOTH_EMPTY)


if __name__ == "__main__":
    unittest.main()
