---
title: GitHub 开源项目调研矩阵 · 阶段2
type: 调研矩阵
status: draft（待负责人审核）
updated: 2026-12-04
---

# GitHub 开源项目调研矩阵

> 检索日期 2026-12-04。数据来源：GitHub 搜索 API + commits API，均为真实响应。
> **Stars 只反映关注度，不作为方法价值的判据。**

## 证据等级（全文通用）

| 等级 | 含义 |
|---|---|
| **L1 搜索级** | 仅拿到 GitHub 搜索元数据（地址、stars、描述、更新时间）。**不得据此判断可复现** |
| **L2 目录级** | 拿到最新 commit hash 与日期，但未逐文件读源码。**不得据此判断实现与论文一致** |
| **L3 代码级** | 实际读过源码（文件、类、函数、损失、训练循环）。**只有本地 project-015 的 BCP 达到此级** |

## 矩阵

| # | 方法 / 项目 | 仓库 | 官方性 | Stars | 最新 commit（本轮实测） | 论文 | 证据级 | 与本项目关系 |
|---|---|---|---|---|---|---|---|---|
| 1 | **BCP** | `DeepMed-Lab-ECNU/BCP` | 作者官方 | 228 | `7879f988872f` 2024-07-21 | CVPR 2023 | **L3**（本地 015 有完整代码 + 复现日志 + 权重） | 已在 015 复现 LA 3D；**本次唯一能做代码级审查的项目** |
| 2 | UA-MT | `yulequan/UA-MT` | 作者官方 | 543 | `88ed29ad794f` 2020-11-13 | MICCAI 2019 | L2 | LA 3D 基线候选；代码 5 年未更新 |
| 3 | DTC | `HiLab-git/DTC` | 作者官方 | 338 | `2525b9ccba84` 2022-03-07 | MICCAI 2022 | L2 | 双任务一致性，LA/ACDC 基线候选 |
| 4 | MC-Net | `ycwu1997/MC-Net` | 作者官方 | 189 | `fee453ca299a` 2023-07-10 | MedIA 2022 | L2 | **仓库 archived**，多解码器一致性 |
| 5 | SS-Net | `ycwu1997/SS-Net` | 作者官方 | 133 | `c0a8bf6e535a` 2024-05-23 | MICCAI 2022 | L2 | **仓库 archived**，强基线候选 |
| 6 | SSL4MIS | `HiLab-git/SSL4MIS` | 课题组集合库 | 2713 | `06df6047a59a` 2025-06-07 | 综述 + 多方法 | L2 | 不是单一方法；可作方法索引，不按仓库整体复现 |
| 7 | SASSnet | `kleinzcy/SASSnet` | 作者官方 | 190 | [未取] | MICCAI 2020 | L1 | 形状感知；I 类（结构先验） |
| 8 | MCF | `WYC-321/MCF` | [未核实] | 56 | [未取] | [未核实] | L1 | 互一致性；UC-Seg 论文对照里出现过 |
| 9 | CauSSL | `JuzhengMiao/CauSSL` | [未核实] | 31 | [未取] | [未核实] | L1 | 因果半监督；UC-Seg 对照里出现过 |
| 10 | SemiSAM / SemiSAM+ | `YichiZhang98/SemiSAM` | 作者官方 | 73 | `e64707fcb0b9` 2026-05-06 | MedIA 2025 / BIBM 2024 | L2 | **基础模型 + 半监督**，E 类；D5 切口 3 相关 |
| 11 | GenericSSL | `xmed-lab/GenericSSL` | 作者官方 | 119 | [未取] | NeurIPS 2023 | L1 | 通用半监督框架，3D 体积 |
| 12 | TraCoCo | `yyliu01/TraCoCo` | 作者官方 | 63 | [未取] | TMI 2024 | L1 | 平移一致性，3D |
| 13 | ABD | `Star-chy/ABD` | 作者官方 | 110 | `4efd525e052c` 2025-09-03 | CVPR 2024 | L2 | 自适应双向位移；C 类（扰动） |
| 14 | CV-SSL-MIS | `ziyangwang007/CV-SSL-MIS` | 作者官方 | 118 | [未取] | [未核实] | L1 | CNN + ViT 半监督 |
| 15 | Mamba-UNet | `ziyangwang007/Mamba-UNet` | 作者官方 | 824 | [未取] | [未核实] | L1 | 主干；非半监督方法，只作模块参考 |
| 16 | SAM4MIS | `YichiZhang98/SAM4MIS` | 汇总列表 | 1133 | [未取] | — | L1 | **不是代码仓库**，是 SAM 医学分割项目清单 |
| 17 | awesome-weakly-supervised-segmentation | `YimingCuiCuiCui/...` | 汇总列表 | 214 | [未取] | — | L1 | **不是代码仓库**，弱标注文献索引 |
| 18 | TorchSemiSeg (CPS) | `charlesCXK/TorchSemiSeg` | 作者官方 | 548 | [未取] | CVPR 2021 | L1 | CPS 官方实现，但**自然图像**，需移植 |
| 19 | FedICRA | `llmir/FedICRA` | 作者官方 | 199 | [未取] | [未核实] | L1 | 弱监督 + 联邦，非本项目主线 |
| 20 | pseudo_label_contrastive_training | `krishnabits001/...` | 作者官方 | 59 | [未取] | [未核实] | L1 | 伪标签对比，F 类机制相关 |

## 覆盖情况自查（对照补充要求）

| 要求类别 | 覆盖到的仓库 | 缺口 |
|---|---|---|
| ACDC / LA 直接相关 | BCP、UA-MT、DTC、SSL4MIS | 其余项目未确认是否支持这两个数据集 |
| 经典方法 | UA-MT、DTC、MC-Net、SS-Net、BCP、CPS(TorchSemiSeg) | SASSnet 仅 L1 |
| 2023 年后新方法 | SemiSAM、GenericSSL、ABD、TraCoCo、CV-SSL-MIS | 多数仅 L1 |
| 涂鸦/点标注弱标注 | **只找到汇总列表，未找到可直接用的医学分割代码仓库** | **明确缺口**，需在阶段一文献侧补查 |
| 伪标签噪声 / 不确定性 / 边界 | CauSSL（L1）、SS-Net（L2）、SASSnet（L1） | 未做代码级核实 |
| 基础模型 + 轻量适配 | SemiSAM（L2）、SAM4MIS（L1，仅列表） | 资源需求与云算力成本待评估（不因显存排除） |

## 关键判断

1. **只有 BCP 达到 L3**，因为 015 已经把官方代码复制到本地、跑通、留下日志与权重。其余 19 个都**不能**在本阶段宣称"可复现"。
2. **MC-Net 与 SS-Net 仓库已 archived**，这是真实的维护风险（不是推断），但代码仍可读。
3. **两个高 Stars 仓库（SAM4MIS、awesome-weakly-supervised-segmentation）不是代码仓库**，恰好印证"不能用 Stars 判断方法价值"。
4. **弱标注方向的代码仓库是明确缺口**，本轮检索只得到文献列表。若 D5 切口 1（换标注形式）被选中，需先补一轮专门的代码检索。

## 证据边界

- Stars / 更新时间 / archived 状态来自 GitHub 搜索 API 响应（2026-12-04）。
- commit hash 来自 commits API 实测；标 `[未取]` 的表示本轮没有取，**不是"没有 commit"**。
- License 字段本轮**未逐仓库核实**，一律标 [未核实]，不得当作已知信息使用。
