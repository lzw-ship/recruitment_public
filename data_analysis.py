#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
【数据分析模块】招聘数据与空气质量数据分析系统
功能：数据统计分析、可视化图表、关联分析、报告生成
关键技术：Pandas数据处理、Matplotlib/Seaborn可视化、统计分析
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os
import re
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
plt.rcParams['axes.unicode_minus'] = False


class JobDataAnalyzer:
    """招聘数据分析器"""
    
    def __init__(self, data_file):
        """
        【分析技术1】数据加载与清洗
        初始化分析器
        
        Args:
            data_file: 数据文件路径（CSV格式）
        """
        self.data_file = data_file
        self.df = None
        self.analysis_results = {}
        self.load_data()
    
    def load_data(self):
        """【分析技术1.1】数据加载：读取CSV文件，自动处理编码"""
        try:
            print(f"\n[加载] 读取数据文件: {self.data_file}")
            self.df = pd.read_csv(self.data_file, encoding='utf-8-sig')
            print(f"[成功] 加载 {len(self.df)} 条数据")
            print(f"[字段] {', '.join(self.df.columns.tolist())}")
            
            # 【分析技术1.2】数据清洗：处理缺失值、异常值
            self._clean_data()
            
        except Exception as e:
            print(f"[错误] 数据加载失败: {e}")
            raise
    
    def _clean_data(self):
        """数据清洗"""
        print("\n[清洗] 数据清洗中...")
        
        # 删除完全重复的行
        before = len(self.df)
        self.df.drop_duplicates(inplace=True)
        after = len(self.df)
        if before > after:
            print(f"  - 删除重复行: {before - after} 条")
        
        # 删除关键字段为空的行
        required_fields = ['position', 'company']
        for field in required_fields:
            if field in self.df.columns:
                before = len(self.df)
                self.df = self.df[self.df[field].notna() & (self.df[field] != '')]
                after = len(self.df)
                if before > after:
                    print(f"  - 删除{field}为空: {before - after} 条")
        
        # 【分析技术1.3】薪资数据解析与清洗
        if 'salary' in self.df.columns:
            self.df['salary_min'] = self.df['salary'].apply(self._parse_salary_min)
            self.df['salary_max'] = self.df['salary'].apply(self._parse_salary_max)
            self.df['salary_avg'] = (self.df['salary_min'] + self.df['salary_max']) / 2
        
        print(f"[完成] 清洗后剩余: {len(self.df)} 条数据\n")
    
    def _parse_salary_min(self, salary_str):
        """【分析技术1.4】薪资解析：从薪资字符串中提取最低薪资（K为单位）"""
        if pd.isna(salary_str) or salary_str in ['面议', '未提供', '']:
            return None
        try:
            # 匹配 "10-20K" "10K-20K" "1万-2万" 等格式
            pattern = r'(\d+\.?\d*)[kK万]?[-~至](\d+\.?\d*)[kK万]?'
            match = re.search(pattern, str(salary_str))
            if match:
                min_sal = float(match.group(1))
                # 如果是"万"单位，转换为K
                if '万' in salary_str:
                    min_sal = min_sal * 10
                return min_sal
        except:
            pass
        return None
    
    def _parse_salary_max(self, salary_str):
        """从薪资字符串中提取最高薪资"""
        if pd.isna(salary_str) or salary_str in ['面议', '未提供', '']:
            return None
        try:
            pattern = r'(\d+\.?\d*)[kK万]?[-~至](\d+\.?\d*)[kK万]?'
            match = re.search(pattern, str(salary_str))
            if match:
                max_sal = float(match.group(2))
                if '万' in salary_str:
                    max_sal = max_sal * 10
                return max_sal
        except:
            pass
        return None
    
    def basic_statistics(self):
        """
        【分析技术2】描述性统计分析
        生成基础统计信息
        """
        print("\n" + "="*70)
        print("【数据分析报告】基础统计")
        print("="*70)
        
        stats = {}
        
        # 总体统计
        stats['total_count'] = len(self.df)
        print(f"\n1. 总体统计")
        print(f"   - 总记录数: {stats['total_count']:,} 条")
        
        # 按数据源统计
        if 'source' in self.df.columns:
            print(f"\n2. 数据来源分布")
            source_stats = self.df['source'].value_counts()
            for source, count in source_stats.items():
                percentage = count / len(self.df) * 100
                print(f"   - {source}: {count:,} 条 ({percentage:.1f}%)")
                stats[f'source_{source}'] = count
        
        # 按城市统计（Top 10）
        if 'city' in self.df.columns:
            print(f"\n3. 城市分布（Top 10）")
            city_stats = self.df['city'].value_counts().head(10)
            for city, count in city_stats.items():
                percentage = count / len(self.df) * 100
                print(f"   - {city}: {count:,} 条 ({percentage:.1f}%)")
        
        # 【分析技术2.1】薪资统计分析
        if 'salary_avg' in self.df.columns:
            salary_data = self.df['salary_avg'].dropna()
            if len(salary_data) > 0:
                print(f"\n4. 薪资统计分析（单位：K/月）")
                print(f"   - 有效薪资数据: {len(salary_data):,} 条")
                print(f"   - 平均薪资: {salary_data.mean():.1f}K")
                print(f"   - 中位数薪资: {salary_data.median():.1f}K")
                print(f"   - 最高薪资: {salary_data.max():.1f}K")
                print(f"   - 最低薪资: {salary_data.min():.1f}K")
                print(f"   - 标准差: {salary_data.std():.1f}K")
                
                # 薪资区间分布
                print(f"\n   薪资区间分布:")
                bins = [0, 10, 15, 20, 30, 50, 100]
                labels = ['10K以下', '10-15K', '15-20K', '20-30K', '30-50K', '50K以上']
                salary_ranges = pd.cut(salary_data, bins=bins, labels=labels)
                for label, count in salary_ranges.value_counts().sort_index().items():
                    percentage = count / len(salary_data) * 100
                    print(f"      {label}: {count:,} 条 ({percentage:.1f}%)")
                
                stats['avg_salary'] = salary_data.mean()
                stats['median_salary'] = salary_data.median()
        
        # 学历要求统计
        if 'education' in self.df.columns:
            print(f"\n5. 学历要求分布")
            edu_stats = self.df['education'].value_counts().head(10)
            for edu, count in edu_stats.items():
                percentage = count / len(self.df) * 100
                print(f"   - {edu}: {count:,} 条 ({percentage:.1f}%)")
        
        # 经验要求统计
        if 'experience' in self.df.columns:
            print(f"\n6. 工作经验要求分布")
            exp_stats = self.df['experience'].value_counts().head(10)
            for exp, count in exp_stats.items():
                percentage = count / len(self.df) * 100
                print(f"   - {exp}: {count:,} 条 ({percentage:.1f}%)")
        
        # 【分析技术2.2】空气质量统计（如果有）
        if 'aqi' in self.df.columns:
            aqi_data = self.df['aqi'].dropna()
            if len(aqi_data) > 0:
                print(f"\n7. 空气质量统计")
                print(f"   - 有效AQI数据: {len(aqi_data):,} 条")
                print(f"   - 平均AQI: {aqi_data.mean():.1f}")
                print(f"   - 中位数AQI: {aqi_data.median():.1f}")
                
                if 'air_quality' in self.df.columns:
                    print(f"\n   空气质量等级分布:")
                    quality_stats = self.df['air_quality'].value_counts()
                    for quality, count in quality_stats.items():
                        percentage = count / len(aqi_data) * 100
                        print(f"      {quality}: {count:,} 条 ({percentage:.1f}%)")
        
        print("="*70 + "\n")
        
        self.analysis_results['basic_stats'] = stats
        return stats
    
    def salary_analysis_by_city(self, top_n=10):
        """
        【分析技术3】薪资城市分析
        按城市分析薪资水平
        """
        if 'salary_avg' not in self.df.columns or 'city' not in self.df.columns:
            print("[警告] 缺少薪资或城市字段，无法进行城市薪资分析")
            return None
        
        print("\n" + "="*70)
        print(f"【薪资分析】Top {top_n} 城市平均薪资排名")
        print("="*70 + "\n")
        
        # 过滤有效薪资数据
        df_valid = self.df[self.df['salary_avg'].notna()].copy()
        
        # 按城市分组计算平均薪资
        city_salary = df_valid.groupby('city').agg({
            'salary_avg': ['mean', 'median', 'count']
        }).round(1)
        
        city_salary.columns = ['平均薪资', '中位数薪资', '职位数量']
        city_salary = city_salary.sort_values('平均薪资', ascending=False).head(top_n)
        
        print(f"{'排名':<6}{'城市':<15}{'平均薪资(K)':<15}{'中位数薪资(K)':<18}{'职位数量':<12}")
        print("-" * 70)
        
        for idx, (city, row) in enumerate(city_salary.iterrows(), 1):
            print(f"{idx:<6}{city:<15}{row['平均薪资']:<15.1f}{row['中位数薪资']:<18.1f}{int(row['职位数量']):<12,}")
        
        print("="*70 + "\n")
        
        self.analysis_results['city_salary'] = city_salary
        return city_salary
    
    def air_quality_job_correlation(self):
        """
        【分析技术4】空气质量与职位关联分析
        分析不同空气质量等级城市的职位分布
        """
        if 'air_quality' not in self.df.columns or 'aqi' not in self.df.columns:
            print("[提示] 数据中无空气质量信息，跳过关联分析")
            return None
        
        print("\n" + "="*70)
        print("【关联分析】空气质量与职位分布")
        print("="*70 + "\n")
        
        # 按空气质量等级统计职位
        df_valid = self.df[self.df['air_quality'].notna()].copy()
        
        quality_stats = df_valid.groupby('air_quality').agg({
            'position': 'count',
            'aqi': 'mean',
            'salary_avg': 'mean'
        }).round(1)
        
        quality_stats.columns = ['职位数量', '平均AQI', '平均薪资']
        
        # 按照空气质量等级排序
        quality_order = ['优', '良', '轻度污染', '中度污染', '重度污染', '严重污染']
        quality_stats = quality_stats.reindex([q for q in quality_order if q in quality_stats.index])
        
        print(f"{'空气质量等级':<15}{'职位数量':<15}{'平均AQI':<15}{'平均薪资(K)':<15}")
        print("-" * 60)
        
        for quality, row in quality_stats.iterrows():
            salary_info = f"{row['平均薪资']:.1f}" if pd.notna(row['平均薪资']) else "N/A"
            print(f"{quality:<15}{int(row['职位数量']):<15,}{row['平均AQI']:<15.1f}{salary_info:<15}")
        
        print("="*70 + "\n")
        
        self.analysis_results['air_quality_correlation'] = quality_stats
        return quality_stats
    
    def generate_visualizations(self, output_dir='analysis_charts'):
        """
        【分析技术5】数据可视化
        生成多种分析图表
        """
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        print("\n[可视化] 生成分析图表...")
        
        chart_count = 0
        
        # 【分析技术5.1】图表1：城市职位数量分布（Top 15）
        if 'city' in self.df.columns:
            try:
                plt.figure(figsize=(12, 6))
                city_counts = self.df['city'].value_counts().head(15)
                
                colors = plt.cm.viridis(range(len(city_counts)))
                bars = plt.bar(range(len(city_counts)), city_counts.values, color=colors)
                plt.xticks(range(len(city_counts)), city_counts.index, rotation=45, ha='right')
                plt.xlabel('城市', fontsize=12)
                plt.ylabel('职位数量', fontsize=12)
                plt.title('Top 15 城市职位数量分布', fontsize=14, fontweight='bold')
                plt.grid(axis='y', alpha=0.3)
                
                # 添加数值标签
                for bar in bars:
                    height = bar.get_height()
                    plt.text(bar.get_x() + bar.get_width()/2., height,
                            f'{int(height):,}',
                            ha='center', va='bottom', fontsize=9)
                
                plt.tight_layout()
                plt.savefig(f'{output_dir}/01_city_distribution.png', dpi=300, bbox_inches='tight')
                plt.close()
                chart_count += 1
                print(f"  ✓ 生成图表: 城市职位分布")
            except Exception as e:
                print(f"  ✗ 图表生成失败: {e}")
        
        # 【分析技术5.2】图表2：薪资分布直方图
        if 'salary_avg' in self.df.columns:
            try:
                salary_data = self.df['salary_avg'].dropna()
                if len(salary_data) > 0:
                    plt.figure(figsize=(10, 6))
                    plt.hist(salary_data, bins=30, color='steelblue', edgecolor='black', alpha=0.7)
                    plt.axvline(salary_data.mean(), color='red', linestyle='--', linewidth=2, label=f'平均值: {salary_data.mean():.1f}K')
                    plt.axvline(salary_data.median(), color='green', linestyle='--', linewidth=2, label=f'中位数: {salary_data.median():.1f}K')
                    plt.xlabel('薪资 (K/月)', fontsize=12)
                    plt.ylabel('职位数量', fontsize=12)
                    plt.title('薪资分布直方图', fontsize=14, fontweight='bold')
                    plt.legend(fontsize=10)
                    plt.grid(axis='y', alpha=0.3)
                    plt.tight_layout()
                    plt.savefig(f'{output_dir}/02_salary_distribution.png', dpi=300, bbox_inches='tight')
                    plt.close()
                    chart_count += 1
                    print(f"  ✓ 生成图表: 薪资分布")
            except Exception as e:
                print(f"  ✗ 图表生成失败: {e}")
        
        # 【分析技术5.3】图表3：城市平均薪资对比（Top 10）
        if 'salary_avg' in self.df.columns and 'city' in self.df.columns:
            try:
                df_valid = self.df[self.df['salary_avg'].notna()]
                city_salary = df_valid.groupby('city')['salary_avg'].mean().sort_values(ascending=False).head(10)
                
                plt.figure(figsize=(12, 6))
                colors = plt.cm.Oranges(range(len(city_salary), 0, -1))
                bars = plt.barh(range(len(city_salary)), city_salary.values, color=colors)
                plt.yticks(range(len(city_salary)), city_salary.index)
                plt.xlabel('平均薪资 (K/月)', fontsize=12)
                plt.ylabel('城市', fontsize=12)
                plt.title('Top 10 城市平均薪资对比', fontsize=14, fontweight='bold')
                plt.grid(axis='x', alpha=0.3)
                
                # 添加数值标签
                for i, bar in enumerate(bars):
                    width = bar.get_width()
                    plt.text(width, bar.get_y() + bar.get_height()/2.,
                            f'{width:.1f}K',
                            ha='left', va='center', fontsize=10)
                
                plt.tight_layout()
                plt.savefig(f'{output_dir}/03_city_salary_comparison.png', dpi=300, bbox_inches='tight')
                plt.close()
                chart_count += 1
                print(f"  ✓ 生成图表: 城市薪资对比")
            except Exception as e:
                print(f"  ✗ 图表生成失败: {e}")
        
        # 【分析技术5.4】图表4：学历要求饼图
        if 'education' in self.df.columns:
            try:
                edu_counts = self.df['education'].value_counts().head(8)
                
                plt.figure(figsize=(10, 8))
                colors = plt.cm.Set3(range(len(edu_counts)))
                wedges, texts, autotexts = plt.pie(edu_counts.values, labels=edu_counts.index, 
                                                     autopct='%1.1f%%', colors=colors,
                                                     startangle=90, textprops={'fontsize': 10})
                plt.title('学历要求分布', fontsize=14, fontweight='bold')
                plt.tight_layout()
                plt.savefig(f'{output_dir}/04_education_distribution.png', dpi=300, bbox_inches='tight')
                plt.close()
                chart_count += 1
                print(f"  ✓ 生成图表: 学历分布")
            except Exception as e:
                print(f"  ✗ 图表生成失败: {e}")
        
        # 【分析技术5.5】图表5：空气质量与职位关系（如果有数据）
        if 'air_quality' in self.df.columns and 'aqi' in self.df.columns:
            try:
                df_valid = self.df[self.df['air_quality'].notna()]
                if len(df_valid) > 0:
                    quality_order = ['优', '良', '轻度污染', '中度污染', '重度污染', '严重污染']
                    quality_counts = df_valid['air_quality'].value_counts()
                    quality_counts = quality_counts.reindex([q for q in quality_order if q in quality_counts.index])
                    
                    plt.figure(figsize=(12, 6))
                    colors = ['#00FF00', '#FFFF00', '#FF9900', '#FF0000', '#990000', '#660000']
                    bars = plt.bar(range(len(quality_counts)), quality_counts.values, 
                                   color=colors[:len(quality_counts)])
                    plt.xticks(range(len(quality_counts)), quality_counts.index, rotation=45, ha='right')
                    plt.xlabel('空气质量等级', fontsize=12)
                    plt.ylabel('职位数量', fontsize=12)
                    plt.title('不同空气质量等级城市的职位分布', fontsize=14, fontweight='bold')
                    plt.grid(axis='y', alpha=0.3)
                    
                    # 添加数值标签
                    for bar in bars:
                        height = bar.get_height()
                        plt.text(bar.get_x() + bar.get_width()/2., height,
                                f'{int(height):,}',
                                ha='center', va='bottom', fontsize=10)
                    
                    plt.tight_layout()
                    plt.savefig(f'{output_dir}/05_air_quality_jobs.png', dpi=300, bbox_inches='tight')
                    plt.close()
                    chart_count += 1
                    print(f"  ✓ 生成图表: 空气质量与职位分布")
            except Exception as e:
                print(f"  ✗ 图表生成失败: {e}")
        
        print(f"\n[完成] 共生成 {chart_count} 个图表，保存在目录: {output_dir}/\n")
        return chart_count
    
    def generate_report(self, output_file='analysis_report.txt'):
        """
        【分析技术6】生成分析报告
        将所有分析结果汇总成文本报告
        """
        print(f"\n[报告] 生成分析报告: {output_file}")
        
        with open(output_file, 'w', encoding='utf-8') as f:
            # 报告标题
            f.write("="*70 + "\n")
            f.write("招聘数据分析报告\n")
            f.write("="*70 + "\n")
            f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"数据来源: {self.data_file}\n")
            f.write(f"数据条数: {len(self.df):,} 条\n")
            f.write("="*70 + "\n\n")
            
            # 基础统计
            if 'basic_stats' in self.analysis_results:
                f.write("一、基础统计信息\n")
                f.write("-"*70 + "\n")
                stats = self.analysis_results['basic_stats']
                f.write(f"总记录数: {stats.get('total_count', 0):,} 条\n")
                if 'avg_salary' in stats:
                    f.write(f"平均薪资: {stats['avg_salary']:.1f}K/月\n")
                    f.write(f"中位数薪资: {stats['median_salary']:.1f}K/月\n")
                f.write("\n")
            
            # 城市薪资排名
            if 'city_salary' in self.analysis_results:
                f.write("二、城市薪资排名（Top 10）\n")
                f.write("-"*70 + "\n")
                city_salary = self.analysis_results['city_salary']
                f.write(f"{'排名':<6}{'城市':<15}{'平均薪资(K)':<15}{'职位数量':<12}\n")
                f.write("-"*70 + "\n")
                for idx, (city, row) in enumerate(city_salary.iterrows(), 1):
                    f.write(f"{idx:<6}{city:<15}{row['平均薪资']:<15.1f}{int(row['职位数量']):<12,}\n")
                f.write("\n")
            
            # 空气质量关联
            if 'air_quality_correlation' in self.analysis_results:
                f.write("三、空气质量与职位关联分析\n")
                f.write("-"*70 + "\n")
                quality_stats = self.analysis_results['air_quality_correlation']
                f.write(f"{'空气质量等级':<15}{'职位数量':<15}{'平均AQI':<15}\n")
                f.write("-"*70 + "\n")
                for quality, row in quality_stats.iterrows():
                    f.write(f"{quality:<15}{int(row['职位数量']):<15,}{row['平均AQI']:<15.1f}\n")
                f.write("\n")
            
            f.write("="*70 + "\n")
            f.write("报告生成完成\n")
            f.write("="*70 + "\n")
        
        print(f"[成功] 报告已保存: {output_file}\n")
    
    def run_full_analysis(self, output_dir='analysis_results'):
        """
        【分析技术7】一键完整分析
        执行所有分析并生成报告和图表
        """
        print("\n" + "="*70)
        print("【数据分析系统】开始完整分析流程")
        print("="*70)
        
        # 创建输出目录
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        # 1. 基础统计
        self.basic_statistics()
        
        # 2. 城市薪资分析
        self.salary_analysis_by_city(top_n=10)
        
        # 3. 空气质量关联分析
        self.air_quality_job_correlation()
        
        # 4. 生成可视化图表
        chart_dir = os.path.join(output_dir, 'charts')
        self.generate_visualizations(output_dir=chart_dir)
        
        # 5. 生成分析报告
        report_file = os.path.join(output_dir, 'analysis_report.txt')
        self.generate_report(output_file=report_file)
        
        print("="*70)
        print("【分析完成】所有分析结果已保存")
        print("="*70)
        print(f"输出目录: {output_dir}/")
        print(f"  - 分析报告: {report_file}")
        print(f"  - 图表目录: {chart_dir}/")
        print("="*70 + "\n")


def main():
    """主函数 - 命令行模式"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='招聘数据分析系统 - 数据统计、可视化、报告生成',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  # 分析整合后的数据文件
  python data_analysis.py integrated_data.csv
  
  # 指定输出目录
  python data_analysis.py integrated_data.csv -o my_analysis
  
  # 只生成统计（不生成图表）
  python data_analysis.py integrated_data.csv --no-charts
        """
    )
    
    parser.add_argument('data_file', type=str, 
                        help='数据文件路径（CSV格式）')
    parser.add_argument('-o', '--output', type=str, default='analysis_results',
                        help='输出目录（默认: analysis_results）')
    parser.add_argument('--no-charts', action='store_true',
                        help='不生成图表，只生成统计报告')
    
    args = parser.parse_args()
    
    # 检查文件是否存在
    if not os.path.exists(args.data_file):
        print(f"\n[错误] 文件不存在: {args.data_file}")
        print("请检查文件路径是否正确\n")
        return
    
    try:
        # 创建分析器
        analyzer = JobDataAnalyzer(args.data_file)
        
        # 执行分析
        if args.no_charts:
            # 只生成统计
            analyzer.basic_statistics()
            analyzer.salary_analysis_by_city()
            analyzer.air_quality_job_correlation()
            
            report_file = os.path.join(args.output, 'analysis_report.txt')
            if not os.path.exists(args.output):
                os.makedirs(args.output)
            analyzer.generate_report(output_file=report_file)
        else:
            # 完整分析（包含图表）
            analyzer.run_full_analysis(output_dir=args.output)
        
        print("✓ 分析成功完成！\n")
        
    except Exception as e:
        print(f"\n[错误] 分析失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()

