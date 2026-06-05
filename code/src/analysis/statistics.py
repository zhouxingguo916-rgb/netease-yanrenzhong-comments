from __future__ import annotations

from collections import Counter

import pandas as pd


def _top_words_from_series(series: pd.Series, n: int = 80) -> list[tuple[str, int]]:
    counter: Counter[str] = Counter()
    for item in series.dropna():
        counter.update(str(item).split())
    return counter.most_common(n)


def _top_words(df: pd.DataFrame, n: int = 80) -> list[tuple[str, int]]:
    return _top_words_from_series(df["tokens"], n)


def _topic_summary(top_words: list[tuple[str, int]]) -> list[dict]:
    groups = {
        "情感与陪伴": {"喜欢", "爱", "想念", "温柔", "难过", "孤独", "陪伴", "快乐", "遗憾"},
        "回忆与青春": {"青春", "回忆", "以前", "后来", "故事", "夏天", "毕业", "时间", "曾经"},
        "歌曲与声音": {"声音", "歌词", "旋律", "好听", "唱歌", "歌曲", "循环", "耳机", "现场"},
        "关系与生活": {"朋友", "恋爱", "分手", "生活", "未来", "城市", "晚上", "睡觉", "晚安"},
    }
    word_counts = dict(top_words)
    summary = []
    for name, vocab in groups.items():
        matched = [(w, word_counts[w]) for w in vocab if w in word_counts]
        score = sum(count for _, count in matched)
        summary.append({"topic": name, "score": score, "keywords": "、".join(w for w, _ in sorted(matched, key=lambda x: x[1], reverse=True)[:8])})
    return sorted(summary, key=lambda x: x["score"], reverse=True)


def _song_profiles(df: pd.DataFrame) -> list[dict]:
    profiles = []
    for song_name, group in df.groupby("song_name"):
        words = _top_words(group, 8)
        profiles.append(
            {
                "song_name": song_name,
                "count": int(len(group)),
                "avg_sentiment": round(float(group["sentiment_score"].mean()), 3),
                "avg_likes": round(float(group["liked_count"].mean()), 2),
                "max_likes": int(group["liked_count"].max()),
                "avg_length": round(float(group["comment_length"].mean()), 2),
                "top_words": "、".join(word for word, _ in words),
            }
        )
    return sorted(profiles, key=lambda item: item["count"], reverse=True)


def _sentiment_examples(df: pd.DataFrame) -> dict:
    positive = df[df["sentiment_score"] >= 0.6].sort_values(["sentiment_score", "liked_count"], ascending=False).head(5)
    negative = df[df["sentiment_score"] <= 0.4].sort_values(["sentiment_score", "liked_count"], ascending=[True, False]).head(5)
    cols = ["song_name", "content", "liked_count", "sentiment_score", "sentiment_label"]
    return {
        "positive": positive[cols].to_dict(orient="records"),
        "negative": negative[cols].to_dict(orient="records"),
    }


def build_analysis(df: pd.DataFrame) -> dict:
    top_words = _top_words(df)
    song_counts = df.groupby("song_name").size().reset_index(name="评论数").sort_values("评论数", ascending=False)
    top_comments = df.sort_values("liked_count", ascending=False).head(30)[
        ["song_name", "content", "liked_count", "user_nickname", "comment_datetime", "sentiment_label"]
    ]
    sentiment_by_song = (
        df.groupby(["song_name", "sentiment_label"]).size().reset_index(name="count")
    )
    daily_sentiment = (
        df.groupby(["comment_date", "song_name"])["sentiment_score"].mean().reset_index(name="avg_sentiment")
    )
    hourly = df.groupby(["comment_hour"]).size().reset_index(name="count")
    active_users = (
        df.groupby("user_nickname")
        .agg(comment_count=("comment_id", "count"), avg_likes=("liked_count", "mean"))
        .reset_index()
        .sort_values(["comment_count", "avg_likes"], ascending=False)
        .head(12)
    )
    like_median = float(df["liked_count"].median()) if len(df) else 0.0
    like_threshold = 1.0 if like_median <= 0 and (df["liked_count"] > 0).any() else like_median
    high_like = df[df["liked_count"] >= like_threshold]
    normal_like = df[df["liked_count"] < like_threshold]
    if high_like.empty:
        high_like = df.sort_values("liked_count", ascending=False).head(max(1, len(df) // 4))
    if normal_like.empty:
        normal_like = df.sort_values("liked_count", ascending=True).head(max(1, len(df) // 2))
    preprocessing = {
        "raw_rows": int(len(df)),
        "processed_rows": int(len(df)),
        "removed_rows": 0,
        "stopwords": "assets/stopwords.txt 自定义停用词表",
        "min_length": 2,
    }
    return {
        "song_counts": song_counts,
        "top_comments": top_comments,
        "top_words": top_words,
        "high_like_words": _top_words(high_like, 80),
        "normal_like_words": _top_words(normal_like, 80),
        "sentiment_by_song": sentiment_by_song,
        "daily_sentiment": daily_sentiment,
        "hourly": hourly,
        "active_users": active_users,
        "topics": _topic_summary(top_words),
        "song_profiles": _song_profiles(df),
        "sentiment_examples": _sentiment_examples(df),
        "preprocessing": preprocessing,
        "like_median": like_threshold,
        "total_comments": int(len(df)),
        "song_total": int(df["song_name"].nunique()),
        "avg_sentiment": float(df["sentiment_score"].mean()) if len(df) else 0.0,
        "avg_length": float(df["comment_length"].mean()) if len(df) else 0.0,
        "max_likes": int(df["liked_count"].max()) if len(df) else 0,
        "date_min": str(df["comment_datetime"].min().date()) if len(df) else "",
        "date_max": str(df["comment_datetime"].max().date()) if len(df) else "",
    }
