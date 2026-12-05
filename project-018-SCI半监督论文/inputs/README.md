# inputs —— 只读

本目录只放**原件**，不修改、不整理、不删除。

## 放什么

- 精读论文的 PDF（命名：`一作姓-年-短名.pdf`，如 `Yu-2019-UA-MT.pdf`）
- 数据集的官方说明、许可文件、划分文件原件

## 不放什么

- 数据集本体（h5 / NIfTI）——在 `project-015/inputs/`，本项目只写路径指针
- 模型权重——在 `project-015/src/ckpt/`
- 自己写的代码、笔记、报告——那些进 `code/` 和 `docs/`

## 路径指针

| 资产 | 位置 |
|---|---|
| LA 100 例 | `project-015/inputs/LA/2018LA_Seg_Training Set/` |
| ACDC 原始 NIfTI | `project-015/inputs/ACDC_raw/` |
| ACDC h5（1734 切片） | `project-015/inputs/ACDC/data/` |
| BCP 官方 ACDC 10% 权重 | `project-015/src/ckpt/ACDC_10.pth` |
| VerSemi 官方代码 | `project-014/src/VerSemi/` |
