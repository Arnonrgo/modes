---
name: vet
description: "Engineering excellence audit: check ADR compliance, find dead code, detect hacks, review documentation"
allowed-tools: default
---

# Skill: VET

A comprehensive engineering excellence audit for your codebase. This skill performs a deep review of code quality, architectural compliance, and documentation adherence.

**This is a sub-skill of Plan mode** - use it during planning to understand current codebase health before creating implementation plans.

## Invocation

- **During Plan**: Use `/vet` to audit before planning changes
- **Standalone**: `/vet` or `/vet [directory]` or `/vet [file]`
- **Options**:
  - `/vet --scope all` - Full project audit (default if no args)
  - `/vet --scope changed` - Only vet files changed since last commit
  - `/vet --focus adr` - Focus on ADR compliance only
  - `/vet --focus docs` - Focus on documentation adherence only
  - `/vet --focus code` - Focus on code quality issues only
  - `/vet --focus tests` - Focus on fluff tests only (runs `/vet-tests`)

## Entry Conditions

- User is in Plan mode or explicitly invokes `/vet`
- Project has source code to analyze
- use `axioms.md` and ADRs if thye exists for compliance checking

## Core Workflow

### Step 1: Load Project Context

1. **Read `axioms.md`** (if exists) for project-specific standards and constraints
2. **Scan for ADRs**, which live as project skills:
   ```bash
   find .claude/skills -maxdepth 2 -iname "SKILL.md" -path "*adr-*" 2>/dev/null
   ```
   Their `description` frontmatter alone gives the gist (when each applies, what
   was decided) — read the body only for ADRs actually relevant to the audit
   scope. If none are found, fall back to legacy plain-file ADRs from before
   this convention:
   ```bash
   find . -type f \( -name "ADR-*.md" -o -name "adr-*.md" \) -not -path "*/node_modules/*" 2>/dev/null | head -50
   ```
3. **Identify documentation standards** from existing docs structure

### Step 2: ADR Compliance Audit

For each ADR found:

1. **Parse the ADR** to extract:
   - Decision made (the "what")
   - Context and rationale (the "why")
   - Affected components/patterns
   - Any specified constraints or rules

2. **Search codebase for violations**:
   - Look for patterns that contradict the decision
   - Identify code that should follow the ADR but doesn't
   - Check if deprecated approaches are still in use

3. **Report findings**:
   ```markdown
   ### ADR Compliance Report
   
   #### ✅ ADR-001: Use Repository Pattern for Data Access
   - Compliant: 15 services follow the pattern
   - No violations found
   
   #### ⚠️ ADR-002: All External Calls Must Have Timeouts
   - Violation: `api/client.go:45` - HTTP call without timeout
   - Violation: `services/payment.ts:123` - Missing context timeout
   ```

### Step 3: Documentation Adherence Audit

Check for documentation completeness and accuracy:

#### Required Documentation
- [ ] `README.md` exists and is up-to-date
- [ ] Public APIs have doc comments
- [ ] Complex functions have explanatory comments
- [ ] `axioms.md` reflects current architecture (if exists)

#### Documentation Drift
- [ ] Code behavior matches documented behavior
- [ ] Examples in docs still work
- [ ] Configuration docs match actual config options
- [ ] Deprecated features are marked as such

#### Missing Documentation
- [ ] New public interfaces without docs
- [ ] Complex business logic without explanation
- [ ] Non-obvious algorithms without comments

### Step 4: Code Quality Audit

Scan for common engineering issues:

#### Dead Code Detection

**Use language-specific CLI tools first** — they are faster and more reliable than manual inspection:

| Language | Tool | Install | Command |
|----------|------|---------|---------|
| Go | deadcode | `go install golang.org/x/tools/cmd/deadcode@latest` | `deadcode ./...` |
| JS/TS | knip | `npx knip` (zero-install) | `npx knip` |
| Python | vulture | `pip install vulture` | `vulture .` |
| Rust | cargo-udeps | `cargo install cargo-udeps` | `cargo udeps` |

Run the appropriate tool and use its output to guide the audit. Fall back to manual analysis only for what the tools can't detect.

Then check for remaining issues:
- Unused functions, methods, classes
- Unreachable code paths
- Commented-out code blocks (> 10 lines)
- Unused imports/dependencies
- Orphaned test files

#### Hack Detection
Look for indicators of temporary solutions:
- `// For ow:`, `// XXX:`, `// FIXME:` or similar
- `// TODO:` items older than 6 months (check git blame)
- Magic numbers without explanation
- Feature flags that are always on/off
- Environment-specific code in production paths
- Hardcoded values that should be configurable
- short cuts that are not professional or not production grade, like not handling errors, no metrics, missing cases - requires deep analysis of the code

#### Code Smells

**Use linters/static analyzers** to accelerate detection:

| Language | Tool | What it catches |
|----------|------|-----------------|
| Go | `staticcheck ./...`, `golangci-lint run` | complexity, style, bugs |
| JS/TS | `npx eslint . --rule 'complexity: [warn, 10]'` | complexity, patterns |
| Python | `ruff check .`, `pylint` | complexity, conventions |
| Rust | `cargo clippy` | idioms, complexity |

Then look for:
- Functions > 100 lines
- Files > 500 lines
- Deeply nested conditionals (> 4 levels)
- Copy-pasted code blocks
- Inconsistent naming conventions
- Mixed abstraction levels
- God classes/modules

#### Error Handling
- Swallowed exceptions
- Generic error messages
- Missing error cases
- Inconsistent error handling patterns

### Step 5: Security Quick Scan

Light-touch security review:

- [ ] No hardcoded secrets, tokens, or passwords
- [ ] No sensitive data in logs
- [ ] Input validation on external boundaries
- [ ] No SQL/command injection vulnerabilities
- [ ] Dependencies don't have known critical CVEs

### Step 5b: Test Audit

Run `/vet-tests` with this vet's scope. Prefer a sub-agent, and run it inline if a sub-agent isn't available. Put its summary and the repairs that fail on production in the report under `## Tests`. Link to the full vet-tests report rather than copying it.

### Step 6: Generate Report

Produce a structured audit report:

```markdown
# Engineering Excellence Audit Report

**Scope**: [full project | directory | file]
**Date**: YYYY-MM-DD
**Files Analyzed**: N

## Executive Summary

- 🔴 Critical Issues: N
- 🟠 Warnings: N  
- 🟡 Suggestions: N
- ✅ Passed Checks: N

## ADR Compliance

### Violations (address immediately)
- ADR-XXX: [description] in `file:line`

### Warnings (review recommended)
- ADR-XXX: [description] in `file:line`

## Documentation

### Missing Documentation
- `path/to/file.ts` - Public function `fooBar()` lacks doc comment

### Stale Documentation
- `docs/api.md` - Endpoint `/api/v2/users` documented but implementation differs

## Code Quality

### Dead Code
| File | Type | Description |
|------|------|-------------|
| `utils/old.ts` | Function | `legacyHelper()` never called |

### Hacks & Tech Debt
| File:Line | Age | Description |
|-----------|-----|-------------|
| `api/handler.go:234` | 8 months | `// TODO: proper error handling` |

### Code Smells
| File | Issue | Recommendation |
|------|-------|----------------|
| `services/user.ts` | 450 lines | Consider splitting into smaller modules |

## Security Notes

- ⚠️ `config/dev.env` may contain secrets - verify not committed

## Recommendations

### High Priority
1. [Most critical fix needed]

### Medium Priority
1. [Important but not urgent]

### Low Priority (Tech Debt Backlog)
1. [Nice to have improvements]
```

## Scope Configuration

The vet skill can be focused on specific areas:

| Flag | What it checks |
|------|----------------|
| `--scope all` | Everything (default) |
| `--scope changed` | Only files changed since last commit |
| `--focus adr` | ADR compliance only |
| `--focus docs` | Documentation adherence only |
| `--focus code` | Code quality (dead code, hacks, smells) |
| `--focus security` | Security quick scan only |
| `--focus tests` | Fluff tests only, via `/vet-tests` |

## Integration with Other Skills

- After `/vet`, consider `/plan` to address critical findings
- Use `/suggest-tests` for files with low coverage identified during vet
- Use `/update-docs` to fix documentation gaps found

## Exit Conditions

- Audit report generated and presented
- User acknowledges findings
- Optionally: Issues tracked in `memory-bank/todo.md`

## Example Sessions

### Example 1: Full Project Vet
```
User: /vet

AI: Starting engineering excellence audit...

Loaded project context:
- Found axioms.md with 12 constraints
- Found 8 ADRs in memory-bank/ADRS/
- Analyzing 156 source files...

[generates full report]
```

### Example 2: Focused ADR Check
```
User: /vet --focus adr

AI: Running ADR compliance audit...

Checking 8 ADRs against codebase...

## ADR Compliance Report

### ✅ Passing (6/8)
- ADR-001: Repository Pattern ✓
- ADR-002: Error Handling ✓
...

### ⚠️ Violations Found (2/8)
- ADR-003: All HTTP Clients Must Use Circuit Breaker
  - `services/external/stripe.go:89` - Direct HTTP call without circuit breaker
  - `services/external/sendgrid.ts:45` - Missing circuit breaker wrapper
```

### Example 3: Pre-PR Vet
```
User: /vet --scope changed

AI: Analyzing files changed since last commit...

Changed files: 5
- src/api/handler.go (modified)
- src/services/user.ts (new)
- tests/api_test.go (modified)
...

[generates focused report on changed files only]
```
