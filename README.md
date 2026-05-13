# 简历解析工具 (Resume Parser)

基于千问大模型的PDF简历解析工具，批量提取简历中的结构化信息并汇总到Excel。

## 功能

- 支持文本型PDF和图片型PDF（自动降级为视觉模型解析）
- 自动识别单个PDF中的多份简历，支持多页简历合并
- 批量并发处理，3个Worker同时工作
- CLI命令行 + GUI图形界面双模式
- 解析失败自动重试（3次指数退避），异常简历不阻塞批量处理
- 完整的日志记录和进度展示

## 解析字段

| 分类 | 字段 |
|------|------|
| 基本信息 | 姓名、性别、年龄、籍贯、电话、邮箱 |
| 第一学历 | 学历、学校、专业 |
| 最高学历 | 学历、学校、专业、毕业时间、学校性质 |
| 其他 | 研究课题、工作经历概括、是否为简历首页 |

## 环境要求

- Python 3.11+
- conda
- 千问API Key（[DashScope](https://dashscope.aliyun.com/) 申请）

## 安装

```bash
# 克隆项目
git clone <repo-url>
cd ResumeExtract_New

# 创建conda环境
conda env create -f environment.yml
conda activate resume-parser

# 设置API Key
set QWEN_API_KEY=your-api-key-here        # Windows
# export QWEN_API_KEY=your-api-key-here   # Linux/Mac

# 国内用户可使用阿里云镜像加速安装
# pip install --index-url https://mirrors.aliyun.com/pypi/simple -r requirements.txt
```

## 使用

### CLI模式

```bash
python -m src.main --input ./Test/TestData --output result.xlsx
```

### GUI模式

```bash
python -m src.main
```

## 输出

Excel文件包含每个解析字段的独立列，失败行以黄色底色标记并附错误信息。

## 运行测试

```bash
pytest tests/ -v

# 跳过需要API Key的集成测试
pytest tests/ -v --ignore=tests/test_integration.py
```

## 项目结构

```
src/
├── models.py           # Resume数据模型
├── pdf_parser.py       # PDF混合解析（文本+图片降级）
├── api_client.py       # 千问API客户端（重试+响应解析）
├── excel_exporter.py   # Excel汇总导出
├── controller.py       # 主控制器（并发编排）
└── main.py             # CLI + GUI入口
tests/
├── test_models.py      # 数据模型测试
├── test_pdf_parser.py  # PDF解析测试
├── test_api_client.py  # API客户端测试（Mock）
├── test_excel_exporter.py  # Excel导出测试
├── test_controller.py  # 控制器测试
└── test_integration.py # 集成测试（需API Key）
Test/
└── TestData/           # 测试用PDF简历
```

## 技术栈

- Python 3.11
- PyMuPDF（PDF解析）
- openpyxl（Excel生成）
- tkinter（GUI）
- Qwen API (qwen-plus / qwen-vl-plus)
- pytest
