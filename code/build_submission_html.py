from __future__ import annotations

from pathlib import Path

import requests
from plotly.offline.offline import get_plotlyjs


ROOT = Path(__file__).resolve().parents[1]
SUBMISSION = ROOT / "outputs" / "submission"
JS_DIR = SUBMISSION / "assets" / "js"


def main() -> None:
    JS_DIR.mkdir(parents=True, exist_ok=True)
    (JS_DIR / "plotly.min.js").write_text(get_plotlyjs(), encoding="utf-8")

    echarts_path = JS_DIR / "echarts.min.js"
    if not echarts_path.exists():
        url = "https://assets.pyecharts.org/assets/v5/echarts.min.js"
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        echarts_path.write_bytes(response.content)

    html = (ROOT / "reports" / "html" / "index.html").read_text(encoding="utf-8")
    html = html.replace("https://cdn.plot.ly/plotly-2.30.0.min.js", "assets/js/plotly.min.js")
    html = html.replace("https://assets.pyecharts.org/assets/v5/echarts.min.js", "assets/js/echarts.min.js")
    (SUBMISSION / "index.html").write_text(html, encoding="utf-8")
    print(SUBMISSION / "index.html")


if __name__ == "__main__":
    main()
