#!/usr/bin/env python3
"""
ESM模型预测脚本
使用ESM-1v/ESM-2进行变异效应预测和序列表示学习
"""
import sys
import argparse
import csv
from pathlib import Path

import torch
import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))
from utils.sequence_utils import apply_mutation, parse_mutation


def load_esm_model(model_name: str = "esm1v_t33_650M_UR90S_1"):
    """
    加载ESM模型
    
    Args:
        model_name: 模型名称
        
    Returns:
        (model, alphabet, batch_converter)
    """
    print(f"加载ESM模型: {model_name}")
    
    import esm
    
    # 加载预训练模型
    if model_name.startswith("esm1v"):
        model, alphabet = esm.pretrained.esm1v_t33_650M_UR90S_1()
    elif model_name.startswith("esm2_t33"):
        model, alphabet = esm.pretrained.esm2_t33_650M_UR50D()
    elif model_name.startswith("esm2_t6"):
        model, alphabet = esm.pretrained.esm2_t6_8M_UR50D()
    else:
        raise ValueError(f"不支持的模型: {model_name}")
    
    batch_converter = alphabet.get_batch_converter()
    model.eval()
    
    if torch.cuda.is_available():
        model = model.cuda()
        print("使用GPU加速")
    
    return model, alphabet, batch_converter


def calculate_mutant_pll(model, alphabet, batch_converter, 
                         wild_type_seq: str, mutation: str) -> float:
    """
    计算突变体的伪似然（Pseudo-likelihood）
    
    Args:
        model: ESM模型
        alphabet: 字母表
        batch_converter: 批次转换器
        wild_type_seq: 野生型序列
        mutation: 突变字符串，如F99S
        
    Returns:
        伪似然分数（越高表示突变越可能被自然接受）
    """
    wild_type_aa, position, mutant_aa = parse_mutation(mutation)
    
    # 生成突变体序列
    mutant_seq = apply_mutation(wild_type_seq, mutation)
    
    # 准备批次数据
    data = [
        ("wild_type", wild_type_seq),
        ("mutant", mutant_seq),
    ]
    
    batch_labels, batch_strs, batch_tokens = batch_converter(data)
    
    if torch.cuda.is_available():
        batch_tokens = batch_tokens.cuda()
    
    # 推理
    with torch.no_grad():
        results = model(batch_tokens, repr_layers=[33], return_contacts=False)
    
    # 获取logits
    logits = results["logits"]  # shape: (batch, seq_len, vocab_size)
    
    # 计算突变位置的log概率
    token_probs = torch.log_softmax(logits, dim=-1)
    
    # 获取突变位置的token索引
    wt_token = alphabet.get_idx(wild_type_aa)
    mt_token = alphabet.get_idx(mutant_aa)
    
    # 注意：ESM的序列索引从1开始（0是<cls>）
    pos_idx = position  # 因为序列前有<cls> token
    
    # 计算野生型和突变体在该位置的概率
    wt_prob = token_probs[0, pos_idx, wt_token].item()
    mt_prob = token_probs[1, pos_idx, mt_token].item()
    
    # 返回突变体的伪似然分数（可以是差值或绝对值）
    return mt_prob


def predict_all_mutations(wild_type_seq: str, mutations: list, 
                          model_name: str = "esm1v_t33_650M_UR90S_1") -> list:
    """
    预测多个突变的效应
    
    Args:
        wild_type_seq: 野生型序列
        mutations: 突变列表
        model_name: 模型名称
        
    Returns:
        预测结果列表
    """
    model, alphabet, batch_converter = load_esm_model(model_name)
    
    results = []
    for mutation in mutations:
        print(f"预测突变: {mutation}")
        try:
            score = calculate_mutant_pll(model, alphabet, batch_converter, 
                                        wild_type_seq, mutation)
            results.append({
                'mutation': mutation,
                'esm_pll_score': score,
                'model': model_name,
                'status': 'success'
            })
            print(f"  伪似然分数: {score:.4f}")
        except Exception as e:
            print(f"  预测失败: {e}")
            results.append({
                'mutation': mutation,
                'esm_pll_score': None,
                'model': model_name,
                'status': f'failed: {str(e)}'
            })
    
    return results


def main():
    parser = argparse.ArgumentParser(description='ESM模型变异效应预测')
    parser.add_argument('--wild-type', required=True, help='野生型序列文件或序列字符串')
    parser.add_argument('--mutations', required=True, help='突变列表，逗号分隔（如F99S,F99A,A149V）')
    parser.add_argument('--model', default='esm1v_t33_650M_UR90S_1', 
                       help='ESM模型名称')
    parser.add_argument('--output', help='输出结果CSV文件')
    
    args = parser.parse_args()
    
    # 加载野生型序列
    print("加载野生型序列...")
    wt_path = Path(args.wild_type)
    if wt_path.exists() and wt_path.suffix in ['.fasta', '.fa']:
        from Bio import SeqIO
        record = next(SeqIO.parse(str(wt_path), 'fasta'))
        wild_type_seq = str(record.seq)
    else:
        wild_type_seq = args.wild_type.strip()
    
    print(f"野生型序列长度: {len(wild_type_seq)} aa")
    
    # 解析突变列表
    mutations = [m.strip() for m in args.mutations.split(',')]
    print(f"待预测突变: {len(mutations)} 个")
    print(f"突变列表: {', '.join(mutations)}")
    
    # 进行预测
    print("\n开始预测...")
    results = predict_all_mutations(wild_type_seq, mutations, args.model)
    
    # 输出结果
    print("\n" + "="*60)
    print("预测结果汇总")
    print("="*60)
    print(f"{'突变':<12} {'伪似然分数':<15} {'状态'}")
    print("-"*60)
    for r in results:
        score_str = f"{r['esm_pll_score']:.4f}" if r['esm_pll_score'] is not None else "N/A"
        print(f"{r['mutation']:<12} {score_str:<15} {r['status']}")
    
    # 保存结果
    if args.output:
        print(f"\n保存结果到: {args.output}")
        with open(args.output, 'w', newline='') as f:
            fieldnames = ['mutation', 'esm_pll_score', 'model', 'status']
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(results)
        print("保存完成")
    
    return 0


if __name__ == '__main__':
    sys.exit(main())
