# Architecture Decision Records (ADR)

ADRs are authored as **project skills**, not plain docs — one directory per
decision under the project's own `.claude/skills/`:

```
.claude/skills/adr-<NNN>-<slug>/SKILL.md
```

- `<NNN>`: zero-padded incremental number (001, 002…).
- `<slug>`: short kebab-case summary, e.g. `graceful-shutdown`.

Living there means the harness lists every ADR's `description` ambiently
while coding — the same mechanism that surfaces any other skill — so a
relevant decision surfaces without anyone having to remember it exists or go
looking in a docs folder.

## Why the skill format, not a plain `.md`

A `SKILL.md`'s frontmatter `description` is always cheap to keep in context;
the body only loads when the skill is actually pulled in. ADRs split along
exactly that line:

- **`description` = the gist.** When this ADR applies (a component, a class
  of change, a decision point) and what was decided — one line each. This is
  the only part that's "free."
- **Body = the detail.** Context, alternatives considered, consequences.
  Costs context only when someone actually opens this ADR, which should be
  rare relative to how often it's *relevant*.

Use `SKILL-TEMPLATE.md` in this folder as the starting point.

## Status values

- **Proposed** – drafted, awaiting review.
- **Active** – accepted and in force.
- **Superseded** – replaced by a newer ADR (link to it).
- **Deprecated** – no longer recommended but still relevant history.

## When to create/update

1. During PLAN mode, when the work makes an architecturally significant,
   hard-to-reverse decision — see the `plan` skill's ADR step.
2. Document alternatives considered, the decision, and consequences in the
   body; keep the frontmatter `description` to the gist only.
3. Commit the ADR alongside the implementation PR.
