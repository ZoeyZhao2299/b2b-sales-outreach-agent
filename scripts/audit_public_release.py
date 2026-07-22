#!/usr/bin/env python3
import argparse
import re
from pathlib import Path


TEXT_SUFFIXES = {".md", ".py", ".json", ".yaml", ".yml", ".toml", ".txt", ".html", ".gitignore"}
BANNED_WORDS = (
    "open" + "creator",
    "zo" + "ey" + " from",
    "fei" + "shu",
    "lark" + "-cli",
)
BANNED_PATTERNS = {
    "private platform identifier": re.compile(r"\b(?:ou|oc|om)_[a-zA-Z0-9]{12,}\b"),
    "non-example email": re.compile(r"\b[A-Z0-9._%+-]+@(?![A-Z0-9.-]*\.(?:example|test|invalid)\b)[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I),
    "likely secret assignment": re.compile(r"(?i)(?:token|secret|password|api[_-]?key)\s*[=:]\s*['\"]?[A-Za-z0-9_\-]{16,}"),
}
BANNED_NAMES = {".env", ".env.local", "send-ledger.json", "records.json", "payload.json"}
BANNED_PARTS = {"runs", "campaign", "generated", "__pycache__", ".git"}


def main():
    parser = argparse.ArgumentParser(description="Fail if public-release artifacts contain private data")
    parser.add_argument("root", nargs="?", default=".")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    findings = []
    for path in root.rglob("*"):
        relative = path.relative_to(root)
        if any(part in BANNED_PARTS for part in relative.parts):
            continue
        if path.is_dir():
            continue
        if path.name in BANNED_NAMES:
            findings.append(f"banned file: {relative}")
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES and path.name != ".gitignore":
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        lowered = text.casefold()
        for word in BANNED_WORDS:
            if word in lowered:
                findings.append(f"organization/provider marker '{word}': {relative}")
        for label, pattern in BANNED_PATTERNS.items():
            if pattern.search(text):
                findings.append(f"{label}: {relative}")
    if findings:
        print("PUBLIC_RELEASE_AUDIT_FAILED")
        for finding in sorted(set(findings)):
            print(f"- {finding}")
        return 2
    print("PUBLIC_RELEASE_AUDIT_PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
