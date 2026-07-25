#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Boss直聘数据采集器
采用 Selenium + WebDriver 方案（改进版）
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, StaleElementReferenceException
import csv
import time
import random
import os
from datetime import datetime
from urllib.parse import quote


class BossCrawler:
    """Boss直聘爬虫 - 使用Selenium"""
    
    def __init__(self):
        self.driver = None
        self.base_url = "https://www.zhipin.com"
        
        # 城市代码映射（Boss直聘使用数字代码）
        self.city_codes = {
            '北京': '101010100',
            '上海': '101020100',
            '广州': '101280100',
            '深圳': '101280600',
            '杭州': '101210100',
            '成都': '101270100',
            '武汉': '101200100',
            '西安': '101110100',
            '南京': '101190100',
            '重庆': '101040100',
        }
        
        # 职位关键词
        self.keywords = [
            'Python', 'Java', 'JavaScript', 'Go', 'C++',
            '前端', '后端', '算法', '数据分析', '产品经理'
        ]
    
    def setup_driver(self, headless=False):
        """
        【Boss技术1】浏览器初始化（setup_driver）- Boss直聘验证码应对策略
        初始化浏览器驱动（增强反检测）
        关键技术：可视模式运行、人工验证码处理、增强反检测配置
        重点：使用可视模式+不禁用图片，支持人工验证码处理
        """
        print("[初始化] 启动Chrome浏览器...")
        
        try:
            options = webdriver.ChromeOptions()
            
            # 【Boss技术1.1】可视模式运行：使用可视浏览器窗口，更接近真实用户行为，降低被检测概率
            if headless:
                options.add_argument('--headless=new')  # 新版无头模式
                print("[配置] 使用无头模式")
            else:
                print("[配置] 使用可视模式（更不容易被检测）")
            
            options.add_argument('--disable-gpu')
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            
            # 【Boss技术1.2】窗口最大化：模拟真实用户
            options.add_argument('--window-size=1920,1080')
            options.add_argument('--start-maximized')
            
            # 浏览器首选项
            prefs = {
                'profile.default_content_setting_values': {
                    'notifications': 2,  # 禁用通知
                },
                # 【Boss技术1.6】人工验证码处理：不禁用图片加载，验证码需要显示图片，支持用户手动操作，自动继续后续流程
                # 'profile.managed_default_content_settings.images': 2,  # 注意：不禁用图片，否则验证码无法显示
                'credentials_enable_service': False,  # 禁用保存密码
                'profile.password_manager_enabled': False,
            }
            options.add_experimental_option('prefs', prefs)
            
            # 忽略证书错误
            options.add_argument('--ignore-certificate-errors')
            options.add_argument('--ignore-ssl-errors')
            
            # 禁用WebRTC（防止真实IP泄露）
            options.add_argument('--disable-webrtc')
            
            self.driver = webdriver.Chrome(options=options)
            
            print("[初始化] 浏览器启动成功")
            print("[提示] 如遇到验证码，请手动完成后继续\n")
            return True
            
        except Exception as e:
            print(f"[错误] 浏览器初始化失败: {e}")
            return False
    
    def _random_delay(self, min_sec=2, max_sec=5):
        """随机延时（模拟人类行为）"""
        delay = random.uniform(min_sec, max_sec)
        time.sleep(delay)
        return delay
    
    def _simulate_human_behavior(self):
        """模拟人类浏览行为"""
        try:
            # 随机滚动
            scroll_height = random.randint(300, 800)
            self.driver.execute_script(f"window.scrollBy(0, {scroll_height});")
            time.sleep(random.uniform(0.5, 1.5))
            
            # 随机返回顶部
            if random.random() > 0.7:
                self.driver.execute_script("window.scrollTo(0, 0);")
                time.sleep(random.uniform(0.3, 0.8))
        except:
            pass
    
    def get_city_code(self, city_name):
        """获取城市代码"""
        return self.city_codes.get(city_name, '101010100')
    
    def build_search_url(self, keyword, city_code, page=1):
        """
        【Boss技术2】URL构造（build_search_url）
        构造搜索URL
        关键技术：城市代码字典映射（9位数字编码）、URL编码（urllib.parse.quote）、f-string动态URL构造
        重点：Boss使用数字城市代码，需要映射表
        """
        encoded_keyword = quote(keyword)  # URL编码
        url = f"{self.base_url}/web/geek/job?query={encoded_keyword}&city={city_code}&page={page}"  # query参数、city参数、page参数
        return url
    
    def parse_job_list(self):
        """
        解析职位列表
        使用Selenium定位元素
        """
        jobs = []
        
        try:
            # 【Boss技术4】职位列表定位
            # 【Boss技术4.1】多选择器备选策略：React应用页面结构经常变化
            wait = WebDriverWait(self.driver, 10)
            
            # Boss直聘最新的选择器（2025年10月更新）
            selectors = [
                'li.job-card-box',  # 最新的选择器
                'li.job-card-wrapper',
                'li[class*="job-card"]',
                '.rec-job-list li',
                'ul[class*="job-list"] li',
            ]
            
            job_cards = None
            for selector in selectors:  # 【Boss技术4.2】循环尝试，选择器动态适配
                try:
                    job_cards = wait.until(
                        EC.presence_of_all_elements_located((By.CSS_SELECTOR, selector))  # 元素存在性检测
                    )
                    if job_cards:
                        print(f"[信息] 使用选择器 {selector}，找到 {len(job_cards)} 个职位")  # 【Boss技术4.3】日志输出（选择器使用情况）
                        break
                except:
                    continue  # 异常捕获
            
            if not job_cards:
                print(f"[警告] 未找到职位列表")
                return []
            
            # 解析每个职位
            for card in job_cards:
                try:
                    job = self._parse_single_job(card)
                    if job:
                        jobs.append(job)
                except StaleElementReferenceException:  # 【Boss技术9.2】异常类型：元素失效（React重新渲染）
                    continue  # 【Boss技术9.3】异常处理：重新查找元素
                except Exception as e:
                    print(f"[警告] 解析职位失败: {e}")
                    continue  # 【Boss技术9.4】标签识别失败处理：填充默认值
            
        except TimeoutException:  # 【Boss技术9.1】异常类型：页面加载超时（网络慢或反爬限制）
            print(f"[警告] 页面加载超时")  # 日志记录
        except Exception as e:
            print(f"[错误] 解析列表失败: {e}")
        
        return jobs
    
    def _parse_single_job(self, card):
        """
        【Boss技术5】单个职位解析（_parse_single_job）- 提取7个字段
        解析单个职位信息（2025年10月更新）
        关键技术：CSS选择器精确定位、多选择器备选、智能标签识别算法
        重点：Boss网站的前端代码并不规范，需要从标签中智能识别
        
        注意：Boss直聘使用字体加密技术隐藏薪资数字，无法通过常规方法提取
        """
        job = {}
        
        try:
            # 【Boss技术5.1】职位名称 - 多选择器备选
            try:
                job_name = card.find_element(By.CSS_SELECTOR, 'a.job-name')
                job['position'] = job_name.text.strip()
            except:
                try:
                    job_name = card.find_element(By.CSS_SELECTOR, '.job-title a, .job-name')
                    job['position'] = job_name.text.strip()
                except:
                    return None
            
            # 公司名称
            try:
                company = card.find_element(By.CSS_SELECTOR, 'span.boss-name')
                job['company'] = company.text.strip()
            except:
                try:
                    company = card.find_element(By.CSS_SELECTOR, '.company-name a, .company-name')
                    job['company'] = company.text.strip()
                except:
                    job['company'] = '未知公司'
            
            # 工作地点
            try:
                location = card.find_element(By.CSS_SELECTOR, 'span.company-location')
                job['location'] = location.text.strip()
            except:
                try:
                    location = card.find_element(By.CSS_SELECTOR, '.job-area, .job-addr')
                    job['location'] = location.text.strip()
                except:
                    job['location'] = '未知'
            
            # 【Boss技术5.2】智能标签识别算法：标签列表（经验、学历等）
            try:
                tags = card.find_elements(By.CSS_SELECTOR, 'ul.tag-list li')  # 标签遍历
                tag_texts = [tag.text.strip() for tag in tags if tag.text.strip()]
                
                # 初始化默认值
                job['experience'] = '经验不限'
                job['education'] = '学历不限'
                
                # 【Boss技术5.3】标签匹配：智能识别标签内容
                for tag in tag_texts:
                    # 【Boss技术5.4】经验识别：包含"年"但不包含工作时间相关的字符（关键词："年"，排除"/"、"天"、"月"）
                    if '年' in tag and '/' not in tag and '天' not in tag and '月' not in tag:
                        job['experience'] = tag
                    # 【Boss技术5.5】学历识别：包含学历关键词（关键词："本科"、"大专"、"硕士"、"博士"）
                    elif any(edu in tag for edu in ['本科', '大专', '硕士', '博士', '学历不限', '高中', '中专']):
                        job['education'] = tag
                
            except:
                job['experience'] = '经验不限'
                job['education'] = '学历不限'
            
            # 数据源标识
            job['source'] = 'Boss直聘'
            
            return job
            
        except Exception as e:
            return None
    
    def crawl_keyword_city(self, keyword, city_name, max_pages=5):
        """
        爬取特定关键词和城市的职位
        
        Args:
            keyword: 职位关键词
            city_name: 城市名称
            max_pages: 最大页数
            
        Returns:
            jobs: 职位列表
        """
        city_code = self.get_city_code(city_name)
        all_jobs = []
        
        print(f"\n{'='*60}")
        print(f"[开始] 爬取 {city_name} 的 {keyword} 职位")
        print(f"{'='*60}")
        
        for page in range(1, max_pages + 1):
            print(f"\n[进度] 第 {page}/{max_pages} 页...")
            
            url = self.build_search_url(keyword, city_code, page)
            print(f"[URL] {url}")
            
            try:
                # 【Boss技术3】页面加载与等待（关键！）
                # 访问页面
                self.driver.get(url)
                
                # 【Boss技术3.1】第二层等待：随机延迟2-3秒，确保AJAX请求完成
                delay = self._random_delay(3, 6)
                
                # 模拟人类浏览行为
                self._simulate_human_behavior()
                
                # 再等待一下
                time.sleep(random.uniform(1, 2))
                
                # 解析职位（包含第一层等待：WebDriverWait显式等待，超时设置10秒）
                jobs = self.parse_job_list()
                
                if not jobs:
                    print(f"[警告] 第 {page} 页没有数据，可能已到末页")
                    break
                
                # 添加元数据
                for job in jobs:
                    job['city'] = city_name
                    job['keyword'] = keyword
                    job['crawl_time'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                
                all_jobs.extend(jobs)
                print(f"[成功] 本页采集 {len(jobs)} 条，累计 {len(all_jobs)} 条")
                
                # 【Boss技术6】翻页处理：URL直接跳转（唯一方式），页码参数递增，driver.get重新加载
                # 【Boss技术6.1】页间延时（增加随机性）：随机延迟3-5秒
                if page < max_pages:
                    delay = random.uniform(5, 10)  # 增加延时
                    print(f"[延时] 等待 {delay:.1f} 秒...")
                    time.sleep(delay)
                    
                    # 偶尔等更久
                    if random.random() > 0.8:
                        extra_delay = random.uniform(3, 8)
                        print(f"[随机] 额外等待 {extra_delay:.1f} 秒（模拟真人）")
                        time.sleep(extra_delay)
                    
            except Exception as e:
                print(f"[错误] 第 {page} 页采集失败: {e}")
                break
        
        print(f"\n[完成] {city_name}-{keyword} 采集完成，共 {len(all_jobs)} 条")
        return all_jobs
    
    def crawl(self, max_pages=5, max_groups=20, output_file='boss_jobs.csv', enable_dedup=True):
        """
        批量采集数据
        
        Args:
            max_pages: 每个组合最大页数
            max_groups: 最大组合数（默认20）
            output_file: 输出文件
            enable_dedup: 是否启用去重
            
        注意：
            Boss直聘使用字体加密技术，薪资字段无法正常采集
            采集字段：职位名称、公司名称、工作地点、工作经验、学历要求
        """
        total_pages = max_groups * max_pages
        estimated_data = int(total_pages * 15 * 0.35)
        
        print("\n" + "="*60)
        print("Boss直聘数据采集器（2025年10月）")
        print("="*60)
        print(f"采集技术: Selenium + WebDriver（浏览器自动化）")
        print(f"采集字段: 职位、公司、地点、经验、学历")
        print(f"⚠ 说明: Boss直聘使用字体加密，薪资字段无法采集")
        print(f"每组页数: {max_pages} 页")
        print(f"最大组数: {max_groups} 个")
        print(f"计划总页数: {total_pages} 页")
        print(f"预计数据: 约 {estimated_data:,} 条（去重后）")
        print(f"数据去重: {'✓ 启用' if enable_dedup else '✗ 禁用'}")
        print(f"输出文件: {output_file}")
        print("="*60 + "\n")
        
        # 初始化浏览器（默认可视模式，更难被检测）
        if not self.setup_driver(headless=False):
            print("[错误] 无法初始化浏览器")
            return 0
        
        # 首次访问首页（建立会话）
        try:
            print("[预热] 首次访问Boss直聘主页...")
            self.driver.get("https://www.zhipin.com")
            time.sleep(random.uniform(3, 5))
            print("[预热] 会话建立成功\n")
        except Exception as e:
            print(f"[警告] 预热访问失败: {e}\n")
        
        try:
            # 初始化CSV
            self._ensure_csv_header(output_file)
            
            # 加载历史数据（用于去重）
            seen_keys = set()
            if enable_dedup:
                seen_keys = self._load_seen_keys(output_file)
                if seen_keys:
                    print(f"✓ 去重已启用，检测到历史数据: {len(seen_keys)} 条\n")
            else:
                print(f"✗ 去重已禁用，所有数据将直接保存\n")
            
            total_written = 0
            current_group = 0
            
            # 开始爬取
            cities = list(self.city_codes.keys())
            
            for keyword in self.keywords:
                for city in cities:
                    current_group += 1
                    
                    if current_group > max_groups:
                        print(f"\n[完成] 已达到最大组数 {max_groups}")
                        break
                    
                    print(f"进度: {current_group}/{max_groups} - 正在爬取 {city} 的 {keyword} 职位...")
                    
                    # 爬取数据
                    jobs = self.crawl_keyword_city(keyword, city, max_pages)
                    
                    # 保存数据
                    if jobs:
                        wrote = self._append_new_rows(output_file, jobs, seen_keys, enable_dedup)
                        total_written += wrote
                        
                        if enable_dedup:
                            print(f"[保存] 写入 {wrote} 条新数据（已去重），累计 {total_written} 条\n")
                        else:
                            print(f"[保存] 写入 {wrote} 条数据，累计 {total_written} 条\n")
                    
                    # 检查是否达到最大组数
                    if current_group >= max_groups:
                        print(f"\n[完成] 已完成 {max_groups} 个组合")
                        break
                    
                    # 组间延时（显著增加）
                    delay = random.uniform(8, 15)
                    print(f"[组间延时] 等待 {delay:.1f} 秒...")
                    time.sleep(delay)
                
                if current_group >= max_groups:
                    break
            
            print("\n" + "="*60)
            print("[成功] 采集完成！")
            print("="*60)
            print(f"总共写入: {total_written} 条数据")
            print(f"输出文件: {output_file}")
            print("="*60 + "\n")
            
            return total_written
            
        except KeyboardInterrupt:
            print("\n\n[中断] 用户手动停止")
            return total_written
        except Exception as e:
            print(f"\n[错误] 采集失败: {e}")
            import traceback
            traceback.print_exc()
            return 0
        finally:
            if self.driver:
                print("\n[清理] 关闭浏览器...")
                self.driver.quit()
    
    def _ensure_csv_header(self, filename):
        """
        【Boss技术8】数据保存
        确保CSV文件有表头
        关键技术：CSV文件格式、UTF-8-BOM编码（Excel兼容）、追加写入模式、DictWriter字典写入、批量写入、自动表头检测、断点续采支持
        重点：字段设计体现了实际可行性（不含薪资、公司类型/福利）
        """
        if not os.path.exists(filename) or os.path.getsize(filename) == 0:
            # Boss直聘可采集的字段（已移除薪资、福利、公司类型等无法正常获取的字段）
            fieldnames = ['position', 'company', 'location', 'experience', 
                          'education', 'source', 'city', 'keyword', 'crawl_time']
            with open(filename, 'w', encoding='utf-8-sig', newline='') as f:  # UTF-8-BOM编码
                writer = csv.DictWriter(f, fieldnames=fieldnames)  # DictWriter字典写入
                writer.writeheader()  # 自动表头检测
            print(f"[初始化] 创建CSV文件: {filename}\n")
    
    def _make_key(self, row):
        """
        【Boss技术7】数据去重（_make_key）
        生成去重键（基于职位、公司、地点）
        关键技术：使用职位名称、公司名称和工作地点三个字段构成元组作为哈希键（忽略薪资字段）
        重点：根据数据特点调整去重策略
        """
        return (
            (row.get('position') or '').strip(),
            (row.get('company') or '').strip(),
            (row.get('location') or '').strip()
        )
    
    def _load_seen_keys(self, filename):
        """加载历史数据键"""
        seen = set()
        if not os.path.exists(filename):
            return seen
        
        try:
            with open(filename, 'r', encoding='utf-8-sig', newline='') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    seen.add(self._make_key(row))
        except Exception as e:
            print(f"[警告] 读取历史数据失败: {e}")
        
        return seen
    
    def _append_new_rows(self, filename, rows, seen_keys, enable_dedup=True):
        """追加新数据到CSV"""
        if not rows:
            return 0
        
        # Boss直聘可采集的字段
        fieldnames = ['position', 'company', 'location', 'experience', 
                      'education', 'source', 'city', 'keyword', 'crawl_time']
        wrote = 0
        
        with open(filename, 'a', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            
            for item in rows:
                if enable_dedup:
                    key = self._make_key(item)
                    if key in seen_keys:
                        continue
                    seen_keys.add(key)
                
                # 确保所有字段都存在
                row = {field: item.get(field, '') for field in fieldnames}
                writer.writerow(row)
                wrote += 1
        
        return wrote


def main():
    """主函数 - 命令行模式"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Boss直聘数据采集器（Selenium）')
    parser.add_argument('-p', '--pages', type=int, help='每组爬取页数（默认：5）')
    parser.add_argument('-g', '--groups', type=int, help='最大组合数（默认：20）')
    parser.add_argument('-o', '--output', type=str, help='输出CSV文件名')
    parser.add_argument('--no-dedup', action='store_true', help='禁用去重')
    parser.add_argument('--test', action='store_true', help='测试模式（快速验证）')
    
    args = parser.parse_args()
    
    # 测试模式
    if args.test:
        config = {
            'max_pages': 2,
            'max_groups': 2,
            'output_file': 'boss_test.csv',
            'enable_dedup': not args.no_dedup
        }
    else:
        config = {
            'max_pages': args.pages or 5,
            'max_groups': args.groups or 20,
            'output_file': args.output or 'boss_jobs.csv',
            'enable_dedup': not args.no_dedup
        }
    
    # 创建爬虫实例
    crawler = BossCrawler()
    
    # 开始爬取
    try:
        total = crawler.crawl(**config)
        print(f"\n✓ 采集成功！共写入 {total} 条数据")
    except KeyboardInterrupt:
        print("\n\n[中断] 用户手动停止")
    except Exception as e:
        print(f"\n[错误] 采集失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
