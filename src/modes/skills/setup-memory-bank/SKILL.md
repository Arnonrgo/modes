---
name: setup-memory-bank
description: "Bootstrap a memory-bank directory structure with plans, documentation, and private folders"
allowed-tools: default
---

# Skill: SETUP-MEMORY-BANK

Create a standard `memory-bank` structure for Modes-enabled projects.

Use this skill when the user asks to bootstrap project memory-bank docs, initialize plan/documentation folders, or set up private notes that should not be committed.

**ADRs are not part of this structure.** They're authored as project skills
under `.claude/skills/adr-<NNN>-<slug>/SKILL.md` — see the `plan` skill's ADR
step and `templates/adr/README.md` — so the harness surfaces them ambiently
while coding instead of them sitting inert in a docs folder.

## Goal

Create this directory layout at the project root:

```text
memory-bank/
├── plans/
├── documentation/
└── private/
```

And ensure `memory-bank/private/` is ignored in `.gitignore`.

## Workflow

### 1) Verify location

Confirm commands run from the project root (where `.gitignore` lives).

### 2) Create folders

Run:

```bash
mkdir -p memory-bank/plans memory-bank/documentation memory-bank/private
```

### 3) Ensure private folder is gitignored

Check whether `.gitignore` already includes `memory-bank/private/`.

If missing, append:

```text
# Modes memory-bank private notes
memory-bank/private/
```

### 4) Confirm result

Report:
- Which folders were created (or already existed)
- Whether `.gitignore` was updated or already configured

## Notes

- Keep the setup idempotent; re-running should not duplicate entries or fail.
- Do not remove or overwrite existing memory-bank files.
