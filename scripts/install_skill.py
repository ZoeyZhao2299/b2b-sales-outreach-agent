#!/usr/bin/env python3
import argparse
import shutil
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
SOURCE = REPO_ROOT / ".agents" / "skills" / "b2b-sales-outreach-agent"


def destination(target, scope, project_root):
    if scope == "project":
        root = Path(project_root or Path.cwd()).resolve()
        mapping = {
            "agents": root / ".agents" / "skills",
            "claude": root / ".claude" / "skills",
            "opencode": root / ".opencode" / "skills",
            "codex": root / ".agents" / "skills",
        }
    else:
        user_root = Path.home()
        mapping = {
            "agents": user_root / ".agents" / "skills",
            "claude": user_root / ".claude" / "skills",
            "opencode": user_root / ".config" / "opencode" / "skills",
            "codex": user_root / ".codex" / "skills",
        }
    return mapping[target] / "b2b-sales-outreach-agent"


def main():
    parser = argparse.ArgumentParser(description="Install the portable B2B Sales Outreach Agent skill")
    parser.add_argument("--target", choices=("agents", "claude", "opencode", "codex"), default="agents")
    parser.add_argument("--scope", choices=("project", "user"), default="project")
    parser.add_argument("--project-root")
    parser.add_argument("--destination")
    parser.add_argument("--install", action="store_true", help="perform the copy; otherwise dry-run")
    parser.add_argument("--force", action="store_true", help="replace an existing installed copy")
    args = parser.parse_args()
    target = Path(args.destination).expanduser().resolve() if args.destination else destination(args.target, args.scope, args.project_root)
    print(f"source={SOURCE}")
    print(f"destination={target}")
    if target == SOURCE.resolve():
        print("already_installed=true")
        return 0
    if not args.install:
        print("dry_run=true")
        return 0
    if target.exists():
        if not args.force:
            raise SystemExit("destination exists; rerun with --force to replace it")
        shutil.rmtree(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(SOURCE, target)
    print("installed=true")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
