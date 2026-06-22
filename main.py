from __future__ import annotations

from pathlib import Path

import webview

from backend.api_bridge import ApiBridge

APP_NAME = "ECIB Audit Platform"
APP_VERSION = "1.0.0"


def main() -> None:
    app_root = Path(__file__).resolve().parent
    frontend = app_root / "frontend" / "index.html"
    api = ApiBridge(app_root)
    webview.create_window(
        title=f"{APP_NAME} v{APP_VERSION}",
        url=str(frontend),
        js_api=api,
        width=1360,
        height=860,
        min_size=(1100, 720),
    )
    webview.start(debug=False)


if __name__ == "__main__":
    main()
