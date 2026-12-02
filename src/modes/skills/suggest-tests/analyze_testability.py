#!/usr/bin/env python3
"""
analyze_testability.py
---------------------
Analyze changed files (from changed_files.py) plus coverage data, and produce a
ranked list of high-value unit test suggestions.

Design goals:
- stdlib-only (Claude Code Skill helper)
- language-agnostic heuristics (regex-based)
- coverage-driven ranking when coverage exists
- graceful fallbacks when git or coverage artifacts are missing

Input:
- changed files JSON via --changed-files-json PATH (recommended), OR via stdin.
  Accepts:
    1) Output of changed_files.py (dict w/ "changed_files")
    2) A list of paths (strings) or objects {path, language}
- coverage via --coverage PATH (optional). Supported formats:
    - coverage.py JSON (coverage json -o coverage.json)
    - Istanbul/Jest JSON summary (coverage-summary.json)
    - lcov info (.lcov/.info)
    - Go coverprofile (cover.out)

Output:
{
  "repo_root": "...",
  "generated_at": "...",
  "weights": {...},
  "ranked": [ ... per-file results ... ],
  "errors": [...]
}
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple


# ============================================================================
# Weights (per plan)
# ============================================================================
WEIGHT_RISK = 0.35
WEIGHT_COVERAGE_GAP = 0.45
WEIGHT_MAINTAINABILITY = 0.20

# Scoring thresholds (mirrors Janus defaults; tweak as needed)
SCORE_HIGH_PRIORITY = 0.60
SCORE_MEDIUM_PRIORITY = 0.40

# Risk scoring constants (mirrors Janus)
COMPLEXITY_THRESHOLD = 15
EXTERNAL_DEPENDENCY_WEIGHT = 0.20
ERROR_PATH_MULTIPLIER = 1.5


# ============================================================================
# Data models
# ============================================================================


@dataclass(frozen=True)
class ChangedFile:
    path: str  # repo-relative
    language: str


@dataclass(frozen=True)
class CoverageInfo:
    line_total: int
    line_covered: int
    branch_total: int = 0
    branch_covered: int = 0
    missing_lines: Optional[Set[int]] = None  # when available


# ============================================================================
# Utilities
# ============================================================================


def _run(cmd: Sequence[str], cwd: Path, timeout: int = 20) -> Tuple[int, str, str]:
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
    code, out, _ = _run(["git", "rev-parse", "--show-toplevel"], cwd=start, timeout=10)
    if code != 0:
        return None
    root = out.strip()
    return Path(root).resolve() if root else None


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return ""


def _now_iso() -> str:
    return datetime.now(tz=timezone.utc).isoformat()


def _normalize_relpath(p: str) -> str:
    p = (p or "").strip()
    if p.startswith("./"):
        p = p[2:]
    p = p.lstrip("/")  # avoid accidental abs paths
    return p


def _count_regex(rx: re.Pattern[str], text: str) -> int:
    return len(rx.findall(text))


def _detect_language_from_path(path: str) -> str:
    suf = Path(path).suffix.lower()
    if suf == ".py":
        return "python"
    if suf in (".ts", ".tsx"):
        return "typescript"
    if suf in (".js", ".jsx", ".mjs", ".cjs"):
        return "javascript"
    if suf == ".go":
        return "go"
    if suf == ".rb":
        return "ruby"
    return "unknown"


# ============================================================================
# Git-derived maintainability signals
# ============================================================================


def _commits_90d(repo_root: Path, rel_path: str) -> int:
    code, out, _ = _run(
        ["git", "log", "--since=90 days ago", "--format=%H", "--", rel_path],
        cwd=repo_root,
        timeout=15,
    )
    if code != 0:
        return 0
    return len([ln for ln in out.splitlines() if ln.strip()])


def _days_since_last_change(repo_root: Path, rel_path: str) -> int:
    code, out, _ = _run(["git", "log", "-1", "--format=%ct", "--", rel_path], cwd=repo_root, timeout=10)
    ts = out.strip() if code == 0 else ""
    if not ts.isdigit():
        return 9999
    commit_dt = datetime.fromtimestamp(int(ts), tz=timezone.utc)
    return max((datetime.now(tz=timezone.utc) - commit_dt).days, 0)


# ============================================================================
# Scoring functions (simplified from Janus)
# ============================================================================


def calculate_risk_score(complexity: int, error_paths: int, total_paths: int, external_calls: int) -> float:
    complexity_score = min(complexity / COMPLEXITY_THRESHOLD, 1.0)
    error_handling_score = error_paths / total_paths if total_paths > 0 else 0.0
    external_deps_score = min(external_calls * EXTERNAL_DEPENDENCY_WEIGHT, 1.0)
    return 0.30 * complexity_score + 0.40 * error_handling_score + 0.30 * external_deps_score


def calculate_coverage_gap_score(
    uncovered_branches: int,
    total_branches: int,
    uncovered_lines: int,
    total_lines: int,
    has_untested_error_paths: bool,
) -> float:
    branch_gap = uncovered_branches / total_branches if total_branches > 0 else 0.0
    line_gap = uncovered_lines / total_lines if total_lines > 0 else 0.0
    gap_score = 0.70 * branch_gap + 0.30 * line_gap
    if has_untested_error_paths:
        gap_score *= ERROR_PATH_MULTIPLIER
    return min(gap_score, 1.0)


def calculate_maintainability_score(commits_90d: int, avg_commits_90d: float, days_since_last_change: int) -> float:
    churn_ratio = (commits_90d / avg_commits_90d) if avg_commits_90d > 0 else 0.0
    churn_score = min(churn_ratio, 1.0)
    recency_score = max(1.0 - (days_since_last_change / 365.0), 0.1)
    return min(0.55 * churn_score + 0.45 * recency_score, 1.0)


def calculate_value_score(risk: float, coverage_gap: float, maintainability: float) -> float:
    return WEIGHT_RISK * risk + WEIGHT_COVERAGE_GAP * coverage_gap + WEIGHT_MAINTAINABILITY * maintainability


def priority_label(score: float) -> str:
    if score >= SCORE_HIGH_PRIORITY:
        return "HIGH"
    if score >= SCORE_MEDIUM_PRIORITY:
        return "MEDIUM"
    return "LOW"


# ============================================================================
# Heuristic patterns (language-agnostic-ish)
# ============================================================================


def _regexes_for_language(lang: str) -> Tuple[re.Pattern[str], re.Pattern[str], re.Pattern[str]]:
    lang = (lang or "unknown").lower()

    if lang == "python":
        branch_rx = re.compile(r"\b(if|elif|for|while|match|case|try|except)\b")
        error_rx = re.compile(r"\braise\b|\bexcept\b|assert\s+")
        io_rx = re.compile(
            r"\b(requests\.|httpx\.|urllib\.|aiohttp\.|subprocess\.|os\.|socket\.|open\(|Path\(|sqlite3\.|psycopg|mysql|redis)\b"
        )
        return branch_rx, error_rx, io_rx

    if lang in ("javascript", "typescript"):
        branch_rx = re.compile(r"\b(if|else if|for|while|switch|case|catch)\b|&&|\|\||\?\s*:")
        error_rx = re.compile(r"\bthrow\b|Promise\.reject\(|new\s+Error\(|\bcatch\b")
        io_rx = re.compile(
            r"\b(fetch\(|axios\.|superagent\.|http\.|https\.|fs\.|pg\.|redis\.|mongoose\.|mongodb\.|amqplib\.|kafkajs\.|s3\.|sns\.|sqs\.|grpc\.)"
        )
        return branch_rx, error_rx, io_rx

    if lang == "go":
        branch_rx = re.compile(r"\b(if|for|switch|case)\b|&&|\|\|")
        error_rx = re.compile(r"panic\(|errors\.New\(|fmt\.Errorf\(|return\s+err")
        io_rx = re.compile(r"\b(http\.|net/http|database/sql|os\.|exec\.)")
        return branch_rx, error_rx, io_rx

    # Generic fallback
    branch_rx = re.compile(r"\b(if|for|while|switch|case|catch|except)\b|&&|\|\||\?")
    error_rx = re.compile(r"\b(throw|raise|panic)\b|new\s+Error\(|Exception")
    io_rx = re.compile(r"\b(http|https|db|sql|redis|fs|open\(|fetch\(|axios|requests)\b", re.IGNORECASE)
    return branch_rx, error_rx, io_rx


def _suggest_strategy(lang: str, external_calls: int, text: str) -> str:
    if external_calls <= 0:
        return "unit"
    # Light heuristics: prefer mocks for I/O boundaries.
    lowered = (text or "").lower()
    if any(tok in lowered for tok in ("database", "sql", "redis", "postgres", "mysql")):
        return "mocks (db client)"
    if any(tok in lowered for tok in ("http", "requests", "fetch", "axios")):
        return "mocks (http client)"
    return "mocks"


# ============================================================================
# Coverage parsing
# ============================================================================


def _resolve_coverage_key(repo_root: Path, raw: str) -> Path:
    p = Path(raw)
    if p.is_absolute():
        return p.resolve()
    return (repo_root / raw).resolve()


def _parse_coverage_json(repo_root: Path, data: Dict[str, Any]) -> Dict[Path, CoverageInfo]:
    cov: Dict[Path, CoverageInfo] = {}

    # coverage.py JSON: {"files": { "path": {"summary": {...}, "missing_lines": [...] } } }
    if isinstance(data.get("files"), dict):
        any_covpy = False
        for raw_path, entry in data["files"].items():
            if not isinstance(entry, dict):
                continue
            summary = entry.get("summary")
            if isinstance(summary, dict) and ("num_statements" in summary or "covered_lines" in summary):
                any_covpy = True
                p = _resolve_coverage_key(repo_root, str(raw_path))
                lt = int(summary.get("num_statements", 0) or 0)
                lc = int(summary.get("covered_lines", 0) or 0)
                bt = int(summary.get("num_branches", 0) or 0)
                bc = int(summary.get("covered_branches", 0) or 0)
                missing_lines_raw = entry.get("missing_lines")
                missing_lines: Optional[Set[int]] = None
                if isinstance(missing_lines_raw, list):
                    missing_lines = {int(x) for x in missing_lines_raw if isinstance(x, int) or (isinstance(x, str) and x.isdigit())}
                cov[p] = CoverageInfo(line_total=lt, line_covered=lc, branch_total=bt, branch_covered=bc, missing_lines=missing_lines)

        if any_covpy:
            return cov

        # Istanbul/Jest summary JSON: {"total": {...}, "<file>": {"lines": {...}, "branches": {...}}}
        any_istanbul = False
        for raw_path, entry in data["files"].items():
            if raw_path == "total" or not isinstance(entry, dict):
                continue
            lines = entry.get("lines", {})
            branches = entry.get("branches", {})
            if not (isinstance(lines, dict) and isinstance(branches, dict)):
                continue
            any_istanbul = True
            p = _resolve_coverage_key(repo_root, str(raw_path))
            lt = int(lines.get("total", 0) or 0)
            lc = int(lines.get("covered", 0) or 0)
            bt = int(branches.get("total", 0) or 0)
            bc = int(branches.get("covered", 0) or 0)
            cov[p] = CoverageInfo(line_total=lt, line_covered=lc, branch_total=bt, branch_covered=bc)

        if any_istanbul:
            return cov

    # coverage-summary.json shape: {"total": {...}, "<file>": {"lines": {...}, "branches": {...}}}
    if any(isinstance(v, dict) for v in data.values()):
        any_summary = False
        for raw_path, entry in data.items():
            if raw_path == "total" or not isinstance(entry, dict):
                continue
            lines = entry.get("lines", {})
            branches = entry.get("branches", {})
            if not (isinstance(lines, dict) and isinstance(branches, dict)):
                continue
            any_summary = True
            p = _resolve_coverage_key(repo_root, str(raw_path))
            lt = int(lines.get("total", 0) or 0)
            lc = int(lines.get("covered", 0) or 0)
            bt = int(branches.get("total", 0) or 0)
            bc = int(branches.get("covered", 0) or 0)
            cov[p] = CoverageInfo(line_total=lt, line_covered=lc, branch_total=bt, branch_covered=bc)
        if any_summary:
            return cov

    return cov


def _parse_lcov(repo_root: Path, text: str) -> Dict[Path, CoverageInfo]:
    cov: Dict[Path, CoverageInfo] = {}
    current: Optional[Path] = None
    line_total = 0
    line_covered = 0
    branch_total = 0
    branch_covered = 0
    missing_lines: Set[int] = set()

    def flush() -> None:
        nonlocal current, line_total, line_covered, branch_total, branch_covered, missing_lines
        if current is None:
            return
        cov[current] = CoverageInfo(
            line_total=line_total,
            line_covered=line_covered,
            branch_total=branch_total,
            branch_covered=branch_covered,
            missing_lines=set(missing_lines) if missing_lines else None,
        )
        current = None
        line_total = line_covered = branch_total = branch_covered = 0
        missing_lines = set()

    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("SF:"):
            flush()
            sf = line[3:].strip()
            current = _resolve_coverage_key(repo_root, sf)
            continue
        if current is None:
            continue
        if line.startswith("DA:"):
            # DA:<line>,<count>
            try:
                ln_s, cnt_s = line[3:].split(",", 1)
                ln = int(ln_s)
                cnt = int(cnt_s.split(",")[0])
            except Exception:
                continue
            line_total += 1
            if cnt > 0:
                line_covered += 1
            else:
                missing_lines.add(ln)
            continue
        if line.startswith("BRDA:"):
            # BRDA:<line>,<block>,<branch>,<taken>
            try:
                parts = line[5:].split(",")
                taken = parts[3] if len(parts) > 3 else "-"
            except Exception:
                continue
            branch_total += 1
            if taken not in ("0", "-", ""):
                branch_covered += 1
            continue
        if line == "end_of_record":
            flush()
            continue

    flush()
    return cov


def _parse_go_coverprofile(repo_root: Path, text: str) -> Dict[Path, CoverageInfo]:
    """
    Very small coverprofile parser:
    - Expand statement ranges to per-line sets (approx).
    - Branch coverage isn't represented; branch totals remain 0.
    """
    cov: Dict[Path, CoverageInfo] = {}
    if not text:
        return cov
    lines = text.splitlines()
    if not lines:
        return cov
    # First line: mode: set|count|atomic
    covered: Dict[Path, Set[int]] = {}
    uncovered: Dict[Path, Set[int]] = {}

    for raw in lines[1:]:
        line = raw.strip()
        if not line:
            continue
        # path/file.go:34.2,36.20 2 1
        try:
            file_part, rest = line.split(":", 1)
            ranges_part, counts_part = rest.split(" ", 1)
            start_str, end_str = ranges_part.split(",")
            start_line = int(start_str.split(".")[0])
            end_line = int(end_str.split(".")[0])
            count = int(counts_part.split()[1])
        except Exception:
            continue
        p = _resolve_coverage_key(repo_root, file_part)
        rng = set(range(start_line, end_line + 1))
        if count > 0:
            covered.setdefault(p, set()).update(rng)
        else:
            uncovered.setdefault(p, set()).update(rng)

    for p, miss in uncovered.items():
        cov_lines = covered.get(p, set())
        miss = set(miss)
        miss.difference_update(cov_lines)
        all_lines = set(miss) | set(cov_lines)
        cov[p] = CoverageInfo(
            line_total=len(all_lines),
            line_covered=len(cov_lines),
            branch_total=0,
            branch_covered=0,
            missing_lines=miss if miss else None,
        )

    # Files with only covered ranges (no uncovered entries)
    for p, cov_lines in covered.items():
        if p in cov:
            continue
        cov[p] = CoverageInfo(
            line_total=len(cov_lines),
            line_covered=len(cov_lines),
            branch_total=0,
            branch_covered=0,
            missing_lines=None,
        )

    return cov


def load_coverage(repo_root: Path, coverage_path: Optional[Path]) -> Tuple[Dict[Path, CoverageInfo], List[str]]:
    if coverage_path is None:
        return {}, []
    errors: List[str] = []
    if not coverage_path.exists():
        return {}, [f"Coverage path not found: {coverage_path}"]

    try:
        raw = coverage_path.read_text(encoding="utf-8", errors="ignore")
    except Exception as e:
        return {}, [f"Failed to read coverage file: {type(e).__name__}: {e}"]

    if coverage_path.suffix.lower() == ".json":
        try:
            data = json.loads(raw)
        except Exception as e:
            return {}, [f"Invalid JSON coverage: {type(e).__name__}: {e}"]
        cov = _parse_coverage_json(repo_root, data if isinstance(data, dict) else {})
        if cov:
            return cov, []
        return {}, ["Unrecognized JSON coverage format (supported: coverage.py JSON, coverage-summary.json)."]

    if coverage_path.suffix.lower() in (".lcov", ".info"):
        cov = _parse_lcov(repo_root, raw)
        return cov, ([] if cov else ["No LCOV records parsed."])

    # Heuristic: treat as go coverprofile if first line starts with "mode:"
    first = raw.splitlines()[0].strip() if raw.splitlines() else ""
    if first.startswith("mode:"):
        cov = _parse_go_coverprofile(repo_root, raw)
        return cov, ([] if cov else ["No coverprofile records parsed."])

    return {}, [f"Unsupported coverage format: {coverage_path.name}"]


# ============================================================================
# Changed files input parsing
# ============================================================================


def load_changed_files(payload: Any) -> Tuple[Optional[str], List[ChangedFile], List[str]]:
    errors: List[str] = []

    if isinstance(payload, dict):
        repo_root = payload.get("repo_root")
        changed = payload.get("changed_files")
        if isinstance(changed, list):
            out: List[ChangedFile] = []
            for item in changed:
                if isinstance(item, dict):
                    path = _normalize_relpath(str(item.get("path", "")))
                    if not path:
                        continue
                    lang = str(item.get("language") or _detect_language_from_path(path))
                    out.append(ChangedFile(path=path, language=lang))
                elif isinstance(item, str):
                    path = _normalize_relpath(item)
                    if path:
                        out.append(ChangedFile(path=path, language=_detect_language_from_path(path)))
            return (str(repo_root) if repo_root else None), out, []

        # Support list-of-paths under "files"
        files = payload.get("files")
        if isinstance(files, list):
            out = [ChangedFile(path=_normalize_relpath(str(p)), language=_detect_language_from_path(str(p))) for p in files if str(p).strip()]
            return (str(repo_root) if repo_root else None), out, []

        errors.append("Invalid changed-files JSON: expected key 'changed_files' (list).")
        return (str(repo_root) if repo_root else None), [], errors

    if isinstance(payload, list):
        out2: List[ChangedFile] = []
        for item in payload:
            if isinstance(item, str):
                path = _normalize_relpath(item)
                if path:
                    out2.append(ChangedFile(path=path, language=_detect_language_from_path(path)))
            elif isinstance(item, dict):
                path = _normalize_relpath(str(item.get("path", "")))
                if path:
                    out2.append(ChangedFile(path=path, language=str(item.get("language") or _detect_language_from_path(path))))
        return None, out2, []

    return None, [], ["Unrecognized changed-files input (expected JSON object or list)."]


def _load_json_from_path_or_stdin(path: Optional[Path]) -> Any:
    if path is not None:
        return json.loads(path.read_text(encoding="utf-8", errors="ignore") or "null")
    if sys.stdin is not None and not sys.stdin.isatty():
        data = sys.stdin.read()
        if data.strip():
            return json.loads(data)
    return None


# ============================================================================
# Analysis
# ============================================================================


def _match_coverage(repo_root: Path, cov_by_path: Dict[Path, CoverageInfo], abs_path: Path, lang: str) -> Optional[CoverageInfo]:
    abs_path = abs_path.resolve()
    if abs_path in cov_by_path:
        return cov_by_path[abs_path]

    # Try relative key
    rel = None
    try:
        rel = abs_path.relative_to(repo_root).as_posix()
    except Exception:
        rel = None
    if rel:
        rel_key = (repo_root / rel).resolve()
        if rel_key in cov_by_path:
            return cov_by_path[rel_key]

    # TS->JS mapping (common when coverage reports compiled output)
    if lang == "typescript":
        js_path = abs_path.with_suffix(".js").resolve()
        if js_path in cov_by_path:
            return cov_by_path[js_path]

    # Suffix match fallback (last resort)
    rel_str = rel or abs_path.as_posix()
    rel_js = rel_str.rsplit(".", 1)[0] + ".js" if "." in rel_str else rel_str + ".js"
    for k, v in cov_by_path.items():
        ks = k.as_posix()
        if ks.endswith(rel_str) or ks.endswith(rel_js):
            return v
    return None


def analyze(repo_root: Path, changed_files: List[ChangedFile], cov_by_path: Dict[Path, CoverageInfo]) -> Tuple[List[Dict[str, Any]], List[str]]:
    errors: List[str] = []
    ranked: List[Dict[str, Any]] = []

    if not changed_files:
        return [], ["No changed source files provided."]

    # Precompute churn baseline
    churns: List[int] = []
    for f in changed_files:
        churns.append(_commits_90d(repo_root, f.path))
    avg_churn = (sum(churns) / len(churns)) if churns else 0.0

    for idx, f in enumerate(changed_files):
        rel_path = _normalize_relpath(f.path)
        abs_path = (repo_root / rel_path).resolve()
        text = _read_text(abs_path)
        if not text:
            errors.append(f"Could not read file: {rel_path}")

        branch_rx, error_rx, io_rx = _regexes_for_language(f.language)
        complexity = _count_regex(branch_rx, text)
        error_paths = _count_regex(error_rx, text)
        external_calls = _count_regex(io_rx, text)
        total_paths = max(complexity, 1)

        commits_90d = churns[idx] if idx < len(churns) else _commits_90d(repo_root, rel_path)
        days_since = _days_since_last_change(repo_root, rel_path)

        risk = calculate_risk_score(complexity, error_paths, total_paths, external_calls)
        maintainability = calculate_maintainability_score(commits_90d, avg_churn, days_since)

        cov_entry = _match_coverage(repo_root, cov_by_path, abs_path, f.language)
        coverage_known = cov_entry is not None and cov_entry.line_total > 0

        uncovered_lines = 0
        total_lines = max(len(text.splitlines()), 1)
        uncovered_branches = 0
        total_branches = total_paths
        missing_lines: Optional[Set[int]] = None

        if cov_entry is not None:
            total_lines = max(cov_entry.line_total, 0) or total_lines
            uncovered_lines = max(cov_entry.line_total - cov_entry.line_covered, 0)
            missing_lines = cov_entry.missing_lines
            if cov_entry.branch_total > 0:
                total_branches = cov_entry.branch_total
                uncovered_branches = max(cov_entry.branch_total - cov_entry.branch_covered, 0)

        # Determine whether error-handling appears uncovered (best-effort)
        has_untested_error_paths = False
        if missing_lines and text:
            src_lines = text.splitlines()
            for ln in missing_lines:
                if 1 <= ln <= len(src_lines) and error_rx.search(src_lines[ln - 1]):
                    has_untested_error_paths = True
                    break
        else:
            has_untested_error_paths = bool(error_paths > 0 and uncovered_lines > 0)

        coverage_gap = (
            calculate_coverage_gap_score(
                uncovered_branches,
                total_branches,
                uncovered_lines,
                total_lines,
                has_untested_error_paths,
            )
            if coverage_known
            else 0.0
        )

        score = calculate_value_score(risk, coverage_gap, maintainability)
        priority = priority_label(score)

        strategy = _suggest_strategy(f.language, external_calls, text)

        reasons: List[str] = []
        if coverage_known:
            line_pct = (100.0 * (cov_entry.line_covered / cov_entry.line_total)) if cov_entry and cov_entry.line_total else 0.0
            reasons.append(f"coverage gap: {round(line_pct, 1)}% lines covered")
            if cov_entry and cov_entry.branch_total > 0:
                br_pct = (100.0 * (cov_entry.branch_covered / cov_entry.branch_total)) if cov_entry.branch_total else 0.0
                reasons.append(f"coverage gap: {round(br_pct, 1)}% branches covered")
        else:
            reasons.append("coverage: no data for this file (run tests with coverage)")

        if complexity >= COMPLEXITY_THRESHOLD:
            reasons.append(f"high complexity (branch tokens={complexity})")
        elif complexity >= 8:
            reasons.append(f"moderate complexity (branch tokens={complexity})")

        if error_paths > 0:
            reasons.append(f"error handling present (error tokens={error_paths})")
            if has_untested_error_paths and coverage_known:
                reasons.append("error-handling appears uncovered (heuristic)")

        if external_calls > 0:
            reasons.append(f"external I/O present (tokens={external_calls})")

        if commits_90d >= max(3, int(avg_churn * 1.5) if avg_churn else 3):
            reasons.append(f"high churn (commits 90d={commits_90d})")

        ranked.append(
            {
                "path": rel_path,
                "language": f.language,
                "score": round(score, 3),
                "priority": priority,
                "suggested_strategy": strategy,
                "dimensions": {
                    "risk": round(risk, 3),
                    "coverage_gap": round(coverage_gap, 3),
                    "maintainability": round(maintainability, 3),
                },
                "metrics": {
                    "complexity": complexity,
                    "error_paths": error_paths,
                    "external_calls": external_calls,
                    "commits_90d": commits_90d,
                    "days_since_last_change": days_since,
                },
                "coverage": {
                    "known": bool(coverage_known),
                    "lines": {
                        "covered": (int(cov_entry.line_covered) if cov_entry and coverage_known else None),
                        "total": (int(cov_entry.line_total) if cov_entry and coverage_known else None),
                        "uncovered": (int(uncovered_lines) if coverage_known else None),
                    },
                    "branches": {
                        "covered": (int(cov_entry.branch_covered) if cov_entry and cov_entry.branch_total > 0 else None),
                        "total": (int(cov_entry.branch_total) if cov_entry and cov_entry.branch_total > 0 else None),
                        "uncovered": (int(uncovered_branches) if cov_entry and cov_entry.branch_total > 0 else None),
                    },
                    "missing_lines_count": (len(missing_lines) if missing_lines else None),
                },
                "reasons": reasons,
            }
        )

    ranked.sort(key=lambda r: r["score"], reverse=True)
    return ranked, errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Rank changed files for high-value unit tests.")
    parser.add_argument("--changed-files-json", type=str, default=None, help="Path to changed_files.py JSON output.")
    parser.add_argument("--coverage", type=str, default=None, help="Path to coverage artifact (json/lcov/coverprofile).")
    parser.add_argument("--repo-root", type=str, default=".", help="Repo root (auto-detected if omitted).")
    parser.add_argument("--limit", type=int, default=25, help="Max results to return.")
    args = parser.parse_args()

    start = Path(args.repo_root).resolve()
    repo_root = _git_root(start) or start

    payload = None
    errors: List[str] = []
    try:
        payload = _load_json_from_path_or_stdin(Path(args.changed_files_json) if args.changed_files_json else None)
    except Exception as e:
        errors.append(f"Failed to read changed files JSON: {type(e).__name__}: {e}")
        payload = None

    repo_from_payload, changed_files, errs = load_changed_files(payload)
    errors.extend(errs)

    if repo_from_payload:
        repo_root = Path(repo_from_payload).resolve()

    cov_by_path: Dict[Path, CoverageInfo] = {}
    if args.coverage:
        cov_by_path, cov_errs = load_coverage(repo_root, Path(args.coverage).resolve())
        errors.extend(cov_errs)

    ranked, analysis_errs = analyze(repo_root, changed_files, cov_by_path)
    errors.extend(analysis_errs)

    out = {
        "repo_root": str(repo_root),
        "generated_at": _now_iso(),
        "weights": {
            "risk": WEIGHT_RISK,
            "coverage_gap": WEIGHT_COVERAGE_GAP,
            "maintainability": WEIGHT_MAINTAINABILITY,
        },
        "ranked": ranked[: max(args.limit, 0)],
        "errors": errors,
    }

    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
