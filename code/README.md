# 网易云音乐颜人中五首歌曲评论数据爬取与情感可视化分析

这是一个完整的 Python 数据分析项目，用于爬取颜人中五首歌曲的网易云音乐评论，完成数据清洗、中文分词、情感分析、主题归纳，并生成交互式 HTML 可视化报告。

## 功能

- 批量爬取五首歌曲评论
- 支持分页、限速、异常重试、断点续爬、去重保存
- 保存原始数据到 `data/raw`
- 保存清洗数据到 `data/processed`
- 生成评论数量、点赞 Top、时间分布、高频词、词云、情感分布、情感趋势、歌曲情感对比、主题归纳等交互式图表
- 使用 `pyecharts`、`plotly`、`jinja2` 输出 `reports/html/index.html`

## 目录结构

```text
.
├── README.md
├── requirements.txt
├── config.yaml
├── run_all.py
├── data/
│   ├── raw/
│   └── processed/
├── reports/
│   └── html/
├── src/
│   ├── crawler/
│   ├── processing/
│   ├── analysis/
│   ├── visualization/
│   └── utils/
├── templates/
└── assets/
```

## 安装

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## 配置

编辑 `config.yaml`：

- `songs`：默认写入五首颜人中歌曲名，`id` 可留空，程序会尝试自动搜索 songId。
- `crawl.target_comments_per_song`：正式爬取建议设为 `10000` 到 `30000`。
- `crawl.max_pages_per_song`：防止无限分页。
- `crawl.request_interval_seconds`：限速间隔，建议不要过低。
- `crawl.cookie`：默认留空。如公开接口受限，可填入你自己的网易云 Cookie。

## 一键运行

小样本测试：

```bash
python run_all.py --mode sample
```

正式运行：

```bash
python run_all.py --mode full
```

仅生成报告：

```bash
python run_all.py --skip-crawl
```

生成结果：

- 原始评论：`data/raw/comments_raw.csv`
- 清洗结果：`data/processed/comments_processed.csv`
- HTML 报告：`reports/html/index.html`

## 数据字段

原始数据字段：

- `song_name`
- `song_id`
- `comment_id`
- `content`
- `comment_time`
- `liked_count`
- `user_nickname`
- `user_id`

清洗后新增字段：

- `comment_datetime`
- `comment_date`
- `comment_hour`
- `comment_length`
- `tokens`
- `sentiment_score`
- `sentiment_label`

## 注意事项

- 本项目仅用于学习和课程展示，请遵守网站服务条款。
- 程序默认限速和重试，不建议高频请求。
- HTML 报告中不会展示完整用户 ID。
- 大体量原始数据不建议提交到 GitHub。

## GitHub 提交流程

```bash
git init
git add README.md requirements.txt config.yaml run_all.py src templates assets .gitignore
git commit -m "feat: add netease comments sentiment analysis project"
git branch -M main
git remote add origin https://github.com/<your-name>/<your-repo>.git
git push -u origin main
```

如果需要提交一小份样例数据，可先人工确认数据量和隐私字段，再添加 `data/sample/`。
