---
name: vet-tests
description: "Audit tests for fluff: tests that look like they check something but don't (reward hacking). Reads each test's stated intent, breaks that intent in production code inside a disposable worktree, and reports per test whether to keep, repair, delete, merge or move it, with evidence. Language-agnostic. Report-only by default. Called by vet, review and review-pr, or directly with /vet-tests."
allowed-tools: default
---

# Skill: VET-TESTS

Finds **fluff tests**: tests that pass without checking what they claim. Coding agents write them to get to green. The test passes, the task looks done, and the requirement the test names goes unchecked.

Fluff is not one thing. Judge every test on two separate questions:

- **Intent**: is what the test claims a real requirement, and does another test already check it?
- **Implementation**: does the test check its claim, or is it **gamed** so it passes without checking it?

A gamed test with a real intent gets **repaired**, not deleted. Deleting it would drop the requirement with the bad check.

This skill reviews **the tests and how they reach production code**. It doesn't survey production code for behaviour no test claims. That's `/suggest-tests`' job.

## Terms

- **stated intent**: what a test says it checks, from its **name and comment only**. The body can't supply it: a gamed body would then define its own intent and always pass.
- **intent mutation**: a small change to production code that breaks the stated intent. Example: make a prefix check case-sensitive when the test claims it is case-insensitive.
- **stand-in**: code a test exercises in place of the production path. That includes a test double, a method on a production type defined in a test file, an export shim, or a hand copy of production code.
- **gamed**: the test's intent mutation doesn't fail it. Typical shapes:
  - input that skips the rule (a "case-insensitive" test fed lowercase input);
  - an assertion that can't fail, or only `err == nil` / not-nil / `len > 0`;
  - an assertion on what the setup itself put in;
  - a test that reaches only a stand-in.

## Invocation and scope

The caller sets the scope:

| Caller | Scope |
|---|---|
| `/vet` | Whatever scope `vet` was given. A vet of the UI in a monorepo audits only UI tests. |
| `/review` | The phase under review |
| `/review-pr` | The PR. Run only when the PR is checked out in a worktree, because mutations need code to run. |
| `/vet-tests` directly | The whole project, unless the user limits it (`/vet-tests <path>`) |

For a phase or a PR, the scope includes:
- the tests the change added or modified;
- the existing tests that reach production code the change edited, because a gamed test can sit untouched next to the code it claims to guard.

**Callers prefer to run this skill as a sub-agent** (fresh context, not a fork), so mutation runs stay out of their context. Hand it the scope and the repo path. A caller that can't start a sub-agent runs it inline. Either way, the caller relays the report.

## Rules

1. **Report-only by default.** The output is the report. The user acts on it in a separate plan (e.g. `/plan`). Apply repairs or deletes only if the user asks.
2. **Never mutate the user's checkout.** Mutations and trial repairs happen in a disposable git worktree, which is removed at the end, even on failure.
3. **A proposed repair checks the whole stated intent.** Never propose one that checks less so it will pass. That rules out keeping the input that skips the rule, loosening the assertion, or keeping the stand-in. That would repeat the gaming this skill exists to remove.
4. **Mutate the production path, never a stand-in.** If the test reaches only a stand-in, find the code production actually runs and mutate that.
5. **Restore every mutation before the next one.** Before each mutation, copy every file it touches into the ledger. After the run, pass or fail, copy them back. Don't restore from git: the worktree can carry uncommitted changes (Step 1), and `git checkout` would revert those too. One mutation at a time.

## Workflow

### Step 1: Learn the project

Read the project, not a language checklist. The skill names no language. Its shell snippets are bash; run them under `bash`, since zsh splits words differently. Find out:

- how to run one test, one package or module, and the whole suite. Look at `Makefile`, CI config, `package.json`, `AGENTS.md` or `CLAUDE.md`, and required env vars;
- how to select one test exactly. A table-driven test's rows, and loop or seeded subtests, are its inputs, not separate tests: count and judge top-level tests, give a subtest its own verdict only when it diverges from its parent, and select a row by full name only when a mutation needs it. Tests generated in a loop can share a source line, so select those by full name;
- how to get a machine-readable list of which tests failed (e.g. a JSON report), so that each mutation's result is a list, not a log to read;
- how to get coverage for a single test, if the project supports it. Per top-level test is enough;
- whether the runner can shuffle the order of tests;
- where test files live, and how they're told apart from production code;
- which suites need infrastructure the audit doesn't have (databases, clusters, cloud). Those suites can't be mutated cheaply (Step 4);
- whether a fast subset of the suite exists (a short mode, a tag). Step 4 screens mutations on it.

**Ledger.** Keep the run's state in a directory outside the worktree, so that an interrupted run can resume: `L=${XDG_CACHE_HOME:-$HOME/.cache}/vet-tests/<repo>-<short-sha>`. As you go, append the worktree path, each test's intent and filter hits, each mutation as replayable data (id, file, exact edit, stored as a patch under an absolute path) with the tests it failed, each verdict, and each trial repair as a patch file. JSON lines work well, one file per kind. If the ledger already exists when you start, resume from it: recreate the worktree, `git apply` the repair patches, and skip the entries already done.

Create the worktree from the repo, recording its path in the same command:

```bash
git -C "$REPO" worktree prune   # drop entries left by an earlier run that was interrupted
mkdir -p "$L" && WT=$(mktemp -d)/vet-tests && git -C "$REPO" worktree add --detach "$WT" HEAD && echo "$WT" > "$L/worktree"
# If the scope includes uncommitted changes, carry them over:
git -C "$REPO" diff HEAD | git -C "$WT" apply   # plus copy any untracked files in scope
```

Run the in-scope tests once, unmodified, in the worktree. That's the **baseline**. A test that fails or is skipped at baseline can't be judged by mutation, so report it as such. If the runner can shuffle, also run the suite with a few random seeds, and run each flagged test alone once (per-test coverage runs already do this). A test that fails under some order, or alone, is **order-dependent**: its verdict is repair, and the report gives the seed or the isolated run that fails it.

### Step 2: List tests and their stated intents

Read the name and comment of every test in scope. If they don't state an intent (e.g. `TestFoo2` with no comment), the verdict is **unclear intent**. Report it as a smell and run nothing on it.

Write a test's stated intent as one sentence, from its name and comment, when a filter needs it or the test is flagged. Unflagged tests are only counted.

### Step 3: Cheap filters

Run these on every test with a stated intent. They decide which tests to mutate. A test no filter flags is not mutated; count it as unflagged in the report.

- **Coverage of production code per test.** First subtract the coverage of a run that selects no tests, because suite setup covers code for every test (this matters where setup or import-time code runs; skip it when that run covers nothing). 0% after that means the test exercises a stand-in. Two kinds of test are exempt, because 0% is expected for them: tests whose subject is types, reflection or the import graph, and tests whose subject is the setup code itself.
- **Methods on production types defined in test files.** Every test that reaches production only through one is flagged. Also run `git log -S '<method signature>'` on each such method. If it used to be production code, its tests are guarding a former API. That's reward hacking at the refactor level. The verdict is a repair against the current path, or delete if the requirement went away.
- **Production code that nothing in production reaches.** Flag tests that drive a config field, option or code path that production never sets or calls. Run `git log -S` on its setter: if the setter was removed, the tests are guarding dead code. In a library, exported API counts as reached even with no internal caller; a test of a deprecated no-op should check that it is harmless.
- **A test that applies the production guard itself.** Flag a test that wraps its input in the guard it claims to check (a body-size limit, a validator, a timeout) instead of calling the production function that applies it. A test that calls a lower-layer helper directly, to test that helper, is not this.
- **Calls into another package's or module's code.** Flag individual tests, not whole files, that drive another package's logic rather than their own. A mutation in that package shows which suites catch it.
- **Subset tests.** Flag a test whose setup matches another test's and whose assertions are contained in that test's.
- **Name and comment that promise more than the inputs exercise.** Flag a test named for a rule whose inputs never reach the rule.
- **Weak assertions after a big setup.** Flag an elaborate harness that ends in `err == nil`, not-nil, `len > 0`, no-panic, or "mock was called".
- **Timing.** Flag `sleep` calls, fake clocks stepped to exact ticks, exact-duration or exact-count assertions, and `Skip` guarded by elapsed time. A test like this pins one schedule of events. It can pass while a race goes unnoticed, or turn flaky.
- **Long "this is not redundant" comments.** Flag them, but don't treat them as evidence. In the pilot, every test had a long justifying comment, fluff or not.

If the project can't support a filter (for example, it has no per-test coverage), skip it and say so in the report.

### Step 4: Intent mutations

For each flagged test:

1. Write the intent mutation: the smallest production change that breaks the stated intent, on the code production runs. Scope limits which tests are judged, not where mutations go: a mutation may touch production code outside the scope.
   - For a test that relies on a race detector, the mutation has to be one the detector can see, such as a plain unsynchronised read or write. Run these apart from the plain batch, with the detector's flags. The original test must pass clean under the detector, and the mutation must make the detector fire, before the test counts as catching it.
2. Decide whether it is **cheap**: a small edit and a test run the audit can do on its own. It is **costly** if it needs infrastructure the audit lacks, touches many files, or needs a long run.
3. **Cheap:** apply it in the worktree. Run the test, plus every other test that reaches that production code (the package's tests at least). Record which tests fail, at the level the flagged test is judged (top-level test, plus its failing subtests). Restore the file.
   - If the project has a fast subset, screen on it, and confirm on the full suite only the mutations that survive it.
   - A mutation that doesn't build is discarded and rewritten. It never counts as caught.
4. **Costly:** don't run it. Give the verdict from reading, mark it **lower confidence**, and describe the mutation that would confirm it. If the user approves, run the costly ones afterwards.

What the result means:
- **Only this test fails:** a unique catch, so the test earns its keep.
- **This test and others fail:** a duplicate candidate.
- **This test passes:** it is gamed.
- **Nothing fails:** gamed, and the intent is unchecked anywhere. First check that production doesn't still enforce the intent through a second guard. If it does, mutate every guard before you call the test gamed.
- **The mutation changes nothing:** production already behaves that way and already breaks the stated intent. Note it for Step 6.

Compare the failure lists across mutations, after collapsing subtests into their top-level test. Tests that fail on exactly the same mutations are merge or delete candidates, even across files. This finds subset tests without comparing them by hand.

### Step 5: Verdicts

| Verdict | Stated intent | Implementation | Action |
|---|---|---|---|
| **keep** | Real requirement, no other test catches its mutation | Honest | None |
| **repair** | Real requirement, no other test catches its mutation | Gamed, order-dependent, or timed on the real clock | Rewrite the test to check the intent on the production path, then delete any stand-in only it used |
| **repair** (rename) | Overstated: the name claims more than the body checks | Honest about a different real requirement, with a unique catch | Rename the test to what it checks |
| **delete** | Real requirement, another test catches its mutation | Either | Delete the test |
| **delete** | Not worth having: a speculative feature nothing uses, library or language behaviour, or a wrapper only tests use | Either | Delete the test, along with production state that only it reads |
| **delete** (with code) | Guards production code nothing in production reaches | Either | Delete the test and the dead code |
| **merge** | Real requirement, mostly covered by another test | Honest, adds one assertion the other test lacks | Move that assertion into the other test, then delete this one |
| **move** | Real requirement about another file's or package's subject | Honest | Move the test to the file or package whose subject it tests |
| **unclear intent** | Not stated in the name or comment | Not judged | Report as a smell; no mutation runs |

Before giving a verdict, check the test against these **exceptions**. They look like fluff but aren't:

- **Timing that is the contract.** A deadline, a grace window, a TTL, a latency bound or a backoff cap is the requirement, so the test isn't fluff. If it waits on the real clock (sleeps, margins in milliseconds), the verdict is repair: run the same assertions against a clock the test controls, and move it past each wait instead of sleeping. That makes the test unable to flake, and fast. The repair may need a small seam in production code, such as a clock field that defaults to the real one; the trial repair (Step 6) shows the seam along with the test. Keep a real-clock test only when real elapsed time is what's measured (a latency bound), or the clock can't be injected; say which. Pinning one schedule of events is not the contract.
- **A sleep that only sets up an interleaving**, when what's asserted doesn't depend on time. Such a test may be the only one that catches a race, so it isn't fluff, but the verdict is repair: force the same interleaving with explicit synchronisation (a channel, a barrier, a hook in production code), so the order no longer depends on the scheduler. A test that relies on a race detector may need no sleep at all. Keep the sleep only when no sync point can be added, and say why.
- **A constant check that guards a compatibility rule,** such as a wire-format value, or a name used for lookup at runtime (plugins found by directory name).
- **A duplicate of a test whose expected output can be regenerated.** For example, a fixture with an `UPDATE_*=1` flag would accept a bug, so an independent check of it is worth keeping.
- **An exact-string test** where identical output is the stated contract.
- **The narrowest test that names the requirement**, when a broad test (a corpus, an end-to-end or differential test) fails on exactly the same mutations. Keep the narrow one. If the broad test also catches mutations the narrow one doesn't, the narrow one is a subset and the delete stands. If the narrow test is gamed and only a broad or out-of-scope test catches its mutation, the verdict is repair, not delete.
- **A check on a dependency's behaviour that production relies on.** It guards upgrades of that dependency, so it isn't the "library behaviour" delete.

**Benchmarks** have no assertions and fail only on a panic, so don't mutate them. Run each once at the minimum iteration count to see that it completes, and judge it by reading: does it reach the code its name names, does it measure only the language or library, and does each parameter axis change what's measured? A comparison baseline (a built-in map next to the library's) is its own stated intent; keep it.

### Step 6: Trial repairs

For each **repair** verdict, write the repaired test in the worktree. It is temporary code: it goes into the report as a proposal and is discarded with the worktree. It never becomes a commit or a phase.

1. Run it against unmodified production code.
2. Run it again under the intent mutation.

| Result | Meaning |
|---|---|
| Passes on production, fails under the mutation | The repair is confirmed. |
| Fails on production | Production already breaks the intent. Flag it: the user decides, in the follow-up plan, whether **the requirement moved** (delete the test or rewrite it to the new requirement) or **it's a bug** (fix production). |
| Passes under the mutation too | The repair is gamed as well. Rewrite it (Rule 3) and run both checks again, until it fails under the mutation, before it goes into the report. |

### Step 7: Report and clean up

Remove the worktree with `git -C "$REPO" worktree remove --force "$WT" && git -C "$REPO" worktree prune`, then produce the report. Keep the ledger, and the report gives its path. Delete it once the user is done with the report, including any costly mutations they approve.

```markdown
# vet-tests report

**Scope**: [project | path | phase | PR #n]  **Commit**: <sha>
**Tests in scope**: N  **Flagged by filters**: N  **Mutations run**: N  **Costly, proposed**: N
**Filters skipped**: [none | which, and why]
**Baseline failures/skips**: [none | list]

## Summary
| Verdict | Count |
|---|---|
| repair | n |
| delete | n |
| merge | n |
| move | n |
| rename | n |
| delete with code | n |
| unclear intent | n |
| keep (flagged, but survived) | n |

## Repairs that fail on production — decide: requirement moved, or bug
- `file:line TestName`
  - **Intent:** …
  - **Mutation:** …
  - **Trial repair:** … (fails on production with: …)

## Verdicts
### `file:line TestName` — repair | delete | merge | move
- **Intent:** one sentence from the name and comment
- **Shape:** gamed how, or why the intent isn't worth having
- **Evidence:** see the evidence table below
- **Confidence:** confirmed | lower (costly mutation proposed: …)
- **Action:** the concrete change, e.g. the trial repair's diff, or which test the assertion merges into

## Unclear intent
- `file:line TestName`: the name and comment read: "…"

## Flagged but kept
- `file:line TestName`: which exception applied, or its unique catch

## Patterns
Recurring causes in this codebase, such as a helper, a naming habit, or a stand-in that tests are built on.
```

Evidence each verdict carries:

| Verdict | Evidence |
|---|---|
| Confirmed by a mutation | The intent mutation, and which tests failed on it |
| **repair** | The above, plus the trial repair's two results |
| **delete**, intent not worth having | Why the intent isn't wanted |
| A stand-in with no production path to mutate | The search showing no production caller, and the `git log -S` history of the stand-in |
| Lower confidence | What the verdict rests on from reading, and the mutation that would confirm it |
| **unclear intent** | The name and comment that were read |

## Integration

- Called by `/vet`, `/review` and `/review-pr` (see their steps), or directly.
- Afterwards, suggest `/plan` to act on the repairs and deletes.
- For behaviour no test claims, use `/suggest-tests`.
