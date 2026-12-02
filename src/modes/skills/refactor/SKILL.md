---
name: refactor
description: "Refactoring: AST-based rename, references and transforms across Go/TypeScript/Python with deterministic CLI tools, and restructuring (reshaping code without changing behaviour) behind proven tests, with the old path removed and shipped only if simpler."
allowed-tools: Bash, Read, Agent
---

# Skill: REFACTOR

Token-efficient refactoring via deterministic AST tools. The CLI does the mechanical work; the AI orchestrates and verifies.

## Invocation

`/refactor` — then describe what you want (e.g., "rename HandleRequest to ProcessRequest in pkg/api/")

## Workflow

### 1) Parse user intent

Determine from the user's request:
- **Operation**: rename, find references (more in future)
- **Symbol**: the current name
- **Target**: the new name (for rename)
- **Scope/path**: file or directory to operate on

If any of these are ambiguous, ask the user. Do NOT guess symbol names or paths.

### 2) Check tool availability

Run the doctor check for the detected language:

```bash
bash .claude/skills/refactor/scripts/refactor.sh doctor --lang <detected>
```

Parse the JSON output. If the tool is not available:
- Show the user the install command from `install_hint`
- Suggest the haiku fallback (see section below)
- Do NOT proceed with the CLI if the tool is missing

### 3) Execute the refactoring

```bash
bash .claude/skills/refactor/scripts/refactor.sh rename --symbol <name> --to <new> --path <path>
```

Or for references:
```bash
bash .claude/skills/refactor/scripts/refactor.sh references --symbol <name> --path <path>
```

If the user provided a specific file and line, add `--position <line:col>`.

### 4) Handle results

Parse the JSON output:

- **success**: Report files changed. Proceed to verification.
- **error, type=tool_missing**: Show install hint + suggest haiku fallback.
- **error, type=symbol_not_found**: Ask user to clarify the symbol name or provide a specific file/position.
- **error, type=ambiguous**: Ask user for `--position` to disambiguate.
- **error, type=gopls_error|unsupported**: Report the error and suggest haiku fallback.

### 5) Verify after rename

After a successful rename:
1. Run the appropriate test command:
   - Go: `go test ./...`
   - TypeScript: `npm test` or `npx jest` (whichever the project uses)
   - Python: `pytest` or `python -m pytest`
2. Run the appropriate linter/formatter:
   - Go: `gofmt -l .` then `go vet ./...`
   - TypeScript: `npx tsc --noEmit`
   - Python: `ruff check .` or `flake8`
3. Report any failures to the user.

### 6) Report summary

After verification:
- List files changed and number of replacements
- Report test/lint results
- If tests fail, suggest reviewing the changes

## Haiku Fallback

When the CLI cannot perform the refactoring (missing tool, unsupported operation, complex case), suggest falling back to AI:

**Say to the user:**
> "The refactoring tool can't handle this ([specific reason]). I can do it manually using a cheaper model (haiku). This uses more tokens than the CLI but far fewer than doing it with the main model. Shall I proceed?"

**If user accepts:**

1. First, try to gather references (even if rename failed, references might work):
   ```bash
   bash .claude/skills/refactor/scripts/refactor.sh references --symbol <name> --path <path>
   ```
   If references also fails, use `grep -rn` as a last resort.

2. Spawn a sub-agent with `model: "haiku"`:
   - Pass it the complete list of file:line locations
   - Instruct it: "Rename every occurrence of `<old>` to `<new>` at these specific locations. Only change the identifier, nothing else."
   - The sub-agent uses the Edit tool on each file

3. After the sub-agent completes, run the same verification steps (tests + linter).

**When to suggest fallback:**
- Tool not installed and user doesn't want to install it
- Operation not supported by CLI (e.g., extract function)
- gopls/ts-morph/rope returns an error on a valid request
- Symbol is in a pattern the CLI can't handle (dynamic dispatch, generated code)

**When NOT to fall back:**
- The CLI succeeded — never duplicate work with AI
- The symbol doesn't exist — ask the user to verify the name first
- Path is wrong — ask the user to correct it

## Supported Operations

| Operation | Go | TypeScript | Python | Fallback |
|-----------|-----|------------|--------|----------|
| Rename    | gopls | ts-morph (npx) | rope | haiku |
| References | gopls | ts-morph (npx) | rope | grep |
| Transform | gopatch | jscodeshift | libcst (future) | haiku |
| Extract function | — | — | — | haiku only |
| Move symbol | — | — | — | haiku only |

Operations marked "—" always use the haiku fallback path.

### Transform (structural patch / codemod)

Pattern-based refactoring using language-specific codemod tools. Unlike rename (which is semantic), transform applies structural patterns — ideal for API migrations, bulk style changes, and pattern rewrites.

```bash
bash .claude/skills/refactor/scripts/refactor.sh transform --patch <patch-file> --path <dir> [--dry-run]
```

**Go (gopatch):** Uses `.patch` files with metavariables and +/- syntax:
```
@@
var err identifier
@@
-errors.Wrap(err, "msg")
+fmt.Errorf("msg: %w", err)
```

**TypeScript (jscodeshift):** Uses `.js`/`.ts` transform modules.

**When to use transform vs rename:**
- Rename: changing a single symbol name across all usages (semantic, scope-aware)
- Transform: changing patterns, API calls, or code structure (syntactic, pattern-based)

## Restructuring

For a change that reshapes code (split or merge modules, move a responsibility, replace one path with another) rather than one mechanical edit. Behaviour does not change.

1. **Guardrails first.** Name the tests that pin today's behaviour and show each can fail (`/execute`, rule 6). If there are none, add them before moving code. Type checks and lint don't count.
2. **One path.** Move every caller to the new shape and delete the old one in the same change: no compatibility layer, wrapper or deprecated alias. The exception is callers you can't change (another repo, a public API); name them.
3. **Simpler, or don't ship.** Compare before and after: fewer concepts, branches or files a reader must hold. If it isn't simpler, stop and tell the user.

Do the mechanical steps with the operations above.

## Discovery: Finding What to Refactor

When the user asks to "clean up" or "declutter" without a specific symbol, use language-specific CLI tools to identify candidates before doing manual analysis:

| Language | Tool | Install | What it finds |
|----------|------|---------|---------------|
| Go | deadcode | `go install golang.org/x/tools/cmd/deadcode@latest` | unreachable functions |
| Go | staticcheck | `go install honnef.co/go/tools/cmd/staticcheck@latest` | unused params, deprecated usage |
| JS/TS | knip | `npx knip` (zero-install) | unused exports, files, deps |
| JS/TS | ts-prune | `npx ts-prune` | unused exports |
| Python | vulture | `pip install vulture` | dead code, unused imports |
| Rust | cargo-udeps | `cargo install cargo-udeps` | unused dependencies |

Run the appropriate tool, present findings to the user, then proceed with targeted renames/removals.

## Important Rules

- **Never do AI-based rename when the CLI succeeds.** The whole point is token economy.
- **Always run doctor before the first refactoring** in a session. Cache the result mentally — don't re-run on every invocation.
- **Use discovery CLIs before manual analysis** when the user asks for broad cleanup (e.g., "remove dead code", "declutter this package").
- **Position disambiguation**: If the CLI reports ambiguity or wrong symbol, ask the user for the file and line number rather than guessing.
- **Scope guard**: Only modify what the user asked for. A rename of `Foo` should not also rename `FooBar` or `foo` (case-sensitive by default).
