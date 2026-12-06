from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .store import module_dir
from .util import ResearchDogError, now_iso, read_json, write_json

MODULE_ID_RE = re.compile(r"^[a-z][a-z0-9]*(?:[._-][a-z0-9]+){1,8}$")
COMMIT_RE = re.compile(r"^[0-9a-f]{7,40}$")


def module_path(root: Path, module_id: str) -> Path:
    return module_dir(root) / f"{module_id}.json"


def _validate_contract(contract: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(contract, dict):
        return ["contract must be an object"]
    for key in ("input", "output"):
        value = contract.get(key)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"contract.{key} must be a non-empty string")
    for key in ("assumptions", "contraindications"):
        value = contract.get(key, [])
        if not isinstance(value, list) or any(not isinstance(x, str) for x in value):
            errors.append(f"contract.{key} must be a list of strings")
    return errors


def validate_module(payload: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    mid = payload.get("module_id")
    if not isinstance(mid, str) or not MODULE_ID_RE.fullmatch(mid):
        errors.append("module_id must look like medseg.backbone.segresnet")
    if not isinstance(payload.get("name"), str) or not payload["name"].strip():
        errors.append("name must be a non-empty string")
    source = payload.get("source")
    if not isinstance(source, dict):
        errors.append("source must be an object")
    else:
        for key in ("paper", "repo", "commit", "license"):
            if not isinstance(source.get(key), str) or not source[key].strip():
                errors.append(f"source.{key} must be a non-empty string")
        commit = source.get("commit", "")
        if commit != "UNKNOWN" and not COMMIT_RE.fullmatch(commit):
            errors.append("source.commit must be 7-40 lowercase hex chars or UNKNOWN")
    errors.extend(_validate_contract(payload.get("contract")))
    deps = payload.get("dependencies", [])
    if not isinstance(deps, list) or any(not isinstance(x, str) for x in deps):
        errors.append("dependencies must be a list of module ids")
    compat = payload.get("compatibility", {})
    if not isinstance(compat, dict):
        errors.append("compatibility must be an object")
    else:
        for key in ("compatible_with", "conflicts_with"):
            value = compat.get(key, [])
            if not isinstance(value, list) or any(not isinstance(x, str) for x in value):
                errors.append(f"compatibility.{key} must be a list of module ids")
    return errors


def add_module(
    root: Path,
    *,
    module_id: str,
    name: str,
    paper: str,
    repo: str,
    commit: str,
    license: str,
    input_contract: str,
    output_contract: str,
    depends: list[str] | None = None,
    notes: str = "",
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "schema_version": 1,
        "module_id": module_id,
        "name": name,
        "status": "registered",
        "source": {
            "paper": paper,
            "repo": repo,
            "commit": commit,
            "license": license,
        },
        "contract": {
            "input": input_contract,
            "output": output_contract,
            "assumptions": [],
            "contraindications": [],
        },
        "dependencies": depends or [],
        "compatibility": {"compatible_with": [], "conflicts_with": []},
        "evidence": [],
        "notes": notes,
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    errors = validate_module(payload)
    if errors:
        raise ResearchDogError("; ".join(errors))
    path = module_path(root, module_id)
    if path.exists():
        raise ResearchDogError(f"module already exists: {module_id}")
    write_json(path, payload)
    return {"ok": True, "module": payload, "path": str(path)}


def load_module(root: Path, module_id: str) -> dict[str, Any]:
    path = module_path(root, module_id)
    if not path.exists():
        raise ResearchDogError(f"unknown module: {module_id}")
    payload = read_json(path)
    errors = validate_module(payload)
    if errors:
        raise ResearchDogError(f"invalid module {module_id}: {'; '.join(errors)}")
    return payload


def list_modules(root: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for path in sorted(module_dir(root).glob("*.json")):
        payload = read_json(path)
        out.append(
            {
                "module_id": payload.get("module_id", path.stem),
                "name": payload.get("name", ""),
                "status": payload.get("status", "registered"),
                "source": payload.get("source", {}),
                "input": (payload.get("contract") or {}).get("input", ""),
                "output": (payload.get("contract") or {}).get("output", ""),
            }
        )
    return out


def validate_recipe(root: Path, recipe: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    recipe_id = recipe.get("recipe_id")
    if not isinstance(recipe_id, str) or not recipe_id.strip():
        errors.append("recipe_id must be a non-empty string")
    pipeline = recipe.get("pipeline")
    if not isinstance(pipeline, list) or not pipeline:
        return {"valid": False, "errors": ["pipeline must be a non-empty list"], "warnings": [], "steps": []}

    modules: list[dict[str, Any]] = []
    loaded: dict[str, dict[str, Any]] = {}
    for index, step in enumerate(pipeline, start=1):
        if not isinstance(step, dict):
            errors.append(f"step {index} must be an object")
            continue
        module_id = step.get("module")
        if not isinstance(module_id, str) or not module_id:
            errors.append(f"step {index} missing module")
            continue
        try:
            module = load_module(root, module_id)
        except ResearchDogError as exc:
            errors.append(str(exc))
            continue
        if module_id in loaded:
            errors.append(f"duplicate module in recipe: {module_id}")
        loaded[module_id] = module
        modules.append(module)

    if errors:
        return {"valid": False, "errors": errors, "warnings": warnings, "steps": []}

    steps: list[dict[str, str]] = []
    expected_input = recipe.get("input")
    if not isinstance(expected_input, str) or not expected_input.strip():
        errors.append("recipe.input must be a non-empty string")
    previous_output: str | None = None
    for index, (step, module) in enumerate(zip(pipeline, modules), start=1):
        contract = module["contract"]
        step_input = step.get("input") or contract["input"]
        step_output = step.get("output") or contract["output"]
        if index == 1:
            if expected_input and step_input != expected_input:
                errors.append(f"step 1 input {step_input!r} != recipe.input {expected_input!r}")
        elif previous_output is not None and step_input != previous_output:
            errors.append(f"step {index} input {step_input!r} != previous output {previous_output!r}")
        if step_input != contract["input"]:
            errors.append(
                f"step {index} input {step_input!r} != module contract input {contract['input']!r}"
            )
        if step_output != contract["output"]:
            errors.append(
                f"step {index} output {step_output!r} != module contract output {contract['output']!r}"
            )
        for dep in module.get("dependencies", []):
            if dep not in loaded:
                errors.append(f"step {index} ({module['module_id']}) missing dependency: {dep}")
        steps.append({"module": module["module_id"], "input": step_input, "output": step_output})
        previous_output = step_output

    ids = list(loaded)
    for left_index, left in enumerate(ids):
        left_conflicts = set((loaded[left].get("compatibility") or {}).get("conflicts_with", []))
        for right in ids[left_index + 1 :]:
            right_conflicts = set((loaded[right].get("compatibility") or {}).get("conflicts_with", []))
            if right in left_conflicts or left in right_conflicts:
                errors.append(f"conflict: {left} conflicts with {right}")

    expected_output = recipe.get("output")
    if isinstance(expected_output, str) and expected_output and previous_output != expected_output:
        errors.append(f"final output {previous_output!r} != recipe.output {expected_output!r}")

    # Soft warning: declared compatible_with relationships not present in the recipe.
    for module in modules:
        for other in (module.get("compatibility") or {}).get("compatible_with", []):
            if other not in loaded:
                warnings.append(f"{module['module_id']} declares compatible_with {other}, not in recipe")

    return {"valid": not errors, "errors": errors, "warnings": warnings, "steps": steps}
