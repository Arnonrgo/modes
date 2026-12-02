---
name: suggest-tests
description: "Suggest tests for changed files: analyze coverage gaps, rank by risk, and generate unit tests"
allowed-tools: default
---

# Skill: suggest-tests

This skill focuses on **changed files since the last commit** (or current working tree changes) and prioritizes **tests that cover genuinely uncovered code**.

## Requirements

**Python 3.9+** — The helper scripts use only the Python standard library (no pip install needed).

If `python` is not available, check for `python3`:
```bash
python3 --version  # Should be 3.9 or higher
```

## Files

- `skills/suggest-tests/changed_files.py`: emits JSON describing changed source files (filters tests/configs/generated)
- `skills/suggest-tests/analyze_testability.py`: ranks changed files by **Risk + Coverage Gap + Maintainability** (JSON in → JSON out)

## Workflow

### 1) Get changed files

```bash
python3 skills/suggest-tests/changed_files.py > /tmp/changed_files.json
```

If you want to force a specific diff mode:
- staged only: `--mode cached`
- working tree vs HEAD (staged + unstaged + untracked): `--mode working-tree`
- last commit: `--mode last-commit`

### 2) Run tests with coverage (agent-driven)

Decide how to run tests by inspecting the repo:
- Python: `pyproject.toml`, `pytest.ini`, `tox.ini`, `requirements*`
- JS/TS: `package.json` scripts, `vitest.config.*`, `jest.config.*`
- Go: `go.mod`, `Makefile`

Run the project's unit tests **with coverage enabled**, and produce one of these artifacts:
- **coverage.py JSON** (preferred for Python): `coverage.json`
- **Istanbul/Jest summary**: `coverage/coverage-summary.json`
- **LCOV**: `coverage.lcov` / `lcov.info`
- **Go coverprofile**: `cover.out`

Examples (adjust to project conventions):

```bash
# Python (pytest-cov)
pytest --cov --cov-report=json:coverage.json

# Python (coverage.py)
python -m coverage run -m pytest
python -m coverage json -o coverage.json

# JS/TS (jest)
npx jest --coverage --coverageReporters=json-summary

# Go
go test -coverprofile=cover.out ./...
```

### 3) Rank test suggestions using actual coverage gaps

Run:

```bash
python3 skills/suggest-tests/analyze_testability.py \
  --changed-files-json /tmp/changed_files.json \
  --coverage coverage.json
```

If you don't have a coverage artifact yet, you can still get heuristic ranking (coverage gap will be treated as unknown):

```bash
python3 skills/suggest-tests/analyze_testability.py --changed-files-json /tmp/changed_files.json
```

### 4) Present suggestions (focus on uncovered code)

Summarize results as:
- High / Medium / Low priority buckets
- 1–3 bullet reasons per file (coverage gap %, complexity, error paths, I/O, churn)
- Suggested unit-test strategy (direct unit vs mocks at I/O boundary)

### 5) Generate tests on demand

After the user picks one or more targets:
1. Read the target file(s)
2. Find existing test conventions (framework, fixtures, helpers, naming)
3. Generate **unit tests** that cover:
   - uncovered branches and error paths (from coverage)
   - high-risk paths (complex logic + external calls)
4. Keep changes minimal and idiomatic

## Output contracts

### `changed_files.py`

Outputs:
- `changed_files[]`: `{ path, language, change_type }`
- `excluded`: files filtered out with reasons buckets

### `analyze_testability.py`

Outputs:
- `ranked[]`: per-file score + dimensions + metrics + reasons
- Uses weights: Risk 0.35, Coverage Gap 0.45, Maintainability 0.20
