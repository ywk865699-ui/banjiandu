from __future__ import annotations

from pathlib import Path
from typing import Any

from .store import load_state, save_state, stages_dir
from .util import ResearchDogError, now_iso, require_relative_to, sha256_file, write_json

STAGES: tuple[dict[str, str], ...] = (
    {"id": "w1", "name": "找文献", "evidence": "paper_id 或 DOI 清单"},
    {"id": "w2", "name": "分析论文", "evidence": "方法结构/贡献/歧义审计"},
    {"id": "w3", "name": "拆模块", "evidence": "module.json 与来源 commit"},
    {"id": "w4", "name": "找 Baseline", "evidence": "官方代码/入口/评估定位"},
    {"id": "w5", "name": "方法组合", "evidence": "recipe.json 通过契约校验"},
    {"id": "w6", "name": "实验验证", "evidence": "run.json + logs + artifacts"},
    {"id": "w7", "name": "结果保留", "evidence": "audit.json PASS + 人工复核"},
    {"id": "w8", "name": "论文写作", "evidence": "claim→evidence 对应"},
)
STAGE_BY_ID = {stage["id"]: stage for stage in STAGES}


def list_stages() -> list[dict[str, str]]:
    return [dict(stage) for stage in STAGES]


def stage_status(root: Path) -> list[dict[str, Any]]:
    state = load_state(root)
    out: list[dict[str, Any]] = []
    for stage in STAGES:
        sid = stage["id"]
        row = state.get("stages", {}).get(sid, {})
        out.append(
            {
                "id": sid,
                "name": stage["name"],
                "required_evidence": stage["evidence"],
                "status": row.get("status", "pending"),
                "evidence": row.get("evidence"),
                "sha256": row.get("sha256"),
                "completed_at": row.get("completed_at"),
                "note": row.get("note", ""),
            }
        )
    return out


def complete_stage(root: Path, stage_id: str, evidence: str, note: str = "") -> dict[str, Any]:
    if stage_id not in STAGE_BY_ID:
        raise ResearchDogError(f"unknown stage: {stage_id}")
    state = load_state(root)
    current = state["stages"][stage_id]
    if current.get("status") == "completed":
        raise ResearchDogError(f"stage already completed: {stage_id}")
    index = [stage["id"] for stage in STAGES].index(stage_id)
    if index > 0:
        previous = STAGES[index - 1]["id"]
        if state["stages"][previous].get("status") != "completed":
            raise ResearchDogError(f"previous stage not completed: {previous}")
    evidence_path = Path(evidence)
    if not evidence_path.is_absolute():
        evidence_path = root / evidence_path
    if not evidence_path.exists() or not evidence_path.is_file():
        raise ResearchDogError(f"evidence file not found: {evidence_path}")
    digest = sha256_file(evidence_path)
    evidence_ref = require_relative_to(root, evidence_path)
    record = {
        "stage_id": stage_id,
        "name": STAGE_BY_ID[stage_id]["name"],
        "status": "completed",
        "evidence": evidence_ref,
        "sha256": digest,
        "completed_at": now_iso(),
        "note": note,
    }
    write_json(stages_dir(root) / f"{stage_id}.json", record)
    state["stages"][stage_id] = {
        "status": "completed",
        "evidence": evidence_ref,
        "sha256": digest,
        "completed_at": record["completed_at"],
        "note": note,
    }
    save_state(root, state)
    return {"ok": True, "stage": record}
