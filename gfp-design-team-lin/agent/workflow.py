"""
GFP设计Agent工作流定义
定义Agent的各个阶段和状态转换
"""
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Callable
from enum import Enum
import json


class AgentPhase(Enum):
    """Agent工作阶段"""
    INITIALIZATION = "initialization"
    LITERATURE_REVIEW = "literature_review"
    MUTATION_DESIGN = "mutation_design"
    COMPUTATIONAL_EVALUATION = "computational_evaluation"
    MD_SIMULATION = "md_simulation"
    PARETO_ANALYSIS = "pareto_analysis"
    FINAL_SELECTION = "final_selection"
    COMPLETED = "completed"


class AgentAction(Enum):
    """Agent可执行的动作"""
    EXPLORE = "explore"           # 探索新突变
    EXPLOIT = "exploit"           # 利用已知最优
    VALIDATE = "validate"         # 验证候选
    ANALYZE = "analyze"           # 分析结果
    FINALIZE = "finalize"         # 最终输出


@dataclass
class MutationCandidate:
    """突变候选体"""
    mutations: List[str]           # 突变列表，如['F99S', 'A149V']
    sequence: str                  # 完整序列
    genotype: str                  # 基因型名称
    design_strategy: str           # 设计策略说明
    
    # 预测分数
    esm_score: Optional[float] = None
    rosetta_ddg: Optional[float] = None
    foldx_ddg: Optional[float] = None
    md_rmsd: Optional[float] = None
    brightness_estimate: Optional[float] = None
    
    # 元数据
    priority: int = 0
    status: str = "pending"       # pending/evaluating/validated/rejected
    notes: str = ""
    
    def to_dict(self) -> dict:
        return {
            'mutations': self.mutations,
            'sequence': self.sequence,
            'genotype': self.genotype,
            'design_strategy': self.design_strategy,
            'esm_score': self.esm_score,
            'rosetta_ddg': self.rosetta_ddg,
            'foldx_ddg': self.foldx_ddg,
            'md_rmsd': self.md_rmsd,
            'brightness_estimate': self.brightness_estimate,
            'priority': self.priority,
            'status': self.status,
            'notes': self.notes
        }


@dataclass
class AgentState:
    """Agent状态"""
    phase: AgentPhase = AgentPhase.INITIALIZATION
    wild_type_sequence: str = ""
    
    # 候选池
    candidates: List[MutationCandidate] = field(default_factory=list)
    
    # 评估统计
    total_evaluated: int = 0
    computational_budget_used: float = 0.0
    
    # 当前最优解
    current_best: Optional[MutationCandidate] = None
    
    # 历史记录
    action_history: List[Dict] = field(default_factory=list)
    
    # 设计目标
    objectives: List[str] = field(default_factory=lambda: ['brightness', 'stability'])
    num_final_candidates: int = 6
    
    def add_candidate(self, candidate: MutationCandidate):
        """添加候选体"""
        self.candidates.append(candidate)
    
    def get_validated_candidates(self) -> List[MutationCandidate]:
        """获取已验证的候选体"""
        return [c for c in self.candidates if c.status == 'validated']
    
    def record_action(self, action: AgentAction, details: dict):
        """记录动作历史"""
        self.action_history.append({
            'phase': self.phase.value,
            'action': action.value,
            'details': details
        })
    
    def to_dict(self) -> dict:
        return {
            'phase': self.phase.value,
            'wild_type_sequence': self.wild_type_sequence,
            'candidates': [c.to_dict() for c in self.candidates],
            'total_evaluated': self.total_evaluated,
            'computational_budget_used': self.computational_budget_used,
            'current_best': self.current_best.to_dict() if self.current_best else None,
            'objectives': self.objectives,
            'num_final_candidates': self.num_final_candidates
        }
    
    def save(self, filepath: str):
        """保存状态到文件"""
        with open(filepath, 'w') as f:
            json.dump(self.to_dict(), f, indent=2, ensure_ascii=False)


# 工作流定义
WORKFLOW_STAGES = [
    {
        'phase': AgentPhase.INITIALIZATION,
        'description': '初始化阶段',
        'actions': [AgentAction.EXPLORE],
        'next_phase': AgentPhase.LITERATURE_REVIEW
    },
    {
        'phase': AgentPhase.LITERATURE_REVIEW,
        'description': '文献调研阶段',
        'actions': [AgentAction.EXPLORE, AgentAction.ANALYZE],
        'next_phase': AgentPhase.MUTATION_DESIGN,
        'exit_condition': lambda state: state.total_evaluated >= 5
    },
    {
        'phase': AgentPhase.MUTATION_DESIGN,
        'description': '突变设计阶段',
        'actions': [AgentAction.EXPLORE, AgentAction.EXPLOIT],
        'next_phase': AgentPhase.COMPUTATIONAL_EVALUATION,
        'exit_condition': lambda state: len(state.candidates) >= 10
    },
    {
        'phase': AgentPhase.COMPUTATIONAL_EVALUATION,
        'description': '计算评估阶段',
        'actions': [AgentAction.VALIDATE, AgentAction.ANALYZE],
        'next_phase': AgentPhase.MD_SIMULATION,
        'exit_condition': lambda state: state.total_evaluated >= 10
    },
    {
        'phase': AgentPhase.MD_SIMULATION,
        'description': 'MD模拟验证阶段',
        'actions': [AgentAction.VALIDATE],
        'next_phase': AgentPhase.PARETO_ANALYSIS,
        'exit_condition': lambda state: len(state.get_validated_candidates()) >= 5
    },
    {
        'phase': AgentPhase.PARETO_ANALYSIS,
        'description': '帕累托分析阶段',
        'actions': [AgentAction.ANALYZE],
        'next_phase': AgentPhase.FINAL_SELECTION,
        'exit_condition': lambda state: True  # 直接进入下一阶段
    },
    {
        'phase': AgentPhase.FINAL_SELECTION,
        'description': '最终筛选阶段',
        'actions': [AgentAction.FINALIZE],
        'next_phase': AgentPhase.COMPLETED,
        'exit_condition': lambda state: True
    },
    {
        'phase': AgentPhase.COMPLETED,
        'description': '完成',
        'actions': [],
        'next_phase': None
    }
]


def get_workflow_stage(phase: AgentPhase) -> dict:
    """获取指定阶段的工作流定义"""
    for stage in WORKFLOW_STAGES:
        if stage['phase'] == phase:
            return stage
    raise ValueError(f"未知的工作阶段: {phase}")


def can_transition_to_next_phase(state: AgentState) -> bool:
    """检查是否可以进入下一阶段"""
    current_stage = get_workflow_stage(state.phase)
    
    if 'exit_condition' in current_stage:
        return current_stage['exit_condition'](state)
    
    # 默认可以进入下一阶段
    return True


def get_next_phase(state: AgentState) -> Optional[AgentPhase]:
    """获取下一阶段"""
    current_stage = get_workflow_stage(state.phase)
    return current_stage.get('next_phase')
