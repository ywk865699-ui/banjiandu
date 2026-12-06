from __future__ import annotations

from pathlib import Path
from typing import Any

from .modules import load_module, module_path
from .runner import load_run
from .store import audits_dir
from .util import ResearchDogError, now_iso, read_json, require_relative_to, write_json


def promote_module(root: Path, module_id: str, run_id: str) -> dict[str, Any]:
    module = load_module(root, module_id)
    run = load_run(root, run_id)
    if run.get("status") != "succeeded":
        raise ResearchDogError(f"run is not succeeded: {run_id} ({run.get('status')})")
    if module_id not in (run.get("modules") or []):
        raise ResearchDogError(f"run {run_id} did not declare module {module_id}")
    audit_path = audits_dir(root) / f"{run_id}.json"
    if not audit_path.exists():
        raise ResearchDogError(f"audit missing for run {run_id}; run: audit {run_id}")
    audit = read_json(audit_path)
    if audit.get("status") != "PASS":
        raise ResearchDogError(f"audit is not PASS for run {run_id}")
    module["status"] = "validated"
    module.setdefault("evidence", []).append(
        {
            "run_id": run_id,
            "audit": require_relative_to(root, audit_path),
            "promoted_at": now_iso(),
            "scope": "local run + artifact audit; scientific validity not implied",
        }
    )
    module["updated_at"] = now_iso()
    write_json(module_path(root, module_id), module)
    return {"ok": True, "module": module}
