"""
序列处理工具函数
"""
import re
from typing import List, Tuple, Dict

# 20种标准氨基酸
STANDARD_AMINO_ACIDS = set('ACDEFGHIKLMNPQRSTVWY')


def validate_sequence(sequence: str) -> Tuple[bool, List[str]]:
    """
    验证氨基酸序列是否符合规范
    
    Args:
        sequence: 氨基酸序列字符串
        
    Returns:
        (是否有效, 错误信息列表)
    """
    errors = []
    
    # 检查是否以M开头
    if not sequence.startswith('M'):
        errors.append("序列必须以蛋氨酸（M）开头")
    
    # 检查长度
    if not (220 <= len(sequence) <= 250):
        errors.append(f"序列长度必须在220-250aa之间，当前长度为{len(sequence)}aa")
    
    # 检查是否只包含标准氨基酸
    invalid_chars = set(sequence) - STANDARD_AMINO_ACIDS
    if invalid_chars:
        errors.append(f"包含非法字符: {', '.join(invalid_chars)}")
    
    # 检查是否包含终止密码子
    if '*' in sequence:
        errors.append("序列包含终止密码子（*）")
    
    return len(errors) == 0, errors


def parse_mutation(mutation_str: str) -> Tuple[str, int, str]:
    """
    解析突变字符串，如 F99S -> ('F', 99, 'S')
    
    Args:
        mutation_str: 突变字符串，格式为"原始氨基酸+位置+突变氨基酸"
        
    Returns:
        (原始氨基酸, 位置, 突变氨基酸)
    """
    match = re.match(r'^([A-Z])(\d+)([A-Z])$', mutation_str.strip())
    if not match:
        raise ValueError(f"无效的突变格式: {mutation_str}，应为类似F99S的格式")
    
    wild_type = match.group(1)
    position = int(match.group(2))
    mutant = match.group(3)
    
    return wild_type, position, mutant


def apply_mutation(sequence: str, mutation: str) -> str:
    """
    对序列应用单点突变
    
    Args:
        sequence: 原始序列
        mutation: 突变字符串，如F99S
        
    Returns:
        突变后的序列
    """
    wild_type, position, mutant = parse_mutation(mutation)
    
    # 验证位置是否有效
    if position < 1 or position > len(sequence):
        raise ValueError(f"突变位置{position}超出序列长度{len(sequence)}")
    
    # 验证原始氨基酸是否匹配
    if sequence[position - 1] != wild_type:
        raise ValueError(f"位置{position}的原始氨基酸应为{wild_type}，实际为{sequence[position - 1]}")
    
    # 应用突变
    mutated = list(sequence)
    mutated[position - 1] = mutant
    return ''.join(mutated)


def apply_multiple_mutations(sequence: str, mutations: List[str]) -> str:
    """
    对序列应用多个突变
    
    Args:
        sequence: 原始序列
        mutations: 突变字符串列表
        
    Returns:
        突变后的序列
    """
    result = sequence
    for mutation in mutations:
        result = apply_mutation(result, mutation)
    return result


def find_mutations(wild_type: str, mutant: str) -> List[str]:
    """
    比较两条序列，找出所有突变
    
    Args:
        wild_type: 野生型序列
        mutant: 突变体序列
        
    Returns:
        突变列表，如['F99S', 'A149V']
    """
    if len(wild_type) != len(mutant):
        raise ValueError("两条序列长度不同")
    
    mutations = []
    for i, (wt, mt) in enumerate(zip(wild_type, mutant), 1):
        if wt != mt:
            mutations.append(f"{wt}{i}{mt}")
    
    return mutations


def check_exclusion(sequence: str, exclusion_list: List[str]) -> bool:
    """
    检查序列是否在排除列表中
    
    Args:
        sequence: 待检查序列
        exclusion_list: 排除序列列表
        
    Returns:
        True表示在排除列表中，False表示不在
    """
    return sequence in exclusion_list


def calculate_hydrophobicity(sequence: str) -> float:
    """
    计算序列的平均疏水性（Kyte-Doolittle尺度）
    
    Args:
        sequence: 氨基酸序列
        
    Returns:
        平均疏水性分数
    """
    kd_scale = {
        'A': 1.8, 'R': -4.5, 'N': -3.5, 'D': -3.5, 'C': 2.5,
        'Q': -3.5, 'E': -3.5, 'G': -0.4, 'H': -3.2, 'I': 4.5,
        'L': 3.8, 'K': -3.9, 'M': 1.9, 'F': 2.8, 'P': -1.6,
        'S': -0.8, 'T': -0.7, 'W': -0.9, 'Y': -1.3, 'V': 4.2
    }
    
    if len(sequence) == 0:
        return 0.0
    
    total = sum(kd_scale.get(aa, 0) for aa in sequence)
    return total / len(sequence)


def sequence_to_fasta(sequence: str, header: str = "sequence") -> str:
    """
    将序列转换为FASTA格式
    
    Args:
        sequence: 氨基酸序列
        header: FASTA头信息
        
    Returns:
        FASTA格式字符串
    """
    # 每行60个字符
    lines = [sequence[i:i+60] for i in range(0, len(sequence), 60)]
    return f">{header}\n" + '\n'.join(lines) + '\n'
