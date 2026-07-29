# 招聘与空气质量数据工具集

一组面向数据采集、清洗、关联和分析的 Python 脚本。项目可以将招聘职位记录与城市空气质量观测数据整理为统一数据集，再生成统计报告和图表，适合课程作业、数据分析练习和合规的数据处理场景。

> 本项目仅提供工具和示例流程，不附带任何第三方平台采集结果、Cookie、浏览器配置或登录状态。

## 目录

- [项目能力](#项目能力)
- [运行环境](#运行环境)
- [安装](#安装)
- [快速开始](#快速开始)
- [命令行使用](#命令行使用)
- [数据格式与产物](#数据格式与产物)
- [图形界面](#图形界面)
- [合规与安全](#合规与安全)
- [常见问题](#常见问题)
- [许可证](#许可证)

## 项目能力

| 环节 | 脚本 | 说明 |
| --- | --- | --- |
| 招聘数据采集 | `zhilian_enhanced.py` | 通过 Selenium 采集职位、公司、地点、薪资、经验和学历等公开页面信息。 |
| 招聘数据采集 | `boss_crawler.py` | 采集职位、公司、地点、经验和学历等字段；部分页面的薪资信息受字体加密影响，脚本不会尝试绕过该限制。 |
| 空气质量采集 | `air_quality_crawler.py` | 获取空气质量观测记录，并保存为 CSV。 |
| 数据整合 | `standalone_integrator.py` | 合并两份招聘数据、按职位和公司等字段去重，并以城市为粒度关联空气质量指标。 |
| 数据分析 | `data_analysis.py` | 输出文本报告，并生成城市分布、薪资分布、学历分布和空气质量相关图表。 |
| 图形界面 | `unified_gui.py` | 提供采集、整合和分析的桌面操作入口，运行任务时显示日志与进度。 |

## 运行环境

- Python 3.10 或更高版本
- Google Chrome（招聘数据采集脚本使用 Selenium）
- 可访问相应公开数据源的网络环境

Windows 下建议使用 PowerShell；macOS 和 Linux 请将虚拟环境激活命令改为对应 shell 的写法。

## 安装

克隆仓库后，在项目根目录执行：

```bash
python -m venv .venv
```

激活虚拟环境：

```powershell
.\.venv\Scripts\Activate.ps1
```

安装依赖：

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

依赖包括 `pandas`、`matplotlib`、`seaborn`、`PySide6`、`requests`、`selenium` 和 `webdriver-manager`。首次运行招聘采集脚本时，WebDriver Manager 可能需要下载与本机 Chrome 匹配的驱动。

## 快速开始

下面的流程以命令行方式展示完整链路。先用测试模式确认运行环境和数据源可用，再根据实际需要调整采集范围。

```bash
# 1. 采集少量招聘数据进行验证
python zhilian_enhanced.py --test
python boss_crawler.py --test

# 2. 预览空气质量接口返回的数据，不写入文件
python air_quality_crawler.py --test

# 3. 写入空气质量数据
python air_quality_crawler.py -o air_quality_data.csv -m overwrite

# 4. 合并招聘数据，并按城市关联空气质量数据
python standalone_integrator.py \
  --zhilian zhilian_test.csv \
  --boss boss_test.csv \
  --air air_quality_data.csv \
  -o integrated_data.csv

# 5. 生成报告和图表
python data_analysis.py integrated_data.csv -o analysis_results
```

Windows PowerShell 的多行命令请把反斜杠 `\` 换成反引号 `` ` ``，或者写在同一行。

## 命令行使用

### 采集招聘数据

智联招聘采集器支持交互模式；传入参数后会以命令行配置运行。

```bash
python zhilian_enhanced.py -p 3 -g 5 -o zhilian_jobs.csv -y
```

| 参数 | 含义 |
| --- | --- |
| `-p`, `--pages` | 每个关键词与城市组合最多采集的页数。 |
| `-g`, `--groups` | 最多处理的关键词与城市组合数。 |
| `-o`, `--output` | 输出 CSV 路径。 |
| `--test` | 使用小范围数据验证流程。 |
| `--headless 0/1` | 控制是否显示浏览器窗口。 |
| `-y`, `--yes` | 跳过交互确认。 |
| `--no-dedup` | 关闭采集阶段的去重；默认开启。 |

Boss 直聘采集器的用法：

```bash
python boss_crawler.py -p 3 -g 5 -o boss_jobs.csv
```

它支持 `-p/--pages`、`-g/--groups`、`-o/--output`、`--test` 和 `--no-dedup`。页面展示机制可能导致薪资字段无法可靠取得；输出中不应把缺失薪资当作零值或真实薪资。

### 采集空气质量数据

```bash
python air_quality_crawler.py -o air_quality_data.csv -m overwrite
```

| 参数 | 含义 |
| --- | --- |
| `-o`, `--output` | 输出 CSV 路径，默认 `air_quality_data.csv`。 |
| `-m`, `--mode` | 保存方式：`append` 追加或 `overwrite` 覆盖。 |
| `-i`, `--interval` | 采集间隔（秒）；`0` 表示采集一次。 |
| `--test` | 仅打印数据预览，不写入文件。 |

### 整合数据

```bash
python standalone_integrator.py \
  --zhilian zhilian_jobs.csv \
  --boss boss_jobs.csv \
  --air air_quality_data.csv \
  -o integrated_data.csv \
  --excel
```

整合器会先合并招聘记录，再按城市聚合空气质量数据，并把 AQI、污染物浓度、空气质量等级和监测站数量附加到职位记录。默认开启跨源去重；若需要保留全部原始记录，可加入 `--no-dedup`。`--excel` 会额外导出 Excel 工作簿。

### 生成分析报告与图表

```bash
python data_analysis.py integrated_data.csv -o analysis_results
```

默认会在输出目录生成 `analysis_report.txt` 和图表。若只需要统计报告：

```bash
python data_analysis.py integrated_data.csv -o analysis_results --no-charts
```

## 数据格式与产物

招聘数据在清洗后使用以下核心字段：

| 字段 | 含义 |
| --- | --- |
| `position` | 职位名称 |
| `company` | 公司名称 |
| `salary` | 薪资文本；来源未提供时可能为空或为“面议” |
| `location` | 工作地点 |
| `experience` / `education` | 经验与学历要求 |
| `company_type` | 公司类型或标签（如来源提供） |
| `source` | 数据来源标识 |
| `city` / `keyword` | 城市与检索关键词 |
| `crawl_time` | 采集时间 |

整合后的 CSV 会增加 `aqi`、`pm25`、`pm10`、`co`、`no2`、`so2`、`o3`、`air_quality` 和 `station_count`。空气质量数据按城市聚合，因此这些值用于城市级观察，不代表某一职位地点在某一时刻的精确暴露水平。

默认生成的 CSV、Excel、图表目录和浏览器配置目录已在 `.gitignore` 中排除。请勿将原始数据、下载文件、日志、Cookie 或个人配置提交到仓库。

## 图形界面

不想逐条输入命令时，可以启动桌面界面：

```bash
python unified_gui.py
```

界面包含“智联招聘”“Boss直聘”“空气质量”“数据整合”和“数据分析”五个页签。先设置输出文件与采集范围，完成采集后再选择相应 CSV 进行整合或分析。采集任务在工作线程中运行，日志和进度会显示在窗口内。

## 合规与安全

使用前请确认你对目标数据拥有访问、处理和再分发权限，并遵守数据源的服务条款、`robots.txt`、访问频率要求、隐私规则及适用法律。

- 不要绕过登录、验证码、访问控制或反自动化机制。
- 不要采集、存储或发布与研究目的无关的个人信息。
- 控制请求频率；出现访问限制或异常时应停止任务，而不是反复重试。
- 仅在脱敏、授权和必要性明确的前提下共享导出数据。

本工具不会替代对数据来源、样本偏差、缺失值和城市匹配质量的人工核验。分析结论应说明数据范围、采集时间和处理规则。

## 常见问题

### 浏览器或驱动无法启动

确认已安装 Google Chrome，并重新执行依赖安装。网络受限时，WebDriver Manager 可能无法下载驱动；请先处理网络或驱动版本问题，再运行采集脚本。

### 整合器提示输入文件不存在

检查三个输入路径是否正确。整合器默认查找 `zhilian_massive_data.csv`、`boss_jobs.csv` 和 `air_quality_data.csv`，也可以通过 `--zhilian`、`--boss`、`--air` 显式指定。

### 城市没有关联到空气质量数据

这通常表示空气质量文件中没有对应城市，或站点名称无法解析为可匹配的城市。请检查空气质量 CSV 的站点名称和招聘数据中的 `city` 字段，并在报告中保留未匹配情况。

### Excel 导出失败

Excel 导出依赖 `openpyxl`。如需使用 `--excel`，请安装它：

```bash
pip install openpyxl
```

## 许可证

本项目采用 [MIT License](LICENSE)。
