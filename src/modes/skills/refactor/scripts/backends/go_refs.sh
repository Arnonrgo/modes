#!/usr/bin/env bash
set -euo pipefail

SYMBOL="$1"
PATH_ARG="$2"
POSITION="${3:-}"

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

  if [[ -f "$path" ]]; then
    local match
    match=$(grep -n "\b$symbol\b" "$path" | head -1)
    if [[ -z "$match" ]]; then
      json_error "symbol_not_found" "Symbol '$symbol' not found in $path" "" "true"
    fi
    local line="${match%%:*}"
    local line_content="${match#*:}"
    local col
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
    local file="${result%%:*}"
    local rest="${result#*:}"
    local line="${rest%%:*}"
    local line_content="${rest#*:}"
    local col
    col=$(echo "$line_content" | grep -bo "\b$symbol\b" | head -1 | cut -d: -f1)
    col=$((col + 1))
    echo "$file:$line:$col"
  else
    json_error "invalid_path" "Path not found: $path" "" "true"
  fi
}

location=$(resolve_position "$SYMBOL" "$PATH_ARG")

# gopls must run from the module root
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

output=$(cd "$module_root" && gopls references "$location" 2>&1) || {
  json_error "gopls_error" "gopls references failed: $(echo "$output" | tr '\n' ' ')" "" "true"
}

refs_json="["
count=0
while IFS= read -r line; do
  [[ -z "$line" ]] && continue
  # gopls references outputs: file:line:col-col or file:line:col
  file=$(echo "$line" | cut -d: -f1)
  lineno=$(echo "$line" | cut -d: -f2)
  colno=$(echo "$line" | cut -d: -f3 | cut -d- -f1)

  context=""
  if [[ -f "$file" ]]; then
    context=$(sed -n "${lineno}p" "$file" 2>/dev/null | sed 's/"/\\"/g' | sed 's/[[:space:]]*$//')
  fi

  [[ $count -gt 0 ]] && refs_json+=","
  refs_json+="{\"path\":\"$file\",\"line\":$lineno,\"col\":$colno,\"context\":\"$context\"}"
  count=$((count + 1))
done <<< "$output"
refs_json+="]"

printf '{"status":"success","command":"references","language":"go","symbol":"%s","references":%s,"total_references":%d}\n' \
  "$SYMBOL" "$refs_json" "$count"
