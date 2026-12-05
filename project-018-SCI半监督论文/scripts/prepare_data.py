"""数据准备入口（骨架）。

职责：原始 NIfTI → h5、生成数据划分、更新 data/manifest.json。
**不含实现**，阶段三 T3.1 填。

用法：
    python scripts/prepare_data.py --dataset acdc --label-ratio 0.05 --seed 42
"""

import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="数据准备：转换 / 划分 / 登记校验和")
    p.add_argument("--dataset", required=True, choices=["acdc", "la"], help="数据集")
    p.add_argument("--label-ratio", type=float, default=0.05, help="标注比例，如 0.05")
    p.add_argument("--seed", type=int, default=42, help="划分随机种子")
    p.add_argument("--dry-run", action="store_true", help="只打印将要做什么，不写文件")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    raise NotImplementedError(
        f"阶段三实现（dataset={args.dataset}, label_ratio={args.label_ratio}）。"
        "顺序：读原始数据 → 转 h5（若未转）→ 按比例+种子划分 "
        "→ 写 data/splits/{数据集}_{比例}_s{种子}.txt → 算 sha256 写 manifest.json"
    )


if __name__ == "__main__":
    sys.exit(main())
