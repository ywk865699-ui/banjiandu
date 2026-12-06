from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .audit import audit_run
from .modules import add_module, list_modules, load_module, validate_module, validate_recipe
from .promote import promote_module
from .runner import run_command
from .stages import STAGE_BY_ID, complete_stage, list_stages, stage_status
from .store import init_project, load_state, project_root
from .util import ResearchDogError, read_json

ROOT_PARENT = argparse.ArgumentParser(add_help=False)
ROOT_PARENT.add_argument(
    "--root",
    default=argparse.SUPPRESS,
    help="project root containing .research-dog",
)


def _print(data: Any) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2))


def _root(args: argparse.Namespace) -> Path:
    return project_root(args.root)


def cmd_init(args: argparse.Namespace) -> int:
    result = init_project(args.root)
    _print(result)
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    root = _root(args)
    state = load_state(root)
    modules = list_modules(root)
    runs = state.get("runs", {})
    _print(
        {
            "ok": True,
            "root": str(root),
            "stages": stage_status(root),
            "modules": {
                "total": len(modules),
                "validated": sum(1 for m in modules if m["status"] == "validated"),
            },
            "runs": {
                "total": len(runs),
                "succeeded": sum(1 for r in runs.values() if r.get("status") == "succeeded"),
                "failed": sum(1 for r in runs.values() if r.get("status") == "failed"),
            },
        }
    )
    return 0


def cmd_stage_list(args: argparse.Namespace) -> int:
    _print({"ok": True, "stages": list_stages()})
    return 0


def cmd_stage_status(args: argparse.Namespace) -> int:
    _print({"ok": True, "stages": stage_status(_root(args))})
    return 0


def cmd_stage_complete(args: argparse.Namespace) -> int:
    result = complete_stage(_root(args), args.stage_id, args.evidence, args.note)
    _print(result)
    return 0


def cmd_module_add(args: argparse.Namespace) -> int:
    result = add_module(
        _root(args),
        module_id=args.id,
        name=args.name,
        paper=args.paper,
        repo=args.repo,
        commit=args.commit,
        license=args.license,
        input_contract=args.input,
        output_contract=args.output,
        depends=args.depends,
        notes=args.notes,
    )
    _print(result)
    return 0


def cmd_module_list(args: argparse.Namespace) -> int:
    _print({"ok": True, "modules": list_modules(_root(args))})
    return 0


def cmd_module_show(args: argparse.Namespace) -> int:
    _print({"ok": True, "module": load_module(_root(args), args.module_id)})
    return 0


def cmd_module_verify(args: argparse.Namespace) -> int:
    module = load_module(_root(args), args.module_id)
    errors = validate_module(module)
    _print({"ok": not errors, "module_id": args.module_id, "errors": errors})
    return 0 if not errors else 1


def cmd_recipe_validate(args: argparse.Namespace) -> int:
    root = _root(args)
    recipe = read_json(Path(args.recipe).expanduser().resolve())
    result = validate_recipe(root, recipe)
    _print(result)
    return 0 if result["valid"] else 1


def cmd_run(args: argparse.Namespace) -> int:
    result = run_command(
        _root(args),
        name=args.name,
        command=args.command,
        seed=args.seed,
        dataset=args.dataset,
        modules=args.module,
        recipe=args.recipe,
        artifacts=args.artifact,
        cwd=args.cwd,
        timeout_sec=args.timeout,
    )
    _print(
        {
            "ok": result["ok"],
            "run_id": result["run"]["run_id"],
            "status": result["run"]["status"],
            "exit_code": result["run"]["exit_code"],
            "run_dir": result["run_dir"],
            "artifacts": result["run"]["artifacts"],
            "artifact_errors": result["run"].get("artifact_errors", []),
        }
    )
    return 0 if result["run"]["status"] == "succeeded" else 1


def cmd_audit(args: argparse.Namespace) -> int:
    result = audit_run(_root(args), args.run_id)
    _print(result)
    return 0 if result["ok"] else 1


def cmd_promote(args: argparse.Namespace) -> int:
    result = promote_module(_root(args), args.module_id, args.run_id)
    _print(result)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="research-dog", description="科研狗工作流")
    parser.add_argument("--root", default=None, help="project root containing .research-dog")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init", parents=[ROOT_PARENT], help="初始化 .research-dog")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("status", parents=[ROOT_PARENT], help="查看阶段/模块/run 汇总")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("stage", help="阶段状态机")
    stage_sub = p.add_subparsers(dest="stage_command", required=True)
    sp = stage_sub.add_parser("list", parents=[ROOT_PARENT], help="列出 W1–W8")
    sp.set_defaults(func=cmd_stage_list)
    sp = stage_sub.add_parser("status", parents=[ROOT_PARENT], help="查看阶段完成状态")
    sp.set_defaults(func=cmd_stage_status)
    sp = stage_sub.add_parser("complete", parents=[ROOT_PARENT], help="完成一个阶段")
    sp.add_argument("stage_id", choices=sorted(STAGE_BY_ID))
    sp.add_argument("--evidence", required=True, help="证据文件路径（相对 root 或绝对）")
    sp.add_argument("--note", default="")
    sp.set_defaults(func=cmd_stage_complete)

    p = sub.add_parser("module", help="模块池")
    module_sub = p.add_subparsers(dest="module_command", required=True)
    sp = module_sub.add_parser("add", parents=[ROOT_PARENT], help="注册模块卡")
    sp.add_argument("--id", required=True)
    sp.add_argument("--name", required=True)
    sp.add_argument("--paper", required=True)
    sp.add_argument("--repo", required=True)
    sp.add_argument("--commit", default="UNKNOWN")
    sp.add_argument("--license", required=True)
    sp.add_argument("--input", required=True, help="输入契约，如 image:[B,1,H,W]")
    sp.add_argument("--output", required=True, help="输出契约，如 logits:[B,C,H,W]")
    sp.add_argument("--depends", action="append", default=[], help="依赖模块 id，可重复")
    sp.add_argument("--notes", default="")
    sp.set_defaults(func=cmd_module_add)
    sp = module_sub.add_parser("list", parents=[ROOT_PARENT], help="列出模块")
    sp.set_defaults(func=cmd_module_list)
    sp = module_sub.add_parser("show", parents=[ROOT_PARENT], help="查看模块卡")
    sp.add_argument("module_id")
    sp.set_defaults(func=cmd_module_show)
    sp = module_sub.add_parser("verify", parents=[ROOT_PARENT], help="校验模块卡")
    sp.add_argument("module_id")
    sp.set_defaults(func=cmd_module_verify)

    p = sub.add_parser("recipe", help="配方校验")
    recipe_sub = p.add_subparsers(dest="recipe_command", required=True)
    sp = recipe_sub.add_parser("validate", parents=[ROOT_PARENT], help="校验 recipe.json")
    sp.add_argument("recipe")
    sp.set_defaults(func=cmd_recipe_validate)

    p = sub.add_parser("run", parents=[ROOT_PARENT], help="执行并捕获一次实验")
    p.add_argument("--name", required=True)
    p.add_argument("--command", required=True)
    p.add_argument("--seed", type=int, default=None)
    p.add_argument("--dataset", default="")
    p.add_argument("--module", action="append", default=[])
    p.add_argument("--recipe", default="")
    p.add_argument("--artifact", action="append", default=[])
    p.add_argument("--cwd", default=None)
    p.add_argument("--timeout", type=int, default=None)
    p.set_defaults(func=cmd_run)

    p = sub.add_parser("audit", parents=[ROOT_PARENT], help="审计 run 的 artifact/hash")
    p.add_argument("run_id")
    p.set_defaults(func=cmd_audit)

    p = sub.add_parser("promote", parents=[ROOT_PARENT], help="将模块升为 validated")
    p.add_argument("module_id")
    p.add_argument("--run", dest="run_id", required=True)
    p.set_defaults(func=cmd_promote)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except ResearchDogError as exc:
        _print({"ok": False, "error": str(exc)})
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
