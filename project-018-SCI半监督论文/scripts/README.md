# scripts —— 编排入口

一条命令跑完一步。**只做编排，不放算法**；算法在 `code/` 里。

## 为什么不用 Makefile

Windows 上要装 chocolatey 才有 make。用 Python 脚本，跨平台，还能直接 `import code`。

## 三个入口

| 脚本 | 干什么 | 现在状态 |
|---|---|---|
| `prepare_data.py` | NIfTI → h5、生成划分、写 `data/manifest.json` | 骨架（T3.1 实现） |
| `train.py` | 读 config → 训练 → 落 `metrics.json` | 骨架（T4.1 实现） |
| `evaluate.py` | 用统一评估脚本算四指标 | 骨架（T4.5 实现） |

## 维护脚本（不属于训练流水线）

| 脚本 | 干什么 | 怎么跑 |
|---|---|---|
| `sync_to_github.py` | 把本项目同步到 `github.com/ywk865699-ui/banjiandu` 的 `main`（私有），自动 commit + push | `D:/python/python.exe scripts/sync_to_github.py` |

- 只同步本目录；数据集、权重、其他项目**不在范围内**。
- 克隆在 `缓存/gh-push-banjiandu/`，脚本负责建克隆、配身份、同步、提交、推送；**不 force push**。
- `--dry-run` 只同步到本地克隆；`-m "说明"` 自定义提交信息。
- 仓库是公开的：往 018 以外扩范围前先问人。

## 怎么跑

```bash
# 在项目根目录
D:/anaconda/111/envs/torch311/python.exe scripts/train.py --config experiments/ACDC_BCP_10pct_s42_v1/config.yaml
```

**注意解释器**：训练一律用 `torch311`（2.5.1+cu121，GPU 可用）。`D:/python` 是 CPU 版，只用来跑文档和检查脚本。

## 关于 import

三个脚本开头都有：

```python
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
```

这样 `from code.models import ...` 能命中项目根下的 `code/`。**不做 `pip install -e .`**——包名 `code` 与标准库同名，装包会 shadow（理由写在 `pyproject.toml` 注释里）。

## 规矩

1. **评估只有一份**（`code/eval/`），三个脚本都调它，不许各写一套。
2. **脚本只读 config，不写死超参。**
3. 每个脚本跑完必须留下痕迹：日志、`metrics.json`、或 `manifest.json` 的更新。
