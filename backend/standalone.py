"""Windows 免依赖启动入口，默认使用关键词检索以避免加载深度学习模型。"""

from __future__ import annotations

import os
import threading
import webbrowser

os.environ.setdefault("MARINE_RETRIEVER", "keyword")

from backend.app import app  # noqa: E402


def _open_browser(url: str) -> None:
    webbrowser.open(url)


def main() -> None:
    port = int(os.getenv("PORT", "4173"))
    url = f"http://127.0.0.1:{port}"
    threading.Timer(1.2, _open_browser, args=[url]).start()
    app.run(host="127.0.0.1", port=port, debug=False, threaded=True)


if __name__ == "__main__":
    main()
