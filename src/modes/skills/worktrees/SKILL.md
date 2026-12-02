---
name: worktree
description: "Git worktree automation complementing Claude Code's native EnterWorktree/ExitWorktree. Adds env/dep copying, naming conventions, dirty-state handling, and management commands. Triggers on: '/worktree create', '/worktree list', '/worktree remove', '/worktree status'."
allowed-tools: default
---

# Worktree Skill

Complementary layer on top of Claude Code's native `EnterWorktree` / `ExitWorktree` tools. The native tools handle worktree creation, session switching, and CWD management. This skill adds project-setup automation and management commands.

## Commands

| Command | Purpose |
|---------|---------|
| `/worktree create <name>` | Create worktree with full project setup |
| `/worktree list` | Show all worktrees with status |
| `/worktree remove <name>` | Safe removal with change checks |
| `/worktree status` | Current worktree state |

---

## Create Worktree

Wraps `EnterWorktree` with pre/post setup steps.

### Workflow

1. **Sanitize name:** Normalize (lowercase, trim, spaces→dashes, collapse separators). Validate with `git check-ref-format --branch "feat/<sanitized>"`. The native tool will create the branch; we just validate the name upfront.

2. **Check dirty state:** `git status --porcelain`. If dirty, offer:
   - Commit first (recommended)
   - Stash with `-u`
   - Continue without (warn that uncommitted files won't be in the worktree)

3. **Enter worktree (native):** Call `EnterWorktree` with `name: "feat/<sanitized>"`. This creates the worktree under `.claude/worktrees/`, creates the branch, and switches the session into it.

4. **Copy env files** (from original worktree, if they exist):
   - `.env`, `.env.local`, `.env.development`, `.env.test`
   - `.nvmrc`, `.node-version`, `.npmrc`, `.tool-versions`
   - Any project-specific config referenced in `axioms.md`

5. **Copy or link dependency directories** (if they exist and are large):
   - `node_modules/`, `vendor/`, `.venv/`, `target/`
   - Copying avoids lengthy reinstalls; the worktree shares the same lockfile so versions stay consistent.
   - For very large directories (>500MB), prefer symlinks if the project supports it.

6. **Verify:** `git status` in the new worktree. Report branch name, path, and what was copied.

### Why not just `EnterWorktree` alone?

The native tool creates a bare worktree. Without env files, the app won't run. Without `node_modules`/`vendor`, you'd need a full install. This skill bridges that gap.

---

## List Worktrees

Run `git worktree list` and present a formatted summary:
- Path, branch, and HEAD commit for each
- Flag any with uncommitted changes (`git -C <path> status --porcelain`)
- Indicate which one is the current session (if any)

---

## Remove Worktree

1. **Check safety:**
   - Uncommitted changes in the worktree (`git -C <path> status --porcelain`)
   - Unpushed commits (`git log @{upstream}..HEAD` or against main if no upstream)
   - Open PRs for the branch (`gh pr list --head <branch>`)
2. **Warn** if any of the above exist. Require explicit user confirmation to proceed.
3. **Exit first** (if currently inside): Call `ExitWorktree` with `action: "remove"`.
4. **If not current session's worktree:** `git worktree remove .claude/worktrees/<name>` (or `--force` after user confirms).
5. **Ask** if branch should also be deleted. If yes and PR is merged/closed: `git branch -D feat/<name>`.

---

## Status

Show for the current worktree:
- Branch name and tracking info
- Uncommitted changes summary
- Commits ahead/behind of base branch
- Whether a PR exists for this branch

---

## Error Recovery

| Error | Recovery |
|-------|----------|
| Branch already exists | Offer: enter existing worktree via `EnterWorktree` with `path`, choose different name, or delete old branch |
| EnterWorktree fails | Check `git worktree list` for orphans, `git worktree prune`, retry |
| Worktree locked | Inform user to close editors, then retry |
| Env copy fails | Non-fatal — warn and continue, user can copy manually |

## Integration with Execute

- The `execute` skill should call `/worktree create` before starting implementation work (unless user declines or task is trivial).
- The `execute-checkin` skill works normally inside a worktree — commits go to the feature branch, PRs target the default branch.
- On session end, `ExitWorktree` with `action: "keep"` preserves the work for the next session.
