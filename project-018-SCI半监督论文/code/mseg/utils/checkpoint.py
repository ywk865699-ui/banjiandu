"""权重加载兼容（只读）。

015 的 ``LA_BCP_train.py:79-83`` 用 ``save_net_opt`` 存 ``{'net': ..., 'opt': ...}``，
而 ``test_LA.py:37`` 直接 ``load_state_dict(torch.load(...))``，导致 pre_train
权重无法被现成测试脚本加载。本模块统一解包，不改动任何权重文件。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any


def load_state_dict(
    path: str | Path, *, map_location: str = "cpu"
) -> tuple[dict[str, Any], dict[str, Any]]:
    """加载权重并返回 ``(state_dict, meta)``。

    兼容三种常见封装：

    * ``{'net': state_dict, 'opt': ...}`` —— 015 的 ``save_net_opt`` 格式
    * ``{'state_dict': state_dict, ...}`` —— 部分第三方实现
    * 裸 ``state_dict``

    ``meta`` 含 ``format`` 与 ``has_optimizer``，便于在实验记录里注明来源格式。
    """
    import torch

    obj = torch.load(str(path), map_location=map_location, weights_only=False)

    if isinstance(obj, dict) and isinstance(obj.get("net"), dict):
        return obj["net"], {"format": "wrapped_net_opt", "has_optimizer": "opt" in obj}
    if isinstance(obj, dict) and isinstance(obj.get("state_dict"), dict):
        return obj["state_dict"], {
            "format": "wrapped_state_dict",
            "has_optimizer": "optimizer" in obj,
        }
    if isinstance(obj, dict):
        return obj, {"format": "state_dict", "has_optimizer": False}

    raise TypeError(f"无法识别的权重格式：{type(obj).__name__}")


def describe_state_dict(state: dict[str, Any]) -> dict[str, Any]:
    """统计参数量与键数量，用于核对权重是否与网络匹配。"""
    n_params = 0
    for value in state.values():
        shape = getattr(value, "shape", None)
        if shape is None:
            continue
        count = 1
        for dim in shape:
            count *= int(dim)
        n_params += count
    return {"n_tensors": len(state), "n_params": n_params}
