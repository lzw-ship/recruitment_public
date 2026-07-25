#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
【界面技术】招聘数据采集系统 - 统一GUI界面
整合智联招聘、Boss直聘和数据整合功能
关键技术：PySide6（Qt框架）、多线程处理、实时日志显示、进度可视化
核心亮点：
✓ 友好的图形界面，操作简单
✓ 实时日志显示，进度可视化
✓ 多线程处理，避免界面卡死
✓ 支持智联招聘、Boss直聘、空气质量数据采集
✓ 一键数据整合功能
"""

import sys
import os
from datetime import datetime
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QSpinBox, QLineEdit, QTextEdit, QProgressBar,
    QFileDialog, QMessageBox, QComboBox, QTabWidget, QCheckBox, QGroupBox,
    QFrame
)
from PySide6.QtCore import QThread, Signal, Qt, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QFont, QPalette, QColor, QLinearGradient


class ZhilianThread(QThread):
    """智联招聘采集线程"""
    log_signal = Signal(str)
    progress_signal = Signal(int, int, int, int, int)  # current_group, total_groups, current_page, total_pages, data_count
    finished_signal = Signal(int)
    
    def __init__(self, config):
        super().__init__()
        self.config = config
        self.is_running = True
        
    def run(self):
        try:
            from zhilian_enhanced import ZhilianEnhancedCrawler
            
            class ZhilianWithProgress(ZhilianEnhancedCrawler):
                def __init__(self, log_signal, progress_signal):
                    super().__init__()
                    self.log_signal = log_signal
                    self.progress_signal = progress_signal
                    
                def crawl(self, max_pages=50, max_groups=None, 
                         output_file='zhilian_massive_data.csv', enable_dedup=True):
                    """重写crawl方法以支持进度报告"""
                    def progress_callback(current_group, total_groups, current_page, total_pages, data_count):
                        self.progress_signal.emit(current_group, total_groups, current_page, total_pages, data_count)
                    
                    # 调用父类方法
                    return super().crawl(max_pages, max_groups, output_file, progress_callback, enable_dedup)
            
            crawler = ZhilianWithProgress(self.log_signal, self.progress_signal)
            
            # 重定向print到log_signal
            import builtins
            original_print = builtins.print
            def print_to_log(*args, **kwargs):
                message = ' '.join(map(str, args))
                self.log_signal.emit(message)
                original_print(*args, **kwargs)
            builtins.print = print_to_log
            
            # 开始爬取
            total = crawler.crawl(
                max_pages=self.config['max_pages'],
                max_groups=self.config.get('max_groups'),
                output_file=self.config['output_file'],
                enable_dedup=self.config.get('enable_dedup', True)
            )
            
            builtins.print = original_print
            
            if self.is_running:
                self.log_signal.emit("\n" + "="*60)
                self.log_signal.emit("[完成] 智联招聘采集任务完成！")
                self.log_signal.emit("="*60)
                self.finished_signal.emit(total)
        except Exception as e:
            self.log_signal.emit(f"\n[错误] 采集失败: {e}")
            import traceback
            self.log_signal.emit(traceback.format_exc())
            self.finished_signal.emit(0)
    
    def stop(self):
        self.is_running = False


class BossThread(QThread):
    """Boss直聘采集线程"""
    log_signal = Signal(str)
    progress_signal = Signal(int, int, int)  # current_group, total_groups, data_count
    finished_signal = Signal(int)
    
    def __init__(self, config):
        super().__init__()
        self.config = config
        self.is_running = True
        
    def run(self):
        try:
            from boss_crawler import BossCrawler
            
            crawler = BossCrawler()
            
            # 重定向print到log_signal
            import builtins
            original_print = builtins.print
            def print_to_log(*args, **kwargs):
                message = ' '.join(map(str, args))
                self.log_signal.emit(message)
                original_print(*args, **kwargs)
            builtins.print = print_to_log
            
            # 开始爬取
            total = crawler.crawl(
                max_pages=self.config['max_pages'],
                max_groups=self.config.get('max_groups'),
                output_file=self.config['output_file'],
                enable_dedup=self.config.get('enable_dedup', True)
            )
            
            builtins.print = original_print
            
            if self.is_running:
                self.log_signal.emit("\n" + "="*60)
                self.log_signal.emit("[完成] Boss直聘采集任务完成！")
                self.log_signal.emit("="*60)
                self.finished_signal.emit(total)
        except Exception as e:
            self.log_signal.emit(f"\n[错误] 采集失败: {e}")
            import traceback
            self.log_signal.emit(traceback.format_exc())
            self.finished_signal.emit(0)
    
    def stop(self):
        self.is_running = False


class AirQualityThread(QThread):
    """空气质量采集线程"""
    log_signal = Signal(str)
    finished_signal = Signal(int)
    
    def __init__(self, config):
        super().__init__()
        self.config = config
        self.is_running = True
        
    def run(self):
        try:
            from air_quality_crawler import AirQualityCrawler
            
            crawler = AirQualityCrawler()
            
            # 重定向print到log_signal
            import builtins
            original_print = builtins.print
            def print_to_log(*args, **kwargs):
                message = ' '.join(map(str, args))
                self.log_signal.emit(message)
                original_print(*args, **kwargs)
            builtins.print = print_to_log
            
            # 开始采集
            total = crawler.crawl(
                output_file=self.config['output_file'],
                save_mode=self.config.get('save_mode', 'append')
            )
            
            builtins.print = original_print
            
            if self.is_running:
                self.log_signal.emit("\n" + "="*60)
                self.log_signal.emit("[完成] 空气质量数据采集完成！")
                self.log_signal.emit("="*60)
                self.finished_signal.emit(total)
        except Exception as e:
            self.log_signal.emit(f"\n[错误] 采集失败: {e}")
            import traceback
            self.log_signal.emit(traceback.format_exc())
            self.finished_signal.emit(0)
    
    def stop(self):
        self.is_running = False


class IntegratorThread(QThread):
    """数据整合线程"""
    log_signal = Signal(str)
    finished_signal = Signal(int)
    
    def __init__(self, config):
        super().__init__()
        self.config = config
        
    def run(self):
        try:
            from standalone_integrator import StandaloneDataIntegrator
            
            integrator = StandaloneDataIntegrator()
            
            # 重定向print到log_signal
            import builtins
            original_print = builtins.print
            def print_to_log(*args, **kwargs):
                message = ' '.join(map(str, args))
                self.log_signal.emit(message)
                original_print(*args, **kwargs)
            builtins.print = print_to_log
            
            # 使用独立整合器进行数据整合
            air_file = self.config.get('air_file') if self.config.get('air_file') and os.path.exists(self.config['air_file']) else None
            integrated_output = self.config.get('integrated_output', 'integrated_data.csv')
            
            stats = integrator.integrate_all_data(
                zhilian_file=self.config['zhilian_file'],
                boss_file=self.config['boss_file'],
                air_file=air_file,
                output_file=integrated_output,
                enable_dedup=self.config.get('enable_dedup', True),
                export_excel=self.config.get('export_excel', False)
            )
            
            total = stats.get('integrated_count', 0)
            final_output = integrated_output
            
            # 检查整合是否成功
            if stats.get('success', False):
                self.log_signal.emit(f"\n[成功] 数据整合完成！共 {total} 条数据")
                
                # 导出Excel（如果需要）
                if self.config.get('export_excel', False):
                    self.log_signal.emit("\n[导出] 正在导出Excel...")
                    excel_file = integrated_output.replace('.csv', '.xlsx')
                    integrator._export_to_excel(integrated_output, excel_file)
                    self.log_signal.emit(f"[成功] Excel文件已生成: {excel_file}")
            else:
                self.log_signal.emit("\n[错误] 数据整合失败")
                total = 0
            
            self.log_signal.emit(f"\n[输出] 最终数据文件: {final_output}")
            
            builtins.print = original_print
            
            self.log_signal.emit("\n" + "="*60)
            self.log_signal.emit("[完成] 数据整合任务完成！")
            self.log_signal.emit("="*60)
            self.finished_signal.emit(total)
        except Exception as e:
            self.log_signal.emit(f"\n[错误] 整合失败: {e}")
            import traceback
            self.log_signal.emit(traceback.format_exc())
            self.finished_signal.emit(0)


class UnifiedGUI(QMainWindow):
    """统一GUI界面"""
    
    def __init__(self):
        super().__init__()
        self.zhilian_thread = None
        self.boss_thread = None
        self.air_quality_thread = None
        self.integrator_thread = None
        self.init_ui()
        
    def init_ui(self):
        """初始化UI"""
        self.setWindowTitle('招聘数据采集系统 Pro v4.0')
        self.setGeometry(100, 100, 1200, 800)
        self.setMinimumSize(1000, 700)
        
        # 应用现代化样式
        self.apply_modern_style()
        
        # 主窗口部件
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        
        # 主布局
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        main_widget.setLayout(main_layout)
        
        # 顶部标题栏
        header = self.create_header()
        main_layout.addWidget(header)
        
        # Tab标签页
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        main_layout.addWidget(self.tabs)
        
        # 添加五个标签页
        self.tabs.addTab(self.create_zhilian_tab(), "智联招聘")
        self.tabs.addTab(self.create_boss_tab(), "Boss直聘")
        self.tabs.addTab(self.create_air_quality_tab(), "空气质量")
        self.tabs.addTab(self.create_integrator_tab(), "数据整合")
        self.tabs.addTab(self.create_analysis_tab(), "数据分析")
        
        # 底部状态栏
        self.create_status_bar()
    
    def create_header(self):
        """创建顶部标题栏"""
        header = QFrame()
        header.setObjectName("header")
        header.setFixedHeight(120)
        
        layout = QHBoxLayout()
        layout.setContentsMargins(40, 0, 40, 0)
        layout.setAlignment(Qt.AlignVCenter)
        header.setLayout(layout)
        
        # 左侧标题
        left_layout = QHBoxLayout()
        left_layout.setSpacing(20)
        left_layout.setAlignment(Qt.AlignVCenter)
        
        # 标题组
        title_layout = QVBoxLayout()
        title_layout.setSpacing(5)
        title_layout.setAlignment(Qt.AlignVCenter)
        
        # 主标题
        title_container = QHBoxLayout()
        title_container.setSpacing(15)
        
        title = QLabel('招聘数据采集系统')
        title.setObjectName("mainTitle")
        title.setFont(QFont('Microsoft YaHei', 24, QFont.ExtraBold))
        title_container.addWidget(title)
        
        # Pro标签
        pro_badge = QLabel('PRO')
        pro_badge.setObjectName("proBadge")
        pro_badge.setFont(QFont('Arial', 10, QFont.Bold))
        pro_badge.setFixedSize(45, 24)
        pro_badge.setAlignment(Qt.AlignCenter)
        title_container.addWidget(pro_badge)
        title_container.addStretch()
        
        title_layout.addLayout(title_container)
        
        left_layout.addLayout(title_layout)
        
        layout.addLayout(left_layout)
        layout.addStretch()
        
        # 右侧版本和功能信息
        right_layout = QVBoxLayout()
        right_layout.setAlignment(Qt.AlignCenter)
        
        version = QLabel('v4.0')
        version.setObjectName("version")
        version.setFont(QFont('Arial', 14, QFont.Bold))
        version.setAlignment(Qt.AlignCenter)
        
        update_text = QLabel('Latest')
        update_text.setObjectName("updateText")
        update_text.setFont(QFont('Arial', 8))
        update_text.setAlignment(Qt.AlignCenter)
        
        right_layout.addWidget(version)
        right_layout.addWidget(update_text)
        
        layout.addLayout(right_layout)
        
        return header
    
    def create_status_bar(self):
        """创建底部状态栏"""
        status = self.statusBar()
        status.setStyleSheet("""
            QStatusBar {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #0f0f0f, stop:1 #0a0a0a);
                color: #00ff00;
                font-size: 11px;
                padding: 5px;
                border-top: 2px solid #00ff00;
                box-shadow: 0px -4px 15px rgba(0, 255, 0, 0.3);
                text-shadow: 0px 0px 5px rgba(0, 255, 0, 0.5);
            }
        """)
        status.showMessage('系统就绪')
    
    def apply_modern_style(self):
        """应用现代化样式"""
        self.setStyleSheet("""
            /* 主窗口 */
            QMainWindow {
                background-color: #0a0a0a;
            }
            
            /* 顶部标题栏 */
            #header {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #0a0a0a, stop:0.5 #1a1a1a, stop:1 #0a0a0a);
                border: none;
                border-bottom: 3px solid #00ff00;
                box-shadow: 0px 4px 20px rgba(0, 255, 0, 0.3),
                            inset 0px 1px 0px rgba(0, 255, 0, 0.1);
            }
            
            
            #mainTitle {
                color: #00ff00;
                padding: 0;
                font-size: 24pt;
                text-shadow: 0px 0px 10px rgba(0, 255, 0, 0.8),
                             0px 0px 20px rgba(0, 255, 0, 0.5),
                             0px 0px 30px rgba(0, 255, 0, 0.3);
                letter-spacing: 3px;
            }
            
            #proBadge {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #00ff00, stop:1 #00cc00);
                color: #000000;
                border-radius: 12px;
                border: 2px solid rgba(0, 255, 0, 0.8);
                font-weight: bold;
                letter-spacing: 2px;
                box-shadow: 0px 0px 20px rgba(0, 255, 0, 0.8),
                            inset 0px 1px 2px rgba(255, 255, 255, 0.3);
            }
            
            
            #version {
                color: #00ff00;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(0, 255, 0, 0.15),
                    stop:1 rgba(0, 255, 0, 0.05));
                padding: 10px 24px;
                border-radius: 20px;
                border: 2px solid rgba(0, 255, 0, 0.6);
                min-width: 60px;
                font-size: 16px;
                letter-spacing: 1px;
                box-shadow: 0px 0px 20px rgba(0, 255, 0, 0.5);
            }
            
            #updateText {
                color: #000000;
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #00ff00, stop:1 #00dd00);
                padding: 3px 12px;
                border-radius: 10px;
                margin-top: 4px;
                font-weight: bold;
                letter-spacing: 1px;
                border: 1px solid rgba(0, 255, 0, 0.5);
                box-shadow: 0px 0px 15px rgba(0, 255, 0, 0.7);
            }
            
            /* Tab标签页 */
            QTabWidget::pane {
                border: 2px solid rgba(0, 255, 0, 0.5);
                background-color: #0f0f0f;
                border-radius: 8px;
                margin: 10px;
                box-shadow: 0px 0px 20px rgba(0, 255, 0, 0.2);
            }
            
            QTabBar::tab {
                background-color: #1a1a1a;
                color: rgba(0, 255, 0, 0.7);
                padding: 12px 25px;
                margin-right: 2px;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
                font-size: 13px;
                font-weight: 500;
                font-family: "Microsoft YaHei";
                border: 2px solid rgba(0, 255, 0, 0.2);
                text-shadow: 0px 0px 5px rgba(0, 255, 0, 0.3);
            }
            
            QTabBar::tab:selected {
                background-color: #0f0f0f;
                color: #00ff00;
                font-weight: 600;
                border: 2px solid #00ff00;
                border-bottom: none;
                text-shadow: 0px 0px 10px rgba(0, 255, 0, 0.8);
                box-shadow: 0px 0px 15px rgba(0, 255, 0, 0.4);
            }
            
            QTabBar::tab:hover:!selected {
                background-color: #1f1f1f;
                color: rgba(0, 255, 0, 0.9);
                border-color: rgba(0, 255, 0, 0.4);
            }
            
            /* 分组框 */
            QGroupBox {
                background-color: rgba(0, 255, 0, 0.03);
                border: 2px solid rgba(0, 255, 0, 0.4);
                border-radius: 8px;
                margin-top: 15px;
                padding-top: 20px;
                font-size: 13px;
                font-weight: 600;
                color: #00ff00;
                font-family: "Microsoft YaHei";
                text-shadow: 0px 0px 8px rgba(0, 255, 0, 0.5);
            }
            
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 15px;
                padding: 0 8px;
                color: #00ff00;
                background-color: #0f0f0f;
                text-shadow: 0px 0px 10px rgba(0, 255, 0, 0.8);
            }
            
            /* 输入框 */
            QLineEdit, QSpinBox {
                background-color: #0f0f0f;
                border: 2px solid rgba(0, 255, 0, 0.4);
                border-radius: 6px;
                padding: 8px 12px;
                font-size: 12px;
                color: #00ff00;
                selection-background-color: #00ff00;
                selection-color: #000000;
                text-shadow: 0px 0px 5px rgba(0, 255, 0, 0.3);
            }
            
            QLineEdit:focus, QSpinBox:focus {
                border-color: #00ff00;
                background-color: #141414;
                box-shadow: 0px 0px 12px rgba(0, 255, 0, 0.6);
            }
            
            /* 文本编辑器 */
            QTextEdit {
                background-color: #000000;
                border: 2px solid #3c3c3c;
                border-radius: 6px;
                padding: 10px;
                font-size: 11px;
                font-family: "Consolas", "Courier New", monospace;
                color: #00ff00;
            }
            
            /* 进度条 */
            QProgressBar {
                border: 2px solid rgba(0, 255, 0, 0.4);
                border-radius: 6px;
                background-color: #0f0f0f;
                height: 12px;
                text-align: center;
                font-size: 10px;
                font-weight: 600;
                color: #00ff00;
                text-shadow: 0px 0px 8px rgba(0, 255, 0, 0.8);
            }
            
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #00ff00, stop:0.5 #00ff88, stop:1 #00ff00);
                border-radius: 4px;
                box-shadow: 0px 0px 15px rgba(0, 255, 0, 0.8);
            }
            
            /* 复选框 */
            QCheckBox {
                spacing: 8px;
                font-size: 12px;
                color: #00ff00;
                text-shadow: 0px 0px 5px rgba(0, 255, 0, 0.4);
            }
            
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                border-radius: 4px;
                border: 2px solid rgba(0, 255, 0, 0.4);
                background-color: #0f0f0f;
            }
            
            QCheckBox::indicator:checked {
                background-color: #00ff00;
                border-color: #00ff00;
                box-shadow: 0px 0px 10px rgba(0, 255, 0, 0.8);
            }
            
            /* 标签 */
            QLabel {
                color: #00ff00;
                font-size: 12px;
                text-shadow: 0px 0px 5px rgba(0, 255, 0, 0.4);
            }
            
            /* 按钮基础样式 */
            QPushButton {
                border: 2px solid rgba(0, 255, 0, 0.6);
                border-radius: 6px;
                padding: 10px 20px;
                font-size: 13px;
                font-weight: 600;
                font-family: "Microsoft YaHei";
                min-width: 100px;
                color: #00ff00;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #1a1a1a, stop:1 #0f0f0f);
                text-shadow: 0px 0px 8px rgba(0, 255, 0, 0.6);
                box-shadow: 0px 4px 12px rgba(0, 255, 0, 0.3);
            }
            
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #00ff00, stop:1 #00cc00);
                color: #000000;
                border-color: #00ff00;
                box-shadow: 0px 6px 16px rgba(0, 255, 0, 0.8);
                text-shadow: 0px 0px 10px rgba(0, 255, 0, 1);
            }
            
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #00cc00, stop:1 #009900);
                color: #000000;
                border-color: #00dd00;
                box-shadow: 0px 2px 8px rgba(0, 255, 0, 0.5);
            }
            
            QPushButton:disabled {
                background: #1a1a1a;
                color: rgba(0, 255, 0, 0.3);
                border-color: rgba(0, 255, 0, 0.2);
                box-shadow: none;
                text-shadow: none;
            }
            
            /* 下拉框 */
            QComboBox {
                background-color: #0f0f0f;
                border: 2px solid rgba(0, 255, 0, 0.4);
                border-radius: 6px;
                padding: 8px 12px;
                font-size: 12px;
                color: #00ff00;
                selection-background-color: #00ff00;
                selection-color: #000000;
                text-shadow: 0px 0px 5px rgba(0, 255, 0, 0.3);
            }
            
            QComboBox:hover {
                border-color: rgba(0, 255, 0, 0.6);
                background-color: #141414;
            }
            
            QComboBox:focus {
                border-color: #00ff00;
                box-shadow: 0px 0px 12px rgba(0, 255, 0, 0.6);
            }
            
            QComboBox::drop-down {
                border: none;
                width: 25px;
            }
            
            QComboBox::down-arrow {
                image: none;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 6px solid #00ff00;
                margin-right: 5px;
            }
            
            QComboBox QAbstractItemView {
                border: 2px solid #00ff00;
                background-color: #0f0f0f;
                color: #00ff00;
                selection-background-color: #00ff00;
                selection-color: #000000;
                padding: 5px;
                box-shadow: 0px 0px 20px rgba(0, 255, 0, 0.5);
            }
            
            /* 滚动条 */
            QScrollBar:vertical {
                background: #0f0f0f;
                width: 10px;
                border-radius: 5px;
                margin: 0;
                border: 1px solid rgba(0, 255, 0, 0.2);
            }
            
            QScrollBar::handle:vertical {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 rgba(0, 255, 0, 0.4), stop:1 rgba(0, 255, 0, 0.6));
                border-radius: 5px;
                min-height: 30px;
                border: 1px solid rgba(0, 255, 0, 0.5);
            }
            
            QScrollBar::handle:vertical:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #00ff00, stop:1 #00cc00);
                box-shadow: 0px 0px 10px rgba(0, 255, 0, 0.8);
            }
            
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0;
            }
            
            QScrollBar:horizontal {
                background: #0f0f0f;
                height: 10px;
                border-radius: 5px;
                margin: 0;
                border: 1px solid rgba(0, 255, 0, 0.2);
            }
            
            QScrollBar::handle:horizontal {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(0, 255, 0, 0.4), stop:1 rgba(0, 255, 0, 0.6));
                border-radius: 5px;
                min-width: 30px;
                border: 1px solid rgba(0, 255, 0, 0.5);
            }
            
            QScrollBar::handle:horizontal:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #00ff00, stop:1 #00cc00);
                box-shadow: 0px 0px 10px rgba(0, 255, 0, 0.8);
            }
            
            QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
                width: 0;
            }
            
            /* 消息框/对话框 */
            QMessageBox {
                background-color: #0f0f0f;
                color: #00ff00;
            }
            
            QMessageBox QLabel {
                color: #00ff00;
                background-color: transparent;
                font-size: 13px;
                text-shadow: 0px 0px 5px rgba(0, 255, 0, 0.4);
            }
            
            QMessageBox QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #1a1a1a, stop:1 #0f0f0f);
                color: #00ff00;
                border: 2px solid rgba(0, 255, 0, 0.6);
                border-radius: 6px;
                padding: 8px 20px;
                min-width: 80px;
                text-shadow: 0px 0px 8px rgba(0, 255, 0, 0.6);
                box-shadow: 0px 4px 12px rgba(0, 255, 0, 0.3);
            }
            
            QMessageBox QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #00ff00, stop:1 #00cc00);
                color: #000000;
                border-color: #00ff00;
                box-shadow: 0px 6px 16px rgba(0, 255, 0, 0.8);
                text-shadow: 0px 0px 10px rgba(0, 255, 0, 1);
            }
            
            QMessageBox QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #00cc00, stop:1 #009900);
                color: #000000;
            }
            
            /* 文件对话框 */
            QFileDialog {
                background-color: #0f0f0f;
                color: #00ff00;
            }
            
            QFileDialog QLabel {
                color: #00ff00;
                text-shadow: 0px 0px 5px rgba(0, 255, 0, 0.4);
            }
            
            QFileDialog QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #1a1a1a, stop:1 #0f0f0f);
                color: #00ff00;
                border: 2px solid rgba(0, 255, 0, 0.6);
                border-radius: 6px;
                padding: 8px 20px;
                text-shadow: 0px 0px 8px rgba(0, 255, 0, 0.6);
            }
            
            QFileDialog QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #00ff00, stop:1 #00cc00);
                color: #000000;
            }
        """)
        
    def create_zhilian_tab(self):
        """创建智联招聘标签页"""
        tab = QWidget()
        layout = QVBoxLayout()
        tab.setLayout(layout)
        
        # 配置区域
        config_group = self.create_config_group(
            '智联招聘配置',
            'zhilian',
            'zhilian_massive_data.csv'
        )
        layout.addWidget(config_group)
        
        # 进度区域
        progress_group = QGroupBox("采集进度")
        progress_group.setStyleSheet("""
            QGroupBox {
                background-color: rgba(0, 255, 0, 0.03);
                border: 2px solid rgba(0, 255, 0, 0.5);
                padding-top: 25px;
                border-radius: 8px;
            }
            QGroupBox::title {
                color: #00ff00;
                text-shadow: 0px 0px 10px rgba(0, 255, 0, 0.8);
            }
        """)
        progress_layout = QVBoxLayout()
        progress_layout.setSpacing(10)
        progress_group.setLayout(progress_layout)
        
        self.zhilian_progress = QProgressBar()
        self.zhilian_progress.setValue(0)
        self.zhilian_progress.setMinimumHeight(20)
        progress_layout.addWidget(self.zhilian_progress)
        
        self.zhilian_stats = QLabel("等待开始...")
        self.zhilian_stats.setStyleSheet("font-size: 13px; color: #00ff00; font-weight: 600; text-shadow: 0px 0px 8px rgba(0, 255, 0, 0.6);")
        progress_layout.addWidget(self.zhilian_stats)
        
        layout.addWidget(progress_group)
        
        # 日志区域
        log_group = QGroupBox("运行日志")
        log_layout = QVBoxLayout()
        log_group.setLayout(log_layout)
        
        self.zhilian_log = QTextEdit()
        self.zhilian_log.setReadOnly(True)
        self.zhilian_log.setFont(QFont('Consolas', 9))
        log_layout.addWidget(self.zhilian_log)
        
        layout.addWidget(log_group)
        
        # 控制按钮
        btn_layout = QHBoxLayout()
        
        self.zhilian_start_btn = QPushButton('开始采集')
        self.zhilian_start_btn.clicked.connect(lambda: self.start_zhilian())
        self.zhilian_start_btn.setCursor(Qt.PointingHandCursor)
        self.zhilian_start_btn.setStyleSheet("""
            QPushButton {
                background-color: #000000;
                color: #00ff00;
                font-size: 14px;
                padding: 12px 30px;
                border-radius: 8px;
                font-weight: bold;
                border: 2px solid #00ff00;
            }
            QPushButton:hover {
                background-color: #00ff00;
                color: #000000;
                border: 2px solid #00ff00;
            }
            QPushButton:pressed {
                background-color: #00cc00;
                color: #000000;
            }
        """)
        btn_layout.addWidget(self.zhilian_start_btn)
        
        self.zhilian_stop_btn = QPushButton('停止')
        self.zhilian_stop_btn.clicked.connect(self.stop_zhilian)
        self.zhilian_stop_btn.setEnabled(False)
        self.zhilian_stop_btn.setCursor(Qt.PointingHandCursor)
        self.zhilian_stop_btn.setStyleSheet("""
            QPushButton {
                background-color: #000000;
                color: #ff0000;
                font-size: 14px;
                padding: 12px 30px;
                border-radius: 8px;
                font-weight: bold;
                border: 2px solid #ff0000;
            }
            QPushButton:hover:enabled {
                background-color: #ff0000;
                color: #000000;
                border: 2px solid #ff0000;
            }
            QPushButton:pressed:enabled {
                background-color: #cc0000;
                color: #000000;
            }
            QPushButton:disabled {
                background-color: #000000;
                color: #666666;
                border: 2px solid #666666;
            }
        """)
        btn_layout.addWidget(self.zhilian_stop_btn)
        
        clear_btn = QPushButton('清空日志')
        clear_btn.clicked.connect(lambda: self.zhilian_log.clear())
        clear_btn.setCursor(Qt.PointingHandCursor)
        clear_btn.setStyleSheet("""
            QPushButton {
                background-color: #000000;
                color: #ffffff;
                font-size: 13px;
                padding: 12px 25px;
                border-radius: 8px;
                border: 2px solid #ffffff;
            }
            QPushButton:hover {
                background-color: #ffffff;
                color: #000000;
                border: 2px solid #ffffff;
            }
            QPushButton:pressed {
                background-color: #cccccc;
                color: #000000;
            }
        """)
        btn_layout.addWidget(clear_btn)
        
        layout.addLayout(btn_layout)
        
        return tab
    
    def create_boss_tab(self):
        """创建Boss直聘标签页"""
        tab = QWidget()
        layout = QVBoxLayout()
        tab.setLayout(layout)
        
        # 配置区域
        config_group = self.create_config_group(
            'Boss直聘配置',
            'boss',
            'boss_jobs.csv'
        )
        layout.addWidget(config_group)
        
        # 进度区域
        progress_group = QGroupBox("采集进度")
        progress_group.setStyleSheet("""
            QGroupBox {
                background-color: rgba(0, 255, 0, 0.03);
                border: 2px solid rgba(0, 255, 0, 0.5);
                padding-top: 25px;
                border-radius: 8px;
            }
            QGroupBox::title {
                color: #00ff00;
                text-shadow: 0px 0px 10px rgba(0, 255, 0, 0.8);
            }
        """)
        progress_layout = QVBoxLayout()
        progress_layout.setSpacing(10)
        progress_group.setLayout(progress_layout)
        
        self.boss_progress = QProgressBar()
        self.boss_progress.setValue(0)
        self.boss_progress.setMinimumHeight(20)
        progress_layout.addWidget(self.boss_progress)
        
        self.boss_stats = QLabel("等待开始...")
        self.boss_stats.setStyleSheet("font-size: 13px; color: #00ff00; font-weight: 600; text-shadow: 0px 0px 8px rgba(0, 255, 0, 0.6);")
        progress_layout.addWidget(self.boss_stats)
        
        layout.addWidget(progress_group)
        
        # 日志区域
        log_group = QGroupBox("运行日志")
        log_layout = QVBoxLayout()
        log_group.setLayout(log_layout)
        
        self.boss_log = QTextEdit()
        self.boss_log.setReadOnly(True)
        self.boss_log.setFont(QFont('Consolas', 9))
        log_layout.addWidget(self.boss_log)
        
        layout.addWidget(log_group)
        
        # 控制按钮
        btn_layout = QHBoxLayout()
        
        self.boss_start_btn = QPushButton('开始采集')
        self.boss_start_btn.clicked.connect(lambda: self.start_boss())
        self.boss_start_btn.setCursor(Qt.PointingHandCursor)
        self.boss_start_btn.setStyleSheet("""
            QPushButton {
                background-color: #000000;
                color: #00ff00;
                font-size: 14px;
                padding: 12px 30px;
                border-radius: 8px;
                font-weight: bold;
                border: 2px solid #00ff00;
            }
            QPushButton:hover {
                background-color: #00ff00;
                color: #000000;
                border: 2px solid #00ff00;
            }
            QPushButton:pressed {
                background-color: #00cc00;
                color: #000000;
            }
        """)
        btn_layout.addWidget(self.boss_start_btn)
        
        self.boss_stop_btn = QPushButton('停止')
        self.boss_stop_btn.clicked.connect(self.stop_boss)
        self.boss_stop_btn.setEnabled(False)
        self.boss_stop_btn.setCursor(Qt.PointingHandCursor)
        self.boss_stop_btn.setStyleSheet("""
            QPushButton {
                background-color: #000000;
                color: #ff0000;
                font-size: 14px;
                padding: 12px 30px;
                border-radius: 8px;
                font-weight: bold;
                border: 2px solid #ff0000;
            }
            QPushButton:hover:enabled {
                background-color: #ff0000;
                color: #000000;
                border: 2px solid #ff0000;
            }
            QPushButton:pressed:enabled {
                background-color: #cc0000;
                color: #000000;
            }
            QPushButton:disabled {
                background-color: #000000;
                color: #666666;
                border: 2px solid #666666;
            }
        """)
        btn_layout.addWidget(self.boss_stop_btn)
        
        clear_btn = QPushButton('清空日志')
        clear_btn.clicked.connect(lambda: self.boss_log.clear())
        clear_btn.setCursor(Qt.PointingHandCursor)
        clear_btn.setStyleSheet("""
            QPushButton {
                background-color: #000000;
                color: #ffffff;
                font-size: 13px;
                padding: 12px 25px;
                border-radius: 8px;
                border: 2px solid #ffffff;
            }
            QPushButton:hover {
                background-color: #ffffff;
                color: #000000;
                border: 2px solid #ffffff;
            }
            QPushButton:pressed {
                background-color: #cccccc;
                color: #000000;
            }
        """)
        btn_layout.addWidget(clear_btn)
        
        layout.addLayout(btn_layout)
        
        return tab
    
    def create_air_quality_tab(self):
        """创建空气质量标签页"""
        tab = QWidget()
        layout = QVBoxLayout()
        tab.setLayout(layout)
        
        # 配置区域
        config_group = QGroupBox("空气质量数据配置")
        config_layout = QVBoxLayout()
        config_group.setLayout(config_layout)
        
        # 输出文件
        row1 = QHBoxLayout()
        row1.addWidget(QLabel("输出文件:"))
        self.air_file_edit = QLineEdit("air_quality_data.csv")
        row1.addWidget(self.air_file_edit)
        browse_btn = QPushButton("浏览...")
        browse_btn.setCursor(Qt.PointingHandCursor)
        browse_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #1a1a1a, stop:1 #0f0f0f);
                color: #00ff00;
                padding: 8px 18px;
                border-radius: 6px;
                border: 2px solid rgba(0, 255, 0, 0.6);
                font-size: 12px;
                text-shadow: 0px 0px 8px rgba(0, 255, 0, 0.6);
                box-shadow: 0px 4px 12px rgba(0, 255, 0, 0.3);
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #00ff00, stop:1 #00cc00);
                color: #000000;
                border: 2px solid #00ff00;
                box-shadow: 0px 6px 16px rgba(0, 255, 0, 0.8);
                text-shadow: 0px 0px 10px rgba(0, 255, 0, 1);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #00cc00, stop:1 #009900);
                color: #000000;
                padding: 10px 20px;
            }
        """)
        browse_btn.clicked.connect(lambda: self.browse_air_file())
        row1.addWidget(browse_btn)
        config_layout.addLayout(row1)

        
        layout.addWidget(config_group)
        
        # 日志区域
        log_group = QGroupBox("运行日志")
        log_layout = QVBoxLayout()
        log_group.setLayout(log_layout)
        
        self.air_log = QTextEdit()
        self.air_log.setReadOnly(True)
        self.air_log.setFont(QFont('Consolas', 9))
        log_layout.addWidget(self.air_log)
        
        layout.addWidget(log_group)
        
        # 控制按钮
        btn_layout = QHBoxLayout()
        
        self.air_start_btn = QPushButton('开始采集')
        self.air_start_btn.clicked.connect(lambda: self.start_air_quality())
        self.air_start_btn.setCursor(Qt.PointingHandCursor)
        self.air_start_btn.setStyleSheet("""
            QPushButton {
                background-color: #000000;
                color: #00ff00;
                font-size: 14px;
                padding: 12px 30px;
                border-radius: 8px;
                font-weight: bold;
                border: 2px solid #00ff00;
            }
            QPushButton:hover {
                background-color: #00ff00;
                color: #000000;
                border: 2px solid #00ff00;
            }
            QPushButton:pressed {
                background-color: #00cc00;
                color: #000000;
            }
        """)
        btn_layout.addWidget(self.air_start_btn)
        
        clear_btn = QPushButton('清空日志')
        clear_btn.clicked.connect(lambda: self.air_log.clear())
        clear_btn.setCursor(Qt.PointingHandCursor)
        clear_btn.setStyleSheet("""
            QPushButton {
                background-color: #000000;
                color: #ffffff;
                font-size: 13px;
                padding: 12px 25px;
                border-radius: 8px;
                border: 2px solid #ffffff;
            }
            QPushButton:hover {
                background-color: #ffffff;
                color: #000000;
                border: 2px solid #ffffff;
            }
            QPushButton:pressed {
                background-color: #cccccc;
                color: #000000;
            }
        """)
        btn_layout.addWidget(clear_btn)
        
        layout.addLayout(btn_layout)
        
        return tab
    
    def create_integrator_tab(self):
        """创建数据整合标签页"""
        tab = QWidget()
        layout = QVBoxLayout()
        tab.setLayout(layout)
        
        # 配置区域
        config_group = QGroupBox("整合配置")
        config_layout = QVBoxLayout()
        config_group.setLayout(config_layout)
        
        # 智联文件
        row1 = QHBoxLayout()
        row1.addWidget(QLabel("智联数据:"))
        self.integrator_zhilian_edit = QLineEdit("zhilian_massive_data.csv")
        row1.addWidget(self.integrator_zhilian_edit)
        browse_btn1 = QPushButton("浏览...")
        browse_btn1.setCursor(Qt.PointingHandCursor)
        browse_btn1.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #1a1a1a, stop:1 #0f0f0f);
                color: #00ff00;
                padding: 8px 18px;
                border-radius: 6px;
                border: 2px solid rgba(0, 255, 0, 0.6);
                font-size: 12px;
                text-shadow: 0px 0px 8px rgba(0, 255, 0, 0.6);
                box-shadow: 0px 4px 12px rgba(0, 255, 0, 0.3);
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #00ff00, stop:1 #00cc00);
                color: #000000;
                border: 2px solid #00ff00;
                box-shadow: 0px 6px 16px rgba(0, 255, 0, 0.8);
                text-shadow: 0px 0px 10px rgba(0, 255, 0, 1);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #00cc00, stop:1 #009900);
                color: #000000;
                padding: 10px 20px;
            }
        """)
        browse_btn1.clicked.connect(lambda: self.browse_integrator_file('zhilian'))
        row1.addWidget(browse_btn1)
        config_layout.addLayout(row1)
        
        # Boss文件
        row2 = QHBoxLayout()
        row2.addWidget(QLabel("Boss数据:"))
        self.integrator_boss_edit = QLineEdit("boss_jobs.csv")
        row2.addWidget(self.integrator_boss_edit)
        browse_btn2 = QPushButton("浏览...")
        browse_btn2.setCursor(Qt.PointingHandCursor)
        browse_btn2.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #1a1a1a, stop:1 #0f0f0f);
                color: #00ff00;
                padding: 8px 18px;
                border-radius: 6px;
                border: 2px solid rgba(0, 255, 0, 0.6);
                font-size: 12px;
                text-shadow: 0px 0px 8px rgba(0, 255, 0, 0.6);
                box-shadow: 0px 4px 12px rgba(0, 255, 0, 0.3);
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #00ff00, stop:1 #00cc00);
                color: #000000;
                border: 2px solid #00ff00;
                box-shadow: 0px 6px 16px rgba(0, 255, 0, 0.8);
                text-shadow: 0px 0px 10px rgba(0, 255, 0, 1);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #00cc00, stop:1 #009900);
                color: #000000;
                padding: 10px 20px;
            }
        """)
        browse_btn2.clicked.connect(lambda: self.browse_integrator_file('boss'))
        row2.addWidget(browse_btn2)
        config_layout.addLayout(row2)
        
        # 空气质量文件
        row3 = QHBoxLayout()
        row3.addWidget(QLabel("空气质量:"))
        self.integrator_air_edit = QLineEdit("air_quality_data.csv")
        row3.addWidget(self.integrator_air_edit)
        browse_btn3 = QPushButton("浏览...")
        browse_btn3.setCursor(Qt.PointingHandCursor)
        browse_btn3.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #1a1a1a, stop:1 #0f0f0f);
                color: #00ff00;
                padding: 8px 18px;
                border-radius: 6px;
                border: 2px solid rgba(0, 255, 0, 0.6);
                font-size: 12px;
                text-shadow: 0px 0px 8px rgba(0, 255, 0, 0.6);
                box-shadow: 0px 4px 12px rgba(0, 255, 0, 0.3);
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #00ff00, stop:1 #00cc00);
                color: #000000;
                border: 2px solid #00ff00;
                box-shadow: 0px 6px 16px rgba(0, 255, 0, 0.8);
                text-shadow: 0px 0px 10px rgba(0, 255, 0, 1);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #00cc00, stop:1 #009900);
                color: #000000;
                padding: 10px 20px;
            }
        """)
        browse_btn3.clicked.connect(lambda: self.browse_integrator_file('air'))
        row3.addWidget(browse_btn3)
        config_layout.addLayout(row3)
        
        # 输出文件
        row4 = QHBoxLayout()
        row4.addWidget(QLabel("输出文件:"))
        self.integrator_output_edit = QLineEdit("integrated_data.csv")
        row4.addWidget(self.integrator_output_edit)
        browse_btn4 = QPushButton("浏览...")
        browse_btn4.setCursor(Qt.PointingHandCursor)
        browse_btn4.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #1a1a1a, stop:1 #0f0f0f);
                color: #00ff00;
                padding: 8px 18px;
                border-radius: 6px;
                border: 2px solid rgba(0, 255, 0, 0.6);
                font-size: 12px;
                text-shadow: 0px 0px 8px rgba(0, 255, 0, 0.6);
                box-shadow: 0px 4px 12px rgba(0, 255, 0, 0.3);
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #00ff00, stop:1 #00cc00);
                color: #000000;
                border: 2px solid #00ff00;
                box-shadow: 0px 6px 16px rgba(0, 255, 0, 0.8);
                text-shadow: 0px 0px 10px rgba(0, 255, 0, 1);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #00cc00, stop:1 #009900);
                color: #000000;
                padding: 10px 20px;
            }
        """)
        browse_btn4.clicked.connect(lambda: self.browse_integrator_file('output'))
        row4.addWidget(browse_btn4)
        config_layout.addLayout(row4)
        
        # 选项
        options_layout = QHBoxLayout()
        self.integrator_dedup_check = QCheckBox("启用跨源去重")
        self.integrator_dedup_check.setChecked(True)
        options_layout.addWidget(self.integrator_dedup_check)
        
        self.integrator_excel_check = QCheckBox("导出Excel")
        self.integrator_excel_check.setChecked(False)
        options_layout.addWidget(self.integrator_excel_check)
        
        self.integrator_report_check = QCheckBox("生成报告")
        self.integrator_report_check.setChecked(True)
        options_layout.addWidget(self.integrator_report_check)
        
        options_layout.addStretch()
        config_layout.addLayout(options_layout)
        
        layout.addWidget(config_group)
        
        # 日志区域
        log_group = QGroupBox("运行日志")
        log_layout = QVBoxLayout()
        log_group.setLayout(log_layout)
        
        self.integrator_log = QTextEdit()
        self.integrator_log.setReadOnly(True)
        self.integrator_log.setFont(QFont('Consolas', 9))
        log_layout.addWidget(self.integrator_log)
        
        layout.addWidget(log_group)
        
        # 控制按钮
        btn_layout = QHBoxLayout()
        
        self.integrator_start_btn = QPushButton('开始整合')
        self.integrator_start_btn.clicked.connect(self.start_integrator)
        self.integrator_start_btn.setCursor(Qt.PointingHandCursor)
        self.integrator_start_btn.setStyleSheet("""
            QPushButton {
                background-color: #000000;
                color: #00ff00;
                font-size: 14px;
                padding: 12px 30px;
                border-radius: 8px;
                font-weight: bold;
                border: 2px solid #00ff00;
            }
            QPushButton:hover {
                background-color: #00ff00;
                color: #000000;
                border: 2px solid #00ff00;
            }
            QPushButton:pressed {
                background-color: #00cc00;
                color: #000000;
            }
        """)
        btn_layout.addWidget(self.integrator_start_btn)
        
        clear_btn = QPushButton('清空日志')
        clear_btn.clicked.connect(lambda: self.integrator_log.clear())
        clear_btn.setCursor(Qt.PointingHandCursor)
        clear_btn.setStyleSheet("""
            QPushButton {
                background-color: #000000;
                color: #ffffff;
                font-size: 13px;
                padding: 12px 25px;
                border-radius: 8px;
                border: 2px solid #ffffff;
            }
            QPushButton:hover {
                background-color: #ffffff;
                color: #000000;
                border: 2px solid #ffffff;
            }
            QPushButton:pressed {
                background-color: #cccccc;
                color: #000000;
            }
        """)
        btn_layout.addWidget(clear_btn)
        
        layout.addLayout(btn_layout)
        
        return tab
    
    def create_config_group(self, title, prefix, default_file):
        """创建通用配置组"""
        group = QGroupBox(title)
        layout = QVBoxLayout()
        group.setLayout(layout)
        
        # 第一行：页数和组数
        row1 = QHBoxLayout()
        row1.addWidget(QLabel("每组页数:"))
        pages_spin = QSpinBox()
        pages_spin.setRange(1, 100)
        pages_spin.setValue(10 if prefix == 'zhilian' else 5)
        setattr(self, f'{prefix}_pages_spin', pages_spin)
        row1.addWidget(pages_spin)
        row1.addWidget(QLabel("页"))
        
        row1.addSpacing(20)
        
        row1.addWidget(QLabel("最大组数:"))
        groups_spin = QSpinBox()
        groups_spin.setRange(1, 1000)
        groups_spin.setValue(50 if prefix == 'zhilian' else 20)
        setattr(self, f'{prefix}_groups_spin', groups_spin)
        row1.addWidget(groups_spin)
        row1.addWidget(QLabel("组"))
        
        row1.addStretch()
        layout.addLayout(row1)
        
        
        # 第三行：输出文件
        row3 = QHBoxLayout()
        row3.addWidget(QLabel("输出文件:"))
        file_edit = QLineEdit(default_file)
        setattr(self, f'{prefix}_file_edit', file_edit)
        row3.addWidget(file_edit)
        browse_btn = QPushButton("浏览...")
        browse_btn.setCursor(Qt.PointingHandCursor)
        browse_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #1a1a1a, stop:1 #0f0f0f);
                color: #00ff00;
                padding: 8px 18px;
                border-radius: 6px;
                border: 2px solid rgba(0, 255, 0, 0.6);
                font-size: 12px;
                text-shadow: 0px 0px 8px rgba(0, 255, 0, 0.6);
                box-shadow: 0px 4px 12px rgba(0, 255, 0, 0.3);
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #00ff00, stop:1 #00cc00);
                color: #000000;
                border: 2px solid #00ff00;
                box-shadow: 0px 6px 16px rgba(0, 255, 0, 0.8);
                text-shadow: 0px 0px 10px rgba(0, 255, 0, 1);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #00cc00, stop:1 #009900);
                color: #000000;
                padding: 10px 20px;
            }
        """)
        browse_btn.clicked.connect(lambda: self.browse_file(prefix))
        row3.addWidget(browse_btn)
        layout.addLayout(row3)
        
        # 第四行：去重选项
        row4 = QHBoxLayout()
        dedup_check = QCheckBox("启用去重（推荐）")
        dedup_check.setChecked(True)
        setattr(self, f'{prefix}_dedup_check', dedup_check)
        row4.addWidget(dedup_check)
        row4.addStretch()
        layout.addLayout(row4)
        
        return group
    
    def browse_file(self, prefix):
        """浏览文件"""
        filename, _ = QFileDialog.getSaveFileName(
            self,
            "选择输出文件",
            "",
            "CSV文件 (*.csv)"
        )
        if filename:
            file_edit = getattr(self, f'{prefix}_file_edit')
            file_edit.setText(filename)
    
    def browse_air_file(self):
        """浏览空气质量文件"""
        filename, _ = QFileDialog.getSaveFileName(
            self,
            "选择输出文件",
            "",
            "CSV文件 (*.csv)"
        )
        if filename:
            self.air_file_edit.setText(filename)
    
    def browse_integrator_file(self, file_type):
        """浏览整合器文件"""
        if file_type == 'output':
            filename, _ = QFileDialog.getSaveFileName(
                self,
                "选择输出文件",
                "",
                "CSV文件 (*.csv)"
            )
        else:
            filename, _ = QFileDialog.getOpenFileName(
                self,
                "选择输入文件",
                "",
                "CSV文件 (*.csv)"
            )
        
        if filename:
            if file_type == 'zhilian':
                self.integrator_zhilian_edit.setText(filename)
            elif file_type == 'boss':
                self.integrator_boss_edit.setText(filename)
            elif file_type == 'air':
                self.integrator_air_edit.setText(filename)
            else:
                self.integrator_output_edit.setText(filename)
    
    def start_zhilian(self):
        """开始智联招聘采集"""
        # 获取配置
        config = {
            'max_pages': self.zhilian_pages_spin.value(),
            'max_groups': self.zhilian_groups_spin.value(),
            'output_file': self.zhilian_file_edit.text(),
            'enable_dedup': self.zhilian_dedup_check.isChecked()
        }
        
        # 确认
        total_pages = config['max_groups'] * config['max_pages']
        estimated_data = int(total_pages * 20 * 0.3)  # 每页约20条，去重率约30%
        
        msg = f"准备开始采集:\n\n"
        msg += f"数据源: 智联招聘\n"
        msg += f"采集技术: Selenium WebDriver\n"
        msg += f"爬取组数: {config['max_groups']} 个组合\n"
        msg += f"每组页数: {config['max_pages']} 页\n"
        msg += f"计划总页数: {total_pages} 页\n"
        msg += f"预计数据: 约 {estimated_data:,} 条（去重后）\n"
        msg += f"数据去重: {'启用' if config['enable_dedup'] else '禁用'}\n"
        msg += f"输出文件: {config['output_file']}\n\n"
        msg += "确定开始采集吗？"
        
        reply = QMessageBox.question(
            self, '确认采集', msg,
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.zhilian_log.clear()
            self.zhilian_log.append(f"[{datetime.now().strftime('%H:%M:%S')}] 开始智联招聘采集...")
            
            # 创建并启动线程
            self.zhilian_thread = ZhilianThread(config)
            self.zhilian_thread.log_signal.connect(self.append_zhilian_log)
            self.zhilian_thread.progress_signal.connect(self.update_zhilian_progress)
            self.zhilian_thread.finished_signal.connect(self.zhilian_finished)
            self.zhilian_thread.start()
            
            # 更新按钮状态
            self.zhilian_start_btn.setEnabled(False)
            self.zhilian_stop_btn.setEnabled(True)
            self.statusBar().showMessage('智联招聘采集进行中...')
    
    def stop_zhilian(self):
        """停止智联招聘采集"""
        if self.zhilian_thread:
            self.zhilian_thread.stop()
            self.zhilian_log.append(f"\n[{datetime.now().strftime('%H:%M:%S')}] 正在停止...")
    
    def append_zhilian_log(self, message):
        """添加智联招聘日志"""
        self.zhilian_log.append(message)
        self.zhilian_log.verticalScrollBar().setValue(
            self.zhilian_log.verticalScrollBar().maximum()
        )
    
    def update_zhilian_progress(self, current_group, total_groups, current_page, total_pages, data_count):
        """更新智联招聘进度"""
        if total_pages > 0:
            percentage = int(current_page / total_pages * 100)
            self.zhilian_progress.setValue(percentage)
            
            group_percentage = int(current_group / total_groups * 100) if total_groups > 0 else 0
            self.zhilian_stats.setText(
                f"统计: 组合 {current_group}/{total_groups} ({group_percentage}%) | "
                f"页数 {current_page}/{total_pages} ({percentage}%) | 数据 {data_count} 条"
            )
    
    def zhilian_finished(self, total):
        """智联招聘采集完成"""
        self.zhilian_start_btn.setEnabled(True)
        self.zhilian_stop_btn.setEnabled(False)
        self.zhilian_progress.setValue(100)
        self.statusBar().showMessage(f'智联招聘采集完成！共采集 {total} 条数据')
        
        QMessageBox.information(
            self,
            '采集完成',
            f'智联招聘采集完成！\n\n共采集数据: {total} 条\n输出文件: {self.zhilian_file_edit.text()}'
        )
    
    def start_boss(self):
        """开始Boss直聘采集"""
        # 获取配置
        config = {
            'max_pages': self.boss_pages_spin.value(),
            'max_groups': self.boss_groups_spin.value(),
            'output_file': self.boss_file_edit.text(),
            'enable_dedup': self.boss_dedup_check.isChecked()
        }
        
        # 确认
        total_pages = config['max_groups'] * config['max_pages']
        estimated_data = int(total_pages * 15 * 0.35)  # Boss每页约15条，去重率约35%
        
        msg = f"准备开始采集:\n\n"
        msg += f"数据源: Boss直聘\n"
        msg += f"采集技术: Selenium WebDriver\n"
        msg += f"采集字段: 职位、公司、地点、经验、学历\n"
        msg += f"⚠ 注意: Boss直聘使用字体加密，薪资字段无法采集\n\n"
        msg += f"爬取组数: {config['max_groups']} 个组合\n"
        msg += f"每组页数: {config['max_pages']} 页\n"
        msg += f"计划总页数: {total_pages} 页\n"
        msg += f"预计数据: 约 {estimated_data:,} 条（去重后）\n"
        msg += f"数据去重: {'启用' if config['enable_dedup'] else '禁用'}\n"
        msg += f"输出文件: {config['output_file']}\n\n"
        msg += "确定开始采集吗？"
        
        reply = QMessageBox.question(
            self, '确认采集', msg,
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.boss_log.clear()
            self.boss_log.append(f"[{datetime.now().strftime('%H:%M:%S')}] 开始Boss直聘采集...")
            
            # 创建并启动线程
            self.boss_thread = BossThread(config)
            self.boss_thread.log_signal.connect(self.append_boss_log)
            self.boss_thread.finished_signal.connect(self.boss_finished)
            self.boss_thread.start()
            
            # 更新按钮状态
            self.boss_start_btn.setEnabled(False)
            self.boss_stop_btn.setEnabled(True)
            self.statusBar().showMessage('Boss直聘采集进行中...')
    
    def stop_boss(self):
        """停止Boss直聘采集"""
        if self.boss_thread:
            self.boss_thread.stop()
            self.boss_log.append(f"\n[{datetime.now().strftime('%H:%M:%S')}] 正在停止...")
    
    def append_boss_log(self, message):
        """添加Boss直聘日志"""
        self.boss_log.append(message)
        self.boss_log.verticalScrollBar().setValue(
            self.boss_log.verticalScrollBar().maximum()
        )
    
    def boss_finished(self, total):
        """Boss直聘采集完成"""
        self.boss_start_btn.setEnabled(True)
        self.boss_stop_btn.setEnabled(False)
        self.boss_progress.setValue(100)
        self.statusBar().showMessage(f'Boss直聘采集完成！共采集 {total} 条数据')
        
        QMessageBox.information(
            self,
            '采集完成',
            f'Boss直聘采集完成！\n\n共采集数据: {total} 条\n输出文件: {self.boss_file_edit.text()}'
        )
    
    def start_air_quality(self):
        """开始空气质量数据采集"""
        # 获取配置（默认追加模式）
        config = {
            'output_file': self.air_file_edit.text(),
            'save_mode': 'append'
        }
        
        # 确认
        msg = f"准备开始空气质量数据采集:\n\n"
        msg += f"数据源: 国控站实时空气质量API\n"
        msg += f"接口地址: http://eia-data.com:8080/getPmNowJson\n"
        msg += f"采集字段: 站点、城市、AQI、PM2.5、PM10等\n"
        msg += f"保存模式: 追加\n"
        msg += f"输出文件: {config['output_file']}\n\n"
        msg += "确定开始采集吗？"
        
        reply = QMessageBox.question(
            self, '确认采集', msg,
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.air_log.clear()
            self.air_log.append(f"[{datetime.now().strftime('%H:%M:%S')}] 开始空气质量数据采集...")
            
            # 创建并启动线程
            self.air_quality_thread = AirQualityThread(config)
            self.air_quality_thread.log_signal.connect(self.append_air_log)
            self.air_quality_thread.finished_signal.connect(self.air_quality_finished)
            self.air_quality_thread.start()
            
            # 更新按钮状态
            self.air_start_btn.setEnabled(False)
            self.statusBar().showMessage('空气质量数据采集进行中...')
    
    def append_air_log(self, message):
        """添加空气质量日志"""
        self.air_log.append(message)
        self.air_log.verticalScrollBar().setValue(
            self.air_log.verticalScrollBar().maximum()
        )
    
    def air_quality_finished(self, total):
        """空气质量采集完成"""
        self.air_start_btn.setEnabled(True)
        self.statusBar().showMessage(f'空气质量数据采集完成！共采集 {total} 条数据')
        
        QMessageBox.information(
            self,
            '采集完成',
            f'空气质量数据采集完成！\n\n共采集数据: {total} 条\n输出文件: {self.air_file_edit.text()}'
        )
    
    def start_integrator(self):
        """开始数据整合"""
        # 检查文件是否存在
        zhilian_file = self.integrator_zhilian_edit.text()
        boss_file = self.integrator_boss_edit.text()
        air_file = self.integrator_air_edit.text()
        
        if not os.path.exists(zhilian_file):
            QMessageBox.warning(self, '文件不存在', f'智联数据文件不存在:\n{zhilian_file}')
            return
        
        if not os.path.exists(boss_file):
            QMessageBox.warning(self, '文件不存在', f'Boss数据文件不存在:\n{boss_file}')
            return
        
        # 空气质量文件是可选的
        has_air_data = os.path.exists(air_file)
        
        # 获取配置
        config = {
            'zhilian_file': zhilian_file,
            'boss_file': boss_file,
            'output_file': 'merged_jobs.csv',  # 临时招聘数据合并文件
            'enable_dedup': self.integrator_dedup_check.isChecked(),
            'export_excel': self.integrator_excel_check.isChecked(),
            'generate_report': self.integrator_report_check.isChecked()
        }
        
        # 如果有空气质量数据
        if has_air_data:
            config['air_file'] = air_file
            config['integrated_output'] = self.integrator_output_edit.text()
        
        # 确认
        msg = f"准备开始整合:\n\n"
        msg += f"智联数据: {config['zhilian_file']}\n"
        msg += f"Boss数据: {config['boss_file']}\n"
        if has_air_data:
            msg += f"空气质量: {config['air_file']}\n"
            msg += f"输出文件: {config['integrated_output']}\n"
        else:
            msg += f"空气质量: 无（跳过）\n"
            msg += f"输出文件: {config['output_file']}\n"
        msg += f"跨源去重: {'启用' if config['enable_dedup'] else '禁用'}\n"
        msg += f"导出Excel: {'是' if config['export_excel'] else '否'}\n"
        msg += f"生成报告: {'是' if config['generate_report'] else '否'}\n\n"
        msg += "确定开始整合吗？"
        
        reply = QMessageBox.question(
            self, '确认整合', msg,
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.integrator_log.clear()
            self.integrator_log.append(f"[{datetime.now().strftime('%H:%M:%S')}] 开始数据整合...")
            
            # 创建并启动线程
            self.integrator_thread = IntegratorThread(config)
            self.integrator_thread.log_signal.connect(self.append_integrator_log)
            self.integrator_thread.finished_signal.connect(self.integrator_finished)
            self.integrator_thread.start()
            
            # 更新按钮状态
            self.integrator_start_btn.setEnabled(False)
            self.statusBar().showMessage('数据整合进行中...')
    
    def append_integrator_log(self, message):
        """添加整合器日志"""
        self.integrator_log.append(message)
        self.integrator_log.verticalScrollBar().setValue(
            self.integrator_log.verticalScrollBar().maximum()
        )
    
    def integrator_finished(self, total):
        """数据整合完成"""
        self.integrator_start_btn.setEnabled(True)
        self.statusBar().showMessage(f'数据整合完成！共 {total} 条数据')
        
        output_file = self.integrator_output_edit.text()
        
        QMessageBox.information(
            self,
            '整合完成',
            f'数据整合完成！\n\n整合后数据: {total} 条\n输出文件: {output_file}'
        )
    
    def create_analysis_tab(self):
        """创建数据分析标签页"""
        tab = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        
        # 配置区域
        config_group = QGroupBox("数据分析配置")
        config_layout = QVBoxLayout()
        
        # 数据文件选择
        file_layout = QHBoxLayout()
        file_layout.addWidget(QLabel("数据文件:"))
        self.analysis_file_edit = QLineEdit('integrated_data.csv')
        file_layout.addWidget(self.analysis_file_edit)
        browse_btn = QPushButton("浏览...")
        browse_btn.clicked.connect(self.browse_analysis_file)
        file_layout.addWidget(browse_btn)
        config_layout.addLayout(file_layout)
        
        # 输出目录
        output_layout = QHBoxLayout()
        output_layout.addWidget(QLabel("输出目录:"))
        self.analysis_output_edit = QLineEdit('analysis_results')
        output_layout.addWidget(self.analysis_output_edit)
        config_layout.addLayout(output_layout)
        
        # 选项
        options_layout = QHBoxLayout()
        self.analysis_charts_check = QCheckBox("生成图表")
        self.analysis_charts_check.setChecked(True)
        self.analysis_report_check = QCheckBox("生成报告")
        self.analysis_report_check.setChecked(True)
        options_layout.addWidget(self.analysis_charts_check)
        options_layout.addWidget(self.analysis_report_check)
        options_layout.addStretch()
        config_layout.addLayout(options_layout)
        
        config_group.setLayout(config_layout)
        layout.addWidget(config_group)
        
        # 日志显示区域
        log_group = QGroupBox("分析日志")
        log_layout = QVBoxLayout()
        log_group.setLayout(log_layout)
        
        self.analysis_log = QTextEdit()
        self.analysis_log.setReadOnly(True)
        self.analysis_log.setFont(QFont('Consolas', 9))
        log_layout.addWidget(self.analysis_log)
        
        layout.addWidget(log_group)
        
        # 控制按钮
        btn_layout = QHBoxLayout()
        
        self.analysis_start_btn = QPushButton('开始分析')
        self.analysis_start_btn.clicked.connect(self.start_analysis)
        self.analysis_start_btn.setCursor(Qt.PointingHandCursor)
        self.analysis_start_btn.setStyleSheet("""
            QPushButton {
                background-color: #000000;
                color: #00ff00;
                font-size: 14px;
                padding: 12px 30px;
                border-radius: 8px;
                font-weight: bold;
                border: 2px solid #00ff00;
            }
            QPushButton:hover {
                background-color: #00ff00;
                color: #000000;
                border: 2px solid #00ff00;
            }
            QPushButton:pressed {
                background-color: #00cc00;
                color: #000000;
            }
        """)
        btn_layout.addWidget(self.analysis_start_btn)
        
        clear_btn = QPushButton('清空日志')
        clear_btn.clicked.connect(lambda: self.analysis_log.clear())
        clear_btn.setCursor(Qt.PointingHandCursor)
        clear_btn.setStyleSheet("""
            QPushButton {
                background-color: #000000;
                color: #ffffff;
                font-size: 12px;
                padding: 10px 20px;
                border-radius: 6px;
                border: 2px solid #666666;
            }
            QPushButton:hover {
                background-color: #333333;
                border: 2px solid #999999;
            }
        """)
        btn_layout.addWidget(clear_btn)
        
        layout.addLayout(btn_layout)
        
        tab.setLayout(layout)
        return tab
    
    def browse_analysis_file(self):
        """浏览选择数据文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择数据文件",
            "",
            "CSV文件 (*.csv);;所有文件 (*)"
        )
        if file_path:
            self.analysis_file_edit.setText(file_path)
    
    def start_analysis(self):
        """开始数据分析"""
        data_file = self.analysis_file_edit.text()
        
        # 检查文件是否存在
        if not os.path.exists(data_file):
            QMessageBox.warning(self, '文件不存在', f'数据文件不存在:\n{data_file}')
            return
        
        # 确认
        msg = f"准备开始数据分析:\n\n"
        msg += f"数据文件: {data_file}\n"
        msg += f"输出目录: {self.analysis_output_edit.text()}\n"
        msg += f"生成图表: {'是' if self.analysis_charts_check.isChecked() else '否'}\n"
        msg += f"生成报告: {'是' if self.analysis_report_check.isChecked() else '否'}\n\n"
        msg += "确定开始分析吗？"
        
        reply = QMessageBox.question(
            self, '确认分析', msg,
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.analysis_log.clear()
            self.analysis_log.append(f"[{datetime.now().strftime('%H:%M:%S')}] 开始数据分析...")
            self.analysis_log.append(f"数据文件: {data_file}")
            
            try:
                from data_analysis import JobDataAnalyzer
                
                # 创建分析器
                analyzer = JobDataAnalyzer(data_file)
                self.analysis_log.append(f"[{datetime.now().strftime('%H:%M:%S')}] 数据加载成功")
                
                output_dir = self.analysis_output_edit.text()
                
                # 执行分析
                if self.analysis_charts_check.isChecked():
                    self.analysis_log.append(f"\n[{datetime.now().strftime('%H:%M:%S')}] 执行完整分析（包含图表）...")
                    analyzer.run_full_analysis(output_dir=output_dir)
                else:
                    self.analysis_log.append(f"\n[{datetime.now().strftime('%H:%M:%S')}] 执行统计分析...")
                    # 只生成统计
                    analyzer.basic_statistics()
                    analyzer.salary_analysis_by_city()
                    analyzer.air_quality_job_correlation()
                    
                    if self.analysis_report_check.isChecked():
                        if not os.path.exists(output_dir):
                            os.makedirs(output_dir)
                        report_file = os.path.join(output_dir, 'analysis_report.txt')
                        analyzer.generate_report(output_file=report_file)
                        self.analysis_log.append(f"[{datetime.now().strftime('%H:%M:%S')}] 报告已生成: {report_file}")
                
                self.analysis_log.append(f"\n[{datetime.now().strftime('%H:%M:%S')}] ✓ 分析完成！")
                self.analysis_log.append(f"输出目录: {output_dir}")
                
                QMessageBox.information(
                    self,
                    '分析完成',
                    f'数据分析完成！\n\n结果已保存到:\n{output_dir}'
                )
                
                self.statusBar().showMessage('数据分析完成！')
                
            except Exception as e:
                error_msg = f"[{datetime.now().strftime('%H:%M:%S')}] ✗ 分析失败: {str(e)}"
                self.analysis_log.append(error_msg)
                QMessageBox.critical(self, '分析失败', f'数据分析失败:\n{str(e)}')
                self.statusBar().showMessage('数据分析失败')


def main():
    """主函数"""
    app = QApplication(sys.argv)
    
    # 设置应用样式为Fusion（更现代）
    app.setStyle('Fusion')
    
    # 设置应用名称
    app.setApplicationName('招聘数据采集系统')
    app.setOrganizationName('Data Crawler Pro')
    
    # 创建主窗口
    window = UnifiedGUI()
    
    # 居中显示
    screen = app.primaryScreen().geometry()
    window_geometry = window.frameGeometry()
    center_point = screen.center()
    window_geometry.moveCenter(center_point)
    window.move(window_geometry.topLeft())
    
    window.show()
    
    sys.exit(app.exec())


if __name__ == '__main__':
    main()

