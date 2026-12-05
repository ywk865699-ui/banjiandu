"""三维整卷评估指标（A1 决策：保持 3D 整卷形态）。

距离单位
--------
* ``spacing=None`` 时，MedPy 使用**单位体素间距**，距离单位为
  **voxel units（体素单位）**——不是毫米，也不是「像素」。当前 ACDC 评估即此口径。
* 只有显式传入**已证实为毫米**的 spacing，距离才是 **mm units**。
* frame 批的 pixdim 单位未证实，**其 HD95/ASD 只能报 voxel units，不得标 mm**；
  也不得与 sax 的 mm 结果当作同一物理单位比较。

关键约定
--------
1. **数组轴序是 (S, H, W) = (k, i, j)**，不是 SimpleITK 的 (z, y, x)。
   传入的 ``spacing`` 必须与数组轴一一对应，即 ``(pixdim[2], pixdim[0], pixdim[1])``。
2. ``spacing=None`` 表示按体素计数（voxel units），这是当前默认。
3. 空预测且 GT 非空时：**Dice 自然为 0，HD95/ASD 记为 None（undefined）**——
   不得记 0（A2 决策，已批准）。
4. 空参考与双空**没有负责人批准的科研口径**，本模块只做工程防护：返回
   ``None`` 并打状态标记，避免崩溃或误记为 0。它们不构成评估协议。
   当前 ACDC 划分 200 卷三类齐全，这两条分支不可达。
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

#: 正常计算
STATUS_OK = "ok"
#: A2 已批准：GT 非空、预测为空 → Dice 0，距离指标 undefined
STATUS_EMPTY_PREDICTION = "empty_prediction"
#: **工程防护**，无已批准的科研口径（当前 ACDC 划分不可达）
STATUS_EMPTY_REFERENCE = "empty_reference"
#: **工程防护**，无已批准的科研口径（当前 ACDC 划分不可达）
STATUS_BOTH_EMPTY = "both_empty"

#: 距离指标无定义的状态集合
UNDEFINED_DISTANCE_STATUSES = frozenset(
    {STATUS_EMPTY_PREDICTION, STATUS_EMPTY_REFERENCE, STATUS_BOTH_EMPTY}
)


@dataclass(frozen=True)
class CaseMetrics:
    """单个病例、单个类别的指标。

    ``hd95`` / ``asd`` 为 ``None`` 表示该指标无定义，而不是 0。
    """

    case: str
    class_id: int
    status: str
    dice: float | None
    hd95: float | None
    asd: float | None
    n_pred_voxels: int
    n_ref_voxels: int

    @property
    def has_distance(self) -> bool:
        """距离指标是否有效。"""
        return self.hd95 is not None and self.asd is not None


def validate_spacing(
    spacing: Sequence[float] | float | None, ndim: int
) -> tuple[float, ...] | None:
    """校验 spacing 长度与数组维数一致。

    标量视为各轴同值。序列长度不等于 ``ndim`` 时直接报错——三维 spacing
    传给二维数组会抛 ``ValueError``，而不是静默算错。
    """
    if spacing is None:
        return None
    if np.isscalar(spacing):
        value = float(spacing)
        if value <= 0:
            raise ValueError(f"spacing 必须为正数，实际 {value!r}")
        return tuple([value] * ndim)
    seq = tuple(float(x) for x in spacing)
    if len(seq) != ndim:
        raise ValueError(
            f"spacing 长度 {len(seq)} 与数组维数 {ndim} 不符；必须按数组轴顺序给出"
            "（3D 数组需 3 个值，2D 数组需 2 个值）"
        )
    if any(x <= 0 for x in seq):
        raise ValueError(f"spacing 必须为正数，实际 {seq!r}")
    return seq


def compute_case_metrics(
    pred: np.ndarray,
    ref: np.ndarray,
    class_id: int,
    *,
    case: str = "",
    spacing: Sequence[float] | float | None = None,
) -> CaseMetrics:
    """计算一个病例一个类别的 Dice / HD95 / ASD。

    Parameters
    ----------
    pred, ref
        同形状的整卷标签数组，轴序 ``(S, H, W)``。
    class_id
        前景类别编号（ACDC: 1=RV, 2=Myo, 3=LV）。
    spacing
        与数组轴对应的体素间距；``None`` 表示 **voxel units**（单位体素间距），
        不是毫米。只有传入已证实为毫米的 spacing 时，距离才是 mm units。
    """
    from medpy import metric

    pred = np.asarray(pred)
    ref = np.asarray(ref)
    if pred.shape != ref.shape:
        raise ValueError(f"pred 与 ref 形状不一致：{pred.shape} vs {ref.shape}")

    sp = validate_spacing(spacing, pred.ndim)

    p = pred == class_id
    r = ref == class_id
    n_pred = int(p.sum())
    n_ref = int(r.sum())

    # 以下两个分支（双空、空参考）属于**工程防护**，不是已批准的评估口径。
    # 当前 ACDC 划分 200 卷三类齐全，均不可达。
    if n_pred == 0 and n_ref == 0:
        return CaseMetrics(case, class_id, STATUS_BOTH_EMPTY, None, None, None, 0, 0)
    if n_ref == 0:
        # 工程防护：参考为空，Dice 与距离指标都无定义
        return CaseMetrics(case, class_id, STATUS_EMPTY_REFERENCE, None, None, None, n_pred, 0)
    if n_pred == 0:
        # A2 已批准：Dice 自然为 0；距离指标无定义（不得记 0）
        return CaseMetrics(case, class_id, STATUS_EMPTY_PREDICTION, 0.0, None, None, 0, n_ref)

    dice = float(metric.binary.dc(p, r))
    hd95 = float(metric.binary.hd95(p, r, voxelspacing=sp))
    asd = float(metric.binary.asd(p, r, voxelspacing=sp))
    return CaseMetrics(case, class_id, STATUS_OK, dice, hd95, asd, n_pred, n_ref)


def evaluate_volume(
    pred: np.ndarray,
    ref: np.ndarray,
    class_ids: Sequence[int] = (1, 2, 3),
    *,
    case: str = "",
    spacing: Sequence[float] | float | None = None,
) -> list[CaseMetrics]:
    """对一卷数据逐类计算指标，返回每类一条记录。"""
    return [
        compute_case_metrics(pred, ref, cid, case=case, spacing=spacing)
        for cid in class_ids
    ]
