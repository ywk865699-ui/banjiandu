---
title: GitHub 能力增强项目调研矩阵 · 阶段2
type: 调研矩阵
status: draft（待负责人审核）
updated: 2026-12-04
---

# GitHub 能力增强项目调研矩阵

> 2026-12-04 GitHub API 实测：License、Stars、最近 push、commit hash 均为真实响应。
> **本轮未安装、未运行任何候选工具。**

## 矩阵

| 项目 | 仓库 | 类型 | License（实测） | Stars | 最近 push | commit hash | 对应缺口 |
|---|---|---|---|---|---|---|---|
| **SimpleITK** | `SimpleITK/SimpleITK` | Python 库 | Apache-2.0 | 1100 | 2026-12-03 | `08895ae401cd` | #2/#3 空间信息、spacing、重采样、标签对应 |
| **pytest** | `pytest-dev/pytest` | Python 库 | MIT | 14873 | 2026-12-02 | `f0b067d1921a` | #8 代码测试（pyproject 已配未装） |
| **ruff** | `astral-sh/ruff` | Python 工具 | MIT | 51778 | 2026-12-04 | `2db7585973c7` | #8 代码质量（pyproject 已配未装） |
| **pre-commit** | `pre-commit/pre-commit` | Python 工具 | MIT | 15726 | 2026-11-09 | `ba5c4209a6d5` | #10 Git/provenance 自动化 |
| **nnU-Net** | `MIC-DKFZ/nnUNet` | 完整平台 | Apache-2.0 | 9096 | 2026-12-04 | `98acb1979d51` | #2/#3 数据指纹、自动预处理（**只借鉴不整体引入**） |
| **MONAI** | `Project-MONAI/MONAI` | 完整平台 | Apache-2.0 | 8896 | 2026-12-01 | `f300d3def29b` | #3/#6 transforms、指标（**过重**） |
| **MLflow** | `mlflow/mlflow` | 完整平台 | Apache-2.0 | 29081 | 2026-12-04 | `73d1b4ec74cc` | #4 实验追踪（**过重，暂不用**） |
| **DVC** | `iterative/dvc` | 完整平台 | Apache-2.0 | 16023 | 2026-12-01 | `b59add99ee66` | #5 数据版本（**阶段0已决策不用**） |
| **Quarto** | `quarto-dev/quarto-cli` | 报告平台 | NOASSERTION | 6241 | 2026-12-03 | `356c17c1b7eb` | #7 自动报告（**过重**） |
| **papermill** | `nteract/papermill` | Python 工具 | BSD-3-Clause | 6503 | 2026-10-05 | `e4e4ddd36203` | #7 报告自动化（可选） |

## 按"能解决 018 真实问题"排序

| 级别 | 项目 | 判断 |
|---|---|---|
| **A 高价值轻量** | SimpleITK、pytest、ruff | 直接补真实缺口，单库安装，不改项目结构 |
| **B 局部借鉴** | nnU-Net（数据指纹/预处理思路）、pre-commit | 不引入整套，只抄思路或轻量接入 |
| **C 暂缓** | papermill、MONAI | 需求未到，先手工跑通 |
| **D 明确不引入** | DVC、MLflow、Quarto | 已决策不用 / 过重 / 重复现有能力 |

## 重复建设检查（第三节要求）

| 候选 | 与已有能力重复吗 | 结论 |
|---|---|---|
| 文献类工具 | **100% 重复**——018 已有 13 个文献 Skill + Zotero | 本轮**未调研任何文献类 GitHub 工具**，主动排除 |
| DVC | 与 `data/manifest.json` sha256 + git 指针重复，且阶段0已决策不用 | 排除 |
| MLflow | 与 `experiments/INDEX.csv` + 四件套设计部分重复 | 暂缓 |
| pytest / ruff | pyproject 已配置但**依赖未装**，不算重复 | 补装即可 |
| SimpleITK | 018 完全没有空间信息处理能力 | 真实新增 |

## 证据边界

- License / Stars / push / commit 来自 GitHub API 实测，2026-12-04。
- **未读任何候选仓库源码**，本矩阵只是发现与初筛，不构成技术审查结论。
- Stars 不作为价值判据。
- "安装维护成本"是估计，未经实测，标【待核实】。
