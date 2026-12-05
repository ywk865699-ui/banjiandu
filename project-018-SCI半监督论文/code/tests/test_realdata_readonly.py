"""真实数据只读测试：读取 015 的 NIfTI / H5 / 权重，不做任何写入。

覆盖三项：
1. frame 与 sax 的头部几何分类与 spacing 排列；
2. H5 轴序 ``(S,H,W)`` 与「未转置」的内容级证据；
3. 015 两个权重的封装格式识别（只读加载）。
"""

from __future__ import annotations

import unittest
from pathlib import Path

import numpy as np
from mseg.data.h5_io import read_volume
from mseg.data.spatial import (
    GEOM_CONSISTENT,
    GEOM_INCONSISTENT,
    UNIT_DECLARED_MM,
    UNIT_UNDECLARED,
    build_record,
)
from mseg.utils.checkpoint import load_state_dict

P018 = Path(__file__).resolve().parents[2]
P015 = P018.parent / "project-015-BCP复现"
RAW = P015 / "inputs" / "ACDC_raw" / "training"
H5 = P015 / "inputs" / "ACDC" / "data"

FRAME_NII = RAW / "patient001" / "patient001_frame01.nii.gz"
FRAME_GT = RAW / "patient001" / "patient001_frame01_gt.nii.gz"
FRAME_H5 = H5 / "patient001_frame01.h5"
SAX_NII = RAW / "patient071" / "patient071_sax_ed.nii.gz"
SAX_GT = RAW / "patient071" / "patient071_sax_ed_gt.nii.gz"
PRE_TRAIN = (
    P015 / "src" / "BCP" / "code" / "model" / "BCP" / "LA_BCP_4_labeled"
    / "pre_train" / "VNet_best_model.pth"
)
SELF_TRAIN = (
    P015 / "src" / "BCP" / "code" / "model" / "BCP" / "LA_BCP_4_labeled"
    / "self_train" / "VNet_best_model.pth"
)


@unittest.skipUnless(FRAME_NII.exists(), "缺少 015 的 frame 原始数据")
class TestFrameHeader(unittest.TestCase):
    def test_frame_geometry_is_internally_inconsistent(self):
        rec = build_record(
            case="patient001_frame01",
            split="training",
            phase="ED",
            nifti_path=FRAME_NII,
            upstream_mirror="MedOtter/ACDC",
            upstream_note="README: intensities/labels unaltered; geometry not addressed",
            resampling_history="unknown",
            resampling_note="",
            gt_path=FRAME_GT,
        )
        self.assertEqual(rec.geometry_status, GEOM_INCONSISTENT)
        self.assertEqual(rec.unit_status, UNIT_UNDECLARED)
        self.assertEqual(rec.xyzt_units_byte, 0)
        self.assertEqual(rec.sform_code, 2)
        # 数组轴序 (S,H,W) = (k,i,j)
        self.assertAlmostEqual(rec.spacing_axis_s, 10.0)
        self.assertAlmostEqual(rec.spacing_axis_h, 1.5625)
        self.assertAlmostEqual(rec.spacing_axis_w, 1.5625)
        self.assertFalse(rec.spacing_usable_as_mm)
        self.assertTrue(rec.gt_header_matches_image)


@unittest.skipUnless(SAX_NII.exists(), "缺少 015 的 sax 原始数据")
class TestSaxHeader(unittest.TestCase):
    def test_sax_header_consistent_and_mm(self):
        rec = build_record(
            case="patient071_sax_ed",
            split="training",
            phase="ED",
            nifti_path=SAX_NII,
            upstream_mirror="mathpluscode/ACDC",
            upstream_note="README: resampled to 1x1x10mm, center cropped, 192x192",
            resampling_history="documented",
            resampling_note="resampled to 1mm x 1mm x 10mm; center cropped at LV mask center",
            gt_path=SAX_GT,
        )
        self.assertEqual(rec.geometry_status, GEOM_CONSISTENT)
        self.assertEqual(rec.unit_status, UNIT_DECLARED_MM)
        self.assertEqual(rec.xyzt_units_byte, 10)
        self.assertAlmostEqual(rec.spacing_axis_s, 10.0)
        self.assertAlmostEqual(rec.spacing_axis_h, 1.0)
        self.assertAlmostEqual(rec.spacing_axis_w, 1.0)
        self.assertTrue(rec.spacing_usable_as_mm)


@unittest.skipUnless(FRAME_H5.exists(), "缺少 015 的 H5 数据")
class TestH5AxisLayout(unittest.TestCase):
    def test_h5_shape_is_s_h_w(self):
        image, label = read_volume(FRAME_H5)
        self.assertEqual(image.ndim, 3)
        self.assertEqual(image.shape, (10, 216, 256))
        self.assertEqual(label.shape, image.shape)

    def test_slice_matches_nifti_without_transpose(self):
        import nibabel as nib

        _, label = read_volume(FRAME_H5)
        gt = nib.load(str(FRAME_GT)).get_fdata().astype(np.uint8)
        k = 5
        # frame 为非方阵 (216,256)，形状本身就排除了转置；再逐元素确认内容一致
        self.assertEqual(gt[:, :, k].shape, label[k].shape)
        self.assertEqual(int((gt[:, :, k] != label[k]).sum()), 0)

    def test_sax_square_volume_not_transposed(self):
        if not (H5 / "patient071_frame01.h5").exists():
            self.skipTest("缺少 sax 的 H5")
        import nibabel as nib

        _, label = read_volume(H5 / "patient071_frame01.h5")
        gt = nib.load(str(SAX_GT)).get_fdata().astype(np.uint8)
        k = 5
        self.assertEqual(int((gt[:, :, k] != label[k]).sum()), 0)
        self.assertGreater(int((gt[:, :, k].T != label[k]).sum()), 0)


@unittest.skipUnless(PRE_TRAIN.exists(), "缺少 015 权重")
class TestCheckpointFormats(unittest.TestCase):
    def test_pre_train_is_wrapped(self):
        state, meta = load_state_dict(PRE_TRAIN)
        self.assertEqual(meta["format"], "wrapped_net_opt")
        self.assertTrue(meta["has_optimizer"])
        self.assertEqual(len(state), 259)

    def test_self_train_is_raw(self):
        state, meta = load_state_dict(SELF_TRAIN)
        self.assertEqual(meta["format"], "state_dict")
        self.assertFalse(meta["has_optimizer"])
        self.assertEqual(len(state), 259)


if __name__ == "__main__":
    unittest.main()
