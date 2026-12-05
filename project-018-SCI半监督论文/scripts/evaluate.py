"""评估入口（骨架）。

职责：用**全项目唯一一份**评估脚本算 Dice / Jaccard / 95HD / ASD。
**不含实现**，阶段四 T4.5 填。

用法：
    python scripts/evaluate.py --ckpt <权重路径> --split data/splits/acdc_10pct_s42.txt
"""

import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="评估：四指标")
    p.add_argument("--ckpt", required=True, help="模型权重路径")
    p.add_argument("--split", required=True, help="划分文件路径")
    p.add_argument("--out", default=None, help="metrics.json 输出路径")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    raise NotImplementedError(
        f"阶段五实现（ckpt={args.ckpt}, split={args.split}）。顺序：读权重 → 逐例推理"
        "（滑窗）→ 算 Dice/Jaccard/95HD/ASD → 写 metrics.json。"
        "**这个脚本一改，历史结果全部失效，改动必须单独 commit。**"
    )


if __name__ == "__main__":
    sys.exit(main())
