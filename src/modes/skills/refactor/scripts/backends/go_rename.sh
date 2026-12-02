#!/usr/bin/env bash
set -euo pipefail

SYMBOL="$1"
NEW_NAME="$2"
PATH_ARG="$3"
POSITION="${4:-}"
DRY_RUN="${5:-false}"

json_error() {
  printf '{"status":"error","error_type":"%s","message":"%s","install_hint":"%s","fallback_available":%s}\n' \
    "$1" "$2" "${3:-}" "${4:-true}"
  exit 1
}

if ! command -v gopls &>/dev/null; then
  json_error "tool_missing" "gopls not found in PATH" "brew install gopls"
fi

resolve_position() {
  local symbol="$1" path="$2"

  if [[ -n "$POSITION" ]]; then
    local line col
    line="${POSITION%%:*}"
    col="${POSITION##*:}"
    if [[ -f "$path" ]]; then
      echo "$path:$line:$col"
    else
      json_error "invalid_path" "File not found: $path" "" "true"
    fi
    return
  fi

  local file line col
  if [[ -f "$path" ]]; then
    local match
    match=$(grep -n "\b$symbol\b" "$path" | head -1)
    if [[ -z "$match" ]]; then
      json_error "symbol_not_found" "Symbol '$symbol' not found in $path" "" "true"
    fi
    line="${match%%:*}"
    local line_content="${match#*:}"
    col=$(echo "$line_content" | grep -bo "\b$symbol\b" | head -1 | cut -d: -f1)
    col=$((col + 1))
    echo "$path:$line:$col"
  elif [[ -d "$path" ]]; then
    local result
    result=$(grep -rn --include="*.go" "\b$symbol\b" "$path" | grep -E "(func|type|var|const)\s+$symbol\b" | head -1)
    if [[ -z "$result" ]]; then
      result=$(grep -rn --include="*.go" "\b$symbol\b" "$path" | head -1)
    fi
    if [[ -z "$result" ]]; then
      json_error "symbol_not_found" "Symbol '$symbol' not found in $path" "" "true"
    fi
    file="${result%%:*}"
    local rest="${result#*:}"
    line="${rest%%:*}"
    local line_content="${rest#*:}"
    col=$(echo "$line_content" | grep -bo "\b$symbol\b" | head -1 | cut -d: -f1)
    col=$((col + 1))
    echo "$file:$line:$col"
  else
    json_error "invalid_path" "Path not found: $path" "" "true"
  fi
}

location=$(resolve_position "$SYMBOL" "$PATH_ARG")

# gopls must run from the module root to find all references
module_root=""
search_dir="$PATH_ARG"
[[ -f "$search_dir" ]] && search_dir="$(dirname "$search_dir")"
while [[ "$search_dir" != "/" ]]; do
  if [[ -f "$search_dir/go.mod" ]]; then
    module_root="$search_dir"
    break
  fi
  search_dir="$(dirname "$search_dir")"
done
[[ -z "$module_root" ]] && json_error "no_module" "No go.mod found above $PATH_ARG" "" "true"

if [[ "$DRY_RUN" == "true" ]]; then
  output=$(cd "$module_root" && gopls rename "$location" "$NEW_NAME" 2>&1) || {
    json_error "gopls_error" "gopls rename failed: $(echo "$output" | tr '\n' ' ')" "" "true"
  }
  file_count=$(echo "$output" | grep -c "^---" || echo "0")
  printf '{"status":"success","command":"rename","language":"go","symbol":"%s","new_name":"%s","dry_run":true,"preview":"%s"}\n' \
    "$SYMBOL" "$NEW_NAME" "$(echo "$output" | head -20 | tr '\n' '\\n')"
else
  # Snapshot file mtimes — use module root since gopls renames across the whole module
  scope_dir="$module_root"
  before_snapshot=$(find "$scope_dir" -name "*.go" -exec stat -f "%m %N" {} \; 2>/dev/null | sort)

  output=$(cd "$module_root" && gopls rename -w "$location" "$NEW_NAME" 2>&1) || {
    json_error "gopls_error" "gopls rename failed: $(echo "$output" | tr '\n' ' ')" "" "true"
  }

  # Detect changed files by comparing mtimes
  after_snapshot=$(find "$scope_dir" -name "*.go" -exec stat -f "%m %N" {} \; 2>/dev/null | sort)

  changed_files=()
  while IFS= read -r line; do
    [[ -z "$line" ]] && continue
    changed_files+=("${line#* }")
  done < <(comm -13 <(echo "$before_snapshot") <(echo "$after_snapshot"))

  # Fallback: check git diff
  if [[ ${#changed_files[@]} -eq 0 ]]; then
    while IFS= read -r f; do
      [[ -n "$f" ]] && changed_files+=("$f")
    done < <(git diff --name-only 2>/dev/null | grep '\.go$' || true)
  fi

  # Fallback: scan for new name if nothing else works
  if [[ ${#changed_files[@]} -eq 0 ]]; then
    while IFS= read -r f; do
      [[ -n "$f" ]] && changed_files+=("$f")
    done < <(grep -rl "\b$NEW_NAME\b" "$scope_dir" --include="*.go" 2>/dev/null || true)
  fi

  files_json="["
  total=0
  if [[ ${#changed_files[@]} -gt 0 ]]; then
    for f in "${changed_files[@]}"; do
      [[ -z "$f" ]] && continue
      count=$(grep -c "\b$NEW_NAME\b" "$f" 2>/dev/null || echo "1")
      [[ $total -gt 0 ]] && files_json+=","
      files_json+="{\"path\":\"$f\",\"changes\":$count}"
      total=$((total + 1))
    done
  fi
  files_json+="]"

  printf '{"status":"success","command":"rename","language":"go","symbol":"%s","new_name":"%s","files_changed":%s,"total_changes":%d,"dry_run":false}\n' \
    "$SYMBOL" "$NEW_NAME" "$files_json" "$total"
fi
