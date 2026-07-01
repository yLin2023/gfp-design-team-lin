#!/usr/bin/env python3
"""
稳定性计算脚本
支持Rosetta和FoldX两种方法计算突变ΔΔG
"""
import sys
import argparse
import csv
import tempfile
import shutil
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from utils.sequence_utils import parse_mutation


def calculate_rosetta_ddg(pdb_file: str, mutation: str) -> float:
    """
    使用Rosetta计算突变ΔΔG
    
    Args:
        pdb_file: PDB文件路径
        mutation: 突变字符串，如F99S
        
    Returns:
        ΔΔG值（kcal/mol），负值表示更稳定
    """
    try:
        from pyrosetta import pose_from_pdb, get_fa_scorefxn
        from pyrosetta.toolbox.mutants import mutate_residue
    except ImportError:
        raise ImportError("PyRosetta未安装，请先安装PyRosetta")
    
    print(f"  使用Rosetta计算 {mutation}...")
    
    # 加载结构
    pose = pose_from_pdb(pdb_file)
    scorefxn = get_fa_scorefxn()
    
    # 计算野生型能量
    wt_score = scorefxn(pose)
    
    # 解析突变
    wild_type_aa, position, mutant_aa = parse_mutation(mutation)
    
    # 应用突变
    mutate_residue(pose, position, mutant_aa)
    
    # 计算突变体能量
    mt_score = scorefxn(pose)
    
    # 计算ΔΔG
    ddg = mt_score - wt_score
    
    print(f"    野生型能量: {wt_score:.2f} REU")
    print(f"    突变体能量: {mt_score:.2f} REU")
    print(f"    ΔΔG: {ddg:.2f} kcal/mol")
    
    return ddg


def calculate_foldx_ddg(pdb_file: str, mutation: str, 
                        foldx_bin: str = "foldx") -> float:
    """
    使用FoldX计算突变ΔΔG
    
    Args:
        pdb_file: PDB文件路径
        mutation: 突变字符串，如F99S
        foldx_bin: FoldX可执行文件路径
        
    Returns:
        ΔΔG值（kcal/mol），负值表示更稳定
    """
    import subprocess
    
    print(f"  使用FoldX计算 {mutation}...")
    
    # 创建临时工作目录
    work_dir = tempfile.mkdtemp()
    pdb_path = Path(pdb_file)
    
    try:
        # 复制PDB到工作目录
        shutil.copy(pdb_file, work_dir)
        
        # 解析突变
        wild_type_aa, position, mutant_aa = parse_mutation(mutation)
        
        # 创建individual_list.txt
        mutation_str = f"{wild_type_aa}A{position}{mutant_aa};"
        list_file = Path(work_dir) / "individual_list.txt"
        list_file.write_text(mutation_str)
        
        # 运行FoldX BuildModel
        cmd = [
            foldx_bin,
            "--command=BuildModel",
            f"--pdb={pdb_path.name}",
            "--mutant-file=individual_list.txt",
            "--output-dir=./",
            "--numberOfRuns=3",
        ]
        
        result = subprocess.run(
            cmd,
            cwd=work_dir,
            capture_output=True,
            text=True,
            timeout=300
        )
        
        if result.returncode != 0:
            print(f"    FoldX运行失败: {result.stderr}")
            return None
        
        # 读取结果
        result_file = Path(work_dir) / f"Dif_{pdb_path.stem}.fxout"
        if not result_file.exists():
            print("    未找到结果文件")
            return None
        
        # 解析ΔΔG
        with open(result_file, 'r') as f:
            lines = f.readlines()
        
        # 跳过标题行
        ddg_values = []
        for line in lines[1:]:  # 跳过第一行标题
            parts = line.strip().split('\t')
            if len(parts) >= 2:
                try:
                    ddg = float(parts[1])  # 第二列通常是ΔΔG
                    ddg_values.append(ddg)
                except ValueError:
                    continue
        
        if ddg_values:
            avg_ddg = sum(ddg_values) / len(ddg_values)
            print(f"    ΔΔG: {avg_ddg:.2f} kcal/mol (平均 {len(ddg_values)} 次运行)")
            return avg_ddg
        else:
            print("    未能解析ΔΔG值")
            return None
            
    finally:
        # 清理临时目录
        shutil.rmtree(work_dir, ignore_errors=True)


def main():
    parser = argparse.ArgumentParser(description='蛋白质稳定性计算工具')
    parser.add_argument('--pdb', required=True, help='PDB结构文件')
    parser.add_argument('--mutations', required=True, help='突变列表，逗号分隔')
    parser.add_argument('--method', default='rosetta', 
                       choices=['rosetta', 'foldx'],
                       help='计算方法（rosetta/foldx）')
    parser.add_argument('--foldx-bin', default='foldx', help='FoldX可执行文件路径')
    parser.add_argument('--output', help='输出结果CSV文件')
    
    args = parser.parse_args()
    
    # 解析突变列表
    mutations = [m.strip() for m in args.mutations.split(',')]
    print(f"待计算突变: {len(mutations)} 个")
    print(f"计算方法: {args.method}")
    print(f"PDB文件: {args.pdb}")
    
    # 计算每个突变的ΔΔG
    print("\n开始计算...")
    results = []
    
    for mutation in mutations:
        try:
            if args.method == 'rosetta':
                ddg = calculate_rosetta_ddg(args.pdb, mutation)
            else:  # foldx
                ddg = calculate_foldx_ddg(args.pdb, mutation, args.foldx_bin)
            
            results.append({
                'mutation': mutation,
                'ddg_kcal_mol': ddg,
                'method': args.method,
                'more_stable': ddg < 0 if ddg is not None else None,
                'status': 'success'
            })
        except Exception as e:
            print(f"  计算失败: {e}")
            results.append({
                'mutation': mutation,
                'ddg_kcal_mol': None,
                'method': args.method,
                'more_stable': None,
                'status': f'failed: {str(e)}'
            })
    
    # 输出结果汇总
    print("\n" + "="*60)
    print("计算结果汇总")
    print("="*60)
    print(f"{'突变':<12} {'ΔΔG (kcal/mol)':<18} {'更稳定?':<10} {'状态'}")
    print("-"*60)
    for r in results:
        ddg_str = f"{r['ddg_kcal_mol']:.2f}" if r['ddg_kcal_mol'] is not None else "N/A"
        stable_str = "是" if r['more_stable'] else "否" if r['more_stable'] is not None else "N/A"
        print(f"{r['mutation']:<12} {ddg_str:<18} {stable_str:<10} {r['status']}")
    
    # 保存结果
    if args.output:
        print(f"\n保存结果到: {args.output}")
        with open(args.output, 'w', newline='') as f:
            fieldnames = ['mutation', 'ddg_kcal_mol', 'method', 'more_stable', 'status']
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(results)
        print("保存完成")
    
    return 0


if __name__ == '__main__':
    sys.exit(main())
