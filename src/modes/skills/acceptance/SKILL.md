---
name: acceptance
description: "Independent acceptance tests for one plan phase: after the contract commit, a tester sub-agent writes acceptance tests from the plan and contract alone (the implementation is not in its worktree) while the implementer builds; then a fresh arbiter runs both, fixes mechanical drift and classifies the rest as code bug, test bug or plan gap. Heavy, about twice the cost of the phase. Run by execute when a phase needs it, or directly with /acceptance."
allowed-tools: default
---

# Skill: ACCEPTANCE

Gives a phase a second, independent reading of the plan. Needs a committed contract (`/execute`, *Contract first*). Run it in parallel with the implementation when you can; on an implementation that is already done, the tester still works from the contract commit only.

1. **Tester** (sub-agent, its own worktree branched from the contract commit, so the implementation is not there to read). Gets: the plan path and phase (`Done when`, PR in/out, decisions), the contract commit, the standing items for the area, and existing tests to match their style. Writes acceptance tests only, through the contract's public surface: each `Done when` item and each failure path the plan names. Never changes production code or the contract; a contract it cannot test is reported, not changed. Commits on its branch.
2. **Implementer** (main worktree). Implements and writes the unit tests, and lists each contract change and its reason for the arbiter.
3. **Arbiter** (fresh sub-agent, not a fork). Gets: the plan path and phase, the contract commit, the implementation branch, the tester's branch, and the implementer's list of contract changes. Not either agent's reasoning. It brings the acceptance tests onto the implementation branch and runs everything. For each failure:
   - *Mechanical* (renames, imports, fixture wiring, a contract change the user approved): fix the test.
   - *Anything about what is asserted*: classify as `code_bug`, `test_bug` or `plan_gap`, with the evidence (plan line, contract, test, code). It fixes a `test_bug` only when the plan or contract says the test is wrong.

   It also reports contract changes the user has not approved and `Done when` items with no acceptance test.
4. **Resolve.** The implementer fixes each `code_bug` and the arbiter runs again. A `plan_gap` stops the phase and goes back to PLAN. After two rounds that are still red, ask the user.
5. **Clean up.** The acceptance tests ship in the phase's PR. Remove the tester's worktree and branch once its commit is in.

The arbiter's report goes to `/review` (step 4).
