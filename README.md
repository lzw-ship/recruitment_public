# Recruitment Data Collection Tools

用于演示招聘信息与空气质量数据采集、清洗、整合和可视化的 Python 工具集。

## 功能

- `zhilian_enhanced.py`：招聘信息采集示例
- `boss_crawler.py`：招聘信息采集示例
- `air_quality_crawler.py`：空气质量数据采集示例
- `standalone_integrator.py`：数据清洗与整合
- `data_analysis.py`：分析和图表生成
- `unified_gui.py`：PySide6 图形界面

## 安装

需要 Python 3.10 或更高版本，并已安装 Google Chrome（招聘采集脚本使用 Selenium）。

```bash
python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt
```

## 使用

运行图形界面：

```bash
python unified_gui.py
```

运行数据整合器：

```bash
python standalone_integrator.py --zhilian input_zhilian.csv --boss input_boss.csv --air input_air.csv -o output.csv
```

本仓库不包含从第三方平台采集的招聘数据、分析报告或图表。请使用你有权访问、处理和再分发的数据，并避免提交采集结果、Cookie、登录状态或 API 凭据。

## 合规使用

仅将此项目用于合法、合规的学习和数据处理目的。使用第三方网站或 API 前，请自行确认并遵守其服务条款、robots.txt、速率限制、隐私规则以及适用法律。请勿绕过访问控制、反自动化措施或登录限制。

## 许可证

本项目采用 [MIT License](LICENSE)。
