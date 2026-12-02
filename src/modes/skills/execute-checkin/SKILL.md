---
name: execute-checkin
description: "Checkpoint / check-in commit: autonomously collect files changed in the current chat, generate a meaningful commit message tied to the active plan phase, and commit. Aliases: /checkpoint, /checkin"
allowed-tools: default
---

# Skill: EXECUTE-CHECKIN (aka checkpoint / checkin)

> Sub-skill of `execute`. Creates focused check-in commits from files changed during the current chat session.

## Invocation

- `/execute-checkin`, `/checkpoint`, `/checkin`, or `/modes:execute-checkin`
- Can also be called by the `execute` orchestrator between steps or at natural pause points.

## Recommended Execution

Run this skill in a **sub-agent** (`Agent` tool) to isolate it from the main conversation context. The sub-agent should receive:
- The list of files modified in the current chat session (from tool call history).
- The active plan/phase context.

This keeps the main conversation clean and avoids polluting the chat with git operations.

## Entry Conditions

- Files have been modified in the current chat session.
- Ideally there is an active plan with at least one in-progress phase (but not strictly required -- see fallback in workflow).

## AI Processing Instructions

Use a **cheap model sub-agent** (Haiku or equivalent) with `subagent_type` for the commit message generation step. The orchestrating agent handles file detection and git operations.

### Workflow

1. **Detect changed files**
   - Identify files that were created or modified during the current chat session (files touched by tool calls in this conversation).
   - Run `git status --short` to confirm which files have uncommitted changes.
   - Intersect: only include files that are both changed on disk AND were part of the current chat stream. Do not scoop up unrelated uncommitted changes.

2. **Resolve plan context**
   - Identify the current plan and its active phase (status: `in_progress`).
   - Extract the phase number and name (e.g., "Phase 2: API validation").

3. **Generate commit message** (sub-agent, cheap model)
   - Send the following to a Haiku sub-agent:
     - List of changed files with a brief summary of each change (diff stat or description from chat context).
     - Current phase number and name from the plan.
   - The sub-agent returns a commit message following this format:
     ```
     [Phase N] <concise summary of what changed>

     - <file1>: <what changed>
     - <file2>: <what changed>
     ```
   - Example:
     ```
     [Phase 2] add request validation middleware

     - src/middleware/validate.go: new validation middleware for API requests
     - src/routes/api.go: wire validation middleware into route handlers
     ```

4. **You *MUST Run hygiene checks* ** (before staging)
   - Detect the language(s) of the changed files and run the appropriate formatters and linters:
     - **Go:** `gofmt -w <files>` then `go vet ./...` (and `golangci-lint run` if available).
     - **Python:** `black <files>` (if available), then `ruff check --fix <files>` or `flake8 <files>`.
     - **TypeScript/JavaScript:** `prettier --write <files>` (if available), then `eslint --fix <files>` (if available).
     - **Ruby:** `rubocop -A <files>` (if available).
   - If a formatter **modifies** files, include those formatting changes in the same commit (they are already part of the changed set).
   - If a linter reports **errors** (non-zero exit, unfixable issues), **stop**, report the errors to the user, and do not commit. The user must fix them before the check-in proceeds.
   - try to fix Warnings - but unlike errors don't stop if they are not fixable.

5. **Stage and commit**
   - Stage only the identified files (`git add <file1> <file2> ...`).
   - Commit with the generated message.
   - Report the commit hash and summary to the user.

6. **Determine if a PR is needed**
   - **Default assumption:** main/master is protected and a PR is required. Unless the project's `axioms.md` explicitly states that main/master is unlocked or direct-push is allowed, always treat the default branch as requiring a PR for all changes.
   - **Early development signals** (no PR, just local commits):
     - The branch has no upstream remote tracking branch yet.
     - The project is in an initial scaffolding or prototyping phase (e.g., first few commits, no CI configured, no existing PRs in the repo).
     - The agent's memory or plan context explicitly indicates early/exploratory development.
     - The user previously indicated this is pre-PR work.
     - `axioms.md` explicitly allows direct push to the default branch.
   - **PR signals** (push and open/update a PR):
     - The branch already tracks a remote.
     - There is an existing PR open for this branch.
     - The plan phase is past initial scaffolding (implementation, integration, bug fix, etc.).
     - The repository has CI/review workflows configured.
     - You are on a feature/worktree branch (the normal case).
   - **Action:**
     - If early development AND axioms allow direct push: commit locally only. Report that no PR was created and why.
     - If PR is needed and no PR exists for the branch: push and create a draft PR using `gh pr create --draft` with a summary derived from the commit(s).
     - If PR is needed and a PR already exists: push. The PR updates automatically.
     - **Never push directly to main/master** unless `axioms.md` explicitly permits it.

7. **Resume**
   - Return control to the calling context (execute orchestrator or user).

## Autonomous Behavior

This skill is designed to run **without user interaction**. It should:
- Determine the changed files from the chat stream automatically.
- Run hygiene checks (format + lint) and auto-fix what it can.
- Generate the commit message automatically.
- Stage and commit without asking for confirmation.
- Report the result (commit hash, files, message) after the fact.

Do **not** prompt the user for approval, file selection, or message edits. The whole point is a fast, frictionless checkpoint.

**Exception:** If hygiene checks produce unfixable errors, stop and report them. Do not commit broken code.

## Guardrails

- **Scope guard:** Never stage files that were not modified in the current chat session. Only commit files that appear in tool call results (Edit, Write, etc.) during this conversation. Leave unrelated uncommitted changes untouched.
- **No force push:** Never force-push. Regular pushes are allowed when the PR-needed heuristic triggers (see step 6).
- **No amend:** Each check-in is a new commit. Squashing or amending is left to the user or review phase.
- **Plan fallback:** If no active plan or phase is found, generate a descriptive commit message from the chat context (summarize what was done). Do not ask the user -- just commit with the best message you can produce.
