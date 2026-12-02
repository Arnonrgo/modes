#!/usr/bin/env bash
#
# install-global.sh - Install the Modes framework globally for all Claude Code sessions
#
# Usage:
#   From anywhere:
#     /path/to/modes/install-global.sh
#
# This script creates in ~/.claude/:
#   ~/.claude/skills/<skill>/  → modes/skills/<skill>/  (individual skill symlinks)
#   ~/.claude/templates/       → modes/templates/        (whole-dir symlink)
#
# Skills become available in every Claude Code session automatically.
# Safe to re-run: updates symlinks without touching anything else.
#

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MODES_DIR="$SCRIPT_DIR"
CLAUDE_DIR="$HOME/.claude"

echo "Modes directory:  $MODES_DIR"
echo "Target directory: $CLAUDE_DIR"
echo ""

# =============================================================================
# Skills
# =============================================================================
TARGET_SKILLS_DIR="$CLAUDE_DIR/skills"

echo "Setting up global skills..."

if [ -L "$TARGET_SKILLS_DIR" ]; then
    echo "  Migrating: removing old whole-directory symlink at ~/.claude/skills"
    rm "$TARGET_SKILLS_DIR"
fi

mkdir -p "$TARGET_SKILLS_DIR"

linked=0
skipped=0
stale=0

for SKILL_DIR in "$MODES_DIR/skills"/*/; do
    [ -d "$SKILL_DIR" ] || continue
    SKILL_NAME="$(basename "$SKILL_DIR")"

    [ -f "$SKILL_DIR/SKILL.md" ] || continue

    TARGET="$TARGET_SKILLS_DIR/$SKILL_NAME"
    EXPECTED_LINK="$SKILL_DIR"

    if [ -L "$TARGET" ]; then
        CURRENT_LINK="$(readlink "$TARGET")"
        # Normalise relative vs absolute comparison
        RESOLVED="$(cd "$(dirname "$TARGET")" && cd "$(dirname "$CURRENT_LINK")" && pwd)/$(basename "$CURRENT_LINK")"
        if [ "$RESOLVED" = "${SKILL_DIR%/}" ] || [ "$CURRENT_LINK" = "$EXPECTED_LINK" ]; then
            linked=$((linked + 1))
            continue
        fi
        echo "  Updating: $SKILL_NAME"
        rm "$TARGET"
    elif [ -d "$TARGET" ]; then
        echo "  Keeping:  $SKILL_NAME/ (local override — not replaced)"
        skipped=$((skipped + 1))
        continue
    fi

    ln -s "$EXPECTED_LINK" "$TARGET"
    echo "  ✓ $SKILL_NAME"
    linked=$((linked + 1))
done

# Check for stale symlinks
for ENTRY in "$TARGET_SKILLS_DIR"/*/; do
    [ -L "${ENTRY%/}" ] || continue
    if [ ! -e "${ENTRY%/}" ]; then
        echo "  ⚠ Stale: $(basename "$ENTRY") (target gone — remove manually if unwanted)"
        stale=$((stale + 1))
    fi
done

echo "  Summary: $linked linked, $skipped local overrides kept, $stale stale"
echo ""

# =============================================================================
# Templates
# =============================================================================
TARGET_TEMPLATES="$CLAUDE_DIR/templates"

echo "Setting up global templates..."
if [ -L "$TARGET_TEMPLATES" ]; then
    CURRENT="$(readlink "$TARGET_TEMPLATES")"
    if [ "$CURRENT" = "$MODES_DIR/templates" ]; then
        echo "  ✓ templates already linked"
    else
        rm "$TARGET_TEMPLATES"
        ln -s "$MODES_DIR/templates" "$TARGET_TEMPLATES"
        echo "  ✓ templates → $MODES_DIR/templates (updated)"
    fi
elif [ -d "$TARGET_TEMPLATES" ]; then
    echo "  Keeping: templates/ (local directory — not replaced)"
else
    ln -s "$MODES_DIR/templates" "$TARGET_TEMPLATES"
    echo "  ✓ templates → $MODES_DIR/templates"
fi
echo ""

echo "Done! Modes framework installed globally."
echo ""
echo "Skills and templates are now available in every Claude Code session."
echo "No need to run link-modes.sh in individual projects for skill access."
echo ""
echo "To add project-local skills (override or extend), create a skills/ folder"
echo "in your project and run link-modes.sh from that project."
