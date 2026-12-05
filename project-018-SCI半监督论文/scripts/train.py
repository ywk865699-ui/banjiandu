"""训练入口（骨架）。

职责：读 config → 建数据 → 建模型 → 训练循环 → 落 metrics.json 与日志。
**不含实现**，阶段四 T4.1 填。

用法：
    python scripts/train.py --config experiments/ACDC_BCP_10pct_s42_v1/config.yaml
"""

import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="训练入口")
    p.add_argument("--config", required=True, help="实验配置 yaml 路径")
    p.add_argument("--dry-run", action="store_true", help="只校验配置与数据，不训练")
    p.add_argument("--resume", default=None, help="从某个 checkpoint 续训")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    raise NotImplementedError(
        f"阶段四实现（config={args.config}）。顺序：读 config → 建 DataLoader "
        "→ 建模型 → 训练循环 → 每 N 轮验证 → 落 metrics.json / train.log / git-commit.txt"
    )


if __name__ == "__main__":
    sys.exit(main())
