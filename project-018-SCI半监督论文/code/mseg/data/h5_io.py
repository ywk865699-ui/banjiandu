"""H5 读取与轴序校验（只读）。

H5 由 ``acdc_to_h5.py`` 的 ``np.transpose(..., (2, 0, 1))`` 生成，
轴序固定为 ``(S, H, W) = (k, i, j)``。本模块只做读取与形状断言，
不做任何重采样或轴变换。
"""

from __future__ import annotations

from pathlib import Path

import h5py
import numpy as np

#: H5 数组轴序
AXIS_ORDER = ("S", "H", "W")


def read_volume(path: str | Path) -> tuple[np.ndarray, np.ndarray]:
    """读取整卷 ``image`` 与 ``label``，并校验形状。

    Returns
    -------
    (image, label)
        形状均为 ``(S, H, W)``。

    Raises
    ------
    ValueError
        维数不是 3，或 image/label 形状不一致。
    """
    with h5py.File(str(path), "r") as f:
        if "image" not in f or "label" not in f:
            raise ValueError(f"{path} 缺少 image 或 label 数据集")
        image = f["image"][:]
        label = f["label"][:]

    if image.ndim != 3 or label.ndim != 3:
        raise ValueError(
            f"期望三维 (S,H,W)，实际 image{image.shape} label{label.shape}"
        )
    if image.shape != label.shape:
        raise ValueError(
            f"image 与 label 形状不一致：{image.shape} vs {label.shape}"
        )
    return image, label


def describe_axes(shape: tuple[int, ...]) -> dict[str, int]:
    """把形状映射为轴名，便于日志与报告。"""
    if len(shape) != 3:
        raise ValueError(f"期望三维形状，实际 {shape!r}")
    return dict(zip(AXIS_ORDER, (int(x) for x in shape), strict=True))
