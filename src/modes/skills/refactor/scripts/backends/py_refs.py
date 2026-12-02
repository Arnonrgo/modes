#!/usr/bin/env python3
"""Find all references to a Python symbol using rope."""
import json
import os
import re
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
    from rope.refactor import occurrences
except ImportError:
    json_error("tool_missing", "rope not found", "pip install rope")


def find_project_root(path):
    """Walk up to find a Python project root."""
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
    patterns = [
        rf"^(class\s+)({re.escape(symbol)})\b",
        rf"^(def\s+)({re.escape(symbol)})\b",
        rf"^({re.escape(symbol)})\s*[:=]",
    ]
    for pattern in patterns:
        for m in re.finditer(pattern, source, re.MULTILINE):
            return m.start(m.lastindex)
    match = re.search(rf"\b{re.escape(symbol)}\b", source)
    if match:
        return match.start()
    return None


def offset_to_line_col(source, offset):
    """Convert a character offset to line:col (1-based)."""
    line = source[:offset].count("\n") + 1
    last_newline = source.rfind("\n", 0, offset)
    col = offset - last_newline
    return line, col


def main():
    if len(sys.argv) < 3:
        json_error("missing_arg", "Usage: py_refs.py <symbol> <path> [line:col]")

    symbol = sys.argv[1]
    path_arg = sys.argv[2]
    position = sys.argv[3] if len(sys.argv) > 3 else ""

    path_arg = os.path.abspath(path_arg)
    project_root = find_project_root(path_arg)

    project = rope.base.project.Project(project_root)
    try:
        # Find the resource and offset for the symbol
        resource = None
        offset = None

        if os.path.isfile(path_arg):
            rel_path = os.path.relpath(path_arg, project_root)
            resource = project.get_resource(rel_path)
            if position:
                line, col = position.split(":")
                line, col = int(line), int(col)
                source = resource.read()
                lines = source.split("\n")
                offset = sum(len(lines[i]) + 1 for i in range(line - 1)) + (col - 1)
            else:
                source = resource.read()
                offset = find_symbol_offset(source, symbol)
                if offset is None:
                    json_error("symbol_not_found", f"Symbol '{symbol}' not found in {path_arg}")
        elif os.path.isdir(path_arg):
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

        # Find all occurrences using rope
        finder = occurrences.create_finder(project, symbol, resource, offset)
        refs = []

        for f in project.get_files():
            if not f.path.endswith(".py"):
                continue
            source = f.read()
            for occurrence in finder.find_occurrences(resource=f):
                occ_offset = occurrence.offset
                line, col = offset_to_line_col(source, occ_offset)
                lines = source.split("\n")
                context = lines[line - 1].strip() if line <= len(lines) else ""
                refs.append({
                    "path": os.path.join(project_root, f.path),
                    "line": line,
                    "col": col,
                    "context": context,
                })

        print(json.dumps({
            "status": "success",
            "command": "references",
            "language": "python",
            "symbol": symbol,
            "references": refs,
            "total_references": len(refs),
        }))
    finally:
        project.close()


if __name__ == "__main__":
    main()
