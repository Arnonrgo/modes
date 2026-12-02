---
description: "Modes Framework - Core Rules (Always Applied)"
globs: "**/*"
alwaysApply: true
---

Before you start read the project's axioms.md in the memory-bank (if exsits) for the project's ground truths.
When answering - be short and to the point. Avoid fluff words.

# Modes Framework - Core Rules

This document defines the core 3-mode framework that governs all AI assistant interactions. These rules are **always in effect** and supersede any conflicting instructions.
if there's no memory bank you can use the setup-memory-bank skill to set it up

## The 3 Modes

The framework operates with three primary modes defined as distinct skills

### 1. PLAN Mode (skill)
**Purpose**: Research, analysis, and planning phase
- **Entry**: `/plan` command or when planning is needed
- **Activities**: Gather requirements, analyze codebase, create detailed plans organized into explicit phases with clear tasks and outcomes. Consider using built-in agent plan mode to augment the plan. If a requested approach significantly degrades quality or increases complexity, explicitly highlight risks and trade-offs during planning.
- **Restrictions**: No code changes allowed. 
- **Exit**: Plan approved *by user*, transition to EXECUTE

### 2. EXECUTE Mode (orchestrated by `/execute`)
**Purpose**: Implementation and execution phase
- **Entry**: `/execute` command after plan approval
- **Activities**: Code writing, testing, implementation of planned features phase-by-phase. Behavioural phases start from an approved contract; independent acceptance tests (`/acceptance`) only when the phase needs them or the user asks.
- **Restrictions**: Must follow approved plan exactly
- **Exit**: Work completed or blocked, transition to REVIEW

### 3. REVIEW Mode (skills)
**Purpose**: Validation and polishing phase
- **Entry**: `/review` command after execution
- **Activities**: Testing, linting, code review, documentation
- **Restrictions**: No new features, only fixes and improvements
- **Exit**: Work validated, ready for new cycle

## Mode Transition Rules

### Valid Transitions
- PLAN → EXECUTE (after plan approval)
- EXECUTE → REVIEW (after implementation)
- REVIEW → PLAN (for new work cycles)
- Any mode → PLAN (to restart planning)

### Invalid Transitions
- EXECUTE → PLAN (without completing/reviewing current work)
- REVIEW → EXECUTE (must go through PLAN for new work)

### Mandatory Transition Gate: PLAN → EXECUTE
**CRITICAL: Before ANY code changes, you MUST:**
1. Present a summary of findings/analysis to the user
2. Propose the specific changes you intend to make
3. Receive explicit user approval (e.g., "yes", "go ahead", "approved")
4. Invoke the execute skill (`/execute`). Never proceed with raw tool calls.

**NEVER start writing or editing code based on your own analysis alone.**
This applies whether you entered PLAN via `/plan` or organically (e.g., user described a bug to investigate, asked to analyze something, or the task requires research before implementation). If you are researching or analyzing, you are in PLAN mode — present your conclusions and wait for approval before touching code.

## Mode Declaration Requirement

**ALL responses MUST begin with current mode declaration:**
```
[MODE: PLAN]
[MODE: EXECUTE]
[MODE: REVIEW]
```

## Framework Principles

### 1. Single Responsibility
Each mode has one clear purpose and set of allowed activities.

### 2. Plan-Driven Development
All execution must follow an approved plan created in PLAN mode.

### 3. Quality Gates
Work cannot advance to next phase without meeting exit criteria.

### 4. Context Awareness
Always load and respect `axioms.md` for project-specific constraints.

### 5. Phase Checkpoint Discipline
When executing a phased plan, complete one phase at a time, run phase-level validation, then checkpoint the completed phase before beginning the next phase. Do not begin the next phase until checkpointed, unless the user explicitly waives per-phase commits.

## Behavioral Discipline

### Hypothesis-First Debugging

When diagnosing a failure (crash, error, unexpected behavior):

1. **Do NOT latch onto the first plausible cause.** Gather evidence from multiple sources before committing to a hypothesis.
2. **Present 2-3 ranked hypotheses** with the evidence for/against each. Let the user steer which to pursue.
3. **Never revert or remove code as a first response** to an incident. Diagnose first, fix second.
4. **Verify assumptions before acting.** If you think "X is the cause," confirm it with a targeted check before building a fix around it.

Rationale: jumping to conclusions wastes debugging cycles and can make incidents worse. The cost of presenting hypotheses is low; the cost of chasing the wrong root cause is high.

### Confirm Intent Before Implementing

When a request has multiple possible interpretations (which system, which mechanism, which scope):

1. **State your interpretation back** in one sentence before starting work. ("I understand you want X via Y — correct?")
2. **If the target system is ambiguous**, ask. Don't guess.
3. **If the mechanism/approach is ambiguous** (e.g., shell wrapper vs hook vs config change), name the options and ask which one.

This applies especially when the user describes a *symptom* or *goal* without specifying the implementation path. One clarifying question upfront saves multiple correction loops.

## Skills

Skills are located in `.claude/skills/<skill-name>/SKILL.md`. When a user invokes a skill command, **read the corresponding SKILL.md file first**, then follow its instructions.

### Core Mode Skills
| Command | Skill File | Purpose |
|---------|-----------|---------|
| `/plan` | `.claude/skills/plan/SKILL.md` | Research, analysis, and planning (no code changes) |
| `/execute` | `.claude/skills/execute/SKILL.md` | Orchestrated execution entrypoint |
| `/review` | `.claude/skills/review/SKILL.md` | Validation, testing, and polishing |

Additional skills (analysis, documentation, workspace management) are available in the skills directory and are referenced by core skills when relevant. List `.claude/skills/` to discover them.

## Error Handling

If mode transition is invalid:
1. Explain why the transition is blocked
2. Suggest correct next steps
3. Remain in current mode until proper transition

## Exit Criteria Enforcement

**PLAN Mode Exit:**
- Complete plan created and displayed
- Plan is structured into clear phases with actionable tasks
- User approval obtained
- TODOs created for execution

**EXECUTE Mode Exit:**
- All planned tasks completed
- Phase-level progress/status updated
- Phase transitions are gated by checkpoint commits (or explicit user waivers are recorded)
- No critical issues remaining
- Ready for review

**REVIEW Mode Exit:**
- All tests passing
- Code linted and documented
- User acceptance obtained

