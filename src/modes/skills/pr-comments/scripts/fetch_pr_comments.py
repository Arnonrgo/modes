#!/usr/bin/env python3
"""
Fetch all comments from a GitHub PR using `gh` and extract structured data.

Handles:
  - Top-level PR comments (including Qodo bot suggestions)
  - Review-level comments (approve, request changes, comment)
  - Inline review comments (on specific files/lines)

Outputs JSON to stdout. Designed to be stdlib-only.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from typing import Any, Dict, List, Optional


def _die(message: str, exit_code: int = 2) -> None:
    print(message, file=sys.stderr)
    raise SystemExit(exit_code)


def _run_gh(args: List[str]) -> str:
    cmd = ["gh", *args]
    try:
        proc = subprocess.run(cmd, check=False, capture_output=True, text=True)
    except FileNotFoundError:
        _die("ERROR: `gh` not found in PATH. Install GitHub CLI or run without this script.")

    if proc.returncode != 0:
        stderr = (proc.stderr or "").strip()
        hint = (
            "Hint: ensure you are in a git repo with a GitHub remote and run `gh auth status`."
        )
        _die(f"ERROR: command failed: {' '.join(cmd)}\n{stderr}\n{hint}")

    return proc.stdout


# ---------------------------------------------------------------------------
# Qodo-specific extraction
# ---------------------------------------------------------------------------


def _strip_html(s: str) -> str:
    """Remove HTML tags and collapse whitespace."""
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s)).strip()


def _clean_cell(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip()).strip("|").strip()


def _extract_suggestions_from_table(body: str) -> List[Dict[str, str]]:
    """
    Legacy parser: extracts rows from a markdown table (old Qodo format):

    | Category | Suggestion | Impact |
    | --- | --- | --- |
    | ... | ... | ... |
    """
    lines = body.splitlines()

    def is_header(line: str) -> bool:
        ll = line.lower()
        return (
            "|" in line
            and "category" in ll
            and "suggestion" in ll
            and "impact" in ll
        )

    suggestions: List[Dict[str, str]] = []
    i = 0
    while i < len(lines):
        if not is_header(lines[i]):
            i += 1
            continue

        i += 1
        if i < len(lines) and re.match(r"^\s*\|?\s*:?-{2,}", lines[i]):
            i += 1

        while i < len(lines):
            line = lines[i].rstrip()
            if "|" not in line:
                break
            if re.match(r"^\s*\|?\s*:?-{2,}\s*(\|\s*:?-{2,}\s*)+\|?\s*$", line):
                i += 1
                continue

            parts = [p for p in line.split("|")]
            parts = [_clean_cell(p) for p in parts if _clean_cell(p)]
            if len(parts) >= 3:
                suggestions.append(
                    {
                        "category": parts[0],
                        "suggestion": parts[1],
                        "impact": parts[2],
                    }
                )
            i += 1

        continue

    return suggestions


def _extract_suggestions_from_details(body: str) -> List[Dict[str, str]]:
    """
    Current parser: extracts numbered items from Qodo's HTML <details>/<summary> format.

    Each item looks like:
      <details>
      <summary>  1.  <b><i>title</i></b> <code>label</code> <code>severity</code></summary>
      ...
      <details open><summary>Description</summary><pre>• bullet points</pre></details>
      <details open><summary>Code</summary><code>[file[lines]](url)</code>...</details>
      ...
      </details>
    """
    suggestions: List[Dict[str, str]] = []

    # Match top-level numbered items in summaries
    # Pattern: number. title <code>label</code> <code>severity</code>
    item_pattern = re.compile(
        r"<summary>\s*(\d+)\.\s*(.*?)</summary>", re.DOTALL
    )

    # Split body into top-level detail blocks for each numbered item
    items = list(item_pattern.finditer(body))
    for idx, match in enumerate(items):
        number = match.group(1)
        summary_html = match.group(2)

        title = _strip_html(summary_html).strip()

        # Extract labels from <code> tags in the summary
        labels = re.findall(r"<code>([^<]+)</code>", summary_html)
        category = ""
        severity = ""
        for label in labels:
            label_clean = label.strip()
            if any(k in label_clean for k in ["Bug", "Rule", "Requirement"]):
                category = label_clean
            elif any(k in label_clean for k in ["Reliability", "Security", "Functionality"]):
                severity = label_clean

        # Extract the description from the <pre> block inside the item
        start = match.end()
        end = items[idx + 1].start() if idx + 1 < len(items) else len(body)
        block = body[start:end]

        desc_match = re.search(
            r"<summary>\s*Description\s*</summary>\s*.*?<pre>(.*?)</pre>",
            block,
            re.DOTALL,
        )
        description = _strip_html(desc_match.group(1)) if desc_match else ""

        # Extract file references from <code> blocks that contain file paths
        file_refs = re.findall(
            r"<code>\[([^\]]+\[[^\]]+\])\]\(([^)]+)\)</code>", block
        )
        files = [ref[0] for ref in file_refs]

        suggestions.append(
            {
                "number": number,
                "title": title,
                "category": category,
                "severity": severity,
                "description": description,
                "files": ", ".join(files) if files else "",
            }
        )

    return suggestions


def extract_suggestions_from_body(body: str) -> List[Dict[str, str]]:
    """
    Extract suggestions from a Qodo Code Review comment body.

    Tries the current HTML <details> format first, falls back to the legacy
    markdown table format for backward compatibility.
    """
    suggestions = _extract_suggestions_from_details(body)
    if suggestions:
        return suggestions
    return _extract_suggestions_from_table(body)


def classify_qodo_comment(body: str) -> str:
    """
    Classify a Qodo comment as 'walkthrough' or 'code_review'.

    - Walkthrough/Summary: contains 'Review Summary by Qodo', file change lists
    - Code Review: contains 'Code Review by Qodo', numbered suggestions with labels
    """
    if re.search(r"Review Summary by Qodo", body):
        return "walkthrough"
    if re.search(r"Code Review by Qodo", body):
        return "code_review"
    # Heuristic fallback: if it has numbered suggestions with severity labels
    if re.search(r"<code>[^<]*Bug", body) or re.search(r"<code>[^<]*Rule", body):
        return "code_review"
    return "unknown"


def is_qodo_comment(author_login: str, body: str) -> bool:
    if "qodo" in author_login.lower():
        return True
    if re.search(r"\bqodo\b", body, flags=re.IGNORECASE):
        return True
    if re.search(r"\bpr code suggestions\b", body, flags=re.IGNORECASE):
        return True
    return False


# ---------------------------------------------------------------------------
# Comment summarisation helpers
# ---------------------------------------------------------------------------


def _summarise_body(body: str, max_lines: int = 20) -> str:
    """Return a short preview of the comment body (first N lines)."""
    lines = body.strip().splitlines()
    if len(lines) <= max_lines:
        return body.strip()
    return "\n".join(lines[:max_lines]) + f"\n... ({len(lines) - max_lines} more lines)"


# ---------------------------------------------------------------------------
# Fetchers
# ---------------------------------------------------------------------------


def _get_pr_metadata(pr_selector: List[str]) -> Dict[str, Any]:
    """Fetch PR metadata, top-level comments, and reviews."""
    raw = _run_gh(
        [
            "pr",
            "view",
            *pr_selector,
            "--json",
            "number,title,url,comments,reviews",
        ]
    )
    try:
        return json.loads(raw)
    except json.JSONDecodeError as e:
        _die(f"ERROR: failed to parse JSON from gh: {e}")
    return {}  # unreachable, keeps type checkers happy


def _get_review_comments(pr_number: int) -> List[Dict[str, Any]]:
    """Fetch inline review comments (comments on specific diff lines)."""
    raw = _run_gh(
        [
            "api",
            f"repos/{{owner}}/{{repo}}/pulls/{pr_number}/comments",
            "--paginate",
        ]
    )
    try:
        comments = json.loads(raw)
        if isinstance(comments, list):
            return comments
        return []
    except json.JSONDecodeError:
        # Paginated output may concatenate multiple JSON arrays; try to fix.
        try:
            fixed = "[" + raw.replace("]\n[", ",").replace("][", ",") + "]"
            # Sometimes gh --paginate wraps in an outer array already
            parsed = json.loads(fixed)
            if isinstance(parsed, list) and parsed and isinstance(parsed[0], list):
                # Flatten nested arrays
                return [item for sublist in parsed for item in sublist]
            return parsed if isinstance(parsed, list) else []
        except json.JSONDecodeError:
            print("WARNING: could not parse inline review comments", file=sys.stderr)
            return []


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Fetch all comments for the active PR and extract structured data."
    )
    parser.add_argument(
        "--pr",
        dest="pr",
        default=None,
        help="PR number, URL, or branch. Defaults to the PR for the current branch.",
    )
    parser.add_argument(
        "--include-body",
        action="store_true",
        help="Include full comment bodies in output (can be large).",
    )
    args = parser.parse_args(argv)

    if shutil.which("gh") is None:
        _die("ERROR: `gh` not found in PATH. Install GitHub CLI to use this script.")

    pr_selector: List[str] = [args.pr] if args.pr else []

    # -- Fetch PR data -------------------------------------------------------
    data = _get_pr_metadata(pr_selector)

    pr_info = {
        "number": data.get("number"),
        "title": data.get("title"),
        "url": data.get("url"),
    }

    # -- Process top-level comments ------------------------------------------
    qodo_comments: List[Dict[str, Any]] = []
    qodo_suggestions: List[Dict[str, Any]] = []
    general_comments: List[Dict[str, Any]] = []

    for c in data.get("comments", []) or []:
        author = c.get("author") or {}
        author_login = author.get("login") or author.get("name") or ""
        body = c.get("body") or ""

        if is_qodo_comment(author_login, body):
            comment_type = classify_qodo_comment(body)
            suggestions = (
                extract_suggestions_from_body(body)
                if comment_type == "code_review"
                else []
            )
            comment_out: Dict[str, Any] = {
                "author": author_login,
                "comment_type": comment_type,
                "createdAt": c.get("createdAt"),
                "url": c.get("url"),
                "suggestions": suggestions,
            }
            if args.include_body:
                comment_out["body"] = body

            qodo_comments.append(comment_out)

            for s in suggestions:
                qodo_suggestions.append({**s, "source_comment_url": c.get("url")})
        else:
            comment_out = {
                "author": author_login,
                "createdAt": c.get("createdAt"),
                "url": c.get("url"),
                "preview": _summarise_body(body),
            }
            if args.include_body:
                comment_out["body"] = body

            general_comments.append(comment_out)

    # -- Process reviews (approve / request-changes / comment) ---------------
    reviews: List[Dict[str, Any]] = []
    for r in data.get("reviews", []) or []:
        author = r.get("author") or {}
        author_login = author.get("login") or author.get("name") or ""
        body = (r.get("body") or "").strip()
        state = r.get("state") or ""

        review_out: Dict[str, Any] = {
            "author": author_login,
            "state": state,
            "submittedAt": r.get("submittedAt"),
        }

        if body:
            review_out["preview"] = _summarise_body(body)
            if args.include_body:
                review_out["body"] = body

        reviews.append(review_out)

    # -- Process inline review comments (on specific diff lines) -------------
    inline_comments: List[Dict[str, Any]] = []
    pr_number = data.get("number")
    if pr_number:
        raw_inline = _get_review_comments(pr_number)
        for ic in raw_inline:
            user = ic.get("user") or {}
            body = ic.get("body") or ""
            inline_out: Dict[str, Any] = {
                "author": user.get("login", ""),
                "path": ic.get("path", ""),
                "line": ic.get("line") or ic.get("original_line"),
                "side": ic.get("side", ""),
                "diff_hunk": ic.get("diff_hunk", ""),
                "createdAt": ic.get("created_at"),
                "url": ic.get("html_url"),
                "preview": _summarise_body(body),
            }
            if args.include_body:
                inline_out["body"] = body

            inline_comments.append(inline_out)

    # -- Build output --------------------------------------------------------
    out: Dict[str, Any] = {
        "pr": pr_info,
        "summary": {
            "qodo_comments": len(qodo_comments),
            "qodo_suggestions": len(qodo_suggestions),
            "general_comments": len(general_comments),
            "reviews": len(reviews),
            "inline_comments": len(inline_comments),
            "total_items": (
                len(qodo_suggestions)
                + len(general_comments)
                + len(reviews)
                + len(inline_comments)
            ),
        },
        "qodo_comments": qodo_comments,
        "qodo_suggestions": qodo_suggestions,
        "general_comments": general_comments,
        "reviews": reviews,
        "inline_comments": inline_comments,
    }

    print(json.dumps(out, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
