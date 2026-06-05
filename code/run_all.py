from __future__ import annotations

import argparse
from pathlib import Path

import yaml

from src.analysis.statistics import build_analysis
from src.crawler.comments_spider import CommentsSpider
from src.processing.clean import clean_comments
from src.processing.segment import add_tokens
from src.processing.sentiment import add_sentiment
from src.utils.logger import get_logger
from src.visualization.report import build_report


def load_config(path: str = "config.yaml") -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def ensure_dirs(config: dict) -> None:
    for key in ("raw_csv", "processed_csv", "checkpoint_json", "report_html"):
        Path(config["paths"][key]).parent.mkdir(parents=True, exist_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="网易云音乐评论爬取与情感可视化分析")
    parser.add_argument("--config", default="config.yaml", help="配置文件路径")
    parser.add_argument("--mode", choices=["sample", "full"], default="sample", help="sample 为小样本测试，full 为正式爬取")
    parser.add_argument("--skip-crawl", action="store_true", help="跳过爬虫，直接使用已有 raw 数据生成分析报告")
    args = parser.parse_args()

    config = load_config(args.config)
    ensure_dirs(config)
    logger = get_logger()

    target = (
        config["crawl"]["sample_comments_per_song"]
        if args.mode == "sample"
        else config["crawl"]["target_comments_per_song"]
    )

    if not args.skip_crawl:
        logger.info("开始爬取评论，模式=%s，每首目标=%s", args.mode, target)
        spider = CommentsSpider(config)
        spider.run(target_comments_per_song=target)
    else:
        logger.info("跳过爬虫，使用已有原始数据")

    logger.info("开始清洗数据")
    cleaned = clean_comments(config["paths"]["raw_csv"])
    cleaned = add_tokens(cleaned, config["paths"]["stopwords"])
    cleaned = add_sentiment(cleaned)
    processed_path = Path(config["paths"]["processed_csv"])
    cleaned.to_csv(processed_path, index=False, encoding="utf-8-sig")
    logger.info("清洗数据已保存：%s", processed_path)

    logger.info("开始构建统计分析与 HTML 报告")
    analysis = build_analysis(cleaned)
    build_report(config, cleaned, analysis)
    logger.info("报告已生成：%s", config["paths"]["report_html"])


if __name__ == "__main__":
    main()
