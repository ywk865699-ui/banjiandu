"""合成数据测试：几何分类与 spacing 取值规则（不读真实文件）。"""

from __future__ import annotations

import unittest

from mseg.data.spatial import (
    GEOM_CONSISTENT,
    GEOM_INCONSISTENT,
    UNIT_DECLARED_MM,
    UNIT_UNDECLARED,
    classify_geometry,
    spacing_for_case,
)


class TestClassifyGeometry(unittest.TestCase):
    def test_frame_like_is_inconsistent_and_undeclared(self):
        # frame 批实测：pixdim=(1.5625,1.5625,10)，sform 列范数=(1,1,1)，units=0
        geom, unit = classify_geometry(
            (1.5625, 1.5625, 10.0), (1.0, 1.0, 1.0), 0, 2
        )
        self.assertEqual(geom, GEOM_INCONSISTENT)
        self.assertEqual(unit, UNIT_UNDECLARED)

    def test_sax_like_is_consistent_and_mm(self):
        # sax 批实测：pixdim=(1,1,10)，sform 列范数=(1,1,10)，units=10
        geom, unit = classify_geometry((1.0, 1.0, 10.0), (1.0, 1.0, 10.0), 10, 1)
        self.assertEqual(geom, GEOM_CONSISTENT)
        self.assertEqual(unit, UNIT_DECLARED_MM)

    def test_mm_units_but_scale_mismatch_still_inconsistent(self):
        geom, unit = classify_geometry((2.0, 2.0, 5.0), (1.0, 1.0, 1.0), 2, 1)
        self.assertEqual(geom, GEOM_INCONSISTENT)
        self.assertEqual(unit, UNIT_DECLARED_MM)

    def test_no_sform_falls_back_to_consistent(self):
        geom, _ = classify_geometry((1.0, 1.0, 1.0), (1.0, 1.0, 1.0), 0, 0)
        self.assertEqual(geom, GEOM_CONSISTENT)


def _row(
    case: str,
    *,
    unit: str = "mm",
    geometry: str = "header_consistent",
    usable: str = "true",
    s: str = "10.0",
    h: str = "1.0",
    w: str = "1.0",
) -> dict[str, str]:
    """构造一条 sidecar 行（字段值与 CSV 一样都是字符串）。"""
    return {
        "case": case,
        "spacing_unit": unit,
        "geometry_status": geometry,
        "spacing_usable_as_mm": usable,
        "spacing_axis_s": s,
        "spacing_axis_h": h,
        "spacing_axis_w": w,
    }


class TestSpacingForCase(unittest.TestCase):
    """五条准入条件：单位 / 几何 / 可用标记 / 数值 / 顺序。"""

    def setUp(self):
        self.index = {
            "frame_case": _row(
                "frame_case",
                unit="undeclared",
                geometry="internally_inconsistent",
                usable="false",
                h="1.5625",
                w="1.5625",
            ),
            "sax_case": _row("sax_case"),
        }

    # --- 正常路径 ---

    def test_sax_valid_returns_mm_spacing(self):
        self.assertEqual(spacing_for_case("sax_case", self.index), (10.0, 1.0, 1.0))

    def test_return_order_is_s_h_w(self):
        """三个值互不相同，确认顺序严格是 (S, H, W)。"""
        idx = {"c": _row("c", s="10.0", h="1.5", w="2.5")}
        self.assertEqual(spacing_for_case("c", idx), (10.0, 1.5, 2.5))

    # --- 条件 1：单位 ---

    def test_frame_undeclared_unit_returns_none(self):
        self.assertIsNone(spacing_for_case("frame_case", self.index))

    def test_no_unverified_bypass(self):
        """没有绕过开关，防止未验证 spacing 被静默当成毫米。"""
        with self.assertRaises(TypeError):
            spacing_for_case("frame_case", self.index, allow_unverified=True)

    def test_frame_raw_values_available_with_status(self):
        """原始值仍可从 sidecar 行读取，且同行带单位状态。"""
        row = self.index["frame_case"]
        self.assertEqual(float(row["spacing_axis_s"]), 10.0)
        self.assertEqual(row["spacing_unit"], "undeclared")

    # --- 条件 2：几何 ---

    def test_mm_but_inconsistent_geometry_rejected(self):
        idx = {"c": _row("c", geometry="internally_inconsistent")}
        self.assertIsNone(spacing_for_case("c", idx))

    def test_mm_but_unknown_geometry_rejected(self):
        idx = {"c": _row("c", geometry="something_else")}
        self.assertIsNone(spacing_for_case("c", idx))

    # --- 条件 3：可用标记 ---

    def test_mm_but_usable_flag_false_rejected(self):
        idx = {"c": _row("c", usable="false")}
        self.assertIsNone(spacing_for_case("c", idx))

    def test_mm_but_usable_flag_missing_rejected(self):
        row = _row("c")
        del row["spacing_usable_as_mm"]
        self.assertIsNone(spacing_for_case("c", {"c": row}))

    # --- 条件 4：数值 ---

    def test_missing_spacing_raises(self):
        row = _row("c")
        del row["spacing_axis_h"]
        with self.assertRaises(ValueError):
            spacing_for_case("c", {"c": row})

    def test_empty_spacing_raises(self):
        with self.assertRaises(ValueError):
            spacing_for_case("c", {"c": _row("c", w="")})

    def test_non_numeric_spacing_raises(self):
        with self.assertRaises(ValueError):
            spacing_for_case("c", {"c": _row("c", h="abc")})

    def test_non_finite_spacing_raises(self):
        for bad in ("nan", "inf", "-inf"):
            with self.subTest(value=bad):
                with self.assertRaises(ValueError):
                    spacing_for_case("c", {"c": _row("c", s=bad)})

    def test_non_positive_spacing_raises(self):
        for bad in ("0", "0.0", "-1.0"):
            with self.subTest(value=bad):
                with self.assertRaises(ValueError):
                    spacing_for_case("c", {"c": _row("c", w=bad)})

    # --- 其他 ---

    def test_unknown_case_raises(self):
        with self.assertRaises(KeyError):
            spacing_for_case("nope", self.index)


if __name__ == "__main__":
    unittest.main()
