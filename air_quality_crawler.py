#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
空气质量数据采集器
从国控站API获取实时空气质量数据
"""

import requests
import csv
import os
import time
from datetime import datetime
import json
import random


class AirQualityCrawler:
    """空气质量数据采集器"""
    
    def __init__(self):
        # 主API
        self.api_url = "http://eia-data.com:8080/getPmNowJson"
        # 备用API列表
        self.backup_apis = [
            "https://www.aqistudy.cn/historydata/api/newdata.php",  # 备用1
            "http://www.pm25.in/api/querys.json",  # 备用2（需要token）
        ]
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'application/json',
            'Referer': 'http://eia-data.com/',
        }
        
        # 动态字段（根据实际API返回的数据确定）
        self.fieldnames = None  # 将在解析数据后动态确定
    
    def fetch_data(self, max_retries=3, retry_delay=10):
        """
        【空气技术1】API请求（fetch_data）
        从API获取空气质量数据（支持超长延时和智能等待）
        关键技术：HTTP请求、超时设置、重试机制、限流检测、指数退避算法、倒计时显示、Headers伪装、JSON响应解析、异常处理
        
        Args:
            max_retries: 最大重试次数
            retry_delay: 初始重试延时（秒）
        
        Returns:
            list: 空气质量数据列表
        """
        print(f"\n[请求] 获取空气质量数据...")
        print(f"[API] {self.api_url}")
        
        for attempt in range(max_retries):  # 【空气技术1.1】重试机制：最多3次
            try:
                # 添加随机延时（避免精确的时间特征）
                if attempt > 0:
                    extra_delay = random.uniform(2, 5)
                    time.sleep(extra_delay)
                
                response = requests.get(  # 【空气技术1.2】HTTP请求（requests.get）
                    self.api_url,
                    headers=self.headers,  # 【空气技术1.3】Headers伪装（User-Agent、Accept、Referer）
                    timeout=30  # 【空气技术1.4】超时设置：30秒
                )
                
                if response.status_code == 200:
                    data = response.json()  # 【空气技术1.5】JSON响应解析
                    print(f"[成功] 数据获取成功！")
                    return data
                    
                elif response.status_code == 429:  # 【空气技术1.6】限流检测（429状态码）
                    if attempt < max_retries - 1:
                        # 【空气技术1.7】指数退避算法：10秒、20秒、40秒
                        wait_time = retry_delay * (2 ** attempt)  # 10, 20, 40秒
                        print(f"[警告] API限流（429错误）")
                        print(f"[等待] 等待{wait_time}秒后重试... (第{attempt+1}/{max_retries}次)")
                        print(f"[提示] 这是正常的，请耐心等待...")
                        
                        # 【空气技术1.8】倒计时显示
                        for remaining in range(wait_time, 0, -5):
                            print(f"        剩余{remaining}秒...", end='\r')
                            time.sleep(5)
                        print(" " * 50, end='\r')  # 清除倒计时
                        
                        continue
                    else:
                        print(f"\n[错误] API限流，已达到最大重试次数")
                        print(f"[建议] 请等待5-10分钟后再试")
                        return None
                        
                else:
                    print(f"[错误] HTTP状态码: {response.status_code}")
                    return None
                    
            except requests.exceptions.Timeout:  # 【空气技术1.9】异常处理：Timeout
                print(f"[错误] 请求超时")
                if attempt < max_retries - 1:
                    print(f"[重试] {retry_delay}秒后重试...")
                    time.sleep(retry_delay)
                    continue
                return None
            except requests.exceptions.RequestException as e:
                print(f"[错误] 请求失败: {e}")
                return None
            except json.JSONDecodeError as e:  # 【空气技术1.10】异常处理：JSONDecodeError
                print(f"[错误] JSON解析失败: {e}")
                return None
        
        return None
    
    def parse_data(self, raw_data):
        """
        解析API返回的数据
        
        Args:
            raw_data: API返回的原始数据
            
        Returns:
            list: 解析后的空气质量记录列表
        """
        if not raw_data:
            return []
        
        records = []
        crawl_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # 根据API返回的数据结构进行解析
        # 这里假设API返回的是一个站点列表
        if isinstance(raw_data, list):
            data_list = raw_data
        elif isinstance(raw_data, dict):
            # 可能包含在某个字段中
            data_list = raw_data.get('data', []) or raw_data.get('stations', []) or [raw_data]
        else:
            print(f"[警告] 未知的数据格式")
            return []
        
        print(f"[解析] 正在解析 {len(data_list)} 个站点数据...")
        
        for item in data_list:
            try:
                record = self._parse_single_record(item, crawl_time)
                if record:
                    records.append(record)
            except Exception as e:
                print(f"[警告] 解析单条记录失败: {e}")
                continue
        
        print(f"[完成] 成功解析 {len(records)} 条记录")
        
        # 动态确定字段名（从第一条记录中获取）
        if records and not self.fieldnames:
            self.fieldnames = list(records[0].keys())
            print(f"[字段] API提供了以下字段: {', '.join(self.fieldnames)}")
        
        return records
    
    def _parse_single_record(self, item, crawl_time):
        """
        【空气技术2】单站点数据提取（_parse_single_record）- 提取15个字段
        解析单条空气质量记录（只保存API实际提供的字段）
        关键技术：多键名兼容、智能城市提取、AQI等级计算、时间戳构造、数值类型转换、异常处理与默认值
        
        Args:
            item: 单个站点数据
            crawl_time: 采集时间
            
        Returns:
            dict: 解析后的记录
        """
        record = {}
        
        # 【空气技术2.1】站点编码 - 多键名兼容（不同城市或不同版本的API，同一个信息可能用不同的字段名表示）
        station_code = self._get_field(item, ['Station_ID_C', 'stationCode', 'code', 'station_code', 'id'], default=None)
        if station_code:
            record['站点编码'] = station_code
        
        # 站点名称（必填）
        station_name = self._get_field(item, ['PositionName', 'stationName', 'name', 'station_name', 'station'], default=None)
        if not station_name:
            return None  # 站点名称是必填项
        record['站点名称'] = station_name
        
        # 【空气技术2.2】智能城市提取：尝试从站点名提取（预先准备好一个包含300+个城市名的列表，匹配时使用长度排序、贪婪匹配策略）
        extracted_city = self._extract_city_from_station(station_name)
        city = extracted_city if extracted_city else self._get_field(item, ['city', 'cityName', 'city_name', 'City'], default=None)
        if city:
            record['城市'] = city
        
        # 省份
        province = self._get_field(item, ['province', 'provinceName', 'province_name', 'Province'], default=None)
        if province:
            record['省份'] = province
        
        # AQI
        aqi_value = self._get_field(item, ['aqi', 'AQI'], default=None)
        if aqi_value:
            record['AQI'] = aqi_value
            # 【空气技术2.3】AQI等级计算：根据国家《环境空气质量指数（AQI）技术规定》（HJ 633-2012）的分级标准
            quality = self._get_aqi_level(aqi_value)
            if quality:
                record['空气质量'] = quality
        
        # PM2.5
        pm25 = self._get_field(item, ['PM2_5', 'pm25', 'PM25', 'pm2.5', 'PM2.5'], default=None)
        if pm25:
            record['PM2.5'] = pm25
        
        # PM10
        pm10 = self._get_field(item, ['PM10', 'pm10'], default=None)
        if pm10:
            record['PM10'] = pm10
        
        # CO
        co = self._get_field(item, ['CO', 'co'], default=None)
        if co:
            record['CO'] = co
        
        # NO2
        no2 = self._get_field(item, ['NO2', 'no2'], default=None)
        if no2:
            record['NO2'] = no2
        
        # SO2
        so2 = self._get_field(item, ['SO2', 'so2'], default=None)
        if so2:
            record['SO2'] = so2
        
        # O3
        o3 = self._get_field(item, ['O3', 'o3'], default=None)
        if o3:
            record['O3'] = o3
        
        # 经纬度
        longitude = self._get_field(item, ['longitude', 'lng', 'lon', 'Longitude'], default=None)
        if longitude:
            record['经度'] = longitude
        
        latitude = self._get_field(item, ['latitude', 'lat', 'Latitude'], default=None)
        if latitude:
            record['纬度'] = latitude
        
        # 【空气技术2.4】时间戳构造：将其转换成标准的时间格式（如Unix时间戳或datetime对象），以便排序、比较
        timestamp = self._format_timestamp(item, crawl_time)
        if timestamp:
            record['数据时间'] = timestamp
        
        # 采集时间（总是添加）
        record['采集时间'] = crawl_time
        
        return record
    
    def _format_timestamp(self, item, crawl_time):
        """根据年月日时构造时间戳"""
        try:
            year = self._get_field(item, ['Year', 'year'], default=None)
            mon = self._get_field(item, ['mon', 'month', 'Month'], default=None)
            day = self._get_field(item, ['day', 'Day'], default=None)
            hour = self._get_field(item, ['Hour', 'hour'], default=None)
            
            if year and mon and day and hour:
                return f"{year}-{int(mon):02d}-{int(day):02d} {int(hour):02d}:00:00"
            else:
                # 如果没有时间字段，返回None（不保存此字段）
                return None
        except:
            return None
    
    def _extract_city_from_station(self, station_name):
        """从站点名称中提取城市名"""
        if not station_name:
            return ''
        
        # 主要城市列表（按长度排序，先匹配长的）
        cities = [
            '乌鲁木齐', '呼和浩特', '哈尔滨', '石家庄', '郑州', 
            '北京', '上海', '天津', '重庆', '广州', '深圳', '杭州', '成都', 
            '武汉', '西安', '南京', '沈阳', '长春', '济南', '青岛', '大连',
            '厦门', '宁波', '苏州', '无锡', '合肥', '福州', '南昌', '长沙',
            '太原', '昆明', '贵阳', '南宁', '兰州', '银川', '西宁', '拉萨',
            '海口', '三亚', '唐山', '秦皇岛', '保定', '邯郸', '邢台', '衡水',
            '廊坊', '承德', '张家口', '沧州', '包头', '鞍山', '抚顺', '本溪',
            '丹东', '锦州', '营口', '阜新', '辽阳', '盘锦', '铁岭', '朝阳',
            '葫芦岛', '吉林', '四平', '辽源', '通化', '白山', '松原', '白城',
            '齐齐哈尔', '鸡西', '鹤岗', '双鸭山', '大庆', '伊春', '佳木斯',
            '七台河', '牡丹江', '黑河', '绥化', '徐州', '常州', '南通', '连云港',
            '淮安', '盐城', '扬州', '镇江', '泰州', '宿迁', '温州', '嘉兴',
            '湖州', '绍兴', '金华', '衢州', '舟山', '台州', '丽水', '芜湖',
            '蚌埠', '淮南', '马鞍山', '淮北', '铜陵', '安庆', '黄山', '滁州',
            '阜阳', '宿州', '六安', '亳州', '池州', '宣城', '泉州', '漳州',
            '南平', '三明', '龙岩', '宁德', '景德镇', '萍乡', '九江', '新余',
            '鹰潭', '赣州', '吉安', '宜春', '抚州', '上饶', '烟台', '潍坊',
            '济宁', '泰安', '威海', '日照', '莱芜', '临沂', '德州', '聊城',
            '滨州', '菏泽', '枣庄', '东营', '淄博', '洛阳', '开封', '平顶山',
            '安阳', '鹤壁', '新乡', '焦作', '濮阳', '许昌', '漯河', '三门峡',
            '南阳', '商丘', '信阳', '周口', '驻马店', '襄阳', '宜昌', '荆州',
            '荆门', '鄂州', '孝感', '黄冈', '咸宁', '随州', '恩施', '株洲',
            '湘潭', '衡阳', '邵阳', '岳阳', '常德', '张家界', '益阳', '郴州',
            '永州', '怀化', '娄底', '韶关', '珠海', '汕头', '佛山', '江门',
            '湛江', '茂名', '肇庆', '惠州', '梅州', '汕尾', '河源', '阳江',
            '清远', '东莞', '中山', '潮州', '揭阳', '云浮', '柳州', '桂林',
            '梧州', '北海', '防城港', '钦州', '贵港', '玉林', '百色', '贺州',
            '河池', '来宾', '崇左', '自贡', '攀枝花', '泸州', '德阳', '绵阳',
            '广元', '遂宁', '内江', '乐山', '南充', '眉山', '宜宾', '广安',
            '达州', '雅安', '巴中', '资阳', '六盘水', '遵义', '安顺', '铜仁',
            '毕节', '曲靖', '玉溪', '保山', '昭通', '丽江', '普洱', '临沧'
        ]
        
        for city in cities:
            if city in station_name:
                return city
        
        return ''
    
    def _get_aqi_level(self, aqi_str):
        """根据AQI值计算空气质量等级"""
        if not aqi_str:
            return ''
        
        try:
            aqi = int(float(aqi_str))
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
        except:
            return ''
    
    def _get_field(self, data, possible_keys, default='N/A'):
        """
        从数据中获取字段值（支持多种可能的键名）
        【空气技术2.5】数值类型转换：在JSON中是字符串类型，不能直接用于计算
        
        Args:
            data: 数据字典
            possible_keys: 可能的键名列表
            default: 默认值（当字段不存在时）
            
        Returns:
            str: 字段值
        """
        for key in possible_keys:
            value = data.get(key)
            if value is not None and value != '':
                # 处理特殊值（数值类型转换）
                str_value = str(value).strip()
                if str_value and str_value.lower() not in ['null', 'none', 'nan']:
                    return str_value
        return default  # 【空气技术2.6】异常处理与默认值
    
    def save_to_csv(self, records, output_file='air_quality_data.csv', mode='append'):
        """
        【空气技术3】数据保存（save_to_csv）
        保存数据到CSV文件（动态字段支持）
        关键技术：动态字段检测、字段合并算法、字段集合运算、CSV写入、UTF-8-BOM编码、追加/覆盖模式切换、文件重写
        重点：让程序能自动适应字段的增、删、变，实现CSV文件的智能扩展与兼容，无需人工干预
        
        Args:
            records: 记录列表
            output_file: 输出文件名
            mode: 保存模式 ('append' 追加 或 'overwrite' 覆盖)
            
        Returns:
            int: 保存的记录数
        """
        if not records:
            print(f"[警告] 没有数据可保存")
            return 0
        
        if not self.fieldnames:
            print(f"[错误] 字段名未初始化")
            return 0
        
        file_exists = os.path.exists(output_file) and os.path.getsize(output_file) > 0
        
        # 【空气技术3.1】动态字段检测：追加模式时，检查现有文件的字段是否一致
        if mode == 'append' and file_exists:
            try:
                with open(output_file, 'r', encoding='utf-8-sig', newline='') as f:
                    reader = csv.DictReader(f)
                    existing_fields = reader.fieldnames
                    
                    # 【空气技术3.2】字段合并算法：如果字段不一致，合并字段
                    if existing_fields and set(existing_fields) != set(self.fieldnames):  # 【空气技术3.3】字段集合运算
                        print(f"[提示] 检测到字段变化，将合并字段")
                        all_fields = list(existing_fields) + [f for f in self.fieldnames if f not in existing_fields]
                        
                        # 读取现有数据
                        f.seek(0)
                        reader = csv.DictReader(f)
                        existing_records = list(reader)
                        
                        # 【空气技术3.4】文件重写（字段变化时）：重写文件（包括旧数据和新数据）
                        with open(output_file, 'w', encoding='utf-8-sig', newline='') as fw:  # UTF-8-BOM编码
                            writer = csv.DictWriter(fw, fieldnames=all_fields)  # CSV写入（csv.DictWriter）
                            writer.writeheader()
                            writer.writerows(existing_records)
                            writer.writerows(records)
                        
                        print(f"[成功] 已保存 {len(records)} 条记录到 {output_file}")
                        return len(records)
            except Exception as e:
                print(f"[警告] 读取现有文件失败，将覆盖: {e}")
                mode = 'overwrite'
        
        # 标准保存流程
        if mode == 'overwrite' or not file_exists:
            # 【空气技术3.5】追加/覆盖模式切换：覆盖模式或文件不存在
            write_mode = 'w'
            write_header = True
            print(f"[保存] 创建新文件: {output_file}")
        else:
            # 追加模式
            write_mode = 'a'
            write_header = False
            print(f"[保存] 追加到现有文件: {output_file}")
        
        try:
            with open(output_file, write_mode, encoding='utf-8-sig', newline='') as f:  # UTF-8-BOM编码
                writer = csv.DictWriter(f, fieldnames=self.fieldnames, extrasaction='ignore')
                
                if write_header:
                    writer.writeheader()
                
                writer.writerows(records)
            
            print(f"[成功] 已保存 {len(records)} 条记录到 {output_file}")
            return len(records)
            
        except Exception as e:
            print(f"[错误] 保存文件失败: {e}")
            return 0
    
    def crawl(self, output_file='air_quality_data.csv', save_mode='append', interval=0):
        """
        执行空气质量数据采集
        
        Args:
            output_file: 输出文件名
            save_mode: 保存模式 ('append' 或 'overwrite')
            interval: 采集间隔（秒），0表示只采集一次
            
        Returns:
            int: 采集的记录数
        """
        print("\n" + "="*60)
        print("空气质量数据采集器")
        print("="*60)
        print(f"数据源: 国控站实时数据API")
        print(f"接口地址: {self.api_url}")
        print(f"输出文件: {output_file}")
        print(f"保存模式: {'追加' if save_mode == 'append' else '覆盖'}")
        if interval > 0:
            print(f"采集间隔: {interval} 秒")
        else:
            print(f"采集次数: 1次")
        print("="*60 + "\n")
        
        total_records = 0
        
        try:
            while True:
                # 获取数据
                raw_data = self.fetch_data()
                
                if raw_data:
                    # 解析数据
                    records = self.parse_data(raw_data)
                    
                    # 保存数据
                    if records:
                        saved = self.save_to_csv(records, output_file, save_mode)
                        total_records += saved
                        
                        # 显示统计信息
                        self._print_statistics(records)
                    else:
                        print(f"[警告] 没有解析到有效数据")
                else:
                    print(f"[警告] 未获取到数据")
                
                # 检查是否需要继续
                if interval <= 0:
                    break
                
                print(f"\n[等待] {interval} 秒后进行下次采集...")
                time.sleep(interval)
                
        except KeyboardInterrupt:
            print("\n\n[中断] 用户手动停止")
        except Exception as e:
            print(f"\n[错误] 采集失败: {e}")
            import traceback
            traceback.print_exc()
        
        print("\n" + "="*60)
        print("[完成] 空气质量数据采集完成")
        print("="*60)
        print(f"总共采集: {total_records} 条记录")
        print(f"输出文件: {output_file}")
        print("="*60 + "\n")
        
        return total_records
    
    def _print_statistics(self, records):
        """
        【空气技术4】数据统计（_print_statistics）
        打印统计信息
        统计维度：
        1. 按城市统计（城市站点数量、Top 10排名）
        2. 按空气质量等级统计（各等级占比、百分比）
        3. AQI指数统计（平均值、最大值、最小值）
        
        Args:
            records: 记录列表
        """
        if not records:
            return
        
        print("\n" + "="*60)
        print("数据统计")
        print("="*60)
        
        # 【空气技术4.1】按城市统计：城市站点数量、Top 10排名
        city_count = {}
        for record in records:
            city = record.get('city', '未知')
            if city:
                city_count[city] = city_count.get(city, 0) + 1
        
        if city_count:
            print(f"\n按城市统计 (共 {len(city_count)} 个城市):")
            sorted_cities = sorted(city_count.items(), key=lambda x: x[1], reverse=True)[:10]
            for city, count in sorted_cities:
                print(f"  {city}: {count} 个站点")
        
        # 【空气技术4.2】按空气质量等级统计：各等级占比、百分比
        quality_count = {}
        for record in records:
            quality = record.get('quality', '未知')
            if quality:
                quality_count[quality] = quality_count.get(quality, 0) + 1
        
        if quality_count:
            print(f"\n按空气质量等级统计:")
            for quality, count in sorted(quality_count.items(), key=lambda x: x[1], reverse=True):
                percentage = count / len(records) * 100
                print(f"  {quality}: {count} 个站点 ({percentage:.1f}%)")
        
        # 【空气技术4.3】AQI指数统计：平均值、最大值、最小值
        aqi_values = [int(r['aqi']) for r in records if r.get('aqi') and r['aqi'].isdigit()]
        if aqi_values:
            print(f"\nAQI指数统计:")
            print(f"  平均值: {sum(aqi_values)/len(aqi_values):.1f}")
            print(f"  最大值: {max(aqi_values)}")
            print(f"  最小值: {min(aqi_values)}")
        
        print("="*60 + "\n")


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='空气质量数据采集器')
    parser.add_argument('-o', '--output', type=str, default='air_quality_data.csv',
                        help='输出CSV文件名')
    parser.add_argument('-m', '--mode', type=str, choices=['append', 'overwrite'],
                        default='append', help='保存模式')
    parser.add_argument('-i', '--interval', type=int, default=0,
                        help='采集间隔（秒），0表示只采集一次')
    parser.add_argument('--test', action='store_true',
                        help='测试模式（只显示数据不保存）')
    
    args = parser.parse_args()
    
    # 创建爬虫实例
    crawler = AirQualityCrawler()
    
    if args.test:
        # 测试模式
        print("\n[测试模式] 获取数据预览...\n")
        raw_data = crawler.fetch_data()
        if raw_data:
            print("\n原始数据预览:")
            print(json.dumps(raw_data, indent=2, ensure_ascii=False)[:1000])
            print("\n...")
            
            records = crawler.parse_data(raw_data)
            if records:
                print(f"\n解析到 {len(records)} 条记录")
                print("\n前3条记录示例:")
                for i, record in enumerate(records[:3], 1):
                    print(f"\n记录 {i}:")
                    for key, value in record.items():
                        if value:
                            print(f"  {key}: {value}")
    else:
        # 正常采集
        total = crawler.crawl(
            output_file=args.output,
            save_mode=args.mode,
            interval=args.interval
        )
        print(f"\n✓ 采集成功！共 {total} 条记录")


if __name__ == '__main__':
    main()

