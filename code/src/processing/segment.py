from __future__ import annotations

from pathlib import Path

import jieba
import pandas as pd


def load_stopwords(path: str) -> set[str]:
    file_path = Path(path)
    if not file_path.exists():
        return set()
    return {line.strip() for line in file_path.read_text(encoding="utf-8").splitlines() if line.strip()}


def tokenize(text: str, stopwords: set[str]) -> list[str]:
    words = []
    for word in jieba.lcut(text):
        word = word.strip()
        if len(word) < 2:
            continue
        if word in stopwords:
            continue
        if word.isdigit():
            continue
        words.append(word)
    return words


def add_tokens(df: pd.DataFrame, stopwords_path: str) -> pd.DataFrame:
    stopwords = load_stopwords(stopwords_path)
    result = df.copy()
    result["tokens"] = result["content"].map(lambda text: " ".join(tokenize(str(text), stopwords)))
    return result

