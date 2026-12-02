#!/usr/bin/env python3
"""
changed_files.py
----------------
Get source files changed since the last commit (or currently staged/unstaged),
filtering out tests/configs/generated files, and emit JSON suitable for a
Claude Code skill to consume.

Diff selection (auto):
1) working tree vs HEAD (includes staged + unstaged) + untracked files
2) if clean: last commit via `git show HEAD`

Output JSON (shape is stable; fields may be null when unavailable):
{
  "repo_root": "...",
  "diff_source": "cached" | "working-tree" | "last-commit" | "none",
  "changed_files": [{"path": "...", "language": "...", "change_type": "M"}],
  "excluded": {"tests": [...], "not_source": [...], "generated_or_vendor": [...], "deleted": [...]},
  "errors": [...]
}
"""

from __future__ import annotations

import argparse
import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple


# NOTE: Keep this script stdlib-only; it is used by a Claude Code Skill.


LANG_BY_SUFFIX: Dict[str, str] = {
    # Python
    ".py": "python",
    # Node / browser
    ".js": "javascript",
    ".jsx": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    # Go
    ".go": "go",
    # Ruby
    ".rb": "ruby",
    # Java/Kotlin
    ".java": "java",
    ".kt": "kotlin",
    ".kts": "kotlin",
    # Rust
    ".rs": "rust",
    # C/C++
    ".c": "c",
    ".h": "c",
    ".cc": "cpp",
    ".cpp": "cpp",
    ".cxx": "cpp",
    ".hpp": "cpp",
    ".hh": "cpp",
    # C#
    ".cs": "csharp",
    # PHP
    ".php": "php",
    # Swift
    ".swift": "swift",
}

EXCLUDED_DIRS = {
    ".git",
    ".hg",
    ".svn",
    ".claude",
    ".cursor",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".tox",
    "node_modules",
    "dist",
    "build",
    "out",
    "coverage",
    ".next",
    ".nuxt",
    "vendor",
}

TEST_DIRS = {
    "test",
    "tests",
    "__tests__",
    "spec",
    "specs",
    "e2e",
    "integration",
    "__e2e__",
    "cypress",
    "playwright",
}

GENERATED_SUFFIXES = {
    ".pyc",
    ".pyo",
    ".pyd",
    ".class",
    ".o",
    ".obj",
    ".a",
    ".so",
    ".dylib",
    ".dll",
    ".exe",
    ".map",
}


@dataclass(frozen=True)
class ChangedFile:
    path: str  # repo-relative
    language: str
    change_type: str  # A|M|D|R|C|?


def _run(cmd: Sequence[str], cwd: Path, timeout: int = 10) -> Tuple[int, str, str]:
    try:
        proc = subprocess.run(
            list(cmd),
            cwd=str(cwd),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=timeout,
            check=False,
        )
        return proc.returncode, (proc.stdout or ""), (proc.stderr or "")
    except Exception as e:  # pragma: no cover (best-effort)
        return 1, "", f"{type(e).__name__}: {e}"


def _git_root(start: Path) -> Optional[Path]:
    code, out, _ = _run(["git", "rev-parse", "--show-toplevel"], cwd=start)
    if code != 0:
        return None
    root = out.strip()
    return Path(root).resolve() if root else None


def _parse_name_status(text: str) -> List[Tuple[str, str]]:
    items: List[Tuple[str, str]] = []
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        parts = line.split("\t")
        if not parts:
            continue
        status = parts[0].strip()
        if not status:
            continue
        # Renames/copies: R100 <old> <new>, keep <new>
        if status.startswith(("R", "C")) and len(parts) >= 3:
            items.append((status[0], parts[-1].strip()))
            continue
        if len(parts) >= 2:
            items.append((status[0], parts[1].strip()))
            continue
        # Fallback: "M path" (space-separated)
        space_parts = line.split(None, 1)
        if len(space_parts) == 2:
            items.append((space_parts[0][0], space_parts[1].strip()))
    return items


def _normalize_relpath(p: str) -> str:
    p = (p or "").strip()
    if p.startswith("./"):
        p = p[2:]
    # Avoid accidental absolute paths; keep leading "." for dotfiles.
    p = p.lstrip("/")
    return p


def _detect_language(path: Path) -> Optional[str]:
    name = path.name.lower()
    if name.endswith(".d.ts"):
        return None
    suffix = path.suffix.lower()
    return LANG_BY_SUFFIX.get(suffix)


def _is_test_path(path: Path) -> bool:
    parts_lower = {p.lower() for p in path.parts}
    if parts_lower & TEST_DIRS:
        return True
    name = path.name.lower()
    if name.endswith(("_test.go", "_test.py")):
        return True
    if name.startswith("test_"):
        return True
    if any(tok in name for tok in (".test.", ".spec.", ".e2e.", ".integration.")):
        return True
    return False


def _is_excluded_dir(path: Path) -> bool:
    return any(part.lower() in EXCLUDED_DIRS for part in path.parts)


def _is_generated(path: Path) -> bool:
    name = path.name.lower()
    if path.suffix.lower() in GENERATED_SUFFIXES:
        return True
    if name.endswith((".pb.go", ".gen.go")):
        return True
    if name.endswith(".min.js") or name.endswith(".min.css"):
        return True
    return False


def _collect_changed_paths(repo_root: Path, mode: str) -> Tuple[str, List[Tuple[str, str]], List[str]]:
    """Return (diff_source, [(status, relpath)], errors)."""
    errors: List[str] = []

    def run_name_status(args: List[str], source: str) -> Tuple[str, List[Tuple[str, str]]]:
        code, out, err = _run(args, cwd=repo_root, timeout=10)
        if code != 0 and err.strip():
            errors.append(f"{source}: {err.strip()}")
        parsed = _parse_name_status(out)
        return source, parsed

    def list_untracked() -> List[Tuple[str, str]]:
        code, out, err = _run(["git", "ls-files", "--others", "--exclude-standard"], cwd=repo_root, timeout=10)
        if code != 0 and err.strip():
            errors.append(f"untracked: {err.strip()}")
            return []
        items: List[Tuple[str, str]] = []
        for line in (out or "").splitlines():
            p = _normalize_relpath(line)
            if p:
                items.append(("A", p))
        return items

    if mode == "cached":
        source, items = run_name_status(["git", "diff", "--cached", "--name-status"], "cached")
        # Include untracked files so new source files are suggested too.
        return source, items + list_untracked(), errors
    if mode == "working-tree":
        # Diff HEAD..working-tree includes both staged and unstaged changes.
        source, items = run_name_status(["git", "diff", "--name-status", "HEAD"], "working-tree")
        return source, items + list_untracked(), errors
    if mode == "last-commit":
        # Prefer git show for first-commit friendliness.
        source, items = run_name_status(
            ["git", "show", "--name-status", "--pretty=format:", "HEAD"], "last-commit"
        )
        return source, items, errors

    # auto
    # Prefer current working tree changes; fall back to last commit if clean.
    source, items = run_name_status(["git", "diff", "--name-status", "HEAD"], "working-tree")
    items = items + list_untracked()
    if items:
        return source, items, errors
    source, items = run_name_status(["git", "show", "--name-status", "--pretty=format:", "HEAD"], "last-commit")
    if items:
        return source, items, errors
    return "none", [], errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Emit JSON describing changed source files.")
    parser.add_argument(
        "--mode",
        choices=("auto", "cached", "working-tree", "last-commit"),
        default="auto",
        help="Where to look for changes (default: auto).",
    )
    parser.add_argument(
        "--repo-root",
        default=".",
        help="Path inside the git repository (default: .).",
    )
    args = parser.parse_args()

    start = Path(args.repo_root).resolve()
    repo_root = _git_root(start)

    result: Dict[str, object] = {
        "repo_root": str(repo_root) if repo_root else None,
        "diff_source": "none",
        "changed_files": [],
        "excluded": {"tests": [], "not_source": [], "generated_or_vendor": [], "deleted": []},
        "errors": [],
    }

    if not repo_root:
        result["errors"] = ["Not a git repository (git rev-parse --show-toplevel failed)."]
        print(json.dumps(result, indent=2))
        return 0

    diff_source, items, errors = _collect_changed_paths(repo_root, args.mode)
    result["diff_source"] = diff_source
    if errors:
        result["errors"] = errors

    included: List[ChangedFile] = []
    excluded_tests: List[str] = []
    excluded_not_source: List[str] = []
    excluded_generated: List[str] = []
    excluded_deleted: List[str] = []

    for status, rel in items:
        rel = _normalize_relpath(rel)
        if not rel:
            continue
        p = (repo_root / rel)

        # Deleted files can't be analyzed (but are useful to surface).
        if status == "D" or not p.exists():
            excluded_deleted.append(rel)
            continue

        # Filter vendor/generated/etc.
        if _is_excluded_dir(Path(rel)) or _is_generated(p):
            excluded_generated.append(rel)
            continue

        lang = _detect_language(p)
        if not lang:
            excluded_not_source.append(rel)
            continue

        if _is_test_path(Path(rel)):
            excluded_tests.append(rel)
            continue

        included.append(ChangedFile(path=rel, language=lang, change_type=status or "?"))

    # Deterministic order
    included.sort(key=lambda f: (f.language, f.path))

    result["changed_files"] = [
        {"path": f.path, "language": f.language, "change_type": f.change_type} for f in included
    ]
    result["excluded"] = {
        "tests": sorted(set(excluded_tests)),
        "not_source": sorted(set(excluded_not_source)),
        "generated_or_vendor": sorted(set(excluded_generated)),
        "deleted": sorted(set(excluded_deleted)),
    }

    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
