from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

from .store import load_state, runs_dir, save_state
from .util import (
    ResearchDogError,
    environment_snapshot,
    now_iso,
    require_relative_to,
    sha256_file,
    slugify,
    write_json,
)


def _next_run_id(root: Path, name: str) -> str:
    base = f"{now_iso().replace(':', '').replace('+', '_')}-{slugify(name)}"
    candidate = base
    index = 2
    while (runs_dir(root) / candidate).exists():
        candidate = f"{base}-{index}"
        index += 1
    return candidate


def _artifact_record(cwd: Path, spec: str) -> dict[str, Any]:
    path = Path(spec).expanduser()
    if not path.is_absolute():
        path = cwd / path
    path = path.resolve()
    if not path.exists():
        raise ResearchDogError(f"artifact not found: {path}")
    if path.is_dir():
        raise ResearchDogError(f"artifact must be a file, directory not supported yet: {path}")
    return {
        "path": require_relative_to(cwd, path),
        "absolute_path": str(path),
        "sha256": sha256_file(path),
        "bytes": path.stat().st_size,
    }


def run_command(
    root: Path,
    *,
    name: str,
    command: str,
    seed: int | None = None,
    dataset: str = "",
    modules: list[str] | None = None,
    recipe: str = "",
    artifacts: list[str] | None = None,
    cwd: str | None = None,
    timeout_sec: int | None = None,
) -> dict[str, Any]:
    if not command.strip():
        raise ResearchDogError("command must not be empty")
    workdir = Path(cwd or root).expanduser().resolve()
    if not workdir.exists() or not workdir.is_dir():
        raise ResearchDogError(f"cwd is not a directory: {workdir}")
    run_id = _next_run_id(root, name)
    run_dir = runs_dir(root) / run_id
    run_dir.mkdir(parents=True, exist_ok=False)
    started = now_iso()
    record: dict[str, Any] = {
        "schema_version": 1,
        "run_id": run_id,
        "name": name,
        "status": "running",
        "command": command,
        "seed": seed,
        "dataset": dataset,
        "modules": modules or [],
        "recipe": recipe,
        "artifacts": [],
        "cwd": str(workdir),
        "started_at": started,
        "finished_at": None,
        "exit_code": None,
        "timed_out": False,
        "stdout": "stdout.log",
        "stderr": "stderr.log",
        "environment": environment_snapshot(workdir),
    }
    write_json(run_dir / "run.json", record)

    timed_out = False
    try:
        proc = subprocess.run(
            command,
            cwd=str(workdir),
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout_sec,
            check=False,
        )
        stdout, stderr, exit_code = proc.stdout, proc.stderr, proc.returncode
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        stdout = exc.stdout or ""
        stderr = exc.stderr or ""
        exit_code = None
    except OSError as exc:
        stdout, stderr, exit_code = "", str(exc), None

    (run_dir / "stdout.log").write_text(stdout or "", encoding="utf-8")
    (run_dir / "stderr.log").write_text(stderr or "", encoding="utf-8")

    artifact_records: list[dict[str, Any]] = []
    artifact_errors: list[str] = []
    for spec in artifacts or []:
        try:
            artifact_records.append(_artifact_record(workdir, spec))
        except ResearchDogError as exc:
            artifact_errors.append(str(exc))

    record.update(
        {
            "status": "timeout" if timed_out else ("succeeded" if exit_code == 0 else "failed"),
            "finished_at": now_iso(),
            "exit_code": exit_code,
            "timed_out": timed_out,
            "artifacts": artifact_records,
            "artifact_errors": artifact_errors,
        }
    )
    write_json(run_dir / "run.json", record)
    state = load_state(root)
    state.setdefault("runs", {})[run_id] = {
        "status": record["status"],
        "name": name,
        "path": str(run_dir),
    }
    save_state(root, state)
    return {"ok": True, "run": record, "run_dir": str(run_dir)}


def load_run(root: Path, run_id: str) -> dict[str, Any]:
    path = runs_dir(root) / run_id / "run.json"
    if not path.exists():
        raise ResearchDogError(f"unknown run: {run_id}")
    from .util import read_json

    return read_json(path)
