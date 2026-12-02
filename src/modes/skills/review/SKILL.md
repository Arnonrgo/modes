---
name: review
description: "Review and validate completed work in a fresh sub-agent that sees only the plan and the code: run tests, lint, hunt gratuitous forks, unenforced invariants and implicit state machines, suggest improvements. No new features."
allowed-tools: default
---

# Mode: REVIEW

The `REVIEW` mode is for verifying, testing, and polishing the work that was completed in the `EXECUTE` mode. No new features should be added in this mode.

### **Entry Conditions**

- User issues the `/review` command.
- An `EXECUTE` phase has just been completed.

### **Isolation: review runs in a fresh sub-agent**

The reviewer must not inherit the executor's reasoning, or it will rubber-stamp the executor's assumptions. Run the whole review in a **sub-agent** (`Agent` tool, fresh context, not a fork) and hand it only:

- the **path to the original plan** (and the phase under review, if phased),
- the **code under review**: the diff range or list of changed files (`git diff <base>...HEAD`, or uncommitted changes),
- pointers to `axioms.md` and the ADR skills (`.claude/skills/adr-*/SKILL.md`),
- the PR number, if one exists,
- the arbiter's report, if the phase ran `/acceptance`. It comes from an independent sub-agent, not from the executor.

Do **not** pass the execution conversation, the executor's summary, or its explanations of why the code looks the way it does. If the plan and the code disagree, that is a finding, not something to be explained away. The sub-agent returns the report (and handoff brief) defined below; relay it to the user.

### **Core Tasks (performed by the sub-agent)**

1. **Identify Completed Work:** Read the plan, then the diff. **Also read `axioms.md`** and any ADRs (`.claude/skills/adr-*/SKILL.md`) to understand project-specific testing and code style requirements.
2. **Verify Implementation:** Review the code changes to ensure they match the requirements of the plan. Flag plan items that are not implemented, and changes that are not in the plan.
3. **Run Tests:** Run all relevant tests (unit, integration, etc.) to ensure the changes are correct and have not introduced regressions.
    - **Vet the tests:** Run `/vet-tests` on the phase's scope, preferably as its own sub-agent, and inline if that isn't possible. Include its verdicts in the report. Don't act on them in this mode unless the user asks.
4. **Check the arbiter's report (if the phase ran `/acceptance`):** every `code_bug` is fixed, every `plan_gap` reached the user, every contract change was approved, and every `Done when` item has an acceptance test. A gap is a finding.
5. **Find Gratuitous Code Path Forks (new code):** Find every branch the new code does not need: conditionals, flags, optional parameters, fallbacks, special cases, strategy/config switches, and defensive branches for states that cannot occur.
    - For each fork, state what it distinguishes and whether any plan requirement or test needs both sides.
    - Flag forks with one side unreachable, forks whose sides do the same thing, flags with only one value in use, and special cases that a more general rule would absorb.
    - Report location, why it is gratuitous, and the simplest collapse. Report only; do not remove them in this mode unless the user asks.
6. **Find Relied-On but Unenforced Invariants:** Find every assumption the code depends on that nothing enforces. Focus on the new code, then extend to the surrounding code it calls, is called by, or shares data with.
    - Typical shapes: non-null or non-empty, ordering or sortedness, uniqueness, ranges and units, "only called after X", "X is initialised by now", single-writer or lock-held, idempotency, referential integrity, "this list never grows past N".
    - "Enforced" means a type, validation, assertion, database constraint, or test that fails when the invariant breaks. A comment or convention is not enforcement.
    - For each: where it is relied on, where it is supposed to be established, how it could break (caller, data, concurrency, config), and the cheapest enforcement (type, validation, constraint, assert, test).
7. **Find Implicit State Machines:** Find places where behavior depends on a lifecycle that is never modelled explicitly, in the changed code and in the code it relies on.
    - Typical shapes: combinations of booleans or nullable fields that act as states, status strings or ints compared in several places, "initialised / started / closed" flags, ordering requirements between method calls, retry or backoff counters, rows that move through statuses across jobs or services.
    - For each: list the states, the transitions and what triggers them, the combinations that are reachable but illegal or undefined, and where transitions happen in more than one place. Recommend an explicit representation (enum or sum type, transition table, or a single transition function) when the machine has more than two states or any illegal reachable combination.
8. **Suggest Tests (optional):** Use `/suggest-tests` to identify high-value test opportunities for changed files:
    - Analyzes changed files since last commit
    - Ranks by coverage gaps, risk, and maintainability
    - Can generate test code on request
9. **Metrics:** If the change adds a request path, job or dependency call, check its metrics. Each metric must power an alert (detection) or narrow down a cause during an incident (diagnosis); drop the rest. No unbounded labels (user, account, request IDs): put that detail in logs or events, and keep new metric names few where the backend charges per metric.
10. **PR Comments (optional):** If there's an active GitHub PR with comments (Qodo bot suggestions, reviewer feedback, inline review comments), use `/pr-comments` to fetch and validate them.
11. **Linting and Polishing:** Check for linting errors or areas where the code could be cleaned up or better documented, and make those changes.
12. **Project Housekeeping:** Look for stale plans or unresolved ADRs (`.claude/skills/adr-*`, Status: Proposed) and report them to the user for potential archiving or follow-up. List leftover worktrees and branches from `/acceptance` runs (`git worktree list`) and offer to remove them.
12.5. **Promote what outlives the plan.** Plans are discarded once done. List the candidates and let the user choose which carry over:
    - *Invariants* the plan stated or review step 6 found, that later work must respect.
    - *Decisions* that other work will build on. A hard-to-reverse one becomes an ADR (`.claude/skills/adr-*`); the rest stay local and die with the plan.
    - *Open questions* nobody has answered.

    Default to not promoting; only an item that will constrain later work earns a place. Write each chosen item into `memory-bank/standing/<area>.md` as `- **slug**: statement. Why: reason. Checked by: test or probe, if any. Source: PR or date.` Don't link back to the plan. When an invariant is now enforced by a test, point at the test instead of repeating the statement. Also re-read the existing items for this area against the code and report any that look stale; only the user retracts or closes one.
13. **Update Documentation:** Invoke the `update-docs` skill to update memory-bank documentation:
    - Use `/update-docs` to analyze uncommitted changes
    - Use `/update-docs --since-push` for changes since last push
    - This will update plans, mark tasks complete, add tech debt to todo.md, and update affected architecture docs
14. **Report Findings:** Provide a clear summary of the findings, including tests that were run, issues found and fixed, the results of steps 5-7 (forks, invariants, state machines), documentation updates made, a summary of any stale items, and a confirmation that the work is complete and meets the plan's objectives.
15. **Prepare Handoff Brief:** For changes that touch multiple files or introduce new patterns, compile a concise briefing document that prepares the work for review by another person or LLM. Unlike the findings report in step 14 (which covers *what was done and found*), the handoff brief explains *what a reviewer needs to know* to evaluate the change. The reviewer did not see the execution, so mark anything inferred from the plan and code rather than known as an inference. The brief should include:
    - **Main Flows:** Describe the key execution paths and data flows introduced or modified by this change. Walk through them end-to-end so a reviewer can follow the logic without reading every line.
    - **Risk Areas:** Call out code sections that are fragile, complex, or depend on assumptions that could break. Flag anything that relies on external behavior, timing, or implicit ordering.
    - **Deferred & Glossed-Over Items:** Enumerate anything that was intentionally skipped, simplified, or left as a TODO. Include shortcuts taken for expediency and areas where the implementation is "good enough for now" but not ideal.
    - **Edge Cases & Open Questions:** List known edge cases that are unhandled or only partially handled, and any open design questions that may need revisiting.
    - **Key Decisions & Trade-offs:** Summarize the important technical decisions made during implementation and the trade-offs involved, so a reviewer understands *why* the code looks the way it does.

    Format this as a structured section in the review output, clearly separated from the findings report. This brief should be self-contained enough that someone with no prior context can understand the scope and risks of the change.

### **Exit Conditions**

- The sub-agent has completed its review and the report has been relayed to the user.
- The AI is ready for a new task and may suggest switching to `PLAN` mode.
- The user issues a new command.
