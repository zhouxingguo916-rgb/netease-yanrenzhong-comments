from __future__ import annotations

from collections import Counter
from pathlib import Path

import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import pandas as pd
import seaborn as sns
from wordcloud import WordCloud


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "submission" / "images"
FONT = "C:/Windows/Fonts/simhei.ttf"


def setup() -> pd.DataFrame:
    OUT.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid")
    plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei"]
    plt.rcParams["axes.unicode_minus"] = False
    return pd.read_csv(ROOT / "data" / "processed" / "comments_processed.csv", parse_dates=["comment_datetime"])


def savefig(name: str) -> None:
    plt.tight_layout()
    plt.savefig(OUT / name, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close()


def token_counter(series: pd.Series) -> Counter[str]:
    counter: Counter[str] = Counter()
    for item in series.dropna():
        counter.update(str(item).split())
    return counter


def chart_comment_length(df: pd.DataFrame) -> None:
    plt.figure(figsize=(10, 6))
    sns.histplot(data=df, x="comment_length", hue="song_name", bins=45, kde=True, alpha=.42)
    plt.title("评论长度分布：短句共鸣与长故事并存", fontsize=16)
    plt.xlabel("评论字数")
    plt.ylabel("评论数")
    savefig("comment_length_distribution.png")


def chart_song_counts(df: pd.DataFrame) -> None:
    counts = df.groupby("song_name").size().reset_index(name="count").sort_values("count", ascending=False)
    plt.figure(figsize=(9, 6))
    ax = sns.barplot(data=counts, x="song_name", y="count", palette="Spectral")
    for container in ax.containers:
        ax.bar_label(container, fmt="%d", padding=3)
    plt.title("五首歌曲有效评论数量对比", fontsize=16)
    plt.xlabel("")
    plt.ylabel("有效评论数")
    savefig("song_count_comparison.png")


def chart_likes(df: pd.DataFrame) -> None:
    data = df.copy()
    data["log_likes"] = np.log10(data["liked_count"].clip(lower=0) + 1)
    plt.figure(figsize=(10, 6))
    sns.boxplot(data=data, x="song_name", y="log_likes", palette="Set2")
    sns.stripplot(data=data.sample(min(len(data), 900), random_state=42), x="song_name", y="log_likes", color="#2b2b2b", alpha=.2, size=2)
    plt.title("点赞数分布：log10(点赞数+1)", fontsize=16)
    plt.xlabel("")
    plt.ylabel("log10(点赞数+1)")
    savefig("likes_distribution.png")


def chart_active_users(df: pd.DataFrame) -> None:
    users = (
        df.groupby("user_nickname")
        .agg(comment_count=("comment_id", "count"), avg_likes=("liked_count", "mean"))
        .reset_index()
        .sort_values(["comment_count", "avg_likes"], ascending=False)
        .head(12)
        .sort_values("comment_count")
    )
    plt.figure(figsize=(10, 7))
    sns.barplot(data=users, x="comment_count", y="user_nickname", hue="avg_likes", palette="YlOrRd", dodge=False)
    plt.title("高频用户 Top 12：评论次数与平均点赞", fontsize=16)
    plt.xlabel("评论次数")
    plt.ylabel("")
    plt.legend(title="平均点赞", loc="lower right")
    savefig("active_users_top12.png")


def chart_liked_top(df: pd.DataFrame) -> None:
    top = df.sort_values("liked_count", ascending=False).head(10).copy()
    top["short_content"] = top["content"].astype(str).str.slice(0, 24) + "..."
    top = top.sort_values("liked_count")
    plt.figure(figsize=(11, 7))
    sns.barplot(data=top, x="liked_count", y="short_content", hue="song_name", dodge=False, palette="Set2")
    plt.title("点赞数 Top 10 评论", fontsize=16)
    plt.xlabel("点赞数")
    plt.ylabel("")
    plt.legend(title="歌曲")
    savefig("liked_top10_comments.png")


def chart_timeline(df: pd.DataFrame) -> None:
    daily = df.groupby([df["comment_datetime"].dt.date, "song_name"]).size().reset_index(name="count")
    daily.columns = ["date", "song_name", "count"]
    plt.figure(figsize=(12, 6))
    sns.lineplot(data=daily, x="date", y="count", hue="song_name", marker="o")
    plt.title("评论时间序列：五首歌的热度波峰", fontsize=16)
    plt.xlabel("日期")
    plt.ylabel("评论数")
    plt.xticks(rotation=30)
    savefig("comment_timeline.png")


def chart_hour_heatmap(df: pd.DataFrame) -> None:
    pivot = df.pivot_table(index="song_name", columns="comment_hour", values="comment_id", aggfunc="count", fill_value=0)
    plt.figure(figsize=(12, 5))
    sns.heatmap(pivot, cmap="YlOrRd", linewidths=.4, linecolor="white")
    plt.title("歌曲 x 小时热力图", fontsize=16)
    plt.xlabel("小时")
    plt.ylabel("")
    savefig("hour_song_heatmap.png")


def chart_sentiment_by_song(df: pd.DataFrame) -> None:
    counts = df.groupby(["song_name", "sentiment_label"]).size().reset_index(name="count")
    plt.figure(figsize=(10, 6))
    sns.barplot(data=counts, x="song_name", y="count", hue="sentiment_label", palette={"正向": "#54a24b", "中性": "#f2b701", "负向": "#e45756"})
    plt.title("不同歌曲情感类别对比", fontsize=16)
    plt.xlabel("")
    plt.ylabel("评论数")
    plt.legend(title="情感类别")
    savefig("sentiment_by_song.png")


def chart_top_words(df: pd.DataFrame) -> None:
    top = pd.DataFrame(token_counter(df["tokens"]).most_common(30), columns=["word", "count"]).sort_values("count")
    plt.figure(figsize=(9, 10))
    sns.barplot(data=top, x="count", y="word", palette="rocket")
    plt.title("Top 30 高频词", fontsize=16)
    plt.xlabel("词频")
    plt.ylabel("")
    savefig("top30_words.png")


def chart_song_wordclouds(df: pd.DataFrame) -> None:
    for song_name, group in df.groupby("song_name"):
        safe = {
            "晚安": "song_wordcloud_wanan.png",
            "嗜好": "song_wordcloud_shihao.png",
            "夏夜最后的烟火": "song_wordcloud_xiaye.png",
            "好喜欢你": "song_wordcloud_haoxihuan.png",
            "有些": "song_wordcloud_youxie.png",
        }.get(song_name, f"song_wordcloud_{song_name}.png")
        wc = WordCloud(font_path=FONT, width=1000, height=700, background_color="white", colormap="viridis", max_words=100)
        wc.generate_from_frequencies(token_counter(group["tokens"]))
        wc.to_file(OUT / safe)


def chart_wordclouds(df: pd.DataFrame) -> None:
    counter = token_counter(df["tokens"])
    wc = WordCloud(font_path=FONT, width=1200, height=800, background_color="white", colormap="magma", max_words=160)
    wc.generate_from_frequencies(counter)
    wc.to_file(OUT / "wordcloud_all.png")

    threshold = max(1, df["liked_count"].median())
    high = df[df["liked_count"] >= threshold]
    normal = df[df["liked_count"] < threshold]
    for name, subset, cmap in [
        ("wordcloud_highlikes.png", high, "YlOrRd"),
        ("wordcloud_normal.png", normal, "PuBuGn"),
    ]:
        freqs = token_counter(subset["tokens"])
        wc = WordCloud(font_path=FONT, width=1200, height=800, background_color="white", colormap=cmap, max_words=160)
        wc.generate_from_frequencies(freqs)
        wc.to_file(OUT / name)


def chart_sentiment(df: pd.DataFrame) -> None:
    counts = df["sentiment_label"].value_counts()
    colors = ["#54a24b" if x == "正向" else "#f2b701" if x == "中性" else "#e45756" for x in counts.index]
    plt.figure(figsize=(7, 7))
    wedges, texts, autotexts = plt.pie(counts.values, labels=counts.index, autopct="%1.1f%%", startangle=90, colors=colors, pctdistance=.78)
    centre = plt.Circle((0, 0), .48, fc="white")
    plt.gca().add_artist(centre)
    plt.title("整体情感倾向分布", fontsize=16)
    savefig("sentiment_pie.png")

    daily = df.groupby([df["comment_datetime"].dt.date, "song_name"])["sentiment_score"].mean().reset_index()
    daily.columns = ["date", "song_name", "avg_sentiment"]
    plt.figure(figsize=(12, 6))
    sns.lineplot(data=daily, x="date", y="avg_sentiment", hue="song_name", marker="o")
    plt.axhline(.6, color="#54a24b", linestyle="--", linewidth=1)
    plt.axhline(.4, color="#e45756", linestyle="--", linewidth=1)
    plt.ylim(0, 1)
    plt.title("情感随时间变化趋势", fontsize=16)
    plt.xlabel("日期")
    plt.ylabel("平均情感分")
    plt.xticks(rotation=30)
    savefig("sentiment_timeline.png")

    sample = df.sample(min(len(df), 2200), random_state=42).copy()
    sample["log_likes"] = np.log10(sample["liked_count"].clip(lower=0) + 1)
    plt.figure(figsize=(12, 6))
    sns.scatterplot(data=sample, x="comment_datetime", y="sentiment_score", hue="song_name", size="log_likes", alpha=.55, sizes=(12, 120))
    plt.axhline(.6, color="#54a24b", linestyle="--", linewidth=1)
    plt.axhline(.4, color="#e45756", linestyle="--", linewidth=1)
    plt.title("情感分与点赞数关系", fontsize=16)
    plt.xlabel("评论时间")
    plt.ylabel("情感分")
    plt.xticks(rotation=30)
    savefig("sentiment_vs_likes.png")


def chart_radar(df: pd.DataFrame) -> None:
    grouped = df.groupby("song_name").agg(
        count=("comment_id", "count"),
        avg_sentiment=("sentiment_score", "mean"),
        avg_likes=("liked_count", "mean"),
        avg_length=("comment_length", "mean"),
        max_likes=("liked_count", "max"),
    )
    norm = grouped / grouped.max()
    labels = ["评论规模", "平均情感", "平均点赞", "平均长度", "最高点赞"]
    angles = np.linspace(0, 2 * np.pi, len(labels), endpoint=False).tolist()
    angles += angles[:1]
    plt.figure(figsize=(8, 8))
    ax = plt.subplot(111, polar=True)
    for song, row in norm.iterrows():
        values = row.tolist() + row.tolist()[:1]
        ax.plot(angles, values, linewidth=2, label=song)
        ax.fill(angles, values, alpha=.08)
    ax.set_thetagrids(np.degrees(angles[:-1]), labels)
    ax.set_ylim(0, 1)
    plt.title("五首歌评论画像雷达图", fontsize=16)
    plt.legend(loc="upper right", bbox_to_anchor=(1.28, 1.12))
    savefig("song_radar.png")


def chart_network(df: pd.DataFrame) -> None:
    graph = nx.Graph()
    for song, group in df.groupby("song_name"):
        graph.add_node(f"歌曲：{song}", kind="song", size=len(group))
        for word, count in token_counter(group["tokens"]).most_common(10):
            graph.add_node(word, kind="word", size=count)
            graph.add_edge(f"歌曲：{song}", word, weight=count)
    plt.figure(figsize=(12, 9))
    pos = nx.spring_layout(graph, seed=42, k=.75)
    colors = ["#d84c3f" if graph.nodes[n]["kind"] == "song" else "#2f6f8f" for n in graph.nodes]
    sizes = [260 + min(graph.nodes[n]["size"] * 5, 1200) for n in graph.nodes]
    nx.draw_networkx_edges(graph, pos, alpha=.25, width=.9)
    nx.draw_networkx_nodes(graph, pos, node_color=colors, node_size=sizes, alpha=.86)
    nx.draw_networkx_labels(graph, pos, font_family="SimHei", font_size=10)
    plt.title("歌曲-关键词关系网络图", fontsize=16)
    plt.axis("off")
    savefig("advanced_analysis.png")


def main() -> None:
    df = setup()
    chart_song_counts(df)
    chart_comment_length(df)
    chart_likes(df)
    chart_active_users(df)
    chart_liked_top(df)
    chart_timeline(df)
    chart_hour_heatmap(df)
    chart_sentiment_by_song(df)
    chart_top_words(df)
    chart_song_wordclouds(df)
    chart_wordclouds(df)
    chart_sentiment(df)
    chart_radar(df)
    chart_network(df)
    print(f"saved images to {OUT}")


if __name__ == "__main__":
    main()
