#!/usr/bin/env bash
set -euo pipefail

PATCH_FILE="$1"
PATH_ARG="$2"
DIFF_ONLY="${3:-false}"

json_error() {
  printf '{"status":"error","error_type":"%s","message":"%s","install_hint":"%s","fallback_available":%s}\n' \
    "$1" "$2" "${3:-}" "${4:-true}"
  exit 1
}

if ! command -v gopatch &>/dev/null; then
  json_error "tool_missing" "gopatch not found in PATH" "go install github.com/uber-go/gopatch/cmd/gopatch@latest"
fi

[[ ! -f "$PATCH_FILE" ]] && json_error "invalid_arg" "Patch file not found: $PATCH_FILE" "" "false"

if [[ ! -d "$PATH_ARG" && ! -f "$PATH_ARG" ]]; then
  json_error "invalid_path" "Path not found: $PATH_ARG" "" "false"
fi

# Resolve to Go package pattern if directory
target="$PATH_ARG"
if [[ -d "$PATH_ARG" ]]; then
  target="$PATH_ARG/..."
fi

if [[ "$DIFF_ONLY" == "true" ]]; then
  output=$(gopatch -d -p "$PATCH_FILE" "$target" 2>&1) || {
    json_error "gopatch_error" "gopatch failed: $(echo "$output" | tr '\n' ' ' | head -c 200)" "" "true"
  }
  printf '{"status":"success","command":"transform","language":"go","patch":"%s","dry_run":true,"diff":"%s"}\n' \
    "$PATCH_FILE" "$(echo "$output" | head -50 | sed 's/"/\\"/g' | tr '\n' '\\n')"
else
  # Snapshot files before
  scope_dir="$PATH_ARG"
  [[ -f "$scope_dir" ]] && scope_dir="$(dirname "$scope_dir")"
  before_snapshot=$(find "$scope_dir" -name "*.go" -exec stat -f "%m %N" {} \; 2>/dev/null | sort)

  output=$(gopatch -p "$PATCH_FILE" "$target" 2>&1) || {
    json_error "gopatch_error" "gopatch failed: $(echo "$output" | tr '\n' ' ' | head -c 200)" "" "true"
  }

  # Detect changed files by mtime diff
  after_snapshot=$(find "$scope_dir" -name "*.go" -exec stat -f "%m %N" {} \; 2>/dev/null | sort)

  changed_files=()
  while IFS= read -r line; do
    [[ -z "$line" ]] && continue
    changed_files+=("${line#* }")
  done < <(comm -13 <(echo "$before_snapshot") <(echo "$after_snapshot"))

  # Fallback: git diff
  if [[ ${#changed_files[@]} -eq 0 ]]; then
    while IFS= read -r f; do
      [[ -n "$f" ]] && changed_files+=("$f")
    done < <(git diff --name-only 2>/dev/null | grep '\.go$' || true)
  fi

  files_json="["
  total=0
  if [[ ${#changed_files[@]} -gt 0 ]]; then
    for f in "${changed_files[@]}"; do
      [[ -z "$f" ]] && continue
      [[ $total -gt 0 ]] && files_json+=","
      files_json+="{\"path\":\"$f\"}"
      total=$((total + 1))
    done
  fi
  files_json+="]"

  printf '{"status":"success","command":"transform","language":"go","patch":"%s","files_changed":%s,"total_changes":%d,"dry_run":false}\n' \
    "$PATCH_FILE" "$files_json" "$total"
fi
