from __future__ import annotations

from pathlib import Path
import re

import pandas as pd


MEANINGFUL_PATTERN = re.compile(r"[\u4e00-\u9fffA-Za-z0-9]")


def clean_comments(raw_csv: str) -> pd.DataFrame:
    path = Path(raw_csv)
    if not path.exists():
        raise FileNotFoundError(f"未找到原始数据文件：{raw_csv}。请先运行爬虫或提供已有数据。")

    df = pd.read_csv(path)
    required = {"song_name", "song_id", "comment_id", "content", "comment_time", "liked_count", "user_nickname", "user_id"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"原始数据缺少字段：{sorted(missing)}")

    df = df.drop_duplicates(subset=["comment_id"], keep="last")
    df["content"] = df["content"].fillna("").astype(str).str.strip()
    df = df[df["content"] != ""].copy()
    df = df[df["content"].str.len() >= 2].copy()
    df = df[df["content"].map(lambda text: bool(MEANINGFUL_PATTERN.search(text)))].copy()
    df["liked_count"] = pd.to_numeric(df["liked_count"], errors="coerce").fillna(0).astype(int)
    df["comment_time"] = pd.to_numeric(df["comment_time"], errors="coerce")
    df = df.dropna(subset=["comment_time"])
    df["comment_datetime"] = pd.to_datetime(df["comment_time"], unit="ms", errors="coerce")
    df = df.dropna(subset=["comment_datetime"])
    df["comment_date"] = df["comment_datetime"].dt.date.astype(str)
    df["comment_hour"] = df["comment_datetime"].dt.hour
    df["comment_length"] = df["content"].str.len()

    # Avoid exposing full user IDs in report-ready processed data.
    df["user_id_masked"] = df["user_id"].astype(str).str.replace(r"(\d{2})\d+(\d{2})", r"\1****\2", regex=True)
    return df.reset_index(drop=True)
