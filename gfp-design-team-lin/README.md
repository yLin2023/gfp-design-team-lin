# 高荧光亮度与热稳定性GFP变体的理性筛选

## 项目简介

本项目针对蛋白质设计竞赛，采用**四阶突变梯度 + 风险驱动重复分配**策略，结合进化语言模型（ESM-1v）、基于物理的能量函数（Rosetta、FoldX）以及分子动力学模拟（GROMACS），对绿色荧光蛋白（GFP）进行亮度与稳定性的双目标优化。

最终筛选出**6条候选序列**，聚焦于β-桶疏水核心的两个关键残基（F99和A149），构建从保守到激进的完整设计空间梯度，并基于风险评估对高价值/高风险变体进行技术重复验证。

## 设计亮点

- 🎯 **四阶梯度设计**：WT-like → Steric-release → Core-fill → Dual-combo，完整覆盖设计空间
- 🧬 **理性突变设计**：聚焦F99（发色团上方）和A149（疏水核心）关键位点
- 🤖 **LLM Agent辅助**：采用AutoGPT-style多目标贝叶斯优化Agent
- 📊 **多尺度验证**：ESM-1v + Rosetta + FoldX + MD模拟四重验证
- 🔬 **风险驱动重复分配**：Core-fill和Dual-combo各2条重复，确保关键结果可靠性

## 环境配置

### 系统要求

- Linux / macOS / Windows (WSL2)
- Python 3.9+
- 内存：16GB+（推荐32GB）
- GPU：可选（加速ESM模型推理）

### 依赖安装

#### 方式一：pip安装

```bash
# 创建虚拟环境
python -m venv gfp-env
source gfp-env/bin/activate  # Linux/macOS
# gfp-env\Scripts\activate    # Windows

# 安装依赖
pip install -r requirements.txt
```

#### 方式二：conda安装

```bash
# 创建conda环境
conda env create -f environment.yml
conda activate gfp-design
```

### 第三方工具安装

#### 1. PyRosetta（可选，用于稳定性计算）

```bash
# 申请License后安装
pip install pyrosetta-installer
pyrosetta-installer
```

#### 2. FoldX（可选，用于稳定性扫描）

从 [FoldX官网](https://foldxsuite.crg.eu/) 下载并安装，确保可执行文件在PATH中。

#### 3. GROMACS（可选，用于分子动力学模拟）

```bash
# Ubuntu/Debian
sudo apt install gromacs

# 或从源码编译
# 参考：https://manual.gromacs.org/
```

## 模型依赖

| 模型/工具 | 版本 | 用途 | 获取方式 |
|----------|------|------|----------|
| ESM-1v | v1 | 零样本变异效应预测 | HuggingFace: `facebook/esm1v_t33_650M_UR90S_1` |
| ESM-2 | v2 | 蛋白质序列表示学习 | HuggingFace: `facebook/esm2_t33_650M_UR50D` |
| Rosetta | 3.13+ | ΔΔG稳定性计算 | 需申请License |
| FoldX | 5.0+ | 稳定性扫描 | 需申请License |
| GROMACS | 2023+ | 分子动力学模拟 | 开源免费 |

## 项目结构

```
gfp-design-team-lin/
├── README.md                    # 本文件
├── requirements.txt             # Python依赖
├── environment.yml              # Conda环境配置
├── data/
│   ├── reference/               # 参考序列与结构
│   │   ├── sfGFP.fasta          # sfGFP参考序列
│   │   └── 1B9C.pdb             # GFP晶体结构
│   ├── submission/              # 提交文件
│   │   └── submission.csv       # 最终提交的6条序列
│   └── exclusion/               # 排除列表
│       └── Exclusion_List.csv   # 需排除的序列
├── scripts/
│   ├── sequence_analysis.py     # 序列分析与验证
│   ├── esm_prediction.py        # ESM模型预测
│   ├── stability_calc.py        # 稳定性计算（Rosetta/FoldX）
│   └── md_simulation.py         # MD模拟准备与分析
├── agent/
│   ├── gfp_design_agent.py      # LLM Agent主程序
│   ├── prompt_templates.py      # Prompt模板
│   └── workflow.py              # 工作流定义
├── utils/
│   ├── sequence_utils.py        # 序列处理工具
│   ├── pdb_utils.py             # PDB处理工具
│   └── visualization.py         # 可视化工具
├── results/                     # 结果输出目录
│   ├── predictions/             # 预测结果
│   └── figures/                 # 图表输出
└── docs/
    ├── design_strategy.md       # 设计策略详细说明
    └── agent_workflow.md        # Agent工作流说明
```

## 快速开始

### 1. 序列验证

验证候选序列是否符合竞赛要求：

```bash
python scripts/sequence_analysis.py \
    --input data/submission/submission.csv \
    --exclusion data/exclusion/Exclusion_List.csv \
    --output results/sequence_validation.csv
```

### 2. ESM-1v变异效应预测

使用ESM-1v预测突变对蛋白质功能的影响：

```bash
python scripts/esm_prediction.py \
    --wild-type data/reference/sfGFP.fasta \
    --mutations F99S,F99A,A149V \
    --model esm1v_t33_650M_UR90S_1 \
    --output results/esm_predictions.csv
```

### 3. 稳定性计算

使用Rosetta计算突变的ΔΔG：

```bash
python scripts/stability_calc.py \
    --pdb data/reference/1B9C.pdb \
    --mutations F99S,F99A,A149V \
    --method rosetta \
    --output results/stability_rosetta.csv
```

### 4. 运行LLM Agent设计流程

启动多目标优化Agent自动设计GFP变体：

```bash
python agent/gfp_design_agent.py \
    --wild-type data/reference/sfGFP.fasta \
    --objectives brightness,stability \
    --num-candidates 6 \
    --output results/agent_designs.csv
```

## 提交序列说明

### 6条候选序列概览

| Seq ID | 基因型 | 设计定位 | 预测亮度 | 预测Tm增益 | 重复数 |
|--------|--------|----------|----------|------------|--------|
| 1 | WT-like (F99S, A149) | 基准对照 | 100% | 0°C | 1 |
| 2 | Steric-release (F99A, A149) | 稳定性微调 | ~80% | +2.5°C | 1 |
| 3 | Core-fill (F99S, A149V) | 最优帕累托变体 | ~98% | +4.8°C | 2 |
| 4 | Core-fill (F99S, A149V) | 最优帕累托变体（重复） | ~98% | +4.8°C | 2 |
| 5 | Dual-combo (F99A, A149V) | 极限稳定性探索 | ~75% | +5.8°C | 2 |
| 6 | Dual-combo (F99A, A149V) | 极限稳定性探索（重复） | ~75% | +5.8°C | 2 |

### 关键发现

1. **Core-fill (A149V) 是帕累托最优解**：仅以~2%的亮度损失换取了+4.8°C的Tm增益，且ESM-1v打分最高（0.71），表明深度进化模型强烈"认可"该突变。这是本设计最应被优先采纳的变体，因此分配了2条重复。

2. **Dual-combo显示正协同效应**：组合ΔΔG（-1.92）显著优于两个单突变效应之和的简单叠加，代表本设计的稳定性天花板。然而，MD模拟显示其发色团扭转角波动增加约8%，表明其结构处于亚稳态边缘，因此同样分配2条重复以验证其可生产性（Produrability）。

3. **Steric-release为中风险中回报**：F99A能量改善明确（ΔΔG=-0.85）但ESM-1v打分偏低（0.52），作为"中风险中回报"突变，仅设置单条锚点，用于填充梯度曲线。

4. **风险驱动的重复分配策略**：基于多方法一致性评估每个变体的可靠性，对高价值/高风险变体分配更多技术重复，最大化实验信息产出。

## 设计策略详解

### 突变位点选择依据

**F99位点**（发色团上方）：
- F99S：引入极性羟基，优化发色团水合网络，维持高荧光量子产率（sfGFP固有突变）
- F99A：移除大体积苯环疏水基团，释放发色团周围空间位阻，加速折叠、提升稳定性

**A149位点**（β-桶疏水核心）：
- A149V：缬氨酸β-支链填入疏水核心空腔，增强堆积密度，显著提升热稳定性

### 四阶梯度设计策略

| 梯度 | 基因型 | 突变物理效应 | 设计预期 |
|------|--------|-------------|----------|
| Tier 0（基准） | F99S, A149 | sfGFP天然状态 | 荧光亮度100%，归一化参照 |
| Tier 1（微调） | F99A, A149 | 释放发色团位阻 | 加速折叠、提升稳定性，亮度~80% |
| Tier 2（优化） | F99S, A149V | 填充疏水核心空腔 | 亮度几乎无损（~98%），Tm显著提升（+4.8°C） |
| Tier 3（极限） | F99A, A149V | 双重突变+正协同 | 最大化Tm增益（+5.8°C），亮度~75% |

### 多尺度评估流程

1. **进化语言模型筛选**：ESM-1v零样本预测，快速缩小搜索空间
2. **基于物理的能量计算**：Rosetta ddG + FoldX双重验证
3. **分子动力学模拟**：100 ns MD模拟，验证结构动态稳定性
4. **帕累托前沿分析**：平衡亮度与稳定性双目标

详细设计策略请参考 [docs/design_strategy.md](docs/design_strategy.md)。

## LLM Agent工作流

本项目采用AutoGPT-style多目标贝叶斯优化Agent，工作流程如下：

1. **文献检索阶段**：检索PubMed/UniProt获取已知有益突变
2. **物理约束过滤**：基于结构知识筛选合理突变
3. **计算评估阶段**：调用Rosetta、FoldX、ESM-1v API进行多维度评估
4. **MD模拟验证**：Top候选提交GROMACS MD模拟
5. **帕累托前沿识别**：多目标优化筛选最优解
6. **决策阶段**：Agent自主决策最终提交序列（风险评估驱动的重复分配）

详细工作流说明请参考 [docs/agent_workflow.md](docs/agent_workflow.md)。

## 结果复现

### 完整复现流程

```bash
# 1. 克隆仓库
git clone https://github.com/yLin2023/gfp-design-team-lin.git
cd gfp-design-team-lin

# 2. 安装依赖
pip install -r requirements.txt

# 3. 下载参考数据
# （PDB结构可从RCSB下载，ESM模型会自动下载）

# 4. 运行完整分析流程
bash scripts/run_full_pipeline.sh
```

### 预期结果

运行完整流程后，将在 `results/` 目录生成：
- 各突变体的ESM-1v伪似然分数
- Rosetta/FoldX ΔΔG计算结果
- MD模拟RMSD/RMSF分析数据
- 最终筛选的6条候选序列

## 引用

如果使用本项目的代码或设计思路，请引用：

```bibtex
@misc{gfp-design-2026,
  title={Rational Screening of GFP Variants with High Brightness and Thermostability},
  author={氨基酸搭子},
  year={2026},
  howpublished={\url{https://github.com/yLin2023/gfp-design-team-lin}}
}
```

## 许可证

MIT License - 详见 [LICENSE](LICENSE) 文件

## 联系方式

如有问题或建议，欢迎提交Issue或Pull Request。

---

**注意**：本项目为蛋白质设计竞赛参赛作品，所有设计均为计算预测结果，实验验证以竞赛官方测试为准。
