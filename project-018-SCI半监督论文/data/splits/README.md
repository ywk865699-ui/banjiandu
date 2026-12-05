# splits —— 数据划分

**这个目录进 git，必须进。** 划分一改，所有实验数字作废，它比代码更需要版本化。

## 命名

```
{数据集}_{标注比例}_s{种子}.txt
例：acdc_5pct_s42.txt、acdc_10pct_s42.txt、la_5pct_s42.txt
```

内容一行一个病例 ID，`#` 开头为注释。同一个文件里三类样本用段落分开：

```
# labeled（4 例）
patient001
patient002
...
# unlabeled（76 例）
...
# test（20 例）
...
```

## 规矩

1. **生成后不改。** 要改就出新文件（换种子或换比例），旧文件留着。
2. **每个划分文件在 `experiments/INDEX.csv` 里能查到用它跑过哪些实验。**
3. **病例级不能泄漏**：同一病人不能同时出现在 labeled 和 test。
4. 生成脚本放 `scripts/prepare_data.py`，生成时把脚本的 git commit 记进 `data/manifest.json` 的 `verified_at` 同一条目。

## 现状

空。T3.1 首次生成 ACDC 划分时填。
