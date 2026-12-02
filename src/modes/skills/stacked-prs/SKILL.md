---
name: stacked-prs
description: "Turn a finished feature branch into a stack of PRs built top-down, so a human reviewer sees the flow first and the details after. Plans the parts with the author, builds them as new commits with tracked placeholders, checks that the stack equals the branch, and rebases the rest of the stack after a part merges or changes. Language-agnostic, plain git and gh. Nothing is pushed or opened without approval. Invoke with /stacked-prs."
allowed-tools: default
---

# Skill: STACKED-PRS

Cuts a **finished** feature branch into a stack of PRs a person can review one part at a time. A bottom-up stack starts with plumbing whose purpose appears two PRs later. This one starts with the flow, with placeholders where the details go, and each part fills in more.

The measure is **digestibility for a human reviewer**: can they follow the stack, and do they know what to look at in each part? The checks below only keep that honest.

The skill drives the PRs, not the code. It cuts what the branch already holds. The only code it adds is stand-ins (placeholder bodies, skips, their markers). If a cut needs more than that, write it as ordinary work. The checks still judge the result.

## Terms

- **reference**: the finished branch. A snapshot: the stack is checked against it once, at the build, and review changes aren't made on it.
- **part**: one PR, with one idea. Its base is its parent part, or the default branch if it has none. A part has one parent and may have several children, so the stack is a tree.
- **layer**: a level of the story ("the flow", "the interface", "the implementation") holding one or more parts. Parts with the same parent are **siblings**.
- **foundation**: a part of prerequisites the skeleton can't build without: new types, changed signatures, mechanical churn. It adds no behaviour and nothing in it is used yet, so a reviewer checks only that it is right and skims the churn.
- **skeleton**: the feature working end to end, thin: entry point to result, with placeholders where the details go. It is the first part with behaviour, and the one a reader starts with to see the flow.
- **stand-in**: a line a part adds that the reference doesn't have: a placeholder body, or a skip on a test.
- **overview**: a comment on the root part's PR that tells the feature's story and lists the parts, one line each, grouped by layer, with no PR numbers or status. Kept as `overview.md` next to the manifest until the PRs exist.
- **plan**: every part with its ID (`P1`, `P2`, ...), parent, layer, one-line idea, the hunks it takes, and its stand-ins.
- **manifest**: the plan plus each part's branch, tip and PR number, kept at `${XDG_CACHE_HOME:-$HOME/.cache}/stacked-prs/<repo>-<feature>/manifest.jsonl`, outside the repo. Resume from it if it exists.

## Rules

1. **The author decides the plan.** Propose it, wait for approval, then build.
2. **Push, open, close, retarget and force-push only with the author's approval.** These change what others see.
3. **Work in a separate worktree**, and leave the reference and the author's checkout alone.
4. **Parts are new commits**, one or a few per part, written for the reviewer. No merge commits, and none of the reference's phase commits.
5. **Compare trees, not history.** Every check works whether the project squash-merges, merge-commits or rebases.

## Step 1: Read the reference and say whether a stack is worth it

1. Find the default branch, the reference's merge-base with it, and the diff: files, lines, how much is only new code, and how many call sites into existing code it touches.
2. Check that the reference is current: the default branch has no commits the reference lacks that touch the same files. If it has, stop and bring the reference up to date first. Part trees are checked against it.
3. Find how to build and run the tests, and check that the reference builds and passes. If it doesn't, stop: the reference must be finished.
4. Report what you see. If the feature is small, or all new code with nothing yet calling it (a proof of concept), say that one PR, or two parts, would read as well. The author decides. A stack is for a change a reviewer can't take in at once.

## Step 2: Plan the parts

Cut so that each part has **one idea** and a person can review it in one sitting. Size by how much a reader has to think, not by file count or by the phases the branch was built in. A part that needs "and" to describe it is split.

- **Order follows the story**: why, then the flow, then each piece. Guideline, one strategy for finding parts: take the call graph (the `refactor` skill's AST tools, where the language has them) and put callers before callees. That is a first draft and other strategies may find parts too. When the author's order differs, theirs wins.
- **Name each part by its role** (foundation, skeleton, or what it adds) in its title and the first line of its description, so a reader knows why it comes where it does. A foundation exists only because the skeleton can't build without it: if the skeleton builds without a part, that part isn't a foundation. A foundation that is a few lines is folded into the skeleton.
- **Noise gets its own part**: renames, moves, generated code, and any refactoring the reference already holds. Mark each "mechanical, skim". Don't invent a refactoring.
- **Cut along clean lines.** Siblings touch different lines. When two parts can't be cut apart because both use the same lines, those lines become their own part, the parent of both.
- **Placeholders only where nothing exists yet.** A placeholder stands in for a capability that doesn't exist on the default branch. It is a no-op, since nothing used it before. Behind the project's existing flag, with the new path off by default, it may panic or fail loudly instead. Never invent a flag system. The last part that touches a flag turns it on or removes it.
- **Behaviour that exists today**: a part changes it only behind a flag that is off, or if the author approved it as behaviour-changing. If the reference changes existing behaviour and also restructures, put the behaviour-preserving restructuring in its own part, before the skeleton, with existing tests unchanged. New code that nothing existing calls can't change anything.
- **End-to-end tests arrive with the skeleton**, skipped, and the part that makes them pass removes the skip.
- **At most ten parts.** Ten is a ceiling, not a target. If the plan needs more, say the change was too big for one feature and propose splitting it into two, each with its own stack.

Show the plan as a table, one row per part: ID, parent, layer, idea, size, stand-ins and the part that removes each. Wait for approval.

## Step 3: Build

For each part, parents first, in the worktree:

1. Branch from the parent's branch (the default branch if none), named `stack/<feature>/<id>-<slug>`.
2. Apply the part's hunks from `git diff <merge-base> <reference>`. Select hunks by writing a patch file and `git apply`; interactive `git add -p` isn't available.
3. Add its stand-ins, each with a marker comment in the language's comment syntax: `STACK-PLACEHOLDER(P4)` or `STACK-SKIP(P4)`, where `P4` is a descendant part that removes it. The marker carries no other text. `git grep 'STACK-'` lists every stand-in, and `git grep 'STACK-.*(P4)'` lists what P4 has to remove.
4. Commit with a message that says the part's idea. Record the branch and tip in the manifest.

## Step 4: Check

Run all of these and show the evidence, per part:

| Check | How |
|---|---|
| **Combined tree equals the reference.** | In a scratch worktree, merge every leaf part's branch (each holds its ancestors) and `git diff --quiet <reference>`. |
| **Each part builds and passes.** | Check out the part alone with only its ancestors, then build and run the tests. A test is skipped only under a marker. Also build the combined tree. |
| **Stand-ins are tracked.** | For part N, diff its tree against the reference. Every hunk on lines N has needs a marker. The marker must name a descendant of N, and that descendant's diff must remove the marked lines and the marker. The combined tree has no `STACK-` left. |
| **Each diff holds only its own idea.** | `git diff <parent>..<part>` has exactly the plan's hunks and stand-ins. No work that already merged, none from a descendant or a sibling. |
| **Siblings merge in either order.** | Merge each pair of siblings both ways into a scratch worktree. No conflicts, and the same tree. |
| **Existing behaviour is unchanged.** | Parts that touch code on the default branch are only the approved ones, or sit behind a flag that is off. List the call sites each part touches. |

If a check fails, fix the part, or change the plan with the author, and run the checks again.

## Step 5: Describe

Write one description per part, with the same four sections:

1. **Where this part sits**: its layer and parent. Every part's description links to the overview comment, which names the parts; each part's own description says what it does.
2. **What to review.**
3. **What to skip**: mechanical changes, and every placeholder and skip with the part that removes it. Generate this from the markers (`git grep`), so it can't disagree with the code.
4. **Which tests this part enables.**

End PR descriptions with the attribution line the session gives.

## Step 6: Publish (only on approval)

Write the overview (`overview.md`, next to the manifest) when the plan is approved. Push the branches, then open each PR with `gh pr create --base <parent's branch>`, parents first, with the part's description, and post the overview as a comment on the root part's PR. Give the author the stack as a tree of PR links.

If the stack replaces PRs that already exist, the old tip's tree is the reference. Build new parts, then offer to replace the old PRs. Closing, retargeting or force-pushing them needs approval.

## Step 7: After a part merges or changes

The skill doesn't watch for merges. A person, or a separate agent, runs this step.

A part that merged or changed leaves its descendants on a stale base. A squash merge puts one new commit on the default branch and none of the part's own commits, so a child still carries them and its diff shows the merged part again. A change leaves descendants on the part's old commits.

1. Find the part's old tip in the manifest.
2. For a merge, check that the default branch's tree equals that tip's tree, so nothing was lost. Say so if it differs because the branch moved on.
3. Rebase each child with `git rebase --onto <new base> <old tip> <child>`, then that child's children the same way, parents first. The new base is the default branch for a merge, and the part's new tip for a change. Siblings and their descendants are left alone. The author resolves conflicts.
4. For a merge, retarget each child's PR to the default branch with `gh pr edit --base`.
5. Run the checks in Step 4 that apply to each rebased part (builds and passes, diff holds only its own idea, stand-ins tracked). For a merge, each rebased part's tree should equal what it was before, apart from what the default branch gained. Update the manifest.

The rebase rewrites commits and the force-push (`--force-with-lease`) changes PRs, so ask each time.

After a change, the reference no longer matches the combined tree. Show the difference on request: it is what review changed.

## Step 8: Clean up

When the last part has merged, delete the reference branch, the stack branches (local and remote, with approval) and the manifest.
