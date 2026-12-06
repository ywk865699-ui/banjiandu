from __future__ import annotations

from pathlib import Path
from typing import Any

from .util import ResearchDogError, now_iso, read_json, write_json

STATE_DIR = ".research-dog"
STATE_FILE = "state.json"
SUBDIRS = ("modules", "recipes", "runs", "stages", "audits")

DEFAULT_STAGE_IDS = ("w1", "w2", "w3", "w4", "w5", "w6", "w7", "w8")


def project_root(value: str | Path | None = None) -> Path:
    root = Path(value or ".").expanduser().resolve()
    if not (root / STATE_DIR / STATE_FILE).exists():
        raise ResearchDogError(
            f"not an initialized research-dog project: {root} "
            f"(run: python run.py init --root {root})"
        )
    return root


def init_project(value: str | Path | None = None) -> dict[str, Any]:
    root = Path(value or ".").expanduser().resolve()
    state_dir = root / STATE_DIR
    state_path = state_dir / STATE_FILE
    if state_path.exists():
        return {"ok": True, "created": False, "root": str(root), "state": str(state_path)}
    for name in SUBDIRS:
        (state_dir / name).mkdir(parents=True, exist_ok=True)
    state: dict[str, Any] = {
        "schema_version": 1,
        "created_at": now_iso(),
        "updated_at": now_iso(),
        "stages": {
            sid: {
                "status": "pending",
                "evidence": None,
                "sha256": None,
                "completed_at": None,
                "note": "",
            }
            for sid in DEFAULT_STAGE_IDS
        },
    }
    write_json(state_path, state)
    return {"ok": True, "created": True, "root": str(root), "state": str(state_path)}


def load_state(root: Path) -> dict[str, Any]:
    return read_json(root / STATE_DIR / STATE_FILE)


def save_state(root: Path, state: dict[str, Any]) -> None:
    state["updated_at"] = now_iso()
    write_json(root / STATE_DIR / STATE_FILE, state)


def module_dir(root: Path) -> Path:
    return root / STATE_DIR / "modules"


def runs_dir(root: Path) -> Path:
    return root / STATE_DIR / "runs"


def stages_dir(root: Path) -> Path:
    return root / STATE_DIR / "stages"


def audits_dir(root: Path) -> Path:
    return root / STATE_DIR / "audits"


def recipes_dir(root: Path) -> Path:
    return root / STATE_DIR / "recipes"
