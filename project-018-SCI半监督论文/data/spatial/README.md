# 空间元数据 sidecar

一帧一行，记录 ACDC 原始 NIfTI 头部的空间信息、来源与可信度。
**只读产物**：不修改任何原始数据，不做单位换算，不推测物理间距。

生成命令：

```bash
D:/anaconda/111/envs/torch311/python.exe scripts/build_spatial_sidecar.py
```

## 为什么需要它

H5 转换（`acdc_to_h5.py:53-55`）只写了 `image` 和 `label` 两个 dataset，**没有保留
spacing / origin / direction**。评估若要用物理间距，只能回到原始 NIfTI 头部取值。
本文件把头部信息落盘，避免评估阶段反复读 NIfTI，也留下可追溯的来源记录。

## 数组轴序（关键）

H5 由 `np.transpose(..., (2, 0, 1))` 生成，轴序固定为 **`(S, H, W) = (k, i, j)`**。
因此按数组轴排列的 spacing 是：

```
(S, H, W) = (pixdim[2], pixdim[0], pixdim[1])
```

**不是** SimpleITK 的 `(x, y, z)`，也不是它的简单反转 `(z, y, x)`。
两者只在面内各向同性时数值相同——ACDC 恰好满足，所以容易踩坑。

## 字段

| 字段 | 含义 |
|---|---|
| `case` | 病例名（含时相），如 `patient001_frame01` |
| `split` / `phase` | 官方划分（training/testing）与时相（ED/ES） |
| `nifti_path` / `nifti_sha256` | 原始文件路径与哈希，用于确认未被改动 |
| `upstream_mirror` / `upstream_note` | 上游镜像与其 README 原文摘要 |
| `dim_i/j/k` | NIfTI 三维尺寸（文件轴序 i,j,k） |
| `pixdim_i/j/k` | NIfTI 头部的 pixdim[1..3]（**原始值，未换算**） |
| `xyzt_units_byte` / `xyzt_units_label` | 空间单位声明（0 = UNKNOWN） |
| `qform_code` / `sform_code` | 坐标系数形编码 |
| `sform_col_norm_i/j/k` | sform 矩阵三列的范数，用于判断与 pixdim 是否自洽 |
| `axcodes` | nibabel 给出的方向码 |
| `geometry_status` | `header_consistent` / `internally_inconsistent` |
| `unit_status` | `mm`（头部声明）/ `undeclared`（未声明） |
| `spacing_axis_s/h/w` | 按数组轴 (S,H,W) 排列的间距值 |
| `spacing_unit` | 与 `unit_status` 一致 |
| `spacing_usable_as_mm` | **只有头部声明毫米时才为 true** |
| `resampling_history` | `documented` / `unknown` |
| `resampling_note` | 上游 README 的重采样描述 |
| `gt_header_matches_image` | 标签与图像头部是否完全一致 |
| `source_field_pixdim` / `source_field_units` | 原始字段名，便于回溯 |

## 当前数据的两种情况

| 批 | 病例数 | geometry_status | unit_status | spacing_usable_as_mm |
|---|---|---|---|---|
| frame（MedOtter） | 240 帧 / 120 例 | `internally_inconsistent` | `undeclared` | **false** |
| sax（mathpluscode） | 60 帧 / 30 例 | `header_consistent` | `mm` | true |

**frame 批**：`qform_code=0`、`sform_code=2`，但 sform 列范数为 `(1,1,1)`，与
`pixdim=(1.5625,1.5625,10)` 不符；`xyzt_units=0`（未声明）。上游 README 只承诺
「体素强度与标签未改」，**未提及几何**。

**sax 批**：sform 列范数 `(1,1,10)` 与 pixdim 一致，`xyzt_units=10`（mm+sec）；
上游 README 明确写了重采样到 1×1×10 mm、以左心室掩膜中心裁剪、每层 192×192。

## 距离单位（voxel units vs mm units）

评估时 `spacing=None`，MedPy 使用**单位体素间距**，距离单位为 **voxel units（体素单位）**。
当前 ACDC 评估就是这个口径——**不是毫米，也不是「像素」**（数组是三维的，轴是 S/H/W）。

只有显式传入**已证实为毫米**的 spacing，距离才是 **mm units**。两种单位不可混写、不可互换：

| 批 | 可用的距离单位 | 依据 |
|---|---|---|
| frame | **只能 voxel units** | pixdim 单位未证实，`spacing_usable_as_mm=false` |
| sax | voxel units 或 mm units | 头部声明 mm + 上游 README 记录 1×1×10 mm |

**frame 的 HD95/ASD 不得标为毫米**；也**不得**把 frame 的 voxel units 与 sax 的 mm units
当作同一物理单位直接比较。

## 已知限制（不得越界使用）

1. **frame 的 pixdim 不能当毫米用**。`spacing_usable_as_mm=false` 是硬约束。
   代码里 `spacing_for_case()` 对 frame **一律返回 `None`，没有绕过开关**；
   需要原始值时直接读本表的 `pixdim_*` 字段（同行带 `unit_status` 与 `geometry_status`）。

   `spacing_for_case()` 只有在以下五条**同时满足**时才返回毫米 spacing：

   | # | 条件 | 不满足时 |
   |---|---|---|
   | 1 | `spacing_unit == mm` | 返回 `None` |
   | 2 | `geometry_status == header_consistent` | 返回 `None` |
   | 3 | `spacing_usable_as_mm == true` | 返回 `None` |
   | 4 | 三个 spacing 值均为有限正数 | 抛 `ValueError`（sidecar 损坏） |
   | 5 | 返回顺序严格 `(S, H, W)` | 由字段名顺序保证 |

   条件 1–3 不满足属正常的「不可信」，调用方应回退到 voxel units；
   条件 4 不满足说明 sidecar 数据有问题，必须显式暴露，不得静默放行。
2. **sax 的 1 mm 是重采样网格间距，不是采集分辨率**。
3. **两批网格不同，以 voxel units 计的距离指标不可跨批比较**。
4. `spacing_axis_*` 只是把 pixdim 按数组轴重排，**没有任何换算或修正**。
5. 上游镜像与官方原始数据是否完全一致，**未证实**：哈希只能证明本地文件与镜像相同。

## 相关决策

- A1：保持 3D 整卷评估；spacing 按 `(pixdim[2], pixdim[0], pixdim[1])` 排列；
  frame 不得标为毫米。
- A5：sidecar 属 B 类工程实现，必须保留来源、原始字段、单位状态与转换过程。
