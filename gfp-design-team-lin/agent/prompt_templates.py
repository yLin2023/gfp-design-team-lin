"""
LLM Agent Prompt模板
用于GFP设计Agent的各种提示词
"""

# 系统提示词
SYSTEM_PROMPT = """你是一位专业的蛋白质工程专家，专注于绿色荧光蛋白（GFP）的理性设计与优化。
你的任务是帮助用户设计具有高荧光亮度和高热稳定性的GFP变体。

## 你的专业知识领域：
1. 蛋白质结构与功能关系
2. GFP发色团形成机制
3. 蛋白质折叠与稳定性
4. 计算蛋白质设计方法
5. 分子动力学模拟分析

## 工作原则：
- 始终基于结构生物学原理进行推理
- 平衡多个优化目标（亮度、稳定性、表达量等）
- 提供可验证的设计假设
- 明确标注预测的置信度
- 建议实验验证方案

请以专业、严谨的态度回答问题，并提供详细的推理过程。
"""

# 突变设计提示词
MUTATION_DESIGN_PROMPT = """请基于以下野生型GFP序列，设计可能提高{objective}的突变方案。

野生型序列：
{wild_type_sequence}

## 设计目标：
- 主要目标：{primary_objective}
- 次要目标：{secondary_objective}
- 约束条件：{constraints}

## 已知有益突变参考：
{known_beneficial_mutations}

## 请按以下格式输出：
1. 首先分析目标位点的结构环境
2. 提出3-5个候选突变
3. 对每个突变进行打分（1-10分）并说明理由
4. 推荐优先级最高的1-2个突变进行下一步验证

请详细说明你的设计思路和推理过程。
"""

# 结果分析提示词
RESULT_ANALYSIS_PROMPT = """请分析以下计算预测结果，评估各突变体的优劣。

## 预测结果汇总：
{prediction_results}

## 评估维度：
1. 稳定性（ΔΔG，负值表示更稳定）
2. 进化保守性（ESM分数）
3. 结构合理性
4. 多方法一致性

## 请按以下格式输出：
1. 各突变体的综合评分（1-10分）
2. 帕累托最优解识别
3. 推荐的最终候选序列
4. 风险评估与注意事项

请提供详细的分析和推理过程。
"""

# Agent决策提示词
AGENT_DECISION_PROMPT = """你是一个自主蛋白质设计Agent，需要根据当前状态决定下一步行动。

## 当前状态：
- 已评估突变数：{evaluated_count}
- 当前最优解：{current_best}
- 已消耗计算资源：{resource_usage}

## 可选行动：
1. EXPLORE：探索新的突变位点
2. EXPLOIT：在当前最优解附近进行精细优化
3. VALIDATE：对候选方案进行更严格的验证
4. FINALIZE：输出最终设计方案

## 决策依据：
- 如果已评估数量 < {explore_threshold}，优先探索
- 如果已有明确的最优解，优先利用
- 如果资源充足，增加验证步骤
- 如果接近预算上限，及时收尾

请做出决策并说明理由：
- 选择的行动：
- 具体参数：
- 决策理由：
"""

# 文献检索提示词
LITERATURE_SEARCH_PROMPT = """请总结关于GFP {topic} 的最新研究进展。

重点关注：
1. 关键突变位点及其效应
2. 设计策略与方法
3. 定量数据（亮度倍数、Tm变化等）
4. 作用机制解释

请以结构化方式输出，并标注信息来源的可靠性。
"""

# 结果解释提示词
EXPLANATION_PROMPT = """请解释为什么突变 {mutation} 会{effect}。

## 结构背景信息：
{structural_context}

## 请从以下角度分析：
1. 静电相互作用变化
2. 疏水堆积变化
3. 氢键网络变化
4. 构象熵变化
5. 对发色团环境的影响

请提供详细的分子机制解释。
"""

def get_prompt(template_name: str, **kwargs) -> str:
    """
    获取格式化后的提示词
    
    Args:
        template_name: 模板名称
        **kwargs: 模板变量
        
    Returns:
        格式化后的提示词
    """
    templates = {
        'system': SYSTEM_PROMPT,
        'mutation_design': MUTATION_DESIGN_PROMPT,
        'result_analysis': RESULT_ANALYSIS_PROMPT,
        'agent_decision': AGENT_DECISION_PROMPT,
        'literature_search': LITERATURE_SEARCH_PROMPT,
        'explanation': EXPLANATION_PROMPT,
    }
    
    if template_name not in templates:
        raise ValueError(f"未知的提示词模板: {template_name}")
    
    return templates[template_name].format(**kwargs)
