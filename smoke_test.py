from __future__ import annotations

from pathlib import Path

from backend.api_bridge import ApiBridge
from backend.audit_engine import AuditEngineService


def main() -> None:
    app_root = Path(__file__).resolve().parent
    api = ApiBridge(app_root)
    status = AuditEngineService().get_status()
    dashboard = api.get_dashboard_state()
    assert status["observations"] == 34
    assert dashboard["engine"]["status"] == "Ready"
    print("ECIB Audit Platform smoke test passed.")


if __name__ == "__main__":
    main()
