---
name: update-docs
description: "Update memory-bank documentation based on code changes: plans, architecture docs, todo tracking"
allowed-tools: default
---

# Skill: UPDATE-DOCS

Update memory-bank documentation based on code changes. Invoked during REVIEW or standalone.

The `update-docs` skill/mode analyzes code changes and updates relevant memory-bank documentation. It is typically invoked during the REVIEW phase but can be called standalone.

## Invocation

- **During Review**: Automatically suggested or manually invoked with `/update-docs`
- **Standalone**: `/update-docs` or `/update-docs --since-push`

## Entry Conditions

- Code changes exist (uncommitted or since last push)
- User is in REVIEW mode or explicitly invokes the skill

## Core Workflow

### Step 1: Analyze Changes

1. **Get the diff baseline** (default: uncommitted changes):
   ```bash
   # Default: uncommitted changes
   git diff HEAD --name-only
   git diff HEAD --stat
   
   # If --since-push flag: changes since last push
   git diff origin/$(git branch --show-current) --name-only
   git diff origin/$(git branch --show-current) --stat
   ```

2. **Categorize changed files** by component/area:
   - Which services/packages were modified?
   - What type of changes? (feature, bugfix, refactor, config)
   - Any new patterns or architectural shifts?

### Step 2: Identify Documentation Impact

Review these documentation areas for potential updates:

#### Plans (`memory-bank/*.md` plan files)
- [ ] Check if any plan tasks were completed by this work
- [ ] Update task checkboxes (`- [ ]` → `- [x]`)
- [ ] Update phase status if all tasks complete
- [ ] Move fully completed plans to `memory-bank/Completed/`
- [ ] Update `Last Updated` timestamp

#### Architecture/Design Docs (`memory-bank/`)
- [ ] Check if changes affect documented architecture
- [ ] Update component diagrams or descriptions
- [ ] Add new sections for new components/features
- [ ] Propose new documentation files if significant features added

#### Todo Tracking (`memory-bank/todo.md`)
- [ ] Mark completed items as done
- [ ] Identify new tech debt introduced by changes
- [ ] Add TODO items for deferred work or cleanup
- [ ] Update "Next Focus" if priorities changed

#### Component Documentation (`memory-bank/documentation/`)
- [ ] Update affected component docs
- [ ] Add documentation for new components

### Step 3: Propose or Apply Updates

Based on user permissions:

**If edit permissions granted:**
1. Make the documentation changes directly
2. Report summary of what was updated

**If edit permissions not granted:**
1. Present proposed changes in diff format
2. Ask user to approve before applying
3. Apply only approved changes

### Step 4: Report Summary

Provide a structured summary:

```markdown
## Documentation Update Summary

### Changes Applied
- ✅ Updated `PLAN_NAME.md`: Marked 3 tasks complete, updated status
- ✅ Moved `COMPLETED_PLAN.md` to `Completed/`
- ✅ Updated `todo.md`: Added 2 tech debt items, marked 1 complete

### Architecture Docs Updated
- ✅ `COMPONENT_ARCHITECTURE.md`: Added new section for X

### New Documentation Proposed
- 📝 Suggest creating `NEW_FEATURE_DESIGN.md` for [reason]

### ADRs to Validate (manual review)
- ⚠️ Changes touch areas covered by ADR-001 - verify compliance
```

## Scope Rules

### In Scope (Auto-Update)
- Plan progress and completion status
- Task checkboxes in plans
- `todo.md` updates (complete items, new tech debt)
- Architecture/design doc updates for affected components
- Timestamps and metadata
- Moving completed plans to `Completed/`

### Out of Scope (Validate Only)
- **ADRs**: Flag for manual review if changes touch ADR-covered areas
- Creating new ADRs (should be explicit decision in PLAN mode)
- Deleting documentation

## Tech Debt Detection

When analyzing changes, look for these tech debt indicators:

1. **TODOs in code**: Extract `// TODO:` or `# TODO:` comments from diff
2. **Deferred work**: Comments like "handle this later", "optimize", "cleanup"
3. **Workarounds**: Temporary fixes, feature flags, conditional hacks
4. **Missing tests**: New code without corresponding test files
5. **Incomplete error handling**: Generic catches, missing edge cases

Format for `todo.md`:
```markdown
### [Category]
- [ ] [Description] (added: YYYY-MM-DD, source: [file:line])
```

## Exit Conditions

- All documentation updates applied or proposed
- Summary report provided
- User acknowledges completion
- Ready to return to REVIEW mode or complete review

## Examples

### Example 1: Feature Completion
```
User: /update-docs

AI: Analyzing uncommitted changes...

Found 12 files changed across catalog-server and proxy-server.

## Documentation Updates Applied

### Plans Updated
- ✅ `SEGMENT_MANAGER_ACTOR_DESIGN.md`: 
  - Marked "Implement actor lifecycle" complete
  - Marked "Add graceful shutdown" complete
  - Updated phase status: Phase 2 → completed
  - Updated Last Updated: 2026-01-08

### Todo.md Updated
- ✅ Marked complete: "Segment eviction policy design"
- ➕ Added tech debt: "Optimize segment cache warmup (catalog-server/internal/cache.go:45)"

### ADRs to Validate
- ⚠️ Changes touch segment lifecycle - verify ADR-002 compliance

Documentation updates complete. Ready to continue review.
```

### Example 2: Since Last Push
```
User: /update-docs --since-push

AI: Analyzing changes since origin/main (15 commits)...
[proceeds with same workflow]
```

### Example 3: New Feature Without Docs
```
User: /update-docs

AI: Analyzing uncommitted changes...

Found new component: `catalog-server/internal/compactor/`

## Documentation Proposal

### New Documentation Recommended
- 📝 **COMPACTOR_ARCHITECTURE.md**: New compaction subsystem added with 
  significant complexity. Recommend creating dedicated architecture doc.
  
  Suggested outline:
  - Overview & purpose
  - Compaction triggers
  - File selection algorithm
  - Integration with GC

Would you like me to create this documentation? [Y/n]
```
