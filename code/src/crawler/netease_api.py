from __future__ import annotations

import time
from typing import Any

import requests


class NeteaseAPIError(RuntimeError):
    pass


class NeteaseAPI:
    """Small client for public NetEase Cloud Music web endpoints."""

    def __init__(self, config: dict):
        crawl = config["crawl"]
        self.timeout = crawl["timeout_seconds"]
        self.interval = crawl["request_interval_seconds"]
        self.max_retries = crawl["max_retries"]
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": crawl["user_agent"],
                "Referer": "https://music.163.com/",
                "Origin": "https://music.163.com",
            }
        )
        if crawl.get("cookie"):
            self.session.headers.update({"Cookie": crawl["cookie"]})

    def _request_json(self, method: str, url: str, **kwargs: Any) -> dict:
        last_error: Exception | None = None
        for attempt in range(1, self.max_retries + 1):
            try:
                resp = self.session.request(method, url, timeout=self.timeout, **kwargs)
                resp.raise_for_status()
                time.sleep(self.interval)
                return resp.json()
            except Exception as exc:  # requests and JSON decode errors are retried together.
                last_error = exc
                time.sleep(min(2 * attempt, 8))
        raise NeteaseAPIError(f"请求失败：{url}，最后错误：{last_error}") from last_error

    def search_song(self, keyword: str, artist: str = "颜人中") -> dict | None:
        url = "https://music.163.com/api/search/get/web"
        payload = {"s": f"{artist} {keyword}", "type": 1, "offset": 0, "limit": 10}
        data = self._request_json("POST", url, data=payload)
        songs = data.get("result", {}).get("songs", [])
        if not songs:
            return None

        def score(song: dict) -> int:
            name_score = 2 if keyword in song.get("name", "") else 0
            artists = "".join(a.get("name", "") for a in song.get("artists", []))
            artist_score = 3 if artist in artists else 0
            return name_score + artist_score

        best = sorted(songs, key=score, reverse=True)[0]
        return {"id": best.get("id"), "name": best.get("name")}

    def get_comments(self, song_id: int | str, offset: int, limit: int) -> dict:
        # This endpoint is simpler than encrypted weapi endpoints and commonly works for public comments.
        url = f"https://music.163.com/api/v1/resource/comments/R_SO_4_{song_id}"
        return self._request_json("GET", url, params={"offset": offset, "limit": limit})

