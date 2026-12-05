"""空间元数据提取与 sidecar 生成（只读）。

决策约束（A1 / A5，2026-12-04 批准）：

* frame 批 pixdim 的**单位未经证实**，字段名一律不含 ``mm``；
* 只记录原始值与不确定状态，不做任何单位换算或推测；
* 必须保留来源、原始字段名、几何可信度与转换过程。

数组轴序固定为 ``(S, H, W) = (k, i, j)``，由 ``acdc_to_h5.py`` 的
``np.transpose(..., (2, 0, 1))`` 决定。因此按数组轴排列的 spacing 为
``(pixdim[2], pixdim[0], pixdim[1])``——**不是** SimpleITK 的 ``(x, y, z)``，
也不是它的简单反转（两者仅在面内各向同性时数值相同）。
"""

from __future__ import annotations

import hashlib
import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

#: NIfTI ``xyzt_units`` 字节到可读标签的映射（NIfTI-1 规范）
UNIT_LABELS: dict[int, str] = {
    0: "UNKNOWN",
    1: "meter",
    2: "mm",
    3: "micron",
    8: "sec",
    10: "mm+sec",
    16: "msec",
    18: "mm+msec",
    24: "usec",
}

#: 数组轴序（由转换脚本固定）
ARRAY_AXIS_ORDER = ("S", "H", "W")
#: 数组轴对应的 NIfTI 轴
ARRAY_AXIS_SOURCE = ("k", "i", "j")
#: 声明了毫米的 xyzt_units 取值
MM_UNIT_CODES = frozenset({2, 10, 18})

GEOM_CONSISTENT = "header_consistent"
GEOM_INCONSISTENT = "internally_inconsistent"

UNIT_DECLARED_MM = "mm"
UNIT_UNDECLARED = "undeclared"

#: 允许返回毫米 spacing 的几何状态（只有头部自洽才算）
TRUSTED_GEOMETRY = frozenset({GEOM_CONSISTENT})

#: sidecar CSV 里表示「真」的字符串（CSV 写出的是 "true"/"false"）
_TRUE_TOKENS = frozenset({"true", "1", "yes"})

#: 按数组轴 (S, H, W) 排列的 spacing 字段名，顺序即返回顺序
SPACING_FIELDS = ("spacing_axis_s", "spacing_axis_h", "spacing_axis_w")


def sha256_of(path: str | Path, chunk: int = 1 << 20) -> str:
    """计算文件 sha256（分块读取，避免整文件入内存）。"""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            block = f.read(chunk)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def read_nifti_header(path: str | Path) -> dict[str, Any]:
    """读取 NIfTI 头部的原始字段（不做几何重建）。

    nibabel 采用延迟导入，便于在没有 nibabel 的环境里测试纯逻辑函数。
    """
    import nibabel as nib

    img = nib.load(str(path))
    hdr = img.header
    pixdim = tuple(float(x) for x in hdr.get_zooms()[:3])
    srow = tuple(
        tuple(float(x) for x in hdr[f"srow_{axis}"])
        for axis in ("x", "y", "z")
    )
    norms = tuple(
        float(sum(srow[r][c] ** 2 for r in range(3)) ** 0.5) for c in range(3)
    )
    return {
        "dim": tuple(int(x) for x in hdr["dim"][1:4]),
        "pixdim": pixdim,
        "xyzt_units_byte": int(hdr["xyzt_units"]),
        "qform_code": int(hdr["qform_code"]),
        "sform_code": int(hdr["sform_code"]),
        "srow": srow,
        "sform_column_norms": norms,
        "axcodes": tuple(nib.aff2axcodes(img.affine)),
    }


def classify_geometry(
    pixdim: tuple[float, float, float],
    sform_column_norms: tuple[float, float, float],
    xyzt_units_byte: int,
    sform_code: int,
    *,
    tol: float = 1e-3,
) -> tuple[str, str]:
    """判定几何一致性与单位状态。

    返回 ``(geometry_status, unit_status)``。

    判定规则（只描述头部自身是否自洽，不推断成因）：

    * ``sform_code > 0`` 且 sform 列范数与 pixdim 不符 → ``internally_inconsistent``；
    * ``xyzt_units`` 未声明毫米 → ``unit_status = undeclared``。
    """
    norms_match = all(
        abs(a - b) <= tol * max(1.0, abs(b))
        for a, b in zip(sform_column_norms, pixdim, strict=True)
    )
    if sform_code > 0 and not norms_match:
        geometry = GEOM_INCONSISTENT
    else:
        geometry = GEOM_CONSISTENT
    unit = UNIT_DECLARED_MM if xyzt_units_byte in MM_UNIT_CODES else UNIT_UNDECLARED
    return geometry, unit


@dataclass(frozen=True)
class GeometryRecord:
    """一条空间元数据记录（一行 sidecar）。"""

    case: str
    split: str
    phase: str
    nifti_path: str
    nifti_sha256: str
    upstream_mirror: str
    upstream_note: str
    dim_i: int
    dim_j: int
    dim_k: int
    pixdim_i: float
    pixdim_j: float
    pixdim_k: float
    xyzt_units_byte: int
    xyzt_units_label: str
    qform_code: int
    sform_code: int
    sform_col_norm_i: float
    sform_col_norm_j: float
    sform_col_norm_k: float
    axcodes: str
    geometry_status: str
    unit_status: str
    spacing_axis_s: float
    spacing_axis_h: float
    spacing_axis_w: float
    spacing_unit: str
    spacing_usable_as_mm: bool
    resampling_history: str
    resampling_note: str
    gt_header_matches_image: bool
    source_field_pixdim: str
    source_field_units: str

    def to_row(self) -> dict[str, Any]:
        """转成 CSV 行（布尔值写成小写字符串，便于跨工具读取）。"""
        row = asdict(self)
        for key in ("spacing_usable_as_mm", "gt_header_matches_image"):
            row[key] = "true" if row[key] else "false"
        return row


CSV_FIELDS: tuple[str, ...] = tuple(GeometryRecord.__dataclass_fields__)


def build_record(
    *,
    case: str,
    split: str,
    phase: str,
    nifti_path: Path,
    upstream_mirror: str,
    upstream_note: str,
    resampling_history: str,
    resampling_note: str,
    gt_path: Path | None = None,
) -> GeometryRecord:
    """从单个 NIfTI 构建一条记录。"""
    hdr = read_nifti_header(nifti_path)
    geom, unit = classify_geometry(
        hdr["pixdim"],
        hdr["sform_column_norms"],
        hdr["xyzt_units_byte"],
        hdr["sform_code"],
    )

    gt_matches = False
    if gt_path is not None and gt_path.exists():
        gt_hdr = read_nifti_header(gt_path)
        gt_matches = (
            gt_hdr["dim"] == hdr["dim"]
            and gt_hdr["pixdim"] == hdr["pixdim"]
            and gt_hdr["srow"] == hdr["srow"]
        )

    return GeometryRecord(
        case=case,
        split=split,
        phase=phase,
        nifti_path=str(nifti_path),
        nifti_sha256=sha256_of(nifti_path),
        upstream_mirror=upstream_mirror,
        upstream_note=upstream_note,
        dim_i=hdr["dim"][0],
        dim_j=hdr["dim"][1],
        dim_k=hdr["dim"][2],
        pixdim_i=hdr["pixdim"][0],
        pixdim_j=hdr["pixdim"][1],
        pixdim_k=hdr["pixdim"][2],
        xyzt_units_byte=hdr["xyzt_units_byte"],
        xyzt_units_label=UNIT_LABELS.get(
            hdr["xyzt_units_byte"], f"code={hdr['xyzt_units_byte']}"
        ),
        qform_code=hdr["qform_code"],
        sform_code=hdr["sform_code"],
        sform_col_norm_i=hdr["sform_column_norms"][0],
        sform_col_norm_j=hdr["sform_column_norms"][1],
        sform_col_norm_k=hdr["sform_column_norms"][2],
        axcodes="".join(hdr["axcodes"]),
        geometry_status=geom,
        unit_status=unit,
        # 数组轴 (S,H,W) = (k,i,j) → 取 pixdim 的顺序为 (k, i, j)
        spacing_axis_s=hdr["pixdim"][2],
        spacing_axis_h=hdr["pixdim"][0],
        spacing_axis_w=hdr["pixdim"][1],
        spacing_unit=unit,
        # 只有头部明确声明毫米时，才认为该值可当毫米用；否则一律 False
        spacing_usable_as_mm=(unit == UNIT_DECLARED_MM),
        resampling_history=resampling_history,
        resampling_note=resampling_note,
        gt_header_matches_image=gt_matches,
        source_field_pixdim="pixdim[1],pixdim[2],pixdim[3]",
        source_field_units="xyzt_units(byte 123)",
    )


def load_index(path: str | Path) -> dict[str, dict[str, str]]:
    """读取 sidecar CSV，返回 ``{case: row}``。"""
    import csv

    with open(path, newline="", encoding="utf-8") as f:
        return {row["case"]: row for row in csv.DictReader(f)}


def _is_true(value: object) -> bool:
    """解析 sidecar 的布尔字段：只有明确的真值才算真（``bool("false")`` 为 True，不能用）。"""
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in _TRUE_TOKENS
    return False


def _require_positive_finite(row: dict[str, str], field: str) -> float:
    """取出一个必须为有限正数的 spacing 字段。

    Raises
    ------
    ValueError
        字段缺失、非数值、非有限或非正——属于 sidecar 数据损坏，
        必须显式报错，不得静默当作「不可信」放行。
    """
    case = row.get("case")
    raw = row.get(field)
    if raw is None or str(raw).strip() == "":
        raise ValueError(f"sidecar 缺少字段 {field!r}（case={case!r}）")
    try:
        value = float(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"字段 {field!r} 不是数值：{raw!r}（case={case!r}）") from exc
    if not math.isfinite(value):
        raise ValueError(f"字段 {field!r} 不是有限数：{raw!r}（case={case!r}）")
    if value <= 0:
        raise ValueError(f"字段 {field!r} 必须为正：{raw!r}（case={case!r}）")
    return value


def spacing_for_case(
    case: str,
    index: dict[str, dict[str, str]],
) -> tuple[float, float, float] | None:
    """按数组轴序返回 ``(S, H, W)`` 的 spacing（**单位 mm**）；任一条件不满足返回 ``None``。

    放行需**同时**满足五条：

    1. ``spacing_unit`` 明确为 ``mm``；
    2. ``geometry_status`` 属于已确认一致的状态（``header_consistent``）；
    3. ``spacing_usable_as_mm`` 明确为真；
    4. 三个 spacing 值均为**有限正数**；
    5. 返回顺序严格为 ``(S, H, W)``（由字段名顺序保证）。

    条件 1–3 不满足 → 返回 ``None``（正常的「不可信」，调用方回退到 voxel units）。
    条件 4 不满足 → 抛 ``ValueError``（sidecar 数据损坏，必须显式暴露）。
    没有绕过开关：返回裸元组会丢掉单位与可信度，下游无法自证安全。
    需要查看 frame 的原始值时，直接读 sidecar 的 ``pixdim_*`` 字段——那一行
    同时带着 ``unit_status`` 与 ``geometry_status``，不会被误当毫米。
    """
    row = index.get(case)
    if row is None:
        raise KeyError(f"sidecar 中没有病例 {case!r}")

    if row.get("spacing_unit") != UNIT_DECLARED_MM:
        return None
    if row.get("geometry_status") not in TRUSTED_GEOMETRY:
        return None
    if not _is_true(row.get("spacing_usable_as_mm")):
        return None

    values = tuple(_require_positive_finite(row, field) for field in SPACING_FIELDS)
    return values
