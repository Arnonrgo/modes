#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKENDS_DIR="$SCRIPT_DIR/backends"

json_error() {
  local error_type="$1" message="$2" install_hint="${3:-}" fallback="${4:-true}"
  printf '{"status":"error","error_type":"%s","message":"%s","install_hint":"%s","fallback_available":%s}\n' \
    "$error_type" "$message" "$install_hint" "$fallback"
  exit 1
}

detect_language() {
  local path="$1"

  if [[ "$path" == *.go ]]; then echo "go"; return; fi
  if [[ "$path" == *.ts || "$path" == *.tsx ]]; then echo "typescript"; return; fi
  if [[ "$path" == *.py ]]; then echo "python"; return; fi

  if [[ -d "$path" ]]; then
    if [[ -f "$path/go.mod" ]] || find "$path" -maxdepth 2 -name "go.mod" -print -quit 2>/dev/null | grep -q .; then
      echo "go"; return
    fi
    if [[ -f "$path/tsconfig.json" ]] || [[ -f "$path/package.json" ]]; then
      echo "typescript"; return
    fi
    if [[ -f "$path/pyproject.toml" ]] || [[ -f "$path/setup.py" ]] || [[ -f "$path/requirements.txt" ]]; then
      echo "python"; return
    fi
  fi

  json_error "detection_failed" "Cannot detect language from path: $path" "" "true"
}

doctor_check() {
  local lang="${1:-all}"
  local tools="{}"

  check_go() {
    local gopls_available="false" gopls_version="" gopatch_available="false" gopatch_version=""
    if command -v gopls &>/dev/null; then
      gopls_available="true"
      gopls_version="$(gopls version 2>/dev/null | head -1 | awk '{print $2}' || echo "unknown")"
    fi
    if command -v gopatch &>/dev/null; then
      gopatch_available="true"
      gopatch_version="$(gopatch --version 2>/dev/null || echo "installed")"
    fi
    printf '{"gopls":{"available":%s,"version":"%s","capabilities":["rename","references"],"install_hint":"brew install gopls"},"gopatch":{"available":%s,"version":"%s","capabilities":["transform"],"install_hint":"go install github.com/uber-go/gopatch/cmd/gopatch@latest"}}' \
      "$gopls_available" "$gopls_version" "$gopatch_available" "$gopatch_version"
  }

  check_typescript() {
    local available="false" version=""
    if command -v node &>/dev/null && command -v npx &>/dev/null; then
      available="true"
      version="$(node --version 2>/dev/null || echo "unknown")"
    fi
    printf '{"available":%s,"tool":"ts-morph (via npx)","version":"%s","capabilities":["rename","references"],"install_hint":"brew install node"}' \
      "$available" "$version"
  }

  check_python() {
    local available="false" version=""
    if command -v python3 &>/dev/null && python3 -c "import rope" 2>/dev/null; then
      available="true"
      version="$(python3 -c 'import rope; print(rope.VERSION)' 2>/dev/null || echo "unknown")"
    fi
    printf '{"available":%s,"tool":"rope","version":"%s","capabilities":["rename","references"],"install_hint":"pip install rope"}' \
      "$available" "$version"
  }

  case "$lang" in
    go)         printf '{"status":"success","command":"doctor","tools":{"go":%s}}\n' "$(check_go)" ;;
    typescript) printf '{"status":"success","command":"doctor","tools":{"typescript":%s}}\n' "$(check_typescript)" ;;
    python)     printf '{"status":"success","command":"doctor","tools":{"python":%s}}\n' "$(check_python)" ;;
    all)        printf '{"status":"success","command":"doctor","tools":{"go":%s,"typescript":%s,"python":%s}}\n' \
                  "$(check_go)" "$(check_typescript)" "$(check_python)" ;;
  esac
}

cmd_rename() {
  local symbol="" new_name="" path="" position="" lang="" dry_run="false"

  while [[ $# -gt 0 ]]; do
    case "$1" in
      --symbol)   symbol="$2"; shift 2 ;;
      --to)       new_name="$2"; shift 2 ;;
      --path)     path="$2"; shift 2 ;;
      --position) position="$2"; shift 2 ;;
      --lang)     lang="$2"; shift 2 ;;
      --dry-run)  dry_run="true"; shift ;;
      *) json_error "invalid_arg" "Unknown argument: $1" "" "false" ;;
    esac
  done

  [[ -z "$symbol" ]] && json_error "missing_arg" "--symbol is required" "" "false"
  [[ -z "$new_name" ]] && json_error "missing_arg" "--to is required" "" "false"
  [[ -z "$path" ]] && json_error "missing_arg" "--path is required" "" "false"

  [[ -z "$lang" ]] && lang="$(detect_language "$path")"

  case "$lang" in
    go)
      bash "$BACKENDS_DIR/go_rename.sh" "$symbol" "$new_name" "$path" "$position" "$dry_run"
      ;;
    typescript)
      if ! command -v node &>/dev/null; then
        json_error "tool_missing" "node not found in PATH" "brew install node" "true"
      fi
      if [[ ! -d "$BACKENDS_DIR/node_modules/ts-morph" ]]; then
        npm install --prefix "$BACKENDS_DIR" --silent 2>/dev/null || \
          json_error "tool_missing" "Failed to install ts-morph. Run: npm install --prefix $BACKENDS_DIR" "npm install --prefix $BACKENDS_DIR" "true"
      fi
      node "$BACKENDS_DIR/ts_rename.mjs" "$symbol" "$new_name" "$path" "$position" "$dry_run"
      ;;
    python)
      python3 "$BACKENDS_DIR/py_rename.py" "$symbol" "$new_name" "$path" "$position" "$dry_run"
      ;;
    *)
      json_error "unsupported" "Language not supported: $lang" "" "true"
      ;;
  esac
}

cmd_references() {
  local symbol="" path="" position="" lang=""

  while [[ $# -gt 0 ]]; do
    case "$1" in
      --symbol)   symbol="$2"; shift 2 ;;
      --path)     path="$2"; shift 2 ;;
      --position) position="$2"; shift 2 ;;
      --lang)     lang="$2"; shift 2 ;;
      *) json_error "invalid_arg" "Unknown argument: $1" "" "false" ;;
    esac
  done

  [[ -z "$symbol" ]] && json_error "missing_arg" "--symbol is required" "" "false"
  [[ -z "$path" ]] && json_error "missing_arg" "--path is required" "" "false"

  [[ -z "$lang" ]] && lang="$(detect_language "$path")"

  case "$lang" in
    go)
      bash "$BACKENDS_DIR/go_refs.sh" "$symbol" "$path" "$position"
      ;;
    typescript)
      if ! command -v node &>/dev/null; then
        json_error "tool_missing" "node not found in PATH" "brew install node" "true"
      fi
      if [[ ! -d "$BACKENDS_DIR/node_modules/ts-morph" ]]; then
        npm install --prefix "$BACKENDS_DIR" --silent 2>/dev/null || \
          json_error "tool_missing" "Failed to install ts-morph. Run: npm install --prefix $BACKENDS_DIR" "npm install --prefix $BACKENDS_DIR" "true"
      fi
      node "$BACKENDS_DIR/ts_refs.mjs" "$symbol" "$path" "$position"
      ;;
    python)
      python3 "$BACKENDS_DIR/py_refs.py" "$symbol" "$path" "$position"
      ;;
    *)
      json_error "unsupported" "Language not supported: $lang" "" "true"
      ;;
  esac
}

cmd_transform() {
  local patch="" path="" lang="" dry_run="false"

  while [[ $# -gt 0 ]]; do
    case "$1" in
      --patch)   patch="$2"; shift 2 ;;
      --path)    path="$2"; shift 2 ;;
      --lang)    lang="$2"; shift 2 ;;
      --dry-run) dry_run="true"; shift ;;
      *) json_error "invalid_arg" "Unknown argument: $1" "" "false" ;;
    esac
  done

  [[ -z "$patch" ]] && json_error "missing_arg" "--patch is required" "" "false"
  [[ -z "$path" ]] && json_error "missing_arg" "--path is required" "" "false"

  [[ -z "$lang" ]] && lang="$(detect_language "$path")"

  case "$lang" in
    go)
      bash "$BACKENDS_DIR/go_transform.sh" "$patch" "$path" "$dry_run"
      ;;
    typescript)
      if ! command -v node &>/dev/null; then
        json_error "tool_missing" "node not found in PATH" "brew install node" "true"
      fi
      if ! command -v jscodeshift &>/dev/null; then
        json_error "tool_missing" "jscodeshift not found in PATH" "npm install -g jscodeshift" "true"
      fi
      jscodeshift -t "$patch" --parser=tsx "$path" 2>&1 | tail -1
      ;;
    python)
      json_error "unsupported" "Python transform not yet implemented (consider libcst codemods)" "pip install libcst" "true"
      ;;
    *)
      json_error "unsupported" "Language not supported: $lang" "" "true"
      ;;
  esac
}

usage() {
  cat <<'EOF'
Usage: refactor.sh <command> [options]

Commands:
  rename        Rename a symbol across the project
  references    Find all references to a symbol
  transform     Apply a structural patch/codemod
  doctor        Check tool availability

Global flags:
  --lang <go|typescript|python>   Override language detection

Run 'refactor.sh <command> --help' for command-specific usage.
EOF
  exit 0
}

# Main dispatch
[[ $# -eq 0 ]] && usage

command="$1"; shift

case "$command" in
  rename)     cmd_rename "$@" ;;
  references) cmd_references "$@" ;;
  transform)  cmd_transform "$@" ;;
  doctor)
    lang="all"
    while [[ $# -gt 0 ]]; do
      case "$1" in
        --lang) lang="$2"; shift 2 ;;
        *) shift ;;
      esac
    done
    doctor_check "$lang"
    ;;
  --help|-h|help) usage ;;
  *) json_error "invalid_command" "Unknown command: $command" "" "false" ;;
esac
