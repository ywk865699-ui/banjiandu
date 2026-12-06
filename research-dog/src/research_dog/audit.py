from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .runner import load_run
from .store import audits_dir, runs_dir
from .util import now_iso, sha256_file, write_json


def audit_run(root: Path, run_id: str) -> dict[str, Any]:
    run = load_run(root, run_id)
    checks: list[dict[str, Any]] = []

    def check(name: str, passed: bool, detail: str) -> None:
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    check("run_status_succeeded", run.get("status") == "succeeded", f"status={run.get('status')}")
    check("exit_code_zero", run.get("exit_code") == 0, f"exit_code={run.get('exit_code')}")
    check("not_timed_out", not run.get("timed_out", False), f"timed_out={run.get('timed_out')}")

    artifacts = run.get("artifacts") or []
    check("artifacts_present", bool(artifacts), f"{len(artifacts)} artifact(s)")
    check("artifact_errors_empty", not run.get("artifact_errors"), str(run.get("artifact_errors") or []))

    for artifact in artifacts:
        path = Path(artifact.get("absolute_path") or "")
        if not path.exists():
            check(f"artifact_exists:{artifact.get('path')}", False, str(path))
            continue
        actual = sha256_file(path)
        expected = artifact.get("sha256")
        check(
            f"artifact_sha256:{artifact.get('path')}",
            actual == expected,
            f"expected={expected} actual={actual}",
        )
        if path.name == "metrics.json":
            try:
                metrics = json.loads(path.read_text(encoding="utf-8"))
                check("metrics_json_object", isinstance(metrics, dict), type(metrics).__name__)
            except (OSError, json.JSONDecodeError) as exc:
                check("metrics_json_object", False, str(exc))

    status = "PASS" if all(item["passed"] for item in checks) else "FAIL"
    record = {
        "schema_version": 1,
        "run_id": run_id,
        "status": status,
        "audited_at": now_iso(),
        "checks": checks,
        "disclaimer": "PASS 只表示本次运行的退出码/artifact/hash 可核；不证明科学正确性或统计有效性。",
    }
    write_json(audits_dir(root) / f"{run_id}.json", record)
    write_json(runs_dir(root) / run_id / "audit.json", record)
    return {"ok": status == "PASS", "audit": record}
