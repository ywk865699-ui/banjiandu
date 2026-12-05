"""合成数据测试：聚合必须暴露有效样本数与空预测比例（A2）。"""

from __future__ import annotations

import unittest

from mseg.evaluation.aggregate import aggregate_class, format_table
from mseg.evaluation.volume_metrics import (
    STATUS_BOTH_EMPTY,
    STATUS_EMPTY_PREDICTION,
    STATUS_EMPTY_REFERENCE,
    STATUS_OK,
    CaseMetrics,
)


def make(case: str, status: str, dice, hd95, asd, cid: int = 1) -> CaseMetrics:
    return CaseMetrics(case, cid, status, dice, hd95, asd, 100, 100)


class TestAggregate(unittest.TestCase):
    def setUp(self):
        self.metrics = [
            make("c1", STATUS_OK, 0.9, 2.0, 0.5),
            make("c2", STATUS_OK, 0.7, 4.0, 1.5),
            make("c3", STATUS_EMPTY_PREDICTION, 0.0, None, None),
            make("c4", STATUS_EMPTY_REFERENCE, None, None, None),
            make("c5", STATUS_BOTH_EMPTY, None, None, None),
        ]

    def test_counts(self):
        a = aggregate_class(1, self.metrics)
        self.assertEqual(a.n_cases, 5)
        self.assertEqual(a.n_ok, 2)
        self.assertEqual(a.n_valid_distance, 2)
        self.assertEqual(a.n_empty_prediction, 1)
        self.assertEqual(a.n_empty_reference, 1)
        self.assertEqual(a.n_both_empty, 1)
        self.assertAlmostEqual(a.empty_prediction_rate, 0.2)

    def test_dice_includes_empty_prediction_zero(self):
        a = aggregate_class(1, self.metrics)
        # (0.9 + 0.7 + 0.0) / 3，空参考与双空不参与
        self.assertAlmostEqual(a.dice_mean, 1.6 / 3, places=6)

    def test_distance_only_valid_cases(self):
        a = aggregate_class(1, self.metrics)
        self.assertAlmostEqual(a.hd95_mean, 3.0)
        self.assertAlmostEqual(a.asd_mean, 1.0)

    def test_all_undefined_returns_none(self):
        rows = [make("c1", STATUS_EMPTY_PREDICTION, 0.0, None, None)]
        a = aggregate_class(1, rows)
        self.assertIsNone(a.hd95_mean)
        self.assertIsNone(a.asd_mean)
        self.assertAlmostEqual(a.empty_prediction_rate, 1.0)

    def test_table_shows_undefined_and_n(self):
        rows = [make("c1", STATUS_EMPTY_PREDICTION, 0.0, None, None)]
        table = format_table([aggregate_class(1, rows)])
        self.assertIn("undefined", table)
        self.assertIn("n_valid_dist", table)
        self.assertIn("empty_rate", table)

    def test_empty_input(self):
        a = aggregate_class(1, [])
        self.assertEqual(a.n_cases, 0)
        self.assertEqual(a.empty_prediction_rate, 0.0)
        self.assertIsNone(a.dice_mean)


if __name__ == "__main__":
    unittest.main()
