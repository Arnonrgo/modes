#!/usr/bin/env bash
#
# link-modes.sh - Link the Modes framework into your project
#
# Usage:
#   From your project root:
#     ../modes/src/modes/link-modes.sh
#
#   Or with a custom path to modes:
#     /path/to/modes/link-modes.sh
#
# This script creates:
#   .claude/skills/<skill>/  → modes/skills/<skill>/  (individual skill symlinks)
#   .claude/skills/<skill>/  → skills/<skill>/         (local project skills, if skills/ exists)
#   .claude/templates/       → modes/templates/        (whole-dir symlink)
#   AGENTS.md                → modes/AGENTS.md         (core rules)
#   memory-bank/             (project docs directory)
#
# Safe to re-run: updates symlinks, never touches project-local skills (real dirs).
# Migrates from old whole-directory symlink layout automatically.
#
# For Cursor: use install-cursor-plugin.sh instead.
#

set -e

# Resolve where this script lives (i.e., the modes directory)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MODES_DIR="$SCRIPT_DIR"

# Current directory is the target project
PROJECT_DIR="$(pwd)"

# Guard: Don't run from within the modes directory itself
if [ "$PROJECT_DIR" = "$MODES_DIR" ] || [ "$PROJECT_DIR" = "$(dirname "$MODES_DIR")" ]; then
    echo "ERROR: Don't run this script from within the modes directory!"
    echo ""
    echo "Usage: Run from your PROJECT directory:"
    echo "  cd /path/to/your-project"
    echo "  $0"
    exit 1
fi

# Compute relative paths for symlinks at different directory depths
# - RELATIVE_MODES: from project root (for AGENTS.md)
# - RELATIVE_MODES_FROM_SUBDIR: from .claude/ (for templates)
# - RELATIVE_SKILLS: from .claude/skills/ (for individual skill symlinks)
RELATIVE_MODES="$(python3 -c "import os.path; print(os.path.relpath('$MODES_DIR', '$PROJECT_DIR'))")"
RELATIVE_MODES_FROM_SUBDIR="$(python3 -c "import os.path; print(os.path.relpath('$MODES_DIR', '$PROJECT_DIR/.claude'))")"
RELATIVE_SKILLS="$(python3 -c "import os.path; print(os.path.relpath('$MODES_DIR/skills', '$PROJECT_DIR/.claude/skills'))")"

echo "Modes directory: $MODES_DIR"
echo "Project directory: $PROJECT_DIR"
echo "Relative path (from project root): $RELATIVE_MODES"
echo "Relative path (from subdirs): $RELATIVE_MODES_FROM_SUBDIR"
echo "Relative path (skills → skills): $RELATIVE_SKILLS"
echo ""

# =============================================================================
# Helper: Link individual skills from modes into a target skills directory
# =============================================================================
link_skills() {
    local SOURCE_SKILLS_DIR="$1"
    local TARGET_SKILLS_DIR="$2"
    local REL_SKILLS="$3"
    local LABEL="$4"

    echo "Setting up $LABEL skills (individual symlinks)..."

    # Migrate from old whole-directory symlink if present
    if [ -L "$TARGET_SKILLS_DIR" ]; then
        echo "  Migrating: removing old whole-directory symlink at $LABEL/skills"
        rm "$TARGET_SKILLS_DIR"
    fi

    # Ensure skills directory exists as a real directory
    mkdir -p "$TARGET_SKILLS_DIR"

    # Link each skill that has a SKILL.md
    local linked=0
    local skipped=0
    for SKILL_DIR in "$SOURCE_SKILLS_DIR"/*/; do
        [ -d "$SKILL_DIR" ] || continue
        SKILL_NAME="$(basename "$SKILL_DIR")"

        # Only link skills that contain a SKILL.md
        if [ ! -f "$SKILL_DIR/SKILL.md" ]; then
            continue
        fi

        TARGET="$TARGET_SKILLS_DIR/$SKILL_NAME"
        EXPECTED_LINK="$REL_SKILLS/$SKILL_NAME"

        if [ -L "$TARGET" ]; then
            CURRENT_LINK="$(readlink "$TARGET")"
            if [ "$CURRENT_LINK" = "$EXPECTED_LINK" ]; then
                # Already correctly linked
                linked=$((linked + 1))
                continue
            else
                # Symlink exists but points to wrong target — update it
                echo "  Updating: $SKILL_NAME (was → $CURRENT_LINK)"
                rm "$TARGET"
            fi
        elif [ -d "$TARGET" ]; then
            # Real directory — project-local skill, don't touch
            echo "  Keeping: $SKILL_NAME/ (project-local skill)"
            skipped=$((skipped + 1))
            continue
        fi

        ln -s "$EXPECTED_LINK" "$TARGET"
        echo "  ✓ $SKILL_NAME → $EXPECTED_LINK"
        linked=$((linked + 1))
    done

    # Check for stale symlinks (point to skills no longer in modes)
    local stale=0
    for ENTRY in "$TARGET_SKILLS_DIR"/*/; do
        [ -L "${ENTRY%/}" ] || continue
        ENTRY_NAME="$(basename "$ENTRY")"
        if [ ! -e "$TARGET_SKILLS_DIR/$ENTRY_NAME" ]; then
            echo "  ⚠ Stale symlink: $ENTRY_NAME/ (target no longer exists — consider removing)"
            stale=$((stale + 1))
        fi
    done

    echo "  Summary: $linked linked, $skipped project-local, $stale stale"
}

# =============================================================================
# Helper: Clean up old rules symlink if present (rules are deprecated)
# =============================================================================
cleanup_old_rules() {
    local RULES_PATH="$1"
    local LABEL="$2"

    if [ -L "$RULES_PATH" ]; then
        echo "  Removing old $LABEL rules symlink (rules deprecated)"
        rm "$RULES_PATH"
    elif [ -d "$RULES_PATH" ]; then
        echo "  Keeping $LABEL rules/ (project-local directory)"
    fi
}

# =============================================================================
# Helper: Symlink a file at the project root
# =============================================================================
link_root_file() {
    local FILENAME="$1"
    local REL_TARGET="$2"

    echo "Setting up $FILENAME..."
    if [ -L "$PROJECT_DIR/$FILENAME" ]; then
        rm "$PROJECT_DIR/$FILENAME"
    elif [ -f "$PROJECT_DIR/$FILENAME" ]; then
        echo "  Warning: $FILENAME exists as a real file. Backing up to $FILENAME.bak"
        mv "$PROJECT_DIR/$FILENAME" "$PROJECT_DIR/$FILENAME.bak"
    fi
    ln -s "$REL_TARGET" "$PROJECT_DIR/$FILENAME"
    echo "  ✓ $FILENAME → $REL_TARGET"
}

# =============================================================================
# Helper: Symlink a whole directory (templates)
# =============================================================================
link_subdir() {
    local TARGET_PATH="$1"
    local REL_TARGET="$2"
    local LABEL="$3"

    echo "Setting up $LABEL..."
    if [ -L "$TARGET_PATH" ]; then
        rm "$TARGET_PATH"
    elif [ -d "$TARGET_PATH" ]; then
        echo "  Warning: $LABEL exists as a directory. Backing up to ${LABEL}.bak"
        mv "$TARGET_PATH" "${TARGET_PATH}.bak"
    fi
    ln -s "$REL_TARGET" "$TARGET_PATH"
    echo "  ✓ $LABEL → $REL_TARGET"
}

# =============================================================================
# Main
# =============================================================================

# --- Create base directories ---
mkdir -p "$PROJECT_DIR/.claude"

# --- Individual skill symlinks (from modes framework) ---
link_skills "$MODES_DIR/skills" "$PROJECT_DIR/.claude/skills" "$RELATIVE_SKILLS" ".claude"
echo ""

# --- Local project skills (from project's own skills/ folder) ---
if [ -d "$PROJECT_DIR/skills" ]; then
    RELATIVE_LOCAL_SKILLS="$(python3 -c "import os.path; print(os.path.relpath('$PROJECT_DIR/skills', '$PROJECT_DIR/.claude/skills'))")"
    echo "Found local skills/ folder"
    echo "Relative path (local skills): $RELATIVE_LOCAL_SKILLS"
    echo ""
    link_skills "$PROJECT_DIR/skills" "$PROJECT_DIR/.claude/skills" "$RELATIVE_LOCAL_SKILLS" ".claude (local)"
    echo ""
fi

# --- Clean up deprecated symlinks ---
echo "Cleaning up old symlinks..."
cleanup_old_rules "$PROJECT_DIR/.claude/rules" ".claude"

# Remove .cursor/ symlinks from previous versions (now handled by install-cursor-plugin.sh)
if [ -d "$PROJECT_DIR/.cursor/skills" ]; then
    for ENTRY in "$PROJECT_DIR/.cursor/skills"/*/; do
        [ -L "${ENTRY%/}" ] || continue
        ENTRY_NAME="$(basename "$ENTRY")"
        echo "  Removing old .cursor/skills/$ENTRY_NAME symlink"
        rm "${ENTRY%/}"
    done
    rmdir "$PROJECT_DIR/.cursor/skills" 2>/dev/null && echo "  Removed empty .cursor/skills/" || true
fi
if [ -L "$PROJECT_DIR/.cursor/templates" ]; then
    echo "  Removing old .cursor/templates symlink"
    rm "$PROJECT_DIR/.cursor/templates"
fi
if [ -L "$PROJECT_DIR/.cursor/rules" ]; then
    echo "  Removing old .cursor/rules symlink"
    rm "$PROJECT_DIR/.cursor/rules"
fi
echo ""

# --- Templates (whole-dir symlinks) ---
link_subdir "$PROJECT_DIR/.claude/templates" "$RELATIVE_MODES_FROM_SUBDIR/templates" ".claude/templates"
echo ""

# --- Root-level files ---
link_root_file "AGENTS.md" "$RELATIVE_MODES/AGENTS.md"

# Create CLAUDE.md that references AGENTS.md (Claude Code reads CLAUDE.md as entry point)
if [ -L "$PROJECT_DIR/CLAUDE.md" ]; then
    # Remove old symlink from previous versions
    rm "$PROJECT_DIR/CLAUDE.md"
fi
if [ -f "$PROJECT_DIR/CLAUDE.md" ]; then
    echo "  ✓ CLAUDE.md exists (keeping project-local version)"
else
    echo '@AGENTS.md' > "$PROJECT_DIR/CLAUDE.md"
    echo "  ✓ CLAUDE.md created (references AGENTS.md)"
fi
echo ""

# --- memory-bank/ (create if doesn't exist) ---
echo "Setting up memory-bank/..."
mkdir -p "$PROJECT_DIR/memory-bank/adrs"
mkdir -p "$PROJECT_DIR/memory-bank/docs"
mkdir -p "$PROJECT_DIR/memory-bank/archive"
if [ -d "$PROJECT_DIR/memory-bank" ]; then
    echo "  ✓ memory-bank/ ready (ensured adrs/, docs/, archive/ exist)"
fi

echo ""
echo "Done! Modes framework linked successfully."
echo ""
echo "You can now use:"
echo "  - Skills in .claude/skills/, templates in .claude/templates/"
echo "  - AGENTS.md (core rules — read by both Claude Code and Cursor)"
echo "  - memory-bank/ for project documentation"
echo ""
echo "To add project-local skills, create a skills/ folder in your project root."
echo "For Cursor, use install-cursor-plugin.sh instead."
