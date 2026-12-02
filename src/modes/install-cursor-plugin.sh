#!/usr/bin/env bash
#
# install-cursor-plugin.sh - Install the Modes framework as a Cursor plugin
#
# Usage:
#   Global install (available in all Cursor projects):
#     /path/to/modes/src/modes/install-cursor-plugin.sh --global
#
#   Project install (available in current project only):
#     cd /path/to/your-project
#     /path/to/modes/src/modes/install-cursor-plugin.sh --project
#
#   Uninstall:
#     install-cursor-plugin.sh --global --uninstall
#     install-cursor-plugin.sh --project --uninstall
#
# Global install symlinks the plugin into ~/.cursor/plugins/cache/ so Cursor
# discovers it alongside marketplace plugins. Project install symlinks the
# plugin directory into the project's .cursor/ folder.
#
# Safe to re-run: updates existing symlinks.
#

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MODES_DIR="$SCRIPT_DIR"
PLUGIN_NAME="modes"
MARKETPLACE_NAME="local"

# Cursor plugin cache layout: ~/.cursor/plugins/cache/<marketplace>/<plugin>/<id>/
CURSOR_PLUGIN_CACHE="$HOME/.cursor/plugins/cache"
GLOBAL_PLUGIN_DIR="$CURSOR_PLUGIN_CACHE/$MARKETPLACE_NAME/$PLUGIN_NAME/current"

usage() {
    echo "Usage: $0 [--global | --project] [--uninstall]"
    echo ""
    echo "  --global     Install as a global Cursor plugin (~/.cursor/plugins/cache/)"
    echo "  --project    Install into the current project's .cursor/ directory"
    echo "  --uninstall  Remove the installation"
    echo ""
    echo "Examples:"
    echo "  $0 --global                  # Available in all Cursor projects"
    echo "  cd /my-project && $0 --project  # Available in this project only"
    exit 1
}

# =============================================================================
# Parse arguments
# =============================================================================
MODE=""
UNINSTALL=false

while [[ $# -gt 0 ]]; do
    case "$1" in
        --global)  MODE="global";  shift ;;
        --project) MODE="project"; shift ;;
        --uninstall) UNINSTALL=true; shift ;;
        -h|--help) usage ;;
        *) echo "Unknown option: $1"; usage ;;
    esac
done

if [ -z "$MODE" ]; then
    echo "ERROR: Must specify --global or --project"
    echo ""
    usage
fi

# =============================================================================
# Global install: symlink into ~/.cursor/plugins/cache/
# =============================================================================
install_global() {
    echo "Installing Modes as a global Cursor plugin..."
    echo "  Source: $MODES_DIR"
    echo "  Target: $GLOBAL_PLUGIN_DIR"
    echo ""

    mkdir -p "$CURSOR_PLUGIN_CACHE/$MARKETPLACE_NAME/$PLUGIN_NAME"

    if [ -L "$GLOBAL_PLUGIN_DIR" ]; then
        CURRENT="$(readlink "$GLOBAL_PLUGIN_DIR")"
        if [ "$CURRENT" = "$MODES_DIR" ]; then
            echo "  Already installed and up to date."
            return
        fi
        echo "  Updating symlink (was → $CURRENT)"
        rm "$GLOBAL_PLUGIN_DIR"
    elif [ -d "$GLOBAL_PLUGIN_DIR" ]; then
        echo "  Warning: $GLOBAL_PLUGIN_DIR exists as a directory, skipping."
        echo "  Remove it manually if you want to replace it with a symlink."
        return
    fi

    ln -s "$MODES_DIR" "$GLOBAL_PLUGIN_DIR"
    echo "  ✓ Symlinked $GLOBAL_PLUGIN_DIR → $MODES_DIR"
    echo ""
    echo "Done! Restart Cursor to pick up the plugin."
    echo "Skills will be available as /modes:<skill-name> in all projects."
}

uninstall_global() {
    echo "Uninstalling global Modes Cursor plugin..."

    if [ -L "$GLOBAL_PLUGIN_DIR" ]; then
        rm "$GLOBAL_PLUGIN_DIR"
        echo "  ✓ Removed symlink at $GLOBAL_PLUGIN_DIR"

        # Clean up empty parent directories
        rmdir "$CURSOR_PLUGIN_CACHE/$MARKETPLACE_NAME/$PLUGIN_NAME" 2>/dev/null || true
        rmdir "$CURSOR_PLUGIN_CACHE/$MARKETPLACE_NAME" 2>/dev/null || true
    elif [ -d "$GLOBAL_PLUGIN_DIR" ]; then
        echo "  $GLOBAL_PLUGIN_DIR is a real directory, not removing (not ours)."
    else
        echo "  Nothing to uninstall (no symlink found)."
    fi
}

# =============================================================================
# Project install: symlink into .cursor/ in the current project
# =============================================================================
install_project() {
    local PROJECT_DIR
    PROJECT_DIR="$(pwd)"

    if [ "$PROJECT_DIR" = "$MODES_DIR" ] || [ "$PROJECT_DIR" = "$(dirname "$MODES_DIR")" ]; then
        echo "ERROR: Don't run this from within the modes directory!"
        echo "  cd /path/to/your-project"
        echo "  $0 --project"
        exit 1
    fi

    echo "Installing Modes as a project-level Cursor plugin..."
    echo "  Source: $MODES_DIR"
    echo "  Project: $PROJECT_DIR"
    echo ""

    local RELATIVE_MODES
    RELATIVE_MODES="$(python3 -c "import os.path; print(os.path.relpath('$MODES_DIR', '$PROJECT_DIR/.cursor/plugins/$PLUGIN_NAME'))")"

    mkdir -p "$PROJECT_DIR/.cursor/plugins"

    local TARGET="$PROJECT_DIR/.cursor/plugins/$PLUGIN_NAME"

    if [ -L "$TARGET" ]; then
        CURRENT="$(readlink "$TARGET")"
        if [ "$CURRENT" = "$RELATIVE_MODES" ]; then
            echo "  Already installed and up to date."
            return
        fi
        echo "  Updating symlink (was → $CURRENT)"
        rm "$TARGET"
    elif [ -d "$TARGET" ]; then
        echo "  Warning: $TARGET exists as a directory, skipping."
        echo "  Remove it manually if you want to replace it with a symlink."
        return
    fi

    ln -s "$RELATIVE_MODES" "$TARGET"
    echo "  ✓ Symlinked .cursor/plugins/$PLUGIN_NAME → $RELATIVE_MODES"
    echo ""
    echo "Done! Restart Cursor to pick up the plugin."
    echo "Skills will be available as /modes:<skill-name> in this project."
}

uninstall_project() {
    local PROJECT_DIR
    PROJECT_DIR="$(pwd)"
    local TARGET="$PROJECT_DIR/.cursor/plugins/$PLUGIN_NAME"

    echo "Uninstalling project-level Modes Cursor plugin..."

    if [ -L "$TARGET" ]; then
        rm "$TARGET"
        echo "  ✓ Removed symlink at .cursor/plugins/$PLUGIN_NAME"
        rmdir "$PROJECT_DIR/.cursor/plugins" 2>/dev/null || true
    elif [ -d "$TARGET" ]; then
        echo "  $TARGET is a real directory, not removing (not ours)."
    else
        echo "  Nothing to uninstall (no symlink found)."
    fi
}

# =============================================================================
# Main
# =============================================================================
case "$MODE" in
    global)
        if [ "$UNINSTALL" = true ]; then
            uninstall_global
        else
            install_global
        fi
        ;;
    project)
        if [ "$UNINSTALL" = true ]; then
            uninstall_project
        else
            install_project
        fi
        ;;
esac
