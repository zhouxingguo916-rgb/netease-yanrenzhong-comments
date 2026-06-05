from __future__ import annotations

from pathlib import Path

import pandas as pd
from tqdm import tqdm

from src.crawler.netease_api import NeteaseAPI
from src.utils.checkpoint import CheckpointStore
from src.utils.logger import get_logger


RAW_COLUMNS = [
    "song_name",
    "song_id",
    "comment_id",
    "content",
    "comment_time",
    "liked_count",
    "user_nickname",
    "user_id",
]


class CommentsSpider:
    def __init__(self, config: dict):
        self.config = config
        self.api = NeteaseAPI(config)
        self.logger = get_logger()
        self.raw_path = Path(config["paths"]["raw_csv"])
        self.checkpoints = CheckpointStore(config["paths"]["checkpoint_json"])
        self.page_size = int(config["crawl"]["page_size"])
        self.max_pages = int(config["crawl"]["max_pages_per_song"])

    def _load_existing(self) -> pd.DataFrame:
        if self.raw_path.exists():
            return pd.read_csv(self.raw_path)
        return pd.DataFrame(columns=RAW_COLUMNS)

    def _append_rows(self, rows: list[dict]) -> None:
        if not rows:
            return
        existing = self._load_existing()
        merged = pd.concat([existing, pd.DataFrame(rows)], ignore_index=True)
        merged = merged.drop_duplicates(subset=["comment_id"], keep="last")
        self.raw_path.parent.mkdir(parents=True, exist_ok=True)
        merged.to_csv(self.raw_path, index=False, encoding="utf-8-sig")

    def _resolve_song(self, song: dict) -> dict:
        if song.get("id"):
            return song
        found = self.api.search_song(song["name"], self.config["project"]["artist"])
        if not found or not found.get("id"):
            raise RuntimeError(f"无法自动搜索 songId，请在 config.yaml 中手动填写：{song['name']}")
        resolved = dict(song)
        resolved["id"] = found["id"]
        resolved["resolved_name"] = found["name"]
        self.logger.info("自动匹配歌曲：%s -> %s (%s)", song["name"], found["name"], found["id"])
        return resolved

    @staticmethod
    def _parse_comments(song: dict, comments: list[dict]) -> list[dict]:
        rows = []
        for item in comments:
            user = item.get("user") or {}
            rows.append(
                {
                    "song_name": song["name"],
                    "song_id": song["id"],
                    "comment_id": item.get("commentId"),
                    "content": item.get("content", ""),
                    "comment_time": item.get("time"),
                    "liked_count": item.get("likedCount", 0),
                    "user_nickname": user.get("nickname", ""),
                    "user_id": user.get("userId"),
                }
            )
        return rows

    def crawl_song(self, song_config: dict, target_comments: int) -> None:
        song = self._resolve_song(song_config)
        song_key = str(song["id"])
        offset = int(self.checkpoints.get(song_key, 0))
        current = self._load_existing()
        current_count = int((current["song_id"].astype(str) == song_key).sum()) if not current.empty else 0

        if current_count >= target_comments:
            self.logger.info("%s 已有 %s 条，跳过爬取", song["name"], current_count)
            return

        page_total = min(self.max_pages, max(1, (target_comments - current_count + self.page_size - 1) // self.page_size))
        pbar = tqdm(total=page_total, desc=f"爬取 {song['name']}")
        empty_pages = 0
        for _ in range(page_total):
            data = self.api.get_comments(song["id"], offset=offset, limit=self.page_size)
            comments = data.get("comments", [])
            if not comments:
                empty_pages += 1
                if empty_pages >= 2:
                    break
            rows = self._parse_comments(song, comments)
            self._append_rows(rows)
            offset += self.page_size
            self.checkpoints.set(song_key, offset)
            pbar.update(1)

            current = self._load_existing()
            current_count = int((current["song_id"].astype(str) == song_key).sum())
            if current_count >= target_comments:
                break
        pbar.close()

    def run(self, target_comments_per_song: int) -> None:
        for song in self.config["songs"]:
            self.crawl_song(song, target_comments_per_song)

