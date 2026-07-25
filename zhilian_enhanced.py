#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import TimeoutException, NoSuchElementException, StaleElementReferenceException
from webdriver_manager.chrome import ChromeDriverManager
import time
import csv
import random
import os
import argparse
import sys

class ZhilianEnhancedCrawler:
    
    def __init__(self):
        self.driver = None
        # 扩展关键词列表
        self.keywords = [
            "Python", "Java", "JavaScript", "前端开发", "后端开发",
            "数据分析师", "产品经理", "软件工程师", "开发工程师",
            "架构师", "技术经理", "项目经理", "运维工程师",
            "人工智能", "机器学习", "大数据", "云计算",
            "Android", "iOS", "全栈工程师", "测试工程师",
            "网络安全", "数据库管理员", "系统工程师", "算法工程师",
            "UI设计师", "UX设计师", "产品助理", 
            "数据科学家", "数据工程师", "商业分析师", "BI工程师",
            "区块链工程师", "嵌入式工程师", "硬件工程师", "电气工程师",
            "网络工程师", "安全工程师", "渗透测试", "DevOps工程师",
            "前端工程师", "后端工程师", "全栈开发", "移动开发",
            "游戏开发", "图形开发", "量化工程师", "金融科技",
            "ERP实施顾问", "SAP顾问", "系统集成", "技术支持",
            "技术总监", "CTO", "技术专家", "高级工程师",
            "首席架构师", "解决方案架构师", "企业架构师",
            "云计算架构师", "大数据架构师", "微服务架构师", "技术架构师"
        ]
        
        # 扩展城市列表
        self.cities = [
            "北京", "上海", "广州", "深圳", "杭州", "成都",
            "南京", "武汉", "西安", "苏州", "天津", "重庆",
            "青岛", "厦门", "福州", "济南", "郑州", "长沙",
            "沈阳", "大连", "宁波", "无锡", "南通", "东莞",
            "合肥", "哈尔滨", "石家庄", "长春", "昆明", "南昌"
        ]
    
    def setup_driver(self):
        """
        【技术1】浏览器初始化（setup_driver）
        设置Chrome驱动
        关键技术：无头模式配置、浏览器反检测、排除自动化开关、User-Agent伪装、随机窗口大小、JavaScript注入
        目的：避免被网站识别为爬虫
        """
        chrome_options = Options()
        # 可通过环境变量控制是否无头：ZL_HEADLESS=1/0
        headless = os.environ.get('ZL_HEADLESS', '1') == '1'
        if headless:
            chrome_options.add_argument('--headless=new')  # 【技术1.1】无头模式配置：不显示图形用户界面
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--window-size={}x{}'.format(random.randint(1200, 1600), random.randint(800, 1000)))  # 【技术1.3】随机窗口大小：模拟不同用户设备
        
        # 优先使用 Selenium Manager（无需手动下载驱动）
        try:
            self.driver = webdriver.Chrome(options=chrome_options)
            return True
        except Exception as e1:
            print(f"Selenium Manager 初始化失败，回退到 webdriver-manager: {e1}")
            try:
                service = Service(ChromeDriverManager().install())
                self.driver = webdriver.Chrome(service=service, options=chrome_options)
                return True
            except Exception as e2:
                print(f"初始化Chrome驱动失败: {e2}")
                return False
    
    def random_delay(self, min_delay=2, max_delay=5):
        """随机延时"""
        delay = random.uniform(min_delay, max_delay)
        time.sleep(delay)
    
    def close_popups(self):
        """
        【技术4】弹窗处理（close_popups）
        检测并关闭各种弹窗
        关键技术：多选择器查找、元素可见性检测、滚动到元素、普通点击、JavaScript点击、键盘操作、异常捕获
        重点：弹窗会遮挡内容和阻止翻页，必须处理
        """
        try:
            # 【技术4.1】多选择器查找：尝试关闭常见的弹窗（网站可能会更新，提高鲁棒性）
            popup_selectors = [
                # 登录弹窗
                ".zppp-panel-close",
                ".zppp-close",
                "div.zppp-panel-login-normal .zppp-panel-close-btn",
                "div.zppp-panel .zppp-panel-close",
                # 广告弹窗
                ".dialog-close",
                ".close-btn",
                "button.close",
                # 其他可能的关闭按钮
                "[class*='close']",
                "[class*='Close']"
            ]
            
            for selector in popup_selectors:
                try:
                    close_btns = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    for btn in close_btns:
                        if btn.is_displayed():  # 【技术4.2】元素可见性检测：判断页面状态
                            # 【技术4.3】滚动到元素：把目标元素带到可视区域
                            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", btn)
                            time.sleep(0.5)
                            # 尝试点击
                            try:
                                btn.click()  # 【技术4.4】普通点击：模拟鼠标左键单击
                                print(f"    已关闭弹窗: {selector}")
                                time.sleep(1)
                            except:
                                # 【技术4.5】JavaScript点击：在浏览器内部触发元素的点击事件
                                self.driver.execute_script("arguments[0].click();", btn)
                                print(f"    已关闭弹窗(JS): {selector}")
                                time.sleep(1)
                except:
                    continue  # 【技术4.6】异常捕获：防止脚本因单个操作失败而中断
            
            # 【技术4.7】键盘操作：按ESC键关闭弹窗（模拟用户按下键盘上的某个键）
            try:
                from selenium.webdriver.common.keys import Keys
                from selenium.webdriver.common.action_chains import ActionChains
                ActionChains(self.driver).send_keys(Keys.ESCAPE).perform()
                time.sleep(0.5)
            except:
                pass
                
        except Exception as e:
            # 静默失败，不影响主流程
            pass
    
    def crawl(self, max_pages=50, max_groups=None, output_file='zhilian_massive_data.csv', progress_callback=None, enable_dedup=True):

        total_written = 0
        seen_keys = set()
        
        if enable_dedup:
            seen_keys = self._load_seen_keys(output_file)
            if seen_keys:
                print(f"✓ 去重已启用，检测到历史数据: {len(seen_keys)} 条")
        else:
            print(f"✗ 去重已禁用，所有数据将直接保存")
        
        self._ensure_csv_header(output_file)
        
        if not self.setup_driver():
            print("无法初始化浏览器驱动")
            return total_written
        
        try:
            total_combinations = len(self.keywords) * len(self.cities)
            current_combination = 0

            effective_max_groups = max_groups if max_groups else total_combinations
            total_planned_pages = effective_max_groups * max_pages
            
            for keyword in self.keywords:
                for city in self.cities:
                    current_combination += 1
                    print(f"进度: {current_combination}/{effective_max_groups} - 正在爬取 {city} 的 {keyword} 职位...")
                    
                    city_jobs, pages_crawled = self._crawl_city_keyword(keyword, city, max_pages, progress_callback, current_combination, effective_max_groups, total_planned_pages)

                    wrote = self._append_new_rows(output_file, city_jobs, seen_keys, enable_dedup)
                    total_written += wrote
                    if enable_dedup:
                        print(f"已累计写入: {total_written} 条（已去重）")
                    else:
                        print(f"已累计写入: {total_written} 条（未去重）")
                    

                    if max_groups and current_combination >= max_groups:
                        print(f"已完成指定的 {max_groups} 个组合，停止采集。")
                        return total_written
                    
                    # 每个城市关键词组合后稍长延时
                    self.random_delay(3, 6)
                    
                    # 每10个组合增加更长延时
                    if current_combination % 10 == 0:
                        print(f"已完成 {current_combination} 个组合，增加保护性延时...")
                        self.random_delay(10, 20)
                    
                    # 每100个组合增加很长延时
                    if current_combination % 100 == 0:
                        print(f"已完成 {current_combination} 个组合，增加长延时防止被封...")
                        self.random_delay(30, 60)
        
        finally:
            if self.driver:
                self.driver.quit()
        
        return total_written

    def _ensure_csv_header(self, filename):
        """
        【技术9】数据保存
        确保CSV存在表头
        关键技术：CSV文件格式、UTF-8-BOM编码（Excel兼容）、追加写入模式、DictWriter字典写入、断点续采支持
        重点：追加模式（'a'）支持断点续采，UTF-8-BOM确保Excel正确打开中文
        """
        fieldnames = ['position', 'company', 'salary', 'location', 'experience', 
                      'education', 'company_type', 'source', 'city', 'keyword']
        if not os.path.exists(filename) or os.path.getsize(filename) == 0:
            with open(filename, 'w', encoding='utf-8-sig', newline='') as f:  # UTF-8-BOM编码
                writer = csv.DictWriter(f, fieldnames=fieldnames)  # DictWriter字典写入
                writer.writeheader()

    def _make_key(self, row):
        """
        【技术8】数据去重（_make_key）
        生成用于去重的键
        关键技术：使用职位名称、公司名称、工作地点和薪资范围这四个字段组成元组作为哈希键
        重点：使用哈希表实现高效去重，O(1)时间复杂度
        """
        return (
            (row.get('position') or '').strip(),
            (row.get('company') or '').strip(),
            (row.get('location') or '').strip(),
            (row.get('salary') or '').strip()
        )

    def _load_seen_keys(self, filename):
        """从已有CSV加载已存在键用于断点续爬去重"""
        seen = set()
        if not os.path.exists(filename):
            return seen
        try:
            with open(filename, 'r', encoding='utf-8-sig', newline='') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    seen.add(self._make_key(row))
        except Exception as e:
            print(f"读取历史CSV失败，忽略去重预加载: {e}")
        return seen

    def _append_new_rows(self, filename, rows, seen_keys, enable_dedup=True):
        """
        将新数据追加到CSV，返回写入数量
        追加写入模式（'a'模式）：支持断点续采
        
        Args:
            filename: CSV文件名
            rows: 要写入的数据列表
            seen_keys: 已见键集合（用于去重）
            enable_dedup: 是否启用去重
        """
        if not rows:
            return 0
        fieldnames = ['position', 'company', 'salary', 'location', 'experience', 
                      'education', 'company_type', 'source', 'city', 'keyword']
        wrote = 0
        with open(filename, 'a', encoding='utf-8-sig', newline='') as f:  # 追加模式（'a'）
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            for item in rows:
                if enable_dedup:
                    # 启用去重：检查是否重复
                    key = self._make_key(item)
                    if key in seen_keys:
                        continue  # 重复，跳过
                    seen_keys.add(key)
                
                # 写入数据
                row = item.copy()
                if isinstance(row.get('company_type'), list):
                    row['company_type'] = ','.join(row['company_type'])
                writer.writerow(row)
                wrote += 1
        return wrote
    
    def _crawl_city_keyword(self, keyword, city, max_pages, progress_callback=None, current_group=0, total_groups=1, total_planned_pages=1):

        jobs = []
        pages_crawled = 0
        total_pages_so_far = (current_group - 1) * max_pages  # 之前已爬取的总页数
        
        try:
            # 【技术2】URL构造（build_search_url）：动态URL构造（f-string格式化），中文城市名直接拼接（无需编码）
            search_url = f"https://sou.zhaopin.com/?kw={keyword}&city={city}"
            self.driver.get(search_url)  # 【技术3.1】页面访问（driver.get）：在浏览器的地址栏里输入网址并加载
            
            # 【技术3.2】显式等待：超时设置15秒，比固定sleep更智能，元素出现立即继续
            wait = WebDriverWait(self.driver, 15)
            
            for page in range(1, max_pages + 1):
                try:
                    print(f"  正在爬取第 {page} 页...")
                    
                    # 【技术5】职位列表定位：CSS选择器，批量元素查找，By.CSS_SELECTOR定位方式
                    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, ".joblist-box__item")))
                    
                    # 关闭可能的弹窗
                    self.close_popups()
                    
                    # 【技术3.3】随机延迟：延迟范围1-2秒，模拟人工操作，避免被识别
                    time.sleep(random.uniform(1, 2))
                    
                    # 获取当前页面的所有职位项（列表遍历处理）
                    job_items = self.driver.find_elements(By.CSS_SELECTOR, ".joblist-box__item")
                    
                    page_jobs_count = 0
                    for i, item in enumerate(job_items):
                        try:
                            job_info = self._parse_job_item(item)
                            if job_info.get('position'):  # 只保存有效数据
                                job_info['source'] = '智联招聘(增强版)'
                                job_info['city'] = city
                                job_info['keyword'] = keyword
                                jobs.append(job_info)
                                page_jobs_count += 1
                            
                        except StaleElementReferenceException:  # 【技术10.1】异常类型：元素失效（DOM更新导致元素引用失效）
                            # 【技术10.2】异常处理：重新查找元素
                            try:
                                job_items = self.driver.find_elements(By.CSS_SELECTOR, ".joblist-box__item")
                                if i < len(job_items):
                                    job_info = self._parse_job_item(job_items[i])
                                    if job_info.get('position'):
                                        job_info['source'] = '智联招聘(增强版)'
                                        job_info['city'] = city
                                        job_info['keyword'] = keyword
                                        jobs.append(job_info)
                                        page_jobs_count += 1
                            except Exception as e:
                                print(f"    重新获取元素失败: {e}")
                                continue
                        except Exception as e:
                            print(f"    解析单个职位信息出错: {e}")
                            continue
                    
                    print(f"  第 {page} 页获取到 {page_jobs_count} 条职位信息")
                    pages_crawled += 1
                    
                    # 更新进度
                    if progress_callback:
                        current_total_pages = total_pages_so_far + pages_crawled
                        progress_callback(current_group, total_groups, current_total_pages, total_planned_pages, len(jobs))
                    
                    # 【技术7】翻页处理：双重保险（URL跳转失败则点击按钮）
                    if page < max_pages and page_jobs_count > 0:
                        try:
                            # 关闭可能的弹窗
                            self.close_popups()
                            time.sleep(1)
                            
                            # 【技术7.1】方式1：URL直接跳转（优先）- 字符串替换、页码参数递增、driver.get重新加载
                            try:
                                current_url = self.driver.current_url
                                # 智能处理URL，添加或更新页码
                                if f"/p{page}" in current_url:
                                    next_page_url = current_url.replace(f"/p{page}", f"/p{page+1}")
                                elif "/p" in current_url and any(f"/p{i}" in current_url for i in range(1, page)):
                                    # 如果URL中有其他页码，替换它
                                    import re
                                    next_page_url = re.sub(r'/p\d+', f'/p{page+1}', current_url)
                                else:
                                    # URL中没有页码，需要添加
                                    if "?" in current_url:
                                        next_page_url = current_url.split("?")[0] + f"/p{page+1}?" + current_url.split("?")[1]
                                    else:
                                        next_page_url = current_url.rstrip("/") + f"/p{page+1}"
                                
                                print(f"    尝试导航到: p{page+1}")
                                self.driver.get(next_page_url)
                                time.sleep(2)
                                self.random_delay(2, 4)  # 【技术7.2】延时控制：随机延迟2-4秒，模拟人工浏览
                                continue  # 跳过下面的按钮点击逻辑
                            except Exception as e:
                                print(f"    URL导航失败，尝试点击按钮: {e}")
                            
                            # 【技术7.3】方式2：按钮点击（备选）- 多选择器备选、元素可见性检测、JavaScript强制点击
                            next_btn = None
                            selectors = [
                                f"a[href*='/p{page + 1}']",  # 直接找下一页链接
                                "a.soupager__btn.soupager__btn--next",
                                ".soupager__index:last-child",
                                "a:has-text('下一页')",
                                "a[aria-label='下一页']",
                            ]
                            
                            for sel in selectors:
                                try:
                                    elements = self.driver.find_elements(By.CSS_SELECTOR, sel)
                                    for elem in elements:
                                        if elem.is_displayed() and elem.is_enabled():  # 元素可见性检测（is_displayed）
                                            next_btn = elem
                                            break
                                    if next_btn:
                                        break
                                except:
                                    continue
                            
                            if not next_btn:
                                print("    未找到下一页按钮，可能已到最后一页")
                                break
                            
                            # 再次关闭弹窗
                            self.close_popups()
                            time.sleep(0.5)
                            
                            # 滚动到下一页按钮
                            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", next_btn)
                            time.sleep(1)
                            
                            # 尝试点击
                            try:
                                next_btn.click()
                            except:
                                # JavaScript强制点击
                                print("    使用JavaScript点击下一页")
                                self.driver.execute_script("arguments[0].click();", next_btn)
                            
                            # 随机延时
                            self.random_delay(2, 4)
                        except Exception as e:
                            print(f"    翻页失败: {e}")
                            # 翻页失败不退出，继续下一个组合
                            break
                            
                except TimeoutException:  # 【技术10.3】异常类型：超时（页面加载过慢）
                    print(f"  第 {page} 页加载超时")  # 【技术10.4】日志记录
                    break  # 【技术10.5】异常处理：跳过当前页，继续下一页
                except Exception as e:
                    print(f"  处理第 {page} 页时出错: {e}")  # 日志记录
                    break
        
        except Exception as e:
            print(f"处理城市'{city}'关键词'{keyword}'时出错: {e}")
        
        return jobs, pages_crawled
    
    def _parse_job_item(self, item):
        """
        【技术6】单个职位解析（_parse_job_item）
        解析单个职位项 - 提取10个字段
        关键技术：CSS选择器精确定位、元素文本提取、列表索引访问、异常处理、空值填充
        重点：每个字段都有异常处理（try-except），字段缺失时填充空值不中断流程
        
        Args:
            item: Selenium WebElement对象
            
        Returns:
            dict: 职位信息字典
        """
        job_info = {}
        
        # 【技术6.1】职位名称 - CSS选择器精确定位
        try:
            job_info['position'] = item.find_element(By.CSS_SELECTOR, ".jobinfo__name").text.strip()  # 元素文本提取
        except:
            job_info['position'] = ""  # 【技术6.2】空值填充：缺失字段不中断流程
        
        # 公司名称
        try:
            job_info['company'] = item.find_element(By.CSS_SELECTOR, ".companyinfo__name").text.strip()
        except:
            job_info['company'] = ""
        
        # 薪资范围
        try:
            job_info['salary'] = item.find_element(By.CSS_SELECTOR, ".jobinfo__salary").text.strip()
        except:
            job_info['salary'] = ""
        
        # 【技术6.3】工作地点、经验要求、学历要求 - 列表索引访问
        try:
            other_info_items = item.find_elements(By.CSS_SELECTOR, ".jobinfo__other-info-item")
            # 第一个通常是地点（包含图标和文本）
            job_info['location'] = other_info_items[0].text.strip() if len(other_info_items) > 0 else ""
            job_info['experience'] = other_info_items[1].text.strip() if len(other_info_items) > 1 else ""
            job_info['education'] = other_info_items[2].text.strip() if len(other_info_items) > 2 else ""
        except:  # 【技术6.4】异常处理：防止单个字段解析失败影响整体
            job_info['location'] = ""
            job_info['experience'] = ""
            job_info['education'] = ""
        
        # 公司规模和类型
        try:
            company_tags = item.find_elements(By.CSS_SELECTOR, ".companyinfo__tag .joblist-box__item-tag")
            job_info['company_type'] = [tag.text.strip() for tag in company_tags if tag.text.strip()]
        except:
            job_info['company_type'] = []
        
        return job_info

def get_user_config():
    """获取用户配置（命令行参数或交互式输入）"""
    parser = argparse.ArgumentParser(
        description='智联招聘增强版爬虫 - 大规模职位数据采集工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  # 交互式模式（推荐新手）
  python zhilian_enhanced.py
  
  # 命令行模式 - 采集5000条数据
  python zhilian_enhanced.py -n 5000
  
  # 自定义所有参数
  python zhilian_enhanced.py -n 10000 -p 30 -g 50 -o my_data.csv
  
  # 测试模式（快速验证）
  python zhilian_enhanced.py --test
        """
    )
    
    parser.add_argument('-p', '--pages', type=int, 
                        help='每个关键词+城市组合的最大爬取页数（默认: 50）')
    parser.add_argument('-g', '--groups', type=int, 
                        help='最大爬取组数（关键词×城市组合数，默认: 不限制）')
    parser.add_argument('-o', '--output', type=str, 
                        help='输出CSV文件名（默认: zhilian_massive_data.csv）')
    parser.add_argument('--test', action='store_true', 
                        help='测试模式：仅采集20条数据用于验证')
    parser.add_argument('--headless', type=str, choices=['0', '1'], 
                        help='无头模式：1=启用（默认），0=显示浏览器')
    parser.add_argument('-y', '--yes', action='store_true',
                        help='跳过确认，直接开始采集')
    parser.add_argument('--no-dedup', action='store_true',
                        help='禁用去重（默认启用去重）')
    
    args = parser.parse_args()
    
    # 测试模式优先 - 使用主文件，避免产生临时测试文件
    if args.test or os.environ.get('ZL_TEST') == '1':
        return {
            'max_pages': 2,
            'max_groups': 2,
            'output_file': 'zhilian_test.csv',  # 测试时使用测试文件名
            'is_test': True,
            'enable_dedup': not args.no_dedup  # 默认启用去重
        }
    
    # 命令行参数模式
    if args.pages or args.groups or args.output or args.no_dedup:
        config = {
            'max_pages': args.pages or 10,
            'max_groups': args.groups or 50,  # 默认50个组合
            'output_file': args.output or 'zhilian_massive_data.csv',
            'is_test': False,
            'enable_dedup': not args.no_dedup  # 默认启用去重
        }
        
        total_pages = config['max_groups'] * config['max_pages']
        
        if not args.yes:
            print("\n" + "="*60)
            print("爬虫配置")
            print("="*60)
            print(f"每组页数: {config['max_pages']} 页")
            groups_str = f"{config['max_groups']} 个"
            print(f"最大组数: {groups_str}")
            print(f"计划总页数: {total_pages} 页")
            print(f"数据去重: {'✓ 启用（推荐）' if config['enable_dedup'] else '✗ 禁用'}")
            print(f"输出文件: {config['output_file']}")
            print("="*60)
            confirm = input("\n确认开始采集？(y/n): ").strip().lower()
            if confirm not in ['y', 'yes', '是']:
                print("已取消采集。")
                sys.exit(0)
        
        return config
    
    # 交互式模式
    print("\n" + "="*60)
    print("智联招聘增强版爬虫 - 配置向导")
    print("="*60)
    print("提示：直接按回车使用默认值\n")
    
    print("【采集原理说明】")
    print("爬虫会遍历：58个关键词 × 30个城市 = 1740 个组合")
    print("每个组合爬取N页，每页约20条数据")
    print("示例：50组 × 10页 = 500页，预计约3000条（去重后）\n")
    
    # 选择采集模式
    print("请选择采集模式：")
    print("  1. 快速模式    - 10组 × 5页 = 50页（约300条，推荐测试）")
    print("  2. 标准模式    - 50组 × 10页 = 500页（约3000条，推荐）")
    print("  3. 大量模式    - 100组 × 10页 = 1000页（约6000条）")
    print("  4. 自定义模式  - 自己设置页数和组数")
    print()
    
    while True:
        mode_input = input("选择模式 [1-4，默认: 2]: ").strip()
        if not mode_input:
            mode = '2'
            break
        if mode_input in ['1', '2', '3', '4']:
            mode = mode_input
            break
        print("   [错误] 请输入 1-4 之间的数字")
    
    # 根据模式设置参数
    if mode == '1':
        max_pages = 5
        max_groups = 10
        mode_name = "快速模式"
    elif mode == '2':
        max_pages = 10
        max_groups = 50
        mode_name = "标准模式"
    elif mode == '3':
        max_pages = 10
        max_groups = 100
        mode_name = "大量模式"
    else:  # mode == '4'
        mode_name = "自定义模式"
        
        # 获取每组爬取页数
        while True:
            pages_input = input("  每组爬取多少页 [1-100，建议5-30]: ").strip()
            if not pages_input:
                print("   [错误] 自定义模式必须输入页数")
                continue
            try:
                max_pages = int(pages_input)
                if max_pages <= 0 or max_pages > 100:
                    print("   [错误] 页数必须在 1-100 之间")
                    continue
                break
            except ValueError:
                print("   [错误] 请输入有效的数字")
        
        # 获取最大组数
        print(f"\n  提示：总共有 1740 个组合（58关键词 × 30城市）")
        while True:
            groups_input = input("  爬取多少个组合 [1-1740，默认: 50]: ").strip()
            if not groups_input:
                max_groups = 50
                break
            try:
                max_groups = int(groups_input)
                if max_groups <= 0 or max_groups > 1740:
                    print("   [错误] 组数必须在 1-1740 之间")
                    continue
                break
            except ValueError:
                print("   [错误] 请输入有效的数字")
        
        # 显示预计信息
        estimated = int(max_groups * max_pages * 20 * 0.3)
        print(f"\n  计划采集: {max_groups} 组 × {max_pages} 页 = {max_groups * max_pages} 页")
        print(f"  预计数据: 约 {estimated:,} 条（去重后）")
    
    # 获取输出文件名
    print()
    output_input = input("输出文件名 [默认: zhilian_massive_data.csv]: ").strip()
    output_file = output_input if output_input else 'zhilian_massive_data.csv'
    if not output_file.endswith('.csv'):
        output_file += '.csv'
    
    # 询问是否启用去重
    print()
    print("【数据去重选项】")
    print("  启用去重（推荐）：自动过滤重复职位，节省空间，支持断点续爬")
    print("  禁用去重：保存所有采集的数据，可能包含重复")
    print()
    while True:
        dedup_input = input("是否启用去重？[Y/n，默认: Y]: ").strip().lower()
        if not dedup_input or dedup_input in ['y', 'yes', '是']:
            enable_dedup = True
            break
        elif dedup_input in ['n', 'no', '否']:
            enable_dedup = False
            break
        print("   [错误] 请输入 Y 或 N")
    
    config = {
        'max_pages': max_pages,
        'max_groups': max_groups,
        'output_file': output_file,
        'is_test': False,
        'enable_dedup': enable_dedup
    }
    
    # 显示配置摘要
    total_pages = config['max_groups'] * config['max_pages']
    estimated_data = int(config['max_groups'] * config['max_pages'] * 20 * 0.3)
    
    print("\n" + "="*60)
    print("配置摘要")
    print("="*60)
    print(f"[√] 采集模式: {mode_name}")
    print(f"[√] 每组页数: {config['max_pages']} 页")
    print(f"[√] 爬取组数: {config['max_groups']} 个")
    print(f"[√] 计划总页数: {total_pages} 页")
    print(f"[√] 预计数据: 约 {estimated_data:,} 条（去重后）")
    print(f"[√] 数据去重: {'启用（推荐）' if config['enable_dedup'] else '禁用'}")
    print(f"[√] 输出文件: {config['output_file']}")
    
    # 估算时间（基于页数和组数）
    effective_groups_for_time = config['max_groups'] if config['max_groups'] else min(100, 1740)
    estimated_minutes = config['max_pages'] * effective_groups_for_time * 0.5  # 每组每页约0.5分钟
    if estimated_minutes < 60:
        time_str = f"约 {int(estimated_minutes)} 分钟"
    else:
        time_str = f"约 {estimated_minutes/60:.1f} 小时"
    print(f"[√] 预计耗时: {time_str}（实际可能更少，达标即停）")
    print("="*60)
    
    confirm = input("\n确认开始采集？(y/n): ").strip().lower()
    if confirm not in ['y', 'yes', '是']:
        print("\n已取消采集。")
        sys.exit(0)
    
    return config


def main():
    """主函数"""
    # 获取用户配置
    config = get_user_config()
    
    print("\n" + "="*60)
    if config['is_test']:
        print("[测试模式] 开始采集")
    else:
        print("[正式模式] 开始采集")
    print("="*60)
    total_pages = config['max_groups'] * config['max_pages']
    print(f"计划页数: {total_pages} 页")
    print(f"输出: {config['output_file']}")
    print("提示: 可随时按 Ctrl+C 停止，已抓取的数据会保存")
    print("="*60 + "\n")
    
    crawler = ZhilianEnhancedCrawler()
    
    try:
        total = crawler.crawl(
            max_pages=config['max_pages'],
            max_groups=config['max_groups'],
            output_file=config['output_file'],
            enable_dedup=config.get('enable_dedup', True)
        )
        
        print("\n" + "="*60)
        print("[成功] 采集完成！")
        print("="*60)
        print(f"成功写入: {total} 条数据")
        print(f"输出文件: {config['output_file']}")
        print("="*60 + "\n")
        
    except KeyboardInterrupt:
        print("\n\n" + "="*60)
        print("[中断] 用户中断采集")
        print("="*60)
        if os.path.exists(config['output_file']):
            with open(config['output_file'], 'r', encoding='utf-8-sig') as f:
                lines = sum(1 for _ in f) - 1  # 减去表头
            print(f"已保存数据: {lines} 条")
            print(f"输出文件: {config['output_file']}")
        print("提示: 重新运行程序可继续采集（自动去重）")
        print("="*60 + "\n")
        sys.exit(0)
    except Exception as e:
        print(f"\n[错误] 采集过程中出错: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
