"""病例级指标聚合（A2 决策：必须暴露有效样本数与空预测比例）。

聚合规则
--------
* **Dice**：在所有 Dice 有定义的病例上平均（含空预测的 0）。
* **HD95 / ASD**：只在距离指标有效的病例上平均，并单独报告有效例数。
* **不得隐去失败病例**：空预测数、空参考数、双空数与空预测比例必须一并输出。

其中「空参考」「双空」属**工程防护状态**，没有已批准的科研口径；保留这两个计数
只是为了不丢信息，不代表它们是评估协议的一部分。当前 ACDC 划分两类均不可达。
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from .volume_metrics import (
    STATUS_BOTH_EMPTY,
    STATUS_EMPTY_PREDICTION,
    STATUS_EMPTY_REFERENCE,
    STATUS_OK,
    CaseMetrics,
)


@dataclass(frozen=True)
class ClassAggregate:
    """单个类别的聚合结果。"""

    class_id: int
    n_cases: int
    n_valid_distance: int
    n_empty_prediction: int
    n_empty_reference: int
    n_both_empty: int
    n_ok: int
    empty_prediction_rate: float
    dice_mean: float | None
    hd95_mean: float | None
    asd_mean: float | None

    def as_row(self) -> dict[str, object]:
        """转成表格行。"""
        return {
            "class_id": self.class_id,
            "n_cases": self.n_cases,
            "n_ok": self.n_ok,
            "n_valid_distance": self.n_valid_distance,
            "n_empty_pred": self.n_empty_prediction,
            "n_empty_ref": self.n_empty_reference,
            "n_both_empty": self.n_both_empty,
            "empty_pred_rate": self.empty_prediction_rate,
            "dice": self.dice_mean,
            "hd95": self.hd95_mean,
            "asd": self.asd_mean,
        }


def _mean(values: Sequence[float]) -> float | None:
    if not values:
        return None
    return float(sum(values) / len(values))


def aggregate_class(class_id: int, metrics: Iterable[CaseMetrics]) -> ClassAggregate:
    """聚合一个类别的全部病例。"""
    rows = [m for m in metrics if m.class_id == class_id]
    n = len(rows)
    dice_vals = [m.dice for m in rows if m.dice is not None]
    hd_vals = [m.hd95 for m in rows if m.hd95 is not None]
    asd_vals = [m.asd for m in rows if m.asd is not None]
    n_empty_pred = sum(1 for m in rows if m.status == STATUS_EMPTY_PREDICTION)
    n_empty_ref = sum(1 for m in rows if m.status == STATUS_EMPTY_REFERENCE)
    n_both = sum(1 for m in rows if m.status == STATUS_BOTH_EMPTY)
    n_ok = sum(1 for m in rows if m.status == STATUS_OK)
    return ClassAggregate(
        class_id=class_id,
        n_cases=n,
        n_valid_distance=len(hd_vals),
        n_empty_prediction=n_empty_pred,
        n_empty_reference=n_empty_ref,
        n_both_empty=n_both,
        n_ok=n_ok,
        empty_prediction_rate=(n_empty_pred / n) if n else 0.0,
        dice_mean=_mean(dice_vals),
        hd95_mean=_mean(hd_vals),
        asd_mean=_mean(asd_vals),
    )


def aggregate_all(
    metrics: Iterable[CaseMetrics], class_ids: Sequence[int] = (1, 2, 3)
) -> list[ClassAggregate]:
    """按类别聚合。"""
    rows = list(metrics)
    return [aggregate_class(cid, rows) for cid in class_ids]


def _fmt(value: float | None, digits: int = 4) -> str:
    return "undefined" if value is None else f"{value:.{digits}f}"


def format_table(aggregates: Sequence[ClassAggregate]) -> str:
    """输出带有效样本数与空预测率的文本表。"""
    head = (
        "class  n_cases  n_ok  n_valid_dist  n_empty_pred  n_empty_ref  "
        "empty_rate   dice      hd95       asd"
    )
    lines = [head, "-" * len(head)]
    for a in aggregates:
        rate = f"{a.empty_prediction_rate * 100:.1f}%"
        lines.append(
            f"{a.class_id:<6d} {a.n_cases:<7d} {a.n_ok:<5d} "
            f"{a.n_valid_distance:<12d} {a.n_empty_prediction:<13d} "
            f"{a.n_empty_reference:<12d} {rate:<11s} {_fmt(a.dice_mean):<9s} "
            f"{_fmt(a.hd95_mean):<10s} {_fmt(a.asd_mean)}"
        )
    return "\n".join(lines)
