from __future__ import annotations

import pandas as pd
from snownlp import SnowNLP


def score_sentiment(text: str) -> float:
    try:
        return float(SnowNLP(text).sentiments)
    except Exception:
        return 0.5


def label_sentiment(score: float) -> str:
    if score >= 0.6:
        return "正向"
    if score <= 0.4:
        return "负向"
    return "中性"


def add_sentiment(df: pd.DataFrame) -> pd.DataFrame:
    result = df.copy()
    result["sentiment_score"] = result["content"].map(score_sentiment)
    result["sentiment_label"] = result["sentiment_score"].map(label_sentiment)
    return result

