"""生成空间元数据 sidecar（只读原始 NIfTI，不写回任何数据）。

输出
----
``data/spatial/spatial_index.csv``
    一帧一行，记录头部原始字段、来源、几何可信度与单位状态。

``data/spatial/README.md``
    字段说明与已知限制。

设计约束（A1/A5）
-----------------
* frame 批 pixdim 单位未证实，字段名为 ``pixdim_*`` 与 ``spacing_axis_*``，
  **不出现 mm**；``spacing_usable_as_mm`` 一律为 false。
* 不做单位换算，不推测物理间距。
* 保留上游镜像、README 声明与重采样历史。

用法::

    D:/anaconda/111/envs/torch311/python.exe scripts/build_spatial_sidecar.py
"""

from __future__ import annotations

import csv
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

from mseg.data.spatial import (  # noqa: E402
    CSV_FIELDS,
    build_record,
)

RAW = ROOT.parent / "project-015-BCP复现" / "inputs" / "ACDC_raw"
OUT_DIR = ROOT / "data" / "spatial"

MIRROR_NOTES = {
    "MedOtter/ACDC": (
        "README: 'No voxel intensities or segmentation labels were altered'"
        " — 只承诺强度与标签，未提及几何"
    ),
    "mathpluscode/ACDC": (
        "README: 'resampled to 1mm x 1mm x 10mm' + 'center cropped at the left "
        "ventricle mask center' + '192 x 192 pixels'"
    ),
}
RESAMPLING = {
    "MedOtter/ACDC": ("unknown", ""),
    "mathpluscode/ACDC": (
        "documented",
        "resampled to 1mm x 1mm x 10mm; center cropped at LV mask center; 192x192",
    ),
}


def phase_of(case: str) -> str:
    """由文件名判定时相：frame01 / sax_ed 为 ED，其余为 ES。"""
    lowered = case.lower()
    if lowered.endswith("frame01") or lowered.endswith("sax_ed"):
        return "ED"
    return "ES"


def mirror_of(case: str) -> str:
    """由命名判定上游镜像。"""
    return "mathpluscode/ACDC" if "_sax_" in case.lower() else "MedOtter/ACDC"


def main() -> int:
    if not RAW.exists():
        print(f"[ERROR] 找不到原始数据目录：{RAW}")
        return 2

    records = []
    for split in ("training", "testing"):
        split_dir = RAW / split
        if not split_dir.exists():
            continue
        for patient_dir in sorted(p for p in split_dir.iterdir() if p.is_dir()):
            for nii in sorted(patient_dir.glob("*.nii.gz")):
                if nii.name.endswith("_gt.nii.gz"):
                    continue
                case = nii.name[: -len(".nii.gz")]
                mirror = mirror_of(case)
                history, note = RESAMPLING[mirror]
                records.append(
                    build_record(
                        case=case,
                        split=split,
                        phase=phase_of(case),
                        nifti_path=nii,
                        upstream_mirror=mirror,
                        upstream_note=MIRROR_NOTES[mirror],
                        resampling_history=history,
                        resampling_note=note,
                        gt_path=patient_dir / (case + "_gt.nii.gz"),
                    )
                )

    if not records:
        print("[ERROR] 没有扫描到任何 NIfTI")
        return 2

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    csv_path = OUT_DIR / "spatial_index.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for rec in records:
            writer.writerow(rec.to_row())

    print(f"已写出 {csv_path}")
    print(f"  记录数：{len(records)}")
    print(f"  按来源：{dict(Counter(r.upstream_mirror for r in records))}")
    print(f"  按划分：{dict(Counter(r.split for r in records))}")
    print(f"  按几何状态：{dict(Counter(r.geometry_status for r in records))}")
    print(f"  按单位状态：{dict(Counter(r.unit_status for r in records))}")
    print(f"  GT 头部与图像一致：{dict(Counter(r.gt_header_matches_image for r in records))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
