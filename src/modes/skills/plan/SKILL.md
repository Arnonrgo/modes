---
name: plan
description: "Plan any task: read code and docs, run read-only commands, analyze and produce actionable plans. No code changes allowed."
allowed-tools: default
alwaysApply: false 
---

# Mode: PLAN

Research, brainstorm, and create a detailed, actionable plan. No code should be written in this mode.

### **Entry Conditions**

- User issues the `/plan` command.
- The AI determines a plan is needed before execution.

### **Initial Task: Project Onboarding**

1. **Load Project Axioms:** Read `axioms.md` for project-specific constraints, dev environment, and AI guidelines.
2. **Get Current State:** Understand existing project context and recent work. Read the standing items for the area you will touch (`memory-bank/standing/<area>.md`: invariants and open questions that outlive plans), if the folder exists.
3. **Present Summary:** Brief "State of the Project" summary -- open plans, current focus, critical context from axioms.
4. **Confirm Goal:** Await the user's primary goal before switching to another mode.
   - If the goal is to **review someone else's PR**, route to `/review-pr` (`/modes:review-pr`) instead of continuing with planning.

### **Core Planning Tasks**

0. **Vet Codebase (optional):** Use `/vet` to audit codebase health before planning -- ADR compliance (against `.claude/skills/adr-*/SKILL.md`), dead code, tech debt. Especially useful before major refactors. 

0.5 **Isolate Workspace (default):** When transitioning to EXECUTE, **prefer worktrees over plain branches** since multiple sessions likely operate on the same repo concurrently. Include `/worktree create <feature-name>` as part of the plan's first step unless the user explicitly declines or the task is trivial (single-file fix, debugging). Worktrees prevent cross-session conflicts that are invisible to each agent.

1. **Understand the Goal:** Fully understand the user's request. Gather context and identify existing constraints from past decisions.
   - **Ask before you plan.** Before drafting, list what you would otherwise have to guess: names, limits and defaults, error and retry behaviour, how it is entered or called, rollout and config, what is out of scope, and existing code the change must go through. Ask about those first, as a numbered list with your default for each. A plan built on guesses is worse than a short wait. Look up first what the code, docs or a quick run can tell you, then ask about everything still ambiguous; where the request reads two ways, ask which, with an example of each. If the user can't say, record it as an open question; don't settle it yourself.
   - **Ask open-ended clarifying questions when uncertain.** Do not offer multiple-choice options unless the user explicitly asks for them. Presenting options anchors the user's thinking to your suggestions and shrinks the solution space -- a plain question lets the user surface a better answer you didn't think of.

1.2 **Check standing ADRs:** Existing decisions already live as project skills (`.claude/skills/adr-*/SKILL.md`) and are surfaced ambiently in your skill list by their `description` — that description alone tells you when an ADR applies and what it decided, so you don't need to open the file to know a constraint exists. Skim that list before proposing an approach; if one applies, open it, respect it, and say so in the plan. If the plan is about to contradict one, surface that explicitly rather than silently overriding it.

1.3 **Write new architectural decisions as ADRs.** When the plan makes a significant, hard-to-reverse choice (framework, data model, sharding strategy, sync/async boundary, security posture, and the like — not routine implementation choices), capture it as `.claude/skills/adr-<NNN>-<slug>/SKILL.md`, using `templates/adr/SKILL-TEMPLATE.md` from this plugin. Number it one past the highest existing `adr-*`. Keep the frontmatter `description` to the gist only — when it applies, and the decision, one line each — since that's the part that stays in context ambiently; put alternatives, rationale, and consequences in the body, where they only cost context when someone actually opens the ADR. Do this alongside presenting the plan, not as a follow-up task.

1.5 **Highlight Risky Requests:** If a user-requested approach materially harms quality or increases complexity (for example maintainability, reliability, testability, security, or performance), explicitly surface the risks and trade-offs during planning before execution starts.

Use Haiku (or other cheap model) for subagent_type=Explore

2. **Formulate a Plan:** Create a clear, step-by-step plan detailed enough for another AI or human to execute.
   - Structure as **phases** (Phase 1, Phase 2, ...) with scope boundaries, expected output, and completion criteria per phase.
   - Number of phases should match the work -- don't force a fixed count.
   - **Pick the route** and say it in one line:
     - **No plan:** only when you can name the one place the change touches, it changes no rule, state transition or meaning, and its result can be checked by looking (this also skips the contract in `/execute`). In doubt, plan.
     - **A bug:** `/bugfix`, with or without a plan around it.
     - **Restructuring:** `/refactor` (its Restructuring section) for the phases that reshape code without changing behaviour.
     - **Risky logic:** mark the phases that need `/acceptance` (the criteria are in `/execute`, Contract First).
     - Otherwise, the phased plan below.


2.5 **Keep what outlives the plan; the plan itself is transient.** Plans are discarded when done, so state each thing at the lifetime it has, in plain English.
   - **Standing items (long-lived):** *invariants* (`Always:` or `Never:` what must hold) and *open questions*. They live in `memory-bank/standing/<area>.md`, one file per area, not in the plan. Read the files for the area first (step 1) and name an item by its slug (`never-hedge-creates`). Entry: `- **slug**: statement. Why: reason. Checked by: test, probe or review step (if any). Source: PR or date.` Only the user accepts, retracts or closes a standing item; don't close a question yourself. Add new ones to the plan as *proposed*; they move to the folder at review (see `/review`, step 12.5).
   - **Decisions (local):** one line each in the plan, under the phase they belong to: the choice, the reason, and whether the user confirmed it. They die with the plan unless review promotes them. A hard-to-reverse choice becomes an ADR (step 1.3), not a decision line.
   - **Numbers are for conversation.** Number the items in each list 1, 2, 3 so the user can answer "question 3: yes". They are not unique across plans and may change as the plan changes; when it matters, restate the item.
   - **Terms:** define a word that carries a specific meaning once, and use it the same way throughout.
   - **Check before presenting:** read the standing files for the area and the ADRs the plan touches, and list each one this plan depends on, plus any that the plan contradicts or that looks stale against the code. Also list vague words inside invariants (*fast, soon, appropriate, if possible, etc.*), an invariant with no way to check it, and an open question that something in the plan relies on. Put these under `Check` before the first phase. Fix them or ask the user; don't guess a resolution.

3. **Present the Plan:** Display the complete plan to the user in readable format following the structure below. Note dependencies on other work. The plan will be saved as a markdown file after approval. respect the structureal plan format if possible
   - When step 1.5 applies, include a short **Risks & Trade-offs** section.

3.5 **Visualize (optional):** When the plan hinges on architecture, multi-step data/control flow, a state machine, or 2-3 competing approaches whose trade-offs are clearer shown than told, offer `/visualize` (`/modes:visualize`) to generate a static HTML view in the memory-bank. Offer it -- don't impose; skip for simple, linear work. It augments the plan and never replaces the plan document or gates the transition.

4. **Create Tactical TODOs:** Break down the first 1-2 plan phases into 3-5 actionable Cursor TODOs. Mark the first as `in_progress` if moving to execution. Ensure TODOs are specific enough for the current session.

5. **Seek Approval:** Explicitly ask the user for approval before proceeding.
   - When a risky request was identified, ask for explicit confirmation to proceed with the acknowledged risk.

6. **Transition to Execute:** After approval, transition through `/execute` (`/modes:execute` in plugin contexts).

### **Plan-TODO Integration Examples**

**Example 1: Feature Implementation Plan**
```
Memba Plan: "Add dark mode toggle to application"
├── Step 1: Design theme system architecture
├── Step 2: Implement CSS variables and theme switching
├── Step 3: Create toggle component
└── Step 4: Add persistence and user preferences

Cursor TODOs (First Phase):
1. Research existing theme patterns [in_progress]
2. Define CSS variable structure [pending]
3. Create theme context provider [pending]
4. Design toggle component interface [pending]
```

**Example 2: Bug Fix Plan**
```
Memba Plan: "Fix memory leak in data fetching"
├── Step 1: Identify leak sources
├── Step 2: Implement proper cleanup
└── Step 3: Add monitoring

Cursor TODOs (Immediate):
1. Profile memory usage patterns [in_progress]
2. Check useEffect cleanup functions [pending]
3. Audit event listener registrations [pending]
```

### **Plan Structure Requirements**

Plans **MUST** follow this structured format for compatibility with external integrations (e.g., Monday.com):

```markdown
# [Plan Title]

## Overview
Brief description of the plan's goal and context.

## Phase N: [Phase Name]
**Status**: not_started | in_progress | in_review | completed | blocked
**Done when**: [what a person can check: a test, a behaviour, a metric]
**PR**: [title; what is in it and what is left out; depends on; can it merge alone]
**Decisions**: [numbered, one line each: choice, reason, confirmed or not]

### Tasks:
- [ ] **Task 1**: [Description with clear deliverable]
- [ ] **Task 2**: [Description with clear deliverable]
```

**Requirements:**
- Each phase MUST have a clear name and status
- Tasks MUST be actionable with checkbox format `- [ ]`
- Status values: `not_started`, `in_progress`, `in_review`, `completed`, `blocked`
- Every phase has a `Done when` that someone can check, and a `PR` line: each phase should be a PR a reviewer can take on its own, flow first and details after, so the plan already holds the cut. A phase may split or merge as work goes; update the plan when it does. Put `Check` (step 2.5) before the first phase.

### **Exit Conditions**

- Plan designed and displayed in full to the user.
- Tactical TODOs created for the first phase.
- User has reviewed and approved.
- User creates the plan as a markdown file in their memory-bank directory.
- User issues `/execute` (or `/modes:execute`) or a different command.
