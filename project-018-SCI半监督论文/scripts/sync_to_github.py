#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把 project-018 同步到半监督工作流仓库（banjiandu）并推送。

范围写死：只同步本目录（project-018-SCI半监督论文），不含数据集、权重、
其他项目、知识库与记忆。仓库是公开的，超出本目录的内容必须先问人。

用法：
    D:/python/python.exe scripts/sync_to_github.py
    D:/python/python.exe scripts/sync_to_github.py --message "补 v2 审计报告"
    D:/python/python.exe scripts/sync_to_github.py --dry-run
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

REMOTE = "https://github.com/ywk865699-ui/banjiandu.git"
BRANCH = "main"
CLONE_DIRNAME = "gh-push-banjiandu"
IGNORE = {".ruff_cache", "__pycache__", ".pytest_cache", ".venv", "venv", ".mypy_cache"}

PROJECT_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = PROJECT_ROOT.parents[1]
CLONE = WORKSPACE / "缓存" / CLONE_DIRNAME
DEST = CLONE / PROJECT_ROOT.name


def _configure_stdout() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def run(args: list[str], cwd: Path, check: bool = True) -> subprocess.CompletedProcess:
    proc = subprocess.run(args, cwd=str(cwd), capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and proc.returncode != 0:
        raise RuntimeError(f"命令失败: {' '.join(args)}\n{proc.stdout}\n{proc.stderr}")
    return proc


def ensure_clone() -> None:
    if (CLONE / ".git").exists():
        return
    print(f"[clone] {REMOTE} -> {CLONE}")
    CLONE.parent.mkdir(parents=True, exist_ok=True)
    run(["git", "clone", REMOTE, str(CLONE)], cwd=CLONE.parent)
    run(["git", "config", "user.name", "ywk865699-ui"], cwd=CLONE)
    run(["git", "config", "user.email", "ywk865699-ui@users.noreply.github.com"], cwd=CLONE)


def _relative_files(root: Path) -> set[str]:
    result = set()
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in IGNORE]
        for name in filenames:
            result.add(str(Path(dirpath, name).relative_to(root)))
    return result


def sync_files() -> None:
    """覆盖式同步：只新增/覆盖，不删除目标里的旧文件。

    不在脚本里做整目录删除（会触发沙箱的批量删除拦截）。如果源目录删过文件，
    这里只报告，不自动清理；需要清理由人确认后手动 git rm。
    """
    DEST.mkdir(parents=True, exist_ok=True)
    shutil.copytree(PROJECT_ROOT, DEST, dirs_exist_ok=True,
                    ignore=lambda _d, names: [n for n in names if n in IGNORE])
    count = sum(len(files) for _, _, files in os.walk(DEST))
    print(f"[copy] {count} 个文件 -> {DEST}")

    stale = sorted(_relative_files(DEST) - _relative_files(PROJECT_ROOT))
    if stale:
        print(f"[warn] 目标里有 {len(stale)} 个源目录已不存在的文件（未删除）：")
        for name in stale[:10]:
            print(f"       - {name}")
        if len(stale) > 10:
            print("       ...")


def main() -> int:
    parser = argparse.ArgumentParser(description="同步 project-018 到 GitHub")
    parser.add_argument("--message", "-m", default="", help="自定义提交说明")
    parser.add_argument("--dry-run", action="store_true", help="只同步到本地克隆，不提交不推送")
    args = parser.parse_args()

    _configure_stdout()
    ensure_clone()
    sync_files()

    run(["git", "add", "-A"], cwd=CLONE)
    staged = run(["git", "diff", "--cached", "--name-only"], cwd=CLONE).stdout.strip()
    if not staged:
        print("[skip] 没有变更，无需推送")
        return 0
    print(f"[stage] {len(staged.splitlines())} 个文件有变更")

    if args.dry_run:
        print("[dry-run] 已同步到本地克隆，未提交、未推送")
        return 0

    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    message = args.message.strip() or f"chore: 同步 project-018（{stamp}）"
    run(["git", "commit", "-m", message], cwd=CLONE)
    print(f"[commit] {run(['git', 'log', '-1', '--oneline'], cwd=CLONE).stdout.strip()}")

    push = run(["git", "push", "origin", f"HEAD:{BRANCH}"], cwd=CLONE, check=False)
    if push.returncode != 0:
        print("[error] 推送失败，未强推。先手动处理远程分支状态：")
        print(push.stdout.strip())
        print(push.stderr.strip())
        return 1

    print(f"[push] 已推送到 {REMOTE} ({BRANCH})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
