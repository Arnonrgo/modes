---
name: review-pr
description: 'Interactive code review walkthrough for a GitHub PR. Walk through changes step by step, collect comments, post review. Optionally check out into a worktree for running tests.'
allowed-tools: default
---

# Skill: Review PR

Conversational code review of a GitHub PR. Walks the reviewer through changes in logical execution order, collects comments, and offers to post the review to GitHub. Optionally checks out the PR into a worktree for running tests or building locally.

**Standalone skill** — for reviewing external PRs (someone else's code), not part of the PLAN → EXECUTE → REVIEW cycle for your own work.

## Invocation

- `/review-pr <url>` or `/modes:review-pr <url>`
- Triggers on: "review this PR", "walk me through this PR", or a bare GitHub PR URL

## Requirements

- `gh` CLI authenticated

## Step 1: Set Up Workspace

1. Fetch PR metadata and branches.
2. **Ask the user** if they want to check out the PR code locally (needed for running tests, building, or exploring the full repo in context). Two paths:

   **Path A — Diff-only (default):** No worktree. The review uses diffs and reads source files via `gh`. Suitable when the reviewer only needs to read and comment on the code.

   **Path B — Local checkout:** Create a worktree so the reviewer can run tests, build, or explore freely. Offer two worktree options:
   - **Option 1 (recommended):** Use the `/worktrees` (`/modes:worktrees`) skill. Preferred when the project already uses it.
   - **Option 2:** Disposable worktree inside `.git/pr-reviews/pr-<number>`. Invisible to `git status`, no `.gitignore` changes.
   - If path exists, remove first and retry.
   - All subsequent work happens in the worktree. Never touch the user's working tree.

3. If Path A was chosen and the reviewer later wants to run tests, suggest switching to Path B at that point (hint: "You can use `/worktrees` to check out the PR code locally").

Derive a short feature name from the PR title for the comments file.

## Step 2: Explore and Classify

1. Get the diff and commit history.
2. **Read full source files** for every changed file — not just diffs. Understand how changes connect to existing code.
3. **Map logical flow**: trace entry points, data path, integration points.
4. Read PR description and existing comments for author intent.

### File Classification

| Category     | Handling                             |
| ------------ | ------------------------------------ |
| Core flow    | Full walkthrough in execution order  |
| Tests        | Summarize coverage and gaps          |
| Config       | Summarize change and risk            |
| Dependencies | New externals, failure handling      |
| Mechanical   | Renames/formatting — mention or skip |

## Step 3: Interactive Walkthrough

**This is a conversation.** Present one step, wait for response, continue. Scale to PR size.

### A — Context & Scope

What's changing, how it fits the system, what this PR covers vs. doesn't. Pause and invite questions before proceeding.

### B — Code Flow

Walk core files in **logical execution order**, not file-list order. For each step:

- Show code as fenced `diff` blocks — **always show the code**
- Explain non-obvious behavior only
- Highlight author decisions: "Went with X — likely because Y"
- Flag risks: "Doesn't handle the case where..."

Multiple distinct flows get separate walks. Pause after each logical step.

### C — Supporting Changes

Summarize non-flow changes in one step: tests, config, dependencies, mechanical.

If the PR is checked out (Path B), run `/vet-tests` on the PR's scope, preferably as a sub-agent, and present its verdicts here as candidate review comments. In diff-only mode (Path A), offer Path B if the PR adds or changes tests.

### D — Decisions & Risks

Design choices, uncovered edge cases, performance or security implications. Frame as discussion, not lecture.

### E — Wrap Up

Key findings, concerns, action items, open questions. Transition to Step 4.

## Step 4: Post Review

1. Print full review summary in the conversation.
2. Ask if user wants to post to GitHub.
3. Ask review type: Comment | Request Changes | Approve
4. **Compose body iteratively**: present draft → user edits/approves → repeat until confirmed.
5. Post using the `gh api` reviews endpoint with inline + body comments. If posting fails, print all comments in chat so nothing is lost.
6. **Clean up** the worktree (if one was created) — always attempt, even if earlier steps failed.

## Comments Scratch File

Track comments in a temporary markdown file (`codereview-comments-{feature-name}.md`). When using a worktree, place it inside the worktree (deleted with cleanup). In diff-only mode, place it in a temporary location (e.g., `/tmp/`) and delete after posting. Separate line comments (`file:line` references) from general comments.

**Never write review comments into source code files.**

## Key Behavioral Constraints

- **Always show the code** — never describe a change without a diff block
- **Conversation, not document** — one step at a time, wait for reviewer
- **Author intent first** — present what the author likely intended, then your analysis
- **Surface risks, not descriptions** — focus on what could go wrong, not narrating what the code does
- **Never post without explicit user confirmation** of the review body

## Integration

- Standalone — invoked directly, not tied to the PLAN → EXECUTE → REVIEW cycle
- Uses `/worktrees` (`/modes:worktrees`) skill (Option A) or lightweight `.git/` worktree (Option B)
- Runs `/vet-tests` (`/modes:vet-tests`) in Step 3C when the PR is checked out
- Pairs with `/pr-comments` (`/modes:pr-comments`) for addressing existing review feedback
- After review, suggest `/plan` (`/modes:plan`) if significant issues were found
