#!/usr/bin/env python3
"""
序列分析与验证脚本
用于验证提交序列是否符合竞赛要求
"""
import csv
import sys
import argparse
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))
from utils.sequence_utils import validate_sequence, check_exclusion, find_mutations


def load_sequences(csv_file: str) -> list:
    """
    从CSV文件加载序列
    
    Args:
        csv_file: CSV文件路径
        
    Returns:
        序列列表，每个元素为字典
    """
    sequences = []
    with open(csv_file, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            sequences.append(row)
    return sequences


def load_exclusion_list(csv_file: str) -> list:
    """
    加载排除序列列表
    
    Args:
        csv_file: 排除列表CSV文件
        
    Returns:
        排除序列列表
    """
    exclusion = []
    with open(csv_file, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if 'Sequence' in row:
                exclusion.append(row['Sequence'].strip())
    return exclusion


def main():
    parser = argparse.ArgumentParser(description='GFP序列验证与分析工具')
    parser.add_argument('--input', required=True, help='输入序列CSV文件')
    parser.add_argument('--exclusion', help='排除序列列表CSV文件')
    parser.add_argument('--output', help='输出结果CSV文件')
    parser.add_argument('--wild-type', help='野生型序列（用于比较突变）')
    
    args = parser.parse_args()
    
    # 加载序列
    print(f"加载序列文件: {args.input}")
    sequences = load_sequences(args.input)
    print(f"共加载 {len(sequences)} 条序列")
    
    # 加载排除列表
    exclusion_list = []
    if args.exclusion:
        print(f"加载排除列表: {args.exclusion}")
        exclusion_list = load_exclusion_list(args.exclusion)
        print(f"排除列表共 {len(exclusion_list)} 条序列")
    
    # 加载野生型
    wild_type_seq = None
    if args.wild_type:
        if Path(args.wild_type).suffix in ['.fasta', '.fa']:
            from Bio import SeqIO
            record = next(SeqIO.parse(args.wild_type, 'fasta'))
            wild_type_seq = str(record.seq)
        else:
            wild_type_seq = args.wild_type.strip()
    
    # 验证每条序列
    print("\n" + "="*60)
    print("序列验证结果")
    print("="*60)
    
    results = []
    all_valid = True
    
    for i, seq_data in enumerate(sequences, 1):
        seq_id = seq_data.get('Seq_ID', str(i))
        team_name = seq_data.get('Team_Name', '')
        sequence = seq_data.get('Sequence', '').strip()
        
        print(f"\n序列 {seq_id}:")
        print(f"  队伍名: {team_name}")
        print(f"  长度: {len(sequence)} aa")
        
        # 基本验证
        is_valid, errors = validate_sequence(sequence)
        
        if is_valid:
            print(f"  ✓ 基本规范验证通过")
        else:
            print(f"  ✗ 基本规范验证失败:")
            for error in errors:
                print(f"    - {error}")
            all_valid = False
        
        # 排除列表检查
        in_exclusion = False
        if exclusion_list:
            in_exclusion = check_exclusion(sequence, exclusion_list)
            if in_exclusion:
                print(f"  ⚠ 序列在排除列表中！")
                all_valid = False
            else:
                print(f"  ✓ 不在排除列表中")
        
        # 突变分析
        mutations = []
        if wild_type_seq:
            try:
                mutations = find_mutations(wild_type_seq, sequence)
                if mutations:
                    print(f"  突变位点: {', '.join(mutations)}")
                else:
                    print(f"  与野生型序列一致")
            except ValueError as e:
                print(f"  突变分析失败: {e}")
        
        # 保存结果
        results.append({
            'Seq_ID': seq_id,
            'Team_Name': team_name,
            'Length': len(sequence),
            'Starts_with_M': sequence.startswith('M'),
            'Valid_Chars': len(set(sequence) - set('ACDEFGHIKLMNPQRSTVWY')) == 0,
            'Has_Stop': '*' in sequence,
            'In_Exclusion': in_exclusion,
            'Mutations': ', '.join(mutations) if mutations else '',
            'Errors': '; '.join(errors) if errors else ''
        })
    
    # 输出结果
    print("\n" + "="*60)
    if all_valid:
        print("✓ 所有序列验证通过！")
    else:
        print("✗ 存在验证失败的序列，请检查")
    print("="*60)
    
    # 保存到文件
    if args.output:
        print(f"\n保存结果到: {args.output}")
        with open(args.output, 'w', newline='') as f:
            fieldnames = ['Seq_ID', 'Team_Name', 'Length', 'Starts_with_M', 
                         'Valid_Chars', 'Has_Stop', 'In_Exclusion', 'Mutations', 'Errors']
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(results)
        print("保存完成")
    
    return 0 if all_valid else 1


if __name__ == '__main__':
    sys.exit(main())
