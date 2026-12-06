# 科研狗工作流（Research Dog）

这是“科研狗”工作流的**实现目录**，只放工作流代码、schema、示例和测试。

> Benchmark-02 的调研报告、候选项目评分、源码审查证据仍保留在 `diaoyan` 仓库的 `skill-researcher-v0.1/runs/benchmark-02/`。本目录不复制、不复述那份调研报告。

## 它解决什么

把“论文 → 模块 → 配方 → 实验 → 审计 → 入库”做成一个可中断、可追踪、带证据门的本地工作流：

- 阶段状态：W1 找文献 → W2 分析论文 → W3 拆模块 → W4 找 Baseline → W5 组合 → W6 实验 → W7 结果入库 → W8 写作。
- 模块池：每个模块一张 `module.json`，记录来源论文、仓库/commit、输入输出契约、依赖、冲突和证据。
- 配方：`recipe.json` 描述模块顺序，校验契约链、依赖和冲突。
- 实验：包装一条真实命令，保存命令、seed、环境、git commit、日志、artifact 哈希和退出码。
- 审计：检查退出码、artifact 存在性和哈希，输出 PASS/FAIL；只证明“这次运行有可核证据”，不证明科学正确。
- 入库：只有实验成功 + 审计 PASS，模块才能从 `registered` 升到 `validated`。

## 快速开始

在仓库根目录或任意项目根目录执行：

```bash
python research-dog/run.py init --root .
python research-dog/run.py status --root .
```

注册一个模块：

```bash
python research-dog/run.py module add --root . \
  --id medseg.backbone.segresnet \
  --name "MONAI SegResNet" \
  --paper "MONAI Bundle" \
  --repo "https://github.com/Project-MONAI/MONAI" \
  --commit f300d3def29bfd2de1717b3a46881ba92d5cda17 \
  --license Apache-2.0 \
  --input "image:[B,1,H,W]" \
  --output "logits:[B,C,H,W]"
```

查看模块和阶段：

```bash
python research-dog/run.py module list --root .
python research-dog/run.py stage status --root .
```

校验配方：

```bash
# examples/recipe_demo.json 需要同时注册 medseg.head.seg（见 examples/module_head.json）
python research-dog/run.py recipe validate examples/recipe_demo.json --root .
```

运行一次实验并审计：

```bash
python research-dog/run.py run --root . \
  --name "toy-baseline" \
  --command "python -c \"from pathlib import Path; Path('out.txt').write_text('ok')\"" \
  --seed 12345 \
  --dataset "toy" \
  --module medseg.backbone.segresnet \
  --artifact out.txt

python research-dog/run.py audit <run_id> --root .
```

入库：

```bash
python research-dog/run.py promote medseg.backbone.segresnet --run <run_id> --root .
```

## 目录

```text
research-dog/
├─ run.py                     # 无安装入口
├─ pyproject.toml             # 可选 pip install -e .
├─ workflow.json              # W1–W8 阶段定义（说明用）
├─ src/research_dog/
│  ├─ cli.py                  # 命令行
│  ├─ store.py                # .research-dog 状态目录
│  ├─ stages.py               # 阶段状态机
│  ├─ modules.py              # 模块池/配方校验
│  ├─ runner.py               # 实验捕获
│  ├─ audit.py                # artifact 审计
│  └─ promote.py              # 入库门禁
├─ schemas/                   # module/recipe/run 的 JSON Schema
├─ examples/                  # 示例模块与配方（不是已验证模块）
└─ tests/                     # unittest，无外部依赖
```

## 关键规则

1. **文件是真源**：模块、配方、run、audit 都是文件；不依赖数据库。
2. **不覆盖历史**：run 目录按时间戳创建；模块 `validated` 后仍保留旧版本。
3. **证据分级**：模块卡只记录来源与合同；`validated` 必须有本地 run + audit PASS + 人工确认。
4. **不把 exit 0 当科学正确**：审计只检查可核性；Dice 是否有效、统计是否显著仍要人判断。
5. **不自动执行未审查代码**：`run` 会执行你给的真实命令；只在你信任的项目环境中使用。

## 和外部工具的关系

本包是**薄编排层**，不重新实现 nnU-Net、MONAI、Hydra、MLflow 或三个 Doctor。推荐接法：

- `nnU-Net` / `MONAI`：由 `run --command` 包装训练/评估命令，artifact 指向 `metrics.json`、预测目录或日志。
- `Hydra`：配方里的 seed/fold/model 组合展开后，逐条交给 `run`。
- `MLflow`：可选；把 `run_id` 写入 MLflow tag，不把 MLflow 当唯一真源。
- `Experiment Doctor`：可选；把它的 bundle 作为 `--artifact` 纳入审计。
- `Result Doctor` / `Paper Doctor`：可选；本包只做本地最小审计，不替代它们对表格/论文 claim 的规则检查。

## 接入 project-018

`project-018-SCI半监督论文/scripts/train.py` 和 `evaluate.py` 目前是**骨架**（会抛 `NotImplementedError`），所以现在不能靠包装它们得到真实训练结果。阶段四实现后，可这样接：

```bash
python research-dog/run.py run --root . \
  --name "acdc-baseline-s42" \
  --command "D:/anaconda/111/envs/torch311/python.exe project-018-SCI半监督论文/scripts/train.py --config experiments/ACDC_BCP_10pct_s42_v1/config.yaml" \
  --seed 42 --dataset ACDC \
  --module medseg.backbone.segresnet \
  --artifact experiments/ACDC_BCP_10pct_s42_v1/metrics.json
```

`run` 只负责捕获证据；配置、数据划分和评估口径仍由 project-018 自己的规矩管。

## 未实现/未验证

- 没有内置真实医学训练；`run` 只包装命令。
- 没有内置 MLflow server、nnU-Net、MONAI、Doctor 适配器。
- 没有自动生成论文方法模块；`module add` 是人工/Agent 填卡。
- 没有统计显著性检验；审计 PASS ≠ 方法有效。
- Windows/Linux 均只保证本包 Python 逻辑；外部命令的可复现性取决于被包装项目。

## 测试

```bash
cd research-dog
python -m unittest discover -s tests -v
```

测试只覆盖本地状态机、模块校验、run 捕获、审计和入库门禁，不覆盖真实医学实验。
