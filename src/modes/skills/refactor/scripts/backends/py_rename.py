#!/usr/bin/env python3
"""Rename a Python symbol using rope."""
import json
import os
import sys


def json_error(error_type, message, install_hint="", fallback=True):
    print(json.dumps({
        "status": "error",
        "error_type": error_type,
        "message": message,
        "install_hint": install_hint,
        "fallback_available": fallback,
    }))
    sys.exit(1)


try:
    import rope.base.project
    import rope.refactor.rename
    from rope.base import libutils
except ImportError:
    json_error("tool_missing", "rope not found", "pip install rope")


def find_project_root(path):
    """Walk up to find a Python project root (pyproject.toml, setup.py, or .git)."""
    d = path if os.path.isdir(path) else os.path.dirname(path)
    d = os.path.abspath(d)
    while d != "/":
        if any(os.path.exists(os.path.join(d, m)) for m in
               ("pyproject.toml", "setup.py", "setup.cfg", ".git")):
            return d
        d = os.path.dirname(d)
    return os.path.abspath(path) if os.path.isdir(path) else os.path.dirname(os.path.abspath(path))


def find_symbol_offset(source, symbol):
    """Find the offset of a symbol definition in source code."""
    import re
    # Look for definition patterns first
    patterns = [
        rf"^(class\s+)({re.escape(symbol)})\b",
        rf"^(def\s+)({re.escape(symbol)})\b",
        rf"^({re.escape(symbol)})\s*[:=]",
    ]
    for pattern in patterns:
        for m in re.finditer(pattern, source, re.MULTILINE):
            return m.start(m.lastindex)

    # Fall back to first occurrence
    match = re.search(rf"\b{re.escape(symbol)}\b", source)
    if match:
        return match.start()
    return None


def main():
    if len(sys.argv) < 4:
        json_error("missing_arg", "Usage: py_rename.py <symbol> <new_name> <path> [line:col] [true|false]")

    symbol = sys.argv[1]
    new_name = sys.argv[2]
    path_arg = sys.argv[3]
    position = sys.argv[4] if len(sys.argv) > 4 else ""
    dry_run = sys.argv[5] == "true" if len(sys.argv) > 5 else False

    path_arg = os.path.abspath(path_arg)
    project_root = find_project_root(path_arg)

    project = rope.base.project.Project(project_root)
    try:
        if os.path.isfile(path_arg):
            rel_path = os.path.relpath(path_arg, project_root)
            resource = project.get_resource(rel_path)
        elif os.path.isdir(path_arg):
            resource = None
            # Search all python files for the symbol
            for f in project.get_files():
                if f.path.endswith(".py"):
                    source = f.read()
                    offset = find_symbol_offset(source, symbol)
                    if offset is not None:
                        resource = f
                        break
            if resource is None:
                json_error("symbol_not_found", f"Symbol '{symbol}' not found in {path_arg}")
        else:
            json_error("invalid_path", f"Path not found: {path_arg}")

        # Resolve offset
        if position:
            line, col = position.split(":")
            line, col = int(line), int(col)
            source = resource.read()
            lines = source.split("\n")
            offset = sum(len(lines[i]) + 1 for i in range(line - 1)) + (col - 1)
        elif os.path.isfile(path_arg):
            source = resource.read()
            offset = find_symbol_offset(source, symbol)
            if offset is None:
                json_error("symbol_not_found", f"Symbol '{symbol}' not found in {path_arg}")
        # else: offset already set from directory search above

        renamer = rope.refactor.rename.Rename(project, resource, offset)
        changes = renamer.get_changes(new_name)

        if dry_run:
            affected = set()
            for change in changes.changes:
                affected.add(change.resource.path)
            print(json.dumps({
                "status": "success",
                "command": "rename",
                "language": "python",
                "symbol": symbol,
                "new_name": new_name,
                "dry_run": True,
                "files_changed": [{"path": os.path.join(project_root, p)} for p in affected],
                "total_changes": len(affected),
            }))
        else:
            # Collect affected files before applying
            affected = {}
            for change in changes.changes:
                path = change.resource.path
                # Count occurrences of new_name in the new content
                new_content = change.new_contents
                count = new_content.count(new_name)
                affected[path] = count

            project.do(changes)

            print(json.dumps({
                "status": "success",
                "command": "rename",
                "language": "python",
                "symbol": symbol,
                "new_name": new_name,
                "files_changed": [
                    {"path": os.path.join(project_root, p), "changes": c}
                    for p, c in affected.items()
                ],
                "total_changes": len(affected),
                "dry_run": False,
            }))
    finally:
        project.close()


if __name__ == "__main__":
    main()
