from __future__ import annotations

import shutil
from pathlib import Path

import pandas as pd
from jinja2 import Environment, FileSystemLoader, select_autoescape

from src.visualization.charts import build_charts


def _analysis_text(df: pd.DataFrame, analysis: dict) -> dict:
    most_discussed = analysis["song_counts"].iloc[0].to_dict() if len(analysis["song_counts"]) else {"song_name": "", "评论数": 0}
    sentiment = analysis["avg_sentiment"]
    if sentiment >= 0.6:
        sentiment_text = "整体评论情绪偏正向，用户更集中表达喜欢、共鸣和陪伴感。"
    elif sentiment <= 0.4:
        sentiment_text = "整体评论情绪偏负向，评论中可能包含较多遗憾、失落或回忆性表达。"
    else:
        sentiment_text = "整体评论情绪较为均衡，正向共鸣和中性叙述并存。"
    return {
        "most_discussed": most_discussed,
        "sentiment_text": sentiment_text,
        "top_words": "、".join(word for word, _ in analysis["top_words"][:12]),
        "long_report": _long_report(df, analysis, sentiment_text),
    }


def _long_report(df: pd.DataFrame, analysis: dict, sentiment_text: str) -> str:
    song_names = "、".join(analysis["song_counts"]["song_name"].tolist())
    top_words = "、".join(word for word, _ in analysis["top_words"][:10])
    most_active_hour = int(analysis["hourly"].sort_values("count", ascending=False).iloc[0]["comment_hour"]) if len(analysis["hourly"]) else 0
    like_median = analysis.get("like_median", 0)
    return (
        f"本次小样本实验选择颜人中的五首代表歌曲：{song_names}，共获得 {analysis['total_comments']} 条有效评论，"
        f"评论时间覆盖 {analysis['date_min']} 至 {analysis['date_max']}。数据预处理阶段完成评论 ID 去重、空文本过滤、"
        f"时间戳转换、评论长度统计、jieba 中文分词、停用词过滤和 SnowNLP 情感评分。整体来看，评论区不是单纯的歌曲评价区，"
        f"更像是听众把个人经历投射到歌曲里的情绪档案馆。高频词包括 {top_words}，说明用户表达经常围绕夜晚、喜欢、回忆、"
        f"遗憾、声音与陪伴展开。{sentiment_text} 评论最活跃的小时段约为 {most_active_hour} 点，这与网易云音乐评论区常见的"
        f"夜间倾诉场景相吻合。点赞数呈明显长尾分布，中位数约为 {like_median:.0f}，少数高赞评论往往不是简单夸歌，"
        f"而是以更完整的故事、强烈的情绪或一句能被大量听众代入的话获得共鸣。五首歌曲之间也存在差异：有的作品更像温柔的晚安，"
        f"有的更接近失恋后的自我陈述，有的则把夏夜、烟火与回忆连接起来。局限性在于当前为 1000 条小样本，且 SnowNLP 对歌词式、"
        f"反讽式、极短评论的判断可能存在误差；如果继续扩展，可爬取 1 万至 3 万条评论并加入 LDA 主题模型、评论回复网络和歌曲发布时间节点。"
    )


def _copy_report_assets(config: dict) -> None:
    report_path = Path(config["paths"]["report_html"])
    target = report_path.parent / "assets" / "images"
    target.mkdir(parents=True, exist_ok=True)
    image_paths = [song.get("image") for song in config["songs"]]
    image_paths.append(config.get("artist_profile", {}).get("image"))
    for item in image_paths:
        if not item:
            continue
        src = Path(item)
        if src.exists():
            shutil.copy2(src, target / src.name)


def _song_cards(config: dict, df: pd.DataFrame, analysis: dict, charts: dict) -> list[dict]:
    profiles = {item["song_name"]: item for item in analysis["song_profiles"]}
    cards = []
    for idx, song in enumerate(config["songs"]):
        profile = profiles.get(song["name"], {})
        image_name = Path(song.get("image", "")).name
        cards.append(
            {
                "name": song["name"],
                "modal_id": f"song-modal-{idx}",
                "id": song["id"],
                "image": f"assets/images/{image_name}",
                "count": profile.get("count", 0),
                "avg_sentiment": profile.get("avg_sentiment", 0),
                "avg_likes": profile.get("avg_likes", 0),
                "top_words": profile.get("top_words", ""),
                "charts": charts.get("per_song", {}).get(song["name"], {}),
            }
        )
    return cards


def build_report(config: dict, df: pd.DataFrame, analysis: dict) -> None:
    _copy_report_assets(config)
    charts = build_charts(df, analysis)
    env = Environment(
        loader=FileSystemLoader("templates"),
        autoescape=select_autoescape(["html", "xml"]),
    )
    template = env.get_template("report.html.j2")
    top_comments = analysis["top_comments"].copy()
    top_comments["comment_datetime"] = top_comments["comment_datetime"].astype(str)
    sentiment_counts = df["sentiment_label"].value_counts().reset_index()
    sentiment_counts.columns = ["label", "count"]
    sentiment_counts["ratio"] = (sentiment_counts["count"] / len(df) * 100).round(2)
    top_words_table = [
        {"rank": idx + 1, "word": word, "count": count}
        for idx, (word, count) in enumerate(analysis["top_words"][:30])
    ]
    html = template.render(
        config=config,
        analysis=analysis,
        narrative=_analysis_text(df, analysis),
        charts=charts,
        top_comments=top_comments.to_dict(orient="records"),
        song_cards=_song_cards(config, df, analysis, charts),
        topics=analysis["topics"],
        sentiment_counts=sentiment_counts.to_dict(orient="records"),
        top_words_table=top_words_table,
        sentiment_examples=analysis["sentiment_examples"],
        artist_image=f"assets/images/{Path(config['artist_profile']['image']).name}",
    )
    output = Path(config["paths"]["report_html"])
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(html, encoding="utf-8")
