from __future__ import annotations

from src.analysis.statistics import _topic_summary, _top_words


def summarize_topics(df):
    return _topic_summary(_top_words(df))

