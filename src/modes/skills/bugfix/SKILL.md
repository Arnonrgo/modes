---
name: bugfix
description: "Fix a bug by reproducing it first: report 'reproduced: yes/no', add the failing check, make the smallest root-cause fix, show the check failing before and passing after. Used by execute for any bug fix, or directly with /bugfix."
allowed-tools: default
---

# Skill: BUGFIX

1. **Reproduce.** Reproduce it as reported, in a clean setup, before changing any code. Open your report with `reproduced: yes` or `reproduced: no`. Separate what you established from what you inferred; the reporter's guess at the cause is one candidate, not the answer. On `reproduced: no`, stop and ask the user.
2. **Failing check.** Capture the reproduction as a check: a test when one is cheap and honest, otherwise the nearest real check (a script, a request, a run). It must fail now, on the surface where the bug was reported.
3. **Find the cause** from what the running code shows, not from a hunch.
4. **Fix** the root cause with the smallest change. Hiding the failure behind a guard, a retry or a catch is not a fix.
5. **Show it.** The check failing before the fix and passing after, both in the report. The check ships with the fix.
6. **Second miss.** If a second attempt fails the same check, write down what both attempts assumed and question that before a third.

Report under the five headings `/execute` asks for; **Verified** carries the before and after.
