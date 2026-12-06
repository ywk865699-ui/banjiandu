# 科研狗工作流：架构与数据契约

## 1. 分层

```text
CLI / WorkBuddy
  ├─ stage     W1–W8 状态机
  ├─ module    模块池（注册、依赖、冲突）
  ├─ recipe    模块组合（契约链）
  ├─ run       实验捕获（命令、seed、环境、日志、artifact）
  ├─ audit     artifact/hash/退出码审计
  └─ promote   有效模块入库
```

本包是薄编排层，不替代训练框架、实验追踪服务或论文审计工具。

## 2. 文件真源

```text
<project>/.research-dog/
├─ state.json                阶段状态与 run 索引
├─ modules/<module_id>.json  模块卡
├─ recipes/                  可选：已批准配方副本
├─ runs/<run_id>/
│  ├─ run.json               命令、环境、seed、artifact
│  ├─ stdout.log
│  ├─ stderr.log
│  └─ audit.json             审计副本
├─ audits/<run_id>.json      审计真源
└─ stages/<stage_id>.json    阶段证据
```

不使用数据库；所有记录可被 Git 追踪或外部审计。

## 3. 模块卡最小字段

| 字段 | 含义 |
|---|---|
| `module_id` | 稳定 ID，如 `medseg.backbone.segresnet` |
| `source.paper` | 来源论文/方法 |
| `source.repo` | 代码仓库 |
| `source.commit` | 7–40 位 commit 或 `UNKNOWN` |
| `source.license` | 许可证 |
| `contract.input/output` | 输入输出契约（字符串，便于人读和校验） |
| `contract.assumptions` | 适用假设 |
| `contract.contraindications` | 禁忌条件 |
| `dependencies` | 必须一起出现的模块 |
| `compatibility.compatible_with` | 已知可组合 |
| `compatibility.conflicts_with` | 已知冲突 |
| `evidence` | run/audit 证据列表 |

## 4. 配方校验规则

1. `pipeline` 非空，模块必须存在且不重复。
2. 第一步输入 = `recipe.input`。
3. 每一步输入 = 上一步输出。
4. 每一步输入/输出 = 模块契约。
5. 模块依赖必须在配方中且位于当前步骤之前。
6. `conflicts_with` 命中即失败；`compatible_with` 缺失只警告，不自动判错。

这只能拦“接口/依赖明显不兼容”，不能证明两个机制组合会产生方法创新。

## 5. 证据门禁

| 状态 | 条件 |
|---|---|
| `registered` | 模块卡合法 |
| `experimentally_supported` | 预留给外部实验记录；本 CLI 不自动设置 |
| `validated` | `run` 成功 + `audit` PASS + run 声明该模块 + 人工执行 promote |

`audit` 检查：

- `status == succeeded`
- `exit_code == 0`
- 未超时
- artifact 非空、存在、sha256 一致
- `metrics.json`（如果作为 artifact）是 JSON object

**PASS 不证明** Dice 提升、统计显著、临床有效或论文创新。它只证明“这次运行有可复核的退出码和 artifact”。

## 6. 阶段推进

W1–W8 只能顺序完成；每个阶段必须提交一个证据文件，记录 sha256。这样中断后可以知道“上一次到底做到哪一步、依据是什么”。

外部工具映射：

- W1：已有文献检索 Skill；证据为 DOI/paper_id 清单。
- W2：paper2code 风格结构抽取 + 人工贡献判断。
- W3：模块卡。
- W4：nnU-Net/MONAI 入口和评估定位。
- W5：recipe 校验。
- W6：`run` 包装训练/评估。
- W7：`audit` + promote。
- W8：Paper Doctor 风格 claim→evidence；本包不实现。

## 7. 与外部工具的接缝

- **nnU-Net**：`run --command "nnUNetv2_train ..."`；artifact 指向 `metrics.json` 或验证输出目录中的文件。
- **MONAI**：`run --command "python train.py --config ..."`；模块卡记录 Bundle 网络名。
- **Hydra**：先展开 multirun，每个组合一条 `run`；把 `recipe` 字段设为配方 ID。
- **MLflow**：可选；用 `run_id` 写 tag，不让 MLflow 成为唯一证据。
- **Experiment Doctor**：把 bundle 目录中的关键文件复制/指向 `--artifact`；本包不解析其内部规则。
- **Result/Paper Doctor**：在 W7/W8 单独运行；本包不替代。

## 8. 明确不做

- 不自动生成论文方法模块。
- 不自动判断两个模块组合是否“有新意”。
- 不自动跑真实医学训练。
- 不把 `exit 0` 写成 `Dice 提升`。
- 不把静态源码审查写成 E3。
