#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
独立数据整合器
完全独立，不依赖其他文件，集成所有数据整合功能
"""

import csv
import os
import re
from datetime import datetime
import pandas as pd


class StandaloneDataIntegrator:
    """独立数据整合器（集成所有功能，无外部依赖）"""
    
    def __init__(self):
        # 中国主要城市列表（用于从站点名提取城市）
        self.cities = self._build_city_list()
        self.station_city_cache = {}
    
    def _build_city_list(self):
        """构建中国城市列表"""
        cities = [
            '北京', '上海', '天津', '重庆', '广州', '深圳', '杭州', '成都', '武汉', '西安', 
            '南京', '沈阳', '长春', '济南', '青岛', '大连', '厦门', '宁波', '苏州', '无锡', 
            '合肥', '福州', '南昌', '长沙', '太原', '昆明', '贵阳', '南宁', '兰州', '银川', 
            '西宁', '拉萨', '海口', '三亚', '石家庄', '郑州', '哈尔滨', '乌鲁木齐', '呼和浩特',
            '唐山', '秦皇岛', '保定', '邯郸', '邢台', '衡水', '廊坊', '承德', '张家口', '沧州',
            '包头', '鞍山', '抚顺', '本溪', '丹东', '锦州', '营口', '阜新', '辽阳', '盘锦',
            '铁岭', '朝阳', '葫芦岛', '吉林', '四平', '辽源', '通化', '白山', '松原', '白城',
            '齐齐哈尔', '鸡西', '鹤岗', '双鸭山', '大庆', '伊春', '佳木斯', '七台河', '牡丹江',
            '黑河', '绥化', '徐州', '常州', '南通', '连云港', '淮安', '盐城', '扬州', '镇江',
            '泰州', '宿迁', '温州', '嘉兴', '湖州', '绍兴', '金华', '衢州', '舟山', '台州',
            '丽水', '芜湖', '蚌埠', '淮南', '马鞍山', '淮北', '铜陵', '安庆', '黄山', '滁州',
            '阜阳', '宿州', '六安', '亳州', '池州', '宣城', '泉州', '漳州', '南平', '三明',
            '龙岩', '宁德', '景德镇', '萍乡', '九江', '新余', '鹰潭', '赣州', '吉安', '宜春',
            '抚州', '上饶', '烟台', '潍坊', '济宁', '泰安', '威海', '日照', '莱芜', '临沂',
            '德州', '聊城', '滨州', '菏泽', '枣庄', '东营', '淄博', '洛阳', '开封', '平顶山',
            '安阳', '鹤壁', '新乡', '焦作', '濮阳', '许昌', '漯河', '三门峡', '南阳', '商丘',
            '信阳', '周口', '驻马店', '襄阳', '宜昌', '荆州', '荆门', '鄂州', '孝感', '黄冈',
            '咸宁', '随州', '恩施', '株洲', '湘潭', '衡阳', '邵阳', '岳阳', '常德', '张家界',
            '益阳', '郴州', '永州', '怀化', '娄底', '韶关', '珠海', '汕头', '佛山', '江门',
            '湛江', '茂名', '肇庆', '惠州', '梅州', '汕尾', '河源', '阳江', '清远', '东莞',
            '中山', '潮州', '揭阳', '云浮', '柳州', '桂林', '梧州', '北海', '防城港', '钦州',
            '贵港', '玉林', '百色', '贺州', '河池', '来宾', '崇左', '自贡', '攀枝花', '泸州',
            '德阳', '绵阳', '广元', '遂宁', '内江', '乐山', '南充', '眉山', '宜宾', '广安',
            '达州', '雅安', '巴中', '资阳', '六盘水', '遵义', '安顺', '铜仁', '毕节', '曲靖',
            '玉溪', '保山', '昭通', '丽江', '普洱', '临沧'
        ]
        return sorted(cities, key=len, reverse=True)
    
    def extract_city_from_station(self, station_name):
        """从站点名称中智能提取城市"""
        if not station_name:
            return ''
        
        if station_name in self.station_city_cache:
            return self.station_city_cache[station_name]
        
        # 方法1：直接匹配城市名
        for city in self.cities:
            if city in station_name:
                self.station_city_cache[station_name] = city
                return city
        
        # 方法2：特殊规则识别
        beijing_stations = ['万寿西宫', '定陵', '东四', '天坛', '农展馆', '官园', '海淀万柳', '顺义新城', '怀柔镇', '昌平镇', '奥体中心']
        if station_name in beijing_stations:
            self.station_city_cache[station_name] = '北京'
            return '北京'
        
        tianjin_stations = ['勤俭道', '前进道', '淮河道', '跃进路', '团泊洼', '汉北路']
        if station_name in tianjin_stations:
            self.station_city_cache[station_name] = '天津'
            return '天津'
        
        self.station_city_cache[station_name] = ''
        return ''
    
    def _clean_city_name(self, city):
        """清洗城市名称"""
        if not city or pd.isna(city):
            return ''
        
        city = str(city).strip()
        for suffix in ['市', '省', '自治区', '特别行政区']:
            if city.endswith(suffix):
                city = city[:-len(suffix)]
        return city
    
    def _get_aqi_level_text(self, aqi):
        """根据AQI值返回质量等级"""
        if pd.isna(aqi):
            return '未知'
        if aqi <= 50:
            return '优'
        elif aqi <= 100:
            return '良'
        elif aqi <= 150:
            return '轻度污染'
        elif aqi <= 200:
            return '中度污染'
        elif aqi <= 300:
            return '重度污染'
        else:
            return '严重污染'
    
    def merge_job_data(self, zhilian_file, boss_file, output_file, enable_dedup=True):
        """合并招聘数据（智联 + Boss）"""
        print("\n" + "="*60)
        print("合并招聘数据（智联 + Boss）")
        print("="*60)
        print(f"智联招聘: {zhilian_file}")
        print(f"Boss直聘: {boss_file}")
        print(f"输出文件: {output_file}")
        print(f"跨源去重: {'启用' if enable_dedup else '禁用'}")
        print("="*60 + "\n")
        
        # 读取数据
        jobs1 = self._read_csv(zhilian_file)
        jobs2 = self._read_csv(boss_file)
        
        print(f"[读取] {zhilian_file}: {len(jobs1)} 条")
        print(f"[读取] {boss_file}: {len(jobs2)} 条")
        print(f"[合计] 原始数据: {len(jobs1) + len(jobs2)} 条\n")
        
        # 合并数据
        all_jobs = jobs1 + jobs2
        
        # 去重（如果启用）
        if enable_dedup:
            print("[处理] 跨源去重中...")
            all_jobs = self._deduplicate_jobs(all_jobs)
            print(f"[去重] 去重后: {len(all_jobs)} 条\n")
        
        # 数据清洗
        print("[处理] 数据清洗中...")
        all_jobs = self._clean_job_data(all_jobs)
        
        # 保存结果
        self._save_jobs_csv(output_file, all_jobs)
        print(f"[成功] 已保存到: {output_file}\n")
        
        # 统计信息
        self._print_job_statistics(all_jobs)
        
        return len(all_jobs)
    
    def _read_csv(self, filename):
        """读取CSV文件"""
        if not os.path.exists(filename):
            print(f"[警告] 文件不存在: {filename}")
            return []
        
        jobs = []
        try:
            with open(filename, 'r', encoding='utf-8-sig', newline='') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    jobs.append(row)
        except Exception as e:
            print(f"[错误] 读取文件失败 {filename}: {e}")
        
        return jobs
    
    def _deduplicate_jobs(self, jobs):
        """跨源去重"""
        seen_keys = set()
        unique_jobs = []
        
        for job in jobs:
            key = self._make_job_key(job)
            if key not in seen_keys:
                seen_keys.add(key)
                unique_jobs.append(job)
        
        return unique_jobs
    
    def _make_job_key(self, job):
        """生成职位唯一键"""
        return (
            (job.get('position') or '').strip().lower(),
            (job.get('company') or '').strip().lower(),
            (job.get('location') or '').strip()[:10]
        )
    
    def _clean_job_data(self, jobs):
        """清洗职位数据"""
        cleaned_jobs = []
        
        for job in jobs:
            if not self._validate_job(job):
                continue
            
            cleaned_job = {
                'position': self._clean_text(job.get('position', '')),
                'company': self._clean_text(job.get('company', '')),
                'salary': self._clean_salary(job.get('salary', '')) if job.get('salary') else '未提供',
                'location': self._clean_text(job.get('location', '')),
                'experience': self._clean_text(job.get('experience', '')) or '经验不限',
                'education': self._clean_text(job.get('education', '')) or '学历不限',
                'company_type': self._clean_text(job.get('company_type', '')) or '未知',
                'source': job.get('source', '未知来源'),
                'city': job.get('city', ''),
                'keyword': job.get('keyword', ''),
                'crawl_time': job.get('crawl_time', datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
            }
            
            cleaned_jobs.append(cleaned_job)
        
        return cleaned_jobs
    
    def _validate_job(self, job):
        """验证职位数据"""
        required_fields = ['position', 'company', 'location']
        for field in required_fields:
            value = job.get(field, '').strip()
            if not value or value == '':
                return False
        return True
    
    def _clean_text(self, text):
        """清洗文本"""
        if not text:
            return ''
        return text.strip().replace('\n', ' ').replace('\t', ' ').replace('\r', '')
    
    def _clean_salary(self, salary):
        """清洗薪资数据"""
        if not salary:
            return '面议'
        salary = self._clean_text(salary)
        salary = salary.replace('k', 'K')
        return salary
    
    def _save_jobs_csv(self, filename, jobs):
        """保存职位数据到CSV"""
        fieldnames = [
            'position', 'company', 'salary', 'location',
            'experience', 'education', 'company_type',
            'source', 'city', 'keyword', 'crawl_time'
        ]
        
        with open(filename, 'w', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(jobs)
    
    def _print_job_statistics(self, jobs):
        """打印职位统计信息"""
        print("="*60)
        print("数据统计")
        print("="*60)
        
        print(f"总记录数: {len(jobs)} 条\n")
        
        # 按来源统计
        sources = {}
        for job in jobs:
            source = job.get('source', '未知')
            sources[source] = sources.get(source, 0) + 1
        
        print("按来源统计:")
        for source, count in sources.items():
            percentage = count / len(jobs) * 100
            print(f"  {source}: {count} 条 ({percentage:.1f}%)")
        
        # 按城市统计
        cities = {}
        for job in jobs:
            city = job.get('city', '未知')
            if city:
                cities[city] = cities.get(city, 0) + 1
        
        if cities:
            print(f"\n按城市统计 (Top 10):")
            sorted_cities = sorted(cities.items(), key=lambda x: x[1], reverse=True)[:10]
            for city, count in sorted_cities:
                print(f"  {city}: {count} 条")
        
        print("="*60 + "\n")
    
    def aggregate_air_quality_by_city(self, air_file):
        """
        【整合技术5】与招聘数据整合 - 按城市聚合空气质量数据
        实现方法：
        1. 按城市分组聚合空气质量数据
        2. 计算数值型指标的平均值
        3. 空气质量等级取众数
        4. 通过城市名称关联两类数据
        添加到招聘数据的9个空气质量字段：AQI、PM2.5/PM10浓度、CO/NO2/SO2/O3浓度、空气质量等级、监测站点数
        """
        print("\n[处理] 按城市聚合空气质量数据...")
        
        try:
            df = pd.read_csv(air_file, encoding='utf-8-sig')
            
            # 提取城市信息
            for idx, row in df.iterrows():
                station_name = row.get('站点名称', '')
                city = self.extract_city_from_station(station_name)
                df.at[idx, '城市'] = city
            
            air_by_city = {}
            
            # 【整合技术5.1】按城市分组聚合
            city_groups = df.groupby('城市')
            
            for city, group in city_groups:
                if not city or pd.isna(city):
                    continue
                
                metrics = {}
                
                # 【整合技术5.2】计算数值型指标的平均值
                numeric_fields = ['AQI', 'PM2.5', 'PM10', 'CO', 'NO2', 'SO2', 'O3']
                for field in numeric_fields:
                    if field in group.columns:
                        values = pd.to_numeric(group[field], errors='coerce').dropna()
                        if len(values) > 0:
                            metrics[field.lower()] = round(values.mean(), 2)
                
                # 【整合技术5.3】空气质量等级取众数
                if '空气质量' in group.columns:
                    quality_values = group['空气质量'].dropna()
                    if len(quality_values) > 0:
                        mode_values = quality_values.mode()
                        metrics['quality'] = mode_values[0] if len(mode_values) > 0 else None
                
                # 站点数量
                metrics['station_count'] = len(group)
                
                air_by_city[city] = metrics
            
            print(f"[完成] 聚合了 {len(air_by_city)} 个城市的空气质量数据")
            return air_by_city
            
        except Exception as e:
            print(f"[错误] 聚合失败: {e}")
            return {}
    
    def integrate_all_data(self, zhilian_file, boss_file, air_file, output_file='integrated_data.csv', enable_dedup=True, export_excel=False):
        """一键整合所有数据"""
        print("\n" + "="*70)
        print("独立数据整合器 - 一键整合所有数据")
        print("="*70)
        print(f"[输入] 输入文件：")
        print(f"   - 智联招聘: {zhilian_file}")
        print(f"   - Boss直聘: {boss_file}")
        print(f"   - 空气质量: {air_file}")
        print(f"[输出] 输出文件: {output_file}")
        print(f"[配置] 跨源去重: {'启用' if enable_dedup else '禁用'}")
        print("="*70 + "\n")
        
        stats = {'job_count': 0, 'integrated_count': 0, 'match_rate': 0, 'success': False}
        
        try:
            # 步骤1：合并招聘数据
            print("[步骤1/3] 合并招聘数据（智联 + Boss）")
            print("-" * 70)
            
            temp_job_file = '_temp_merged_jobs.csv'
            job_count = self.merge_job_data(zhilian_file, boss_file, temp_job_file, enable_dedup)
            
            if job_count == 0:
                print("\n[错误] 招聘数据合并失败")
                return stats
            
            stats['job_count'] = job_count
            print(f"\n[成功] 招聘数据合并完成：{job_count} 条\n")
            
            # 步骤2：整合空气质量数据
            print("="*70)
            print("[步骤2/3] 整合空气质量数据（解决粒度问题）")
            print("-" * 70)
            
            # 按城市聚合空气质量数据
            air_by_city = self.aggregate_air_quality_by_city(air_file)
            
            if not air_by_city:
                print(f"[警告] 没有可用的空气质量数据")
                if os.path.exists(temp_job_file):
                    os.remove(temp_job_file)
                return stats
            
            # 读取招聘数据
            jobs_df = pd.read_csv(temp_job_file, encoding='utf-8-sig')
            print(f"[成功] 招聘数据: {len(jobs_df)} 条")
            
            # 添加空气质量列
            air_columns = ['aqi', 'pm25', 'pm10', 'co', 'no2', 'so2', 'o3', 'air_quality', 'station_count']
            for col in air_columns:
                jobs_df[col] = None
            
            # 城市名称匹配和数据填充
            print(f"[整合] 关联招聘数据与空气质量数据...\n")
            matched_count = 0
            unmatched_cities = set()
            
            for idx, row in jobs_df.iterrows():
                city = row.get('city', '')
                if not city or pd.isna(city):
                    continue
                
                city_clean = self._clean_city_name(city)
                
                # 尝试匹配
                air_data = None
                if city_clean in air_by_city:
                    air_data = air_by_city[city_clean]
                else:
                    for air_city, data in air_by_city.items():
                        air_city_clean = self._clean_city_name(air_city)
                        if city_clean in air_city_clean or air_city_clean in city_clean:
                            air_data = data
                            break
                
                if air_data:
                    jobs_df.at[idx, 'aqi'] = air_data.get('aqi')
                    jobs_df.at[idx, 'pm25'] = air_data.get('pm2.5')
                    jobs_df.at[idx, 'pm10'] = air_data.get('pm10')
                    jobs_df.at[idx, 'co'] = air_data.get('co')
                    jobs_df.at[idx, 'no2'] = air_data.get('no2')
                    jobs_df.at[idx, 'so2'] = air_data.get('so2')
                    jobs_df.at[idx, 'o3'] = air_data.get('o3')
                    jobs_df.at[idx, 'air_quality'] = air_data.get('quality')
                    jobs_df.at[idx, 'station_count'] = air_data.get('station_count')
                    matched_count += 1
                else:
                    unmatched_cities.add(city)
            
            # 保存结果
            print(f"[保存] 写入整合后的数据...")
            jobs_df.to_csv(output_file, index=False, encoding='utf-8-sig')
            print(f"[成功] 已保存到: {output_file}\n")
            
            # 统计信息
            stats['integrated_count'] = len(jobs_df)
            matched = jobs_df['aqi'].notna().sum()
            stats['match_rate'] = (matched / len(jobs_df) * 100) if len(jobs_df) > 0 else 0
            
            # 打印整合报告
            self._print_integration_report(jobs_df, matched_count, unmatched_cities, air_by_city)
            
            # 步骤3：导出Excel（可选）
            if export_excel:
                print("="*70)
                print("[步骤3/3] 导出到Excel")
                print("-" * 70)
                
                excel_file = output_file.replace('.csv', '.xlsx')
                self._export_to_excel(output_file, excel_file)
                print(f"\n[成功] Excel文件已生成：{excel_file}\n")
            else:
                print("\n[步骤3/3] 跳过Excel导出（使用--excel参数启用）\n")
            
            # 清理临时文件
            if os.path.exists(temp_job_file):
                os.remove(temp_job_file)
                print(f"[清理] 已清理临时文件：{temp_job_file}\n")
            
            stats['success'] = True
            
            # 打印最终统计
            self._print_final_summary(stats, output_file)
            
            return stats
            
        except Exception as e:
            print(f"\n[错误] 整合失败: {e}")
            import traceback
            traceback.print_exc()
            
            if os.path.exists('_temp_merged_jobs.csv'):
                os.remove('_temp_merged_jobs.csv')
            
            return stats
    
    def _print_integration_report(self, df, matched_count, unmatched_cities, air_by_city):
        """打印整合报告"""
        print("="*60)
        print("整合数据统计报告")
        print("="*60)
        
        match_rate = (matched_count / len(df) * 100) if len(df) > 0 else 0
        print(f"\n[匹配统计]")
        print(f"  总记录数: {len(df)}")
        print(f"  成功匹配: {matched_count} ({match_rate:.1f}%)")
        print(f"  未匹配数: {len(df) - matched_count}")
        
        aqi_count = df['aqi'].notna().sum()
        coverage = aqi_count / len(df) * 100 if len(df) > 0 else 0
        print(f"\n[覆盖率] 空气质量数据覆盖率: {coverage:.1f}% ({aqi_count}/{len(df)} 条)")
        
        if unmatched_cities:
            print(f"\n[未匹配城市] ({len(unmatched_cities)}个):")
            unmatched_list = sorted(list(unmatched_cities))[:15]
            print(f"  {', '.join(unmatched_list)}")
            if len(unmatched_cities) > 15:
                print(f"  ... 还有 {len(unmatched_cities) - 15} 个城市")
        
        if air_by_city:
            print(f"\n[可用城市] 空气质量数据覆盖城市 ({len(air_by_city)}个):")
            city_list = sorted(list(air_by_city.keys()))[:20]
            print(f"  {', '.join(city_list)}")
            if len(air_by_city) > 20:
                print(f"  ... 还有 {len(air_by_city) - 20} 个城市")
        
        if 'air_quality' in df.columns:
            quality_stats = df['air_quality'].value_counts()
            if len(quality_stats) > 0:
                print(f"\n[空气质量等级] 按空气质量等级统计职位数:")
                for quality, count in quality_stats.items():
                    if pd.notna(quality):
                        percentage = count / len(df) * 100
                        print(f"  {quality}: {count} 个职位 ({percentage:.1f}%)")
        
        if 'aqi' in df.columns:
            aqi_values = df['aqi'].dropna()
            if len(aqi_values) > 0:
                print(f"\n[AQI统计]")
                print(f"  平均值: {aqi_values.mean():.1f}")
                print(f"  最大值: {aqi_values.max():.0f}")
                print(f"  最小值: {aqi_values.min():.0f}")
        
        if 'city' in df.columns and 'aqi' in df.columns:
            city_stats = df[df['aqi'].notna()].groupby('city').agg({
                'aqi': 'mean',
                'city': 'count'
            }).rename(columns={'city': 'job_count'}).sort_values('job_count', ascending=False).head(10)
            
            if len(city_stats) > 0:
                print(f"\n[Top10城市] 职位数Top10城市（含平均AQI）:")
                for city, row in city_stats.iterrows():
                    quality = self._get_aqi_level_text(row['aqi'])
                    print(f"  {city}: {int(row['job_count'])} 个职位, 平均AQI {row['aqi']:.0f} ({quality})")
        
        print("="*60 + "\n")
    
    def _export_to_excel(self, csv_file, excel_file):
        """导出到Excel"""
        try:
            df = pd.read_csv(csv_file, encoding='utf-8-sig')
            
            with pd.ExcelWriter(excel_file, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name='完整数据', index=False)
                
                if 'city' in df.columns and 'aqi' in df.columns:
                    city_summary = df[df['aqi'].notna()].groupby('city').agg({
                        'position': 'count',
                        'aqi': 'mean',
                        'pm25': 'mean',
                        'pm10': 'mean',
                        'air_quality': lambda x: x.mode()[0] if len(x.mode()) > 0 else None,
                        'station_count': 'first'
                    }).rename(columns={'position': '职位数量'}).round(2)
                    city_summary.to_excel(writer, sheet_name='城市汇总')
                
                if 'air_quality' in df.columns:
                    quality_summary = df[df['air_quality'].notna()].groupby('air_quality').agg({
                        'position': 'count',
                        'aqi': ['mean', 'min', 'max']
                    }).round(2)
                    quality_summary.columns = ['职位数量', '平均AQI', '最小AQI', '最大AQI']
                    quality_summary.to_excel(writer, sheet_name='空气质量等级汇总')
            
            print(f"[成功] 已导出到Excel: {excel_file}")
            return True
            
        except Exception as e:
            print(f"[错误] 导出Excel失败: {e}")
            return False
    
    def _print_final_summary(self, stats, output_file):
        """打印最终统计摘要"""
        print("="*70)
        print("数据整合完成！最终统计")
        print("="*70)
        print(f"\n[数据统计]")
        print(f"   - 招聘数据：{stats['job_count']} 条")
        print(f"   - 整合后数据：{stats['integrated_count']} 条")
        print(f"   - 空气质量匹配率：{stats['match_rate']:.1f}%")
        print(f"\n[输出文件] {output_file}")
        print(f"\n[使用提示]")
        print(f"   - 使用 pandas 读取数据：pd.read_csv('{output_file}')")
        print(f"   - 字段包含：招聘信息 + AQI + PM2.5 + PM10 + 空气质量等级等")
        print("="*70 + "\n")


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='独立数据整合器 - 一键整合招聘数据和空气质量数据',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法：
  # 基本用法（整合所有数据）
  python standalone_integrator.py

  # 指定输入文件
  python standalone_integrator.py --zhilian zhilian_massive_data.csv --boss boss_jobs.csv --air air_quality_data.csv

  # 同时导出Excel
  python standalone_integrator.py --excel

  # 禁用去重
  python standalone_integrator.py --no-dedup

  # 完整示例
  python standalone_integrator.py --zhilian zhilian_massive_data.csv --boss boss_jobs.csv --air air_quality_data.csv -o final_data.csv --excel
        """
    )
    
    parser.add_argument('--zhilian', type=str, default='zhilian_massive_data.csv',
                        help='智联招聘数据文件 (默认: zhilian_massive_data.csv)')
    parser.add_argument('--boss', type=str, default='boss_jobs.csv',
                        help='Boss直聘数据文件 (默认: boss_jobs.csv)')
    parser.add_argument('--air', type=str, default='air_quality_data.csv',
                        help='空气质量数据文件 (默认: air_quality_data.csv)')
    parser.add_argument('-o', '--output', type=str, default='integrated_data.csv',
                        help='输出文件名 (默认: integrated_data.csv)')
    parser.add_argument('--no-dedup', action='store_true',
                        help='禁用跨源去重')
    parser.add_argument('--excel', action='store_true',
                        help='同时导出Excel文件')
    
    args = parser.parse_args()
    
    # 检查输入文件是否存在
    missing_files = []
    for file in [args.zhilian, args.boss, args.air]:
        if not os.path.exists(file):
            missing_files.append(file)
    
    if missing_files:
        print("\n[错误] 以下文件不存在：")
        for file in missing_files:
            print(f"   - {file}")
        print("\n请检查文件路径或使用 --zhilian, --boss, --air 参数指定文件")
        return
    
    # 创建独立整合器
    integrator = StandaloneDataIntegrator()
    
    # 执行整合
    stats = integrator.integrate_all_data(
        zhilian_file=args.zhilian,
        boss_file=args.boss,
        air_file=args.air,
        output_file=args.output,
        enable_dedup=not args.no_dedup,
        export_excel=args.excel
    )
    
    # 根据结果退出
    if stats['success']:
        print("[完成] 所有数据整合成功！\n")
    else:
        print("[失败] 数据整合失败，请查看错误信息\n")


if __name__ == '__main__':
    main()
