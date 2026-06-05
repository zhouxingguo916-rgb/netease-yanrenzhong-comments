from __future__ import annotations

from collections import Counter

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pyecharts import options as opts
from pyecharts.charts import Bar, Graph, Pie, WordCloud
from pyecharts.globals import ThemeType


PLOTLY_CONFIG = {"displaylogo": False, "responsive": True}
PALETTE = ["#e45756", "#4c78a8", "#f2b701", "#54a24b", "#b279a2", "#ff9da6"]
SENTIMENT_COLORS = {"正向": "#54a24b", "中性": "#f2b701", "负向": "#e45756"}


def _plotly_html(fig) -> str:
    fig.update_layout(
        template="simple_white",
        font={"family": "Microsoft YaHei, SimHei, Arial"},
        margin={"l": 40, "r": 24, "t": 56, "b": 40},
        hovermode="closest",
        colorway=PALETTE,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        title={"x": 0.02, "xanchor": "left"},
    )
    return fig.to_html(full_html=False, include_plotlyjs=False, config=PLOTLY_CONFIG)


def _bar_item(value: float, color: str) -> dict:
    return {
        "value": value,
        "itemStyle": {
            "color": color,
            "borderRadius": [10, 10, 4, 4],
            "shadowBlur": 10,
            "shadowColor": "rgba(39, 31, 23, .18)",
            "shadowOffsetY": 5,
        },
        "emphasis": {
            "scale": True,
            "itemStyle": {
                "shadowBlur": 24,
                "shadowColor": "rgba(216, 76, 63, .42)",
                "shadowOffsetY": 10,
            },
        },
    }


def _rounded_bar(
    labels: list[str],
    values: list[float],
    title: str,
    x_name: str = "",
    y_name: str = "",
    horizontal: bool = False,
    height: str = "440px",
) -> str:
    colors = [PALETTE[idx % len(PALETTE)] for idx in range(len(values))]
    chart = Bar(init_opts=opts.InitOpts(theme=ThemeType.LIGHT, width="100%", height=height))
    data = [_bar_item(value, colors[idx]) for idx, value in enumerate(values)]
    if horizontal:
        chart.add_xaxis(labels).add_yaxis("", data, bar_width=16, category_gap="36%").reversal_axis()
    else:
        chart.add_xaxis(labels).add_yaxis("", data, bar_width=34, category_gap="38%")
    chart.set_global_opts(
        title_opts=opts.TitleOpts(title=title, pos_left="2%"),
        legend_opts=opts.LegendOpts(is_show=False),
        tooltip_opts=opts.TooltipOpts(trigger="axis", axis_pointer_type="shadow"),
        xaxis_opts=opts.AxisOpts(name=x_name, axislabel_opts=opts.LabelOpts(rotate=0)),
        yaxis_opts=opts.AxisOpts(name=y_name, splitline_opts=opts.SplitLineOpts(is_show=True)),
        datazoom_opts=[opts.DataZoomOpts(type_="inside")],
    )
    chart.set_series_opts(
        label_opts=opts.LabelOpts(is_show=True, position="top" if not horizontal else "right"),
        emphasis_opts=opts.EmphasisOpts(
            is_scale=True,
            itemstyle_opts={"shadowBlur": 24, "shadowColor": "rgba(216,76,63,.45)"},
        ),
    )
    return chart.render_embed()


def _top_words_from_df(df: pd.DataFrame, n: int = 40) -> list[tuple[str, int]]:
    counter: Counter[str] = Counter()
    for item in df["tokens"].dropna():
        counter.update(str(item).split())
    return counter.most_common(n)


def song_count_chart(song_counts: pd.DataFrame) -> str:
    return _rounded_bar(
        song_counts["song_name"].tolist(),
        song_counts["评论数"].astype(int).tolist(),
        "五首歌曲评论数量对比",
        y_name="评论数",
    )


def liked_top_chart(top_comments: pd.DataFrame) -> str:
    data = top_comments.head(12).copy()
    data["short_content"] = data["content"].astype(str).str.slice(0, 24) + "..."
    return _rounded_bar(
        data.sort_values("liked_count")["short_content"].tolist(),
        data.sort_values("liked_count")["liked_count"].astype(int).tolist(),
        "评论点赞数 Top 评论",
        x_name="点赞数",
        horizontal=True,
        height="520px",
    )


def hourly_chart(hourly: pd.DataFrame) -> str:
    fig = px.area(hourly, x="comment_hour", y="count", markers=True, title="评论发布时间小时分布")
    fig.update_xaxes(dtick=1, title="小时")
    fig.update_yaxes(title="评论数")
    return _plotly_html(fig)


def word_frequency_chart(top_words: list[tuple[str, int]]) -> str:
    data = pd.DataFrame(top_words[:30], columns=["word", "count"]).sort_values("count")
    return _rounded_bar(
        data["word"].tolist(),
        data["count"].astype(int).tolist(),
        "高频词 Top 30",
        x_name="词频",
        horizontal=True,
        height="560px",
    )


def wordcloud_chart(top_words: list[tuple[str, int]], title: str = "评论词云图") -> str:
    chart = (
        WordCloud(init_opts=opts.InitOpts(theme=ThemeType.LIGHT, width="100%", height="460px"))
        .add("", top_words[:120], word_size_range=[14, 72], shape="diamond")
        .set_global_opts(
            title_opts=opts.TitleOpts(title=title, pos_left="2%"),
            tooltip_opts=opts.TooltipOpts(is_show=True),
        )
    )
    return chart.render_embed()


def sentiment_distribution_chart(df: pd.DataFrame, title: str = "整体情感倾向玫瑰图") -> str:
    counts = df["sentiment_label"].value_counts().reset_index()
    counts.columns = ["sentiment_label", "count"]
    pairs = [(row["sentiment_label"], int(row["count"])) for _, row in counts.iterrows()]
    chart = (
        Pie(init_opts=opts.InitOpts(theme=ThemeType.LIGHT, width="100%", height="440px"))
        .add(
            "",
            pairs,
            radius=["22%", "72%"],
            center=["50%", "54%"],
            rosetype="radius",
            selected_mode="single",
            selected_offset=18,
            itemstyle_opts=opts.ItemStyleOpts(border_radius=8, border_color="#fffaf2", border_width=2),
            emphasis_opts=opts.EmphasisOpts(
                is_scale=True,
                itemstyle_opts={"shadowBlur": 26, "shadowColor": "rgba(216,76,63,.38)"},
            ),
        )
        .set_colors([SENTIMENT_COLORS.get(name, "#4c78a8") for name, _ in pairs])
        .set_global_opts(
            title_opts=opts.TitleOpts(title=title, pos_left="2%"),
            legend_opts=opts.LegendOpts(orient="vertical", pos_right="5%", pos_top="20%"),
            tooltip_opts=opts.TooltipOpts(trigger="item", formatter="{b}: {c} ({d}%)"),
        )
        .set_series_opts(label_opts=opts.LabelOpts(formatter="{b}\n{d}%"))
    )
    return chart.render_embed()


def sentiment_trend_chart(daily_sentiment: pd.DataFrame) -> str:
    fig = px.line(
        daily_sentiment,
        x="comment_date",
        y="avg_sentiment",
        color="song_name",
        markers=True,
        title="情感随时间变化",
        color_discrete_sequence=PALETTE,
    )
    fig.add_hline(y=0.6, line_dash="dot", line_color="#54a24b", annotation_text="正向阈值")
    fig.add_hline(y=0.4, line_dash="dot", line_color="#e45756", annotation_text="负向阈值")
    fig.update_yaxes(range=[0, 1], title="平均情感分")
    fig.update_xaxes(title="日期")
    return _plotly_html(fig)


def sentiment_by_song_chart(sentiment_by_song: pd.DataFrame) -> str:
    pivot = sentiment_by_song.pivot_table(index="song_name", columns="sentiment_label", values="count", fill_value=0)
    labels = pivot.index.tolist()
    chart = Bar(init_opts=opts.InitOpts(theme=ThemeType.LIGHT, width="100%", height="440px"))
    chart.add_xaxis(labels)
    for label in ["正向", "中性", "负向"]:
        if label in pivot.columns:
            chart.add_yaxis(
                label,
                pivot[label].astype(int).tolist(),
                bar_width=18,
                itemstyle_opts=opts.ItemStyleOpts(
                    color=SENTIMENT_COLORS[label],
                    border_radius=8,
                    opacity=.88,
                ),
                emphasis_opts=opts.EmphasisOpts(
                    is_scale=True,
                    itemstyle_opts={"shadowBlur": 20, "shadowColor": "rgba(22,24,29,.28)"},
                ),
            )
    chart.set_global_opts(
        title_opts=opts.TitleOpts(title="不同歌曲情感对比", pos_left="2%"),
        tooltip_opts=opts.TooltipOpts(trigger="axis", axis_pointer_type="shadow"),
        yaxis_opts=opts.AxisOpts(name="评论数"),
        xaxis_opts=opts.AxisOpts(axislabel_opts=opts.LabelOpts(rotate=0)),
    )
    chart.set_series_opts(label_opts=opts.LabelOpts(is_show=False))
    return chart.render_embed()


def topic_chart(topics: list[dict]) -> str:
    data = pd.DataFrame(topics)
    if data.empty:
        return _plotly_html(go.Figure().update_layout(title="评论主题归纳"))
    return _rounded_bar(
        data.sort_values("score")["topic"].tolist(),
        data.sort_values("score")["score"].astype(int).tolist(),
        "评论主题归纳",
        x_name="主题关键词命中数",
        horizontal=True,
    )


def comment_length_chart(df: pd.DataFrame, title: str = "评论长度分布：短句共鸣与长故事并存") -> str:
    fig = px.histogram(
        df,
        x="comment_length",
        color="song_name" if df["song_name"].nunique() > 1 else None,
        nbins=45,
        marginal="box",
        opacity=0.76,
        title=title,
        color_discrete_sequence=PALETTE,
    )
    fig.update_xaxes(title="评论字数")
    fig.update_yaxes(title="评论数")
    return _plotly_html(fig)


def likes_distribution_chart(df: pd.DataFrame, title: str = "点赞数分布：用 log10(点赞数+1) 观察长尾") -> str:
    data = df.copy()
    data["log_likes"] = np.log10(data["liked_count"].clip(lower=0) + 1)
    fig = px.box(
        data,
        x="song_name" if data["song_name"].nunique() > 1 else "sentiment_label",
        y="log_likes",
        color="song_name" if data["song_name"].nunique() > 1 else "sentiment_label",
        points="outliers",
        title=title,
        hover_data=["content", "liked_count"],
        color_discrete_sequence=PALETTE,
    )
    fig.update_layout(showlegend=False, xaxis_title="", yaxis_title="log10(点赞数+1)")
    return _plotly_html(fig)


def active_users_chart(active_users: pd.DataFrame) -> str:
    data = active_users.copy().sort_values("comment_count")
    return _rounded_bar(
        data["user_nickname"].astype(str).tolist(),
        data["comment_count"].astype(int).tolist(),
        "高频用户 Top 12：评论次数与平均点赞",
        x_name="评论次数",
        horizontal=True,
        height="480px",
    )


def comment_timeline_chart(df: pd.DataFrame) -> str:
    daily = df.groupby(["comment_date", "song_name"]).size().reset_index(name="count")
    fig = px.area(
        daily,
        x="comment_date",
        y="count",
        color="song_name",
        title="评论时间序列：五首歌的热度波峰",
        color_discrete_sequence=PALETTE,
    )
    fig.update_layout(xaxis_title="日期", yaxis_title="评论数")
    return _plotly_html(fig)


def hour_song_heatmap(df: pd.DataFrame) -> str:
    pivot = df.pivot_table(index="song_name", columns="comment_hour", values="comment_id", aggfunc="count", fill_value=0)
    fig = go.Figure(
        data=go.Heatmap(
            z=pivot.values,
            x=pivot.columns,
            y=pivot.index,
            colorscale=[[0, "#fffaf2"], [0.45, "#8ecae6"], [1, "#d84c3f"]],
            hovertemplate="歌曲=%{y}<br>小时=%{x}<br>评论数=%{z}<extra></extra>",
        )
    )
    fig.update_layout(title="歌曲 x 小时热力图：夜晚情绪在何时被写下", xaxis_title="小时", yaxis_title="")
    return _plotly_html(fig)


def sentiment_likes_scatter(df: pd.DataFrame, title: str = "情感-时间-点赞散点：每个点都是一条评论") -> str:
    data = df.copy()
    if len(data) > 5000:
        data = data.sample(5000, random_state=42)
    data["like_size"] = np.log10(data["liked_count"].clip(lower=0) + 1) + 4
    fig = px.scatter(
        data,
        x="comment_datetime",
        y="sentiment_score",
        color="song_name" if data["song_name"].nunique() > 1 else "sentiment_label",
        size="like_size",
        hover_data={"content": True, "liked_count": True, "like_size": False, "sentiment_label": True},
        title=title,
        color_discrete_sequence=PALETTE,
    )
    fig.add_hline(y=0.6, line_dash="dot", line_color="#54a24b")
    fig.add_hline(y=0.4, line_dash="dot", line_color="#e45756")
    fig.update_yaxes(range=[0, 1], title="情感分")
    fig.update_xaxes(title="评论时间")
    return _plotly_html(fig)


def song_radar_chart(song_profiles: list[dict]) -> str:
    data = pd.DataFrame(song_profiles)
    if data.empty:
        return _plotly_html(go.Figure())
    metrics = ["count", "avg_sentiment", "avg_likes", "avg_length", "max_likes"]
    labels = ["评论规模", "平均情感", "平均点赞", "平均长度", "最高点赞"]
    norm = data[metrics].copy()
    for col in metrics:
        max_value = norm[col].max()
        norm[col] = 0 if max_value == 0 else norm[col] / max_value

    fig = go.Figure()
    for idx, row in data.iterrows():
        values = norm.loc[idx, metrics].tolist()
        fig.add_trace(
            go.Scatterpolar(
                r=values + values[:1],
                theta=labels + labels[:1],
                fill="toself",
                name=row["song_name"],
                hovertemplate="%{theta}: %{r:.2f}<extra></extra>",
            )
        )
    fig.update_layout(title="五首歌评论画像雷达图", polar={"radialaxis": {"visible": True, "range": [0, 1]}})
    return _plotly_html(fig)


def keyword_network_chart(df: pd.DataFrame) -> str:
    nodes = []
    links = []
    categories = [{"name": "歌曲"}, {"name": "关键词"}, {"name": "情感"}]
    seen = set()

    for song_name, group in df.groupby("song_name"):
        song_node = f"歌曲：{song_name}"
        nodes.append({"name": song_node, "symbolSize": 52, "category": 0, "value": len(group)})
        seen.add(song_node)
        for word, count in _top_words_from_df(group, 14):
            if word not in seen:
                nodes.append({"name": word, "symbolSize": min(42, 14 + count * 1.8), "category": 1, "value": count})
                seen.add(word)
            links.append({"source": song_node, "target": word, "value": count})

    for label, count in df["sentiment_label"].value_counts().items():
        node = f"情感：{label}"
        nodes.append({"name": node, "symbolSize": 38, "category": 2, "value": int(count)})
        for song_name in df["song_name"].unique():
            song_df = df[(df["song_name"] == song_name) & (df["sentiment_label"] == label)]
            if len(song_df):
                links.append({"source": f"歌曲：{song_name}", "target": node, "value": int(len(song_df))})

    chart = (
        Graph(init_opts=opts.InitOpts(theme=ThemeType.LIGHT, width="100%", height="640px"))
        .add(
            "",
            nodes,
            links,
            categories=categories,
            layout="force",
            is_roam=True,
            is_draggable=True,
            is_focusnode=True,
            repulsion=780,
            gravity=0.08,
            edge_length=[70, 180],
            friction=0.42,
            label_opts=opts.LabelOpts(is_show=True, position="right", font_size=12),
            linestyle_opts=opts.LineStyleOpts(width=1.2, curve=0.22, opacity=0.58),
            tooltip_opts=opts.TooltipOpts(formatter="{b}<br/>关联权重：{c}"),
            emphasis_opts=opts.EmphasisOpts(
                is_scale=True,
                focus="adjacency",
                itemstyle_opts={"shadowBlur": 24, "shadowColor": "rgba(216,76,63,.55)"},
                linestyle_opts=opts.LineStyleOpts(width=3, opacity=0.95),
            ),
        )
        .set_global_opts(
            title_opts=opts.TitleOpts(title="评论关键词力导向网络：拖拽、缩放、悬停看关联", pos_left="2%"),
            legend_opts=opts.LegendOpts(orient="vertical", pos_right="4%", pos_top="12%"),
            tooltip_opts=opts.TooltipOpts(is_show=True),
        )
    )
    return chart.render_embed()


def _song_active_users(group: pd.DataFrame) -> pd.DataFrame:
    return (
        group.groupby("user_nickname")
        .agg(comment_count=("comment_id", "count"), avg_likes=("liked_count", "mean"))
        .reset_index()
        .sort_values(["comment_count", "avg_likes"], ascending=False)
        .head(8)
    )


def per_song_charts(df: pd.DataFrame) -> dict[str, dict[str, str]]:
    charts: dict[str, dict[str, str]] = {}
    for song_name, group in df.groupby("song_name"):
        words = _top_words_from_df(group, 40)
        charts[song_name] = {
            "sentiment": sentiment_distribution_chart(group, f"《{song_name}》情感玫瑰图"),
            "length": comment_length_chart(group, f"《{song_name}》评论长度分布"),
            "likes": likes_distribution_chart(group, f"《{song_name}》点赞长尾分布"),
            "words": word_frequency_chart(words),
            "wordcloud": wordcloud_chart(words, f"《{song_name}》词云"),
            "scatter": sentiment_likes_scatter(group, f"《{song_name}》情感-时间-点赞散点"),
            "users": active_users_chart(_song_active_users(group)),
        }
    return charts


def build_charts(df: pd.DataFrame, analysis: dict) -> dict[str, object]:
    return {
        "song_count": song_count_chart(analysis["song_counts"]),
        "liked_top": liked_top_chart(analysis["top_comments"]),
        "hourly": hourly_chart(analysis["hourly"]),
        "comment_length": comment_length_chart(df),
        "likes_distribution": likes_distribution_chart(df),
        "active_users": active_users_chart(analysis["active_users"]),
        "comment_timeline": comment_timeline_chart(df),
        "hour_song_heatmap": hour_song_heatmap(df),
        "word_frequency": word_frequency_chart(analysis["top_words"]),
        "wordcloud": wordcloud_chart(analysis["top_words"], "全量评论词云"),
        "high_like_wordcloud": wordcloud_chart(analysis["high_like_words"], "高赞评论词云"),
        "normal_like_wordcloud": wordcloud_chart(analysis["normal_like_words"], "普通评论词云"),
        "sentiment_distribution": sentiment_distribution_chart(df),
        "sentiment_trend": sentiment_trend_chart(analysis["daily_sentiment"]),
        "sentiment_by_song": sentiment_by_song_chart(analysis["sentiment_by_song"]),
        "sentiment_likes_scatter": sentiment_likes_scatter(df),
        "song_radar": song_radar_chart(analysis["song_profiles"]),
        "topic": topic_chart(analysis["topics"]),
        "keyword_network": keyword_network_chart(df),
        "per_song": per_song_charts(df),
    }
