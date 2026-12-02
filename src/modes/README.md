# Modes: A Minimal, Focused AI Development Framework

A streamlined framework for AI-assisted development with three clear modes: **Plan**, **Execute**, and **Review**. Designed for clarity and efficiency.

## Core Principles

1. **Simplicity** - Three intuitive modes replace complex workflows
2. **Focus** - Stay in flow with minimal context switching
3. **Safety** - Built-in checks and balances
4. **Documentation-First** - Key decisions and progress are tracked

## Getting Started

### Prerequisites

The Modes framework has minimal prerequisites: an editor capable of running an AI coding assistant (Cursor, Claude Code, etc.) and a project with source code and markdown documentation.

### Installation Options

| Method | Best for | Setup |
|--------|----------|-------|
| **[Plugin](#plugin-install)** | Cursor or Claude Code users | Clone repo + run script (or marketplace) |
| **[Symlink](#symlink-setup)** | Claude CLI, multi-editor, per-project | Clone repo + run script |
| **[Conductor](#conductor-integration)** | Parallel agent workflows | Clone repo + run script |

---

### Plugin Install

The Modes framework ships as a plugin for both **Cursor** and **Claude Code**. The plugin bundles skills, agents, and framework rules — the same source directory works for both editors.

#### Cursor Plugin

Install locally via the provided script (clone required):

```bash
# Global — available in all Cursor projects
../modes/src/modes/install-cursor-plugin.sh --global

# Per-project — available in this project only
cd /path/to/your-project
../modes/src/modes/install-cursor-plugin.sh --project
```

Restart Cursor after installing. Skills appear as `/modes:<skill-name>` in chat.

To uninstall:

```bash
../modes/src/modes/install-cursor-plugin.sh --global --uninstall
../modes/src/modes/install-cursor-plugin.sh --project --uninstall
```

#### Claude Code Plugin

Install via the Claude Code plugin marketplace — no cloning or symlinks needed:

```
# Add the marketplace (one-time)
/plugin marketplace add arnonrgo/modes

# Install the plugin
/plugin install modes@modes
```

To manage:

```
# Update to latest version
/plugin marketplace update modes

# Disable / re-enable / uninstall
/plugin disable modes@modes
/plugin enable modes@modes
/plugin uninstall modes@modes
```

#### Team setup (Claude Code)

To auto-prompt teammates to install the plugin when they open a project, add to `.claude/settings.json`:

```json
{
  "extraKnownMarketplaces": {
    "modes": {
      "source": {
        "source": "github",
        "repo": "arnonrgo/modes"
      }
    }
  },
  "enabledPlugins": {
    "modes@modes": true
  }
}
```

#### What you get (both editors)

- **18 skills** available as namespaced commands:
  - Core modes: `/modes:plan`, `/modes:execute`, `/modes:review`
  - Analysis: `/modes:vet`, `/modes:vet-tests`, `/modes:suggest-tests`, `/modes:pr-comments`, `/modes:review-pr`
  - Planning aids: `/modes:visualize`, `/modes:stacked-prs`
  - Talks: `/modes:present`
  - Documentation: `/modes:update-docs`, `/modes:setup-memory-bank`
  - Implementation: `/modes:acceptance`, `/modes:bugfix`, `/modes:refactor`
  - Workspace: `/modes:worktrees`, `/modes:execute-checkin`
- **Core agent** (`modes-core`) that enforces the 3-mode framework — mode declarations, transition rules, and quality gates

#### Plugin vs. Symlink comparison

| | Plugin | Symlink |
|--|--------|---------|
| Editor support | Cursor, Claude Code | Cursor, Claude CLI, Claude Code, any editor |
| Installation | Script or marketplace | Clone repo + run `link-modes.sh` |
| Skill names | Namespaced (`/modes:plan`) | Short (`/plan`) |
| Core rules | Built-in agent | `AGENTS.md` at project root |
| Updates | `git pull` (local) or marketplace update | `git pull` (symlinks auto-update) |
| Project files | None (global) or `.cursor/plugins/` (project) | Symlinks in `.claude/`, project root |

---

### Symlink Setup

*For Claude CLI, multi-editor, and per-project setups.*

From your project directory, run the `link-modes.sh` script:

```bash
# Assuming modes is checked out at ../modes relative to your project
../modes/src/modes/link-modes.sh
```

This creates:

| Path | Target | Purpose |
|------|--------|---------|
| `.claude/skills/<skill>/` | `modes/skills/<skill>/` | Individual skill symlinks |
| `.claude/skills/<skill>/` | `skills/<skill>/` | Local project skills (if `skills/` exists) |
| `.claude/templates/` | `modes/templates/` | Shared templates for skills |
| `AGENTS.md` | `modes/AGENTS.md` | Core rules (read by both Claude Code and Cursor) |

### Setup Script (`link-modes.sh`)

The `link-modes.sh` script is the core utility for installing and updating the framework. It intelligently creates relative symlinks to connect your project with the Modes framework.

**Key Features:**
- **Auto-detection**: Calculates relative paths between your project and the framework
- **Individual Skill Symlinks**: Each skill is linked separately, allowing project-local skills alongside shared ones
- **Local Project Skills**: Automatically links skills from a `skills/` folder in your project root (if it exists)
- **Safety Checks**: Prevents running from inside the framework directory
- **Idempotent**: Can be re-run safely — updates symlinks, never touches project-local skills (real directories)
- **Migration-safe**: Automatically migrates from old whole-directory symlink layout

It manages the following connections:
- `.claude/skills/<skill>/` → `modes/skills/<skill>/` (per-skill symlinks)
- `.claude/skills/<skill>/` → `skills/<skill>/` (local project skills)
- `.claude/templates/` → `modes/templates/`
- `AGENTS.md` → `modes/AGENTS.md`

### Manual Installation

If you prefer manual setup:

```bash
# Clone this repository alongside your project
git clone [repo-url] ../modes

# From your project root, create directories and symlinks
mkdir -p .claude/skills

# Link individual skills (repeat for each skill you want)
for skill in ../modes/src/modes/skills/*/; do
  name=$(basename "$skill")
  ln -s "../../modes/src/modes/skills/$name" ".claude/skills/$name"
done

# Link templates and AGENTS.md
ln -s ../modes/src/modes/templates .claude/templates
ln -s ../modes/src/modes/AGENTS.md AGENTS.md
```

### Editor Integration

- **Claude Code / Claude CLI (symlink)**: Uses `link-modes.sh`. Reads `AGENTS.md` at project root; skills in `.claude/skills/*/SKILL.md`
- **Claude Code (plugin)**: Install via `/plugin marketplace add arnonrgo/modes` then `/plugin install modes@modes`. Skills namespaced as `/modes:plan`, `/modes:execute`, etc. Core rules enforced via a built-in agent.
- **Cursor (plugin)**: Install via `install-cursor-plugin.sh --global` (all projects) or `--project` (single project). Skills available as `/modes:plan`, `/modes:execute`, etc. Core rules enforced via the `modes-core` agent.
- **Conductor**: See [Conductor Integration](#conductor-integration) below

Other editors can load the same mode files as long as they can point an AI assistant at the markdown rules.

### Project-Local Skills

Because each skill is symlinked individually, you can add project-specific skills alongside the shared ones:

```bash
# Create a project-local skill
mkdir -p .claude/skills/my-custom-skill
cat > .claude/skills/my-custom-skill/SKILL.md << 'EOF'
---
name: my-custom-skill
description: "Project-specific automation"
---
# My Custom Skill
...
EOF
```

Re-running `link-modes.sh` will never touch project-local skills (real directories) — it only manages its own symlinks.

### Modes Overview

1. **Plan Mode** (`/plan`)
   - Research and design
   - No code changes allowed
   - Build plans as explicit phases with clear outcomes
   - Create ADRs for architectural decisions
   - Output: Clear, actionable plan

2. **Execute Mode** (`/execute`)
   - Implements the approved plan
   - Context-efficient: loads only relevant rules + axioms

3. **Review Mode** (`/review`)
   - Code review and analysis
   - Security scanning
   - Documentation generation
   - Test coverage verification

### Available Skills

These specialized skills can be invoked within relevant modes or standalone:

#### Analysis & Review
- **`vet`** (via `/vet` in Plan mode): Engineering excellence audit (ADR compliance, dead code, hacks, documentation)
- **`vet-tests`** (via `/vet-tests`, or run by `vet`, `review` and `review-pr`): Audit tests for fluff — tests that pass without checking what they claim. Breaks each test's stated intent in production code inside a disposable worktree and reports per test: keep, repair, delete, merge or move
- **`stacked-prs`** (via `/stacked-prs`): Turn a finished feature branch into a stack of PRs built top-down, so a reviewer sees the flow first and the details after. Plans the parts with you, builds them with tracked placeholders, checks the stack equals the branch, and rebases the rest after a part merges or changes
- **`suggest-tests`** (via `/suggest-tests` in Review mode): Identify and generate tests for changed files (Python 3.9+ required, stdlib-only)
- **`pr-comments`** (via `/pr-comments` in Review mode): Fetch all PR comments — Qodo bot suggestions, reviewer feedback, and inline review comments (via `gh`) — and validate whether they apply to the code
- **`review-pr`** (via `/review-pr`, standalone): Interactive code review walkthrough for an external GitHub PR — fetches into a worktree, walks through changes step by step, collects comments, and posts the review to GitHub
- **`update-docs`** (via `/update-docs` in Review mode): Update memory-bank documentation based on changes

#### Planning Aids
- **`visualize`** (via `/visualize`, optional in Plan mode): Generate a static, self-contained HTML visualization (architecture, data/control flow, state, or option trade-offs) into `memory-bank/docs/`. No server — opens via `file://`, versioned by git. Hybrid diagrams: Mermaid for graphs, HTML tables for data, hand-SVG for bespoke visuals.

#### Talks
- **`present`** (via `/present`): Build a talk deck in the author's style - a story told tell-'em-three-times, few words per slide, the content in the speaker notes. `deck.md` is the source; `present.py build` (run with `uv`) renders hand-drawn Mermaid/SVG visuals via headless Chrome, fetches freely licensed photos from Wikimedia Commons, and writes a `.pptx` with native speaker notes plus an HTML preview. Reuses visualize's Mermaid runtime.

#### Implementation & Workspace
- **`acceptance`** (via `/acceptance`, or offered by `execute` for high-risk phases): Independent acceptance tests for one phase — a tester sub-agent writes them from the plan and committed contract alone while you implement, then a fresh arbiter fixes mechanical drift and classifies the rest as code bug, test bug or plan gap. Heavy, about twice the cost of the phase.
- **`bugfix`** (via `/bugfix`, or followed by `execute` for any bug fix): Reproduce first (`reproduced: yes/no`), add the failing check, smallest root-cause fix, check shown failing before and passing after.
- **`refactor`** (via `/refactor`): AST-based refactoring — rename symbols and find references across Go/TypeScript/Python using deterministic CLI tools instead of AI grep+edit loops — plus restructuring: tests proven first, the old path removed, shipped only if simpler.
- **`setup-memory-bank`**: Bootstraps a standard `memory-bank/` with `ADRs`, `plans`, `documentation`, and `private` folders, and ensures `memory-bank/private/` is gitignored.
- **`worktrees`** (via `/worktrees`): Git worktree automation for isolated feature development — create, list, remove, and status of worktrees under `.worktrees/`.
- **`execute-checkin`** (via `/execute-checkin`, aliases `/checkpoint`, `/checkin`): Checkpoint commit — collects files changed in the current chat, generates a commit message tied to the active plan phase, and commits.

#### Standalone Skills (not included in the plugin)
- **`upgrade-node`** (in `src/standalone-skills/`): comprehensive, phased workflow to upgrade a Node.js project to a specified version (default 22.19, supports 24.x). Includes analysis, baseline testing, upgrade execution, and validation. Available via `link-modes.sh` only.

## Project Structure

After running `link-modes.sh`, your project looks like:

```text
your-project/
├── .claude/
│   ├── skills/                      # Real directory with individual symlinks
│   │   ├── plan/        → modes/skills/plan/
│   │   ├── execute/     → modes/skills/execute/
│   │   ├── review/      → modes/skills/review/
│   │   ├── ...          → (other modes skills)
│   │   ├── my-local/    → skills/my-local/     # From project's skills/ folder
│   │   └── my-skill/                # Project-local skill (real dir)
│   └── templates/       → modes/templates/
│
├── AGENTS.md            → modes/AGENTS.md
│
├── skills/                          # Optional: project-specific skills (auto-linked)
│   └── my-local/
│       └── SKILL.md
│
├── memory-bank/                     # Project documentation
│   ├── axioms.md           # Essential project context for AI assistants
│   ├── projectbrief.md     # High-level project goals and requirements
│   ├── PLANS/              # Implementation plans
│   ├── ADRS/               # Architecture Decision Records
│   └── DESIGNS/            # Design documents
│
└── [your source code]
```

### Modes Framework Structure

The modes directory (source of truth) serves as the plugin root for both Cursor and Claude Code, and the symlink source for CLI setups:

```text
modes/
├── .cursor-plugin/
│   └── plugin.json         # Cursor plugin manifest
├── .claude-plugin/
│   └── plugin.json         # Claude Code plugin manifest
│
├── agents/
│   └── modes-core.md       # Core framework rules (plugin agent)
│
├── skills/                 # Skill directories (plugin skills + symlink targets)
│   ├── plan/
│   │   ├── SKILL.md
│   │   └── templates/ → ../../templates/
│   ├── review/
│   │   ├── SKILL.md
│   │   └── templates/ → ../../templates/
│   ├── review-pr/SKILL.md  # Standalone: interactive external PR review
│   ├── update-docs/
│   │   ├── SKILL.md
│   │   └── templates/ → ../../templates/
│   ├── vet/
│   │   ├── SKILL.md
│   │   └── templates/ → ../../templates/
│   ├── vet-tests/SKILL.md  # Fluff-test audit (intent mutations in a disposable worktree)
│   ├── stacked-prs/SKILL.md  # Top-down stacked PRs from a finished branch
│   ├── suggest-tests/      # Python 3.9+ stdlib-only scripts
│   │   ├── SKILL.md
│   │   ├── changed_files.py
│   │   └── analyze_testability.py
│   │   ├── SKILL.md
│   │   ├── scripts/scan.py
│   │   └── prompts/*.md
│   ├── pr-comments/
│   │   ├── SKILL.md
│   │   └── scripts/fetch_pr_comments.py
│   ├── refactor/             # AST refactoring — Go/TS/Python CLI backends
│   │   ├── SKILL.md
│   │   └── scripts/
│   ├── visualize/            # Static HTML visualizations (Mermaid + shared assets)
│   │   ├── SKILL.md
│   │   └── templates/
│   ├── present/              # Talk decks → .pptx with speaker notes (uv + headless Chrome)
│   │   ├── SKILL.md
│   │   ├── scripts/present.py
│   │   └── templates/
│   ├── worktrees/SKILL.md
│   ├── setup-memory-bank/SKILL.md
│   ├── acceptance/SKILL.md  # Independent acceptance tests + arbiter for a phase
│   ├── bugfix/SKILL.md  # Reproduce-first bug fixing
│   ├── execute/SKILL.md
│   └── execute-checkin/SKILL.md
│
├── templates/              # Shared templates (symlinked as whole dir)
│
├── AGENTS.md               # Shared core rules (symlink setup)
├── link-modes.sh           # Symlink setup script
└── install-cursor-plugin.sh # Cursor plugin install script
```

The repo root contains both `.cursor-plugin/marketplace.json` and `.claude-plugin/marketplace.json` which register the marketplace for `arnonrgo/modes`.

You don't need any specific memory or search service; plain markdown files and your VCS are enough. If you do use a separate memory or knowledge system, point it at the same documentation tree so AI assistants can reuse the plans and ADRs you author there.

## Conductor Integration

[Conductor](https://docs.conductor.build/) is a Mac app that runs multiple Claude Code agents in parallel, each with an isolated workspace. The Modes framework integrates with Conductor via a dedicated setup script.

### Quick Setup for Conductor

From your project root (the source repo configured in Conductor):

```bash
# Assuming modes is checked out at ../modes relative to your project
../modes/src/modes/link-conductor-modes.sh
```

This creates:

| File | Purpose |
|------|---------|
| `conductor.json` | Setup script that runs when Conductor creates a workspace |
| `.claude/commands/plan.md` | `/plan` slash command for planning mode |
| `.claude/commands/execute.md` | `/execute` slash command for execution mode |
| `.claude/commands/review.md` | `/review` slash command for review mode |

### How It Works

1. **Setup Phase**: When Conductor creates a new workspace, it runs the setup script from `conductor.json`
2. **Linking**: The setup script calls `link-modes-workspace.sh` which creates symlinks to the modes framework
3. **Usage**: In the workspace, use `/plan`, `/execute`, `/review` commands to switch modes

### Conductor Environment Variables

The setup script uses these Conductor environment variables:

| Variable | Usage |
|----------|-------|
| `$CONDUCTOR_ROOT_PATH` | Locates the modes framework relative to the source repo |
| `$CONDUCTOR_WORKSPACE_PATH` | Current workspace being set up |

### Parallel Agents Workflow

Conductor's strength is running multiple agents in parallel. Consider these patterns:

1. **Mode per Workspace**: Assign different modes to different workspaces
   - Workspace A: Planning (researching feature X)
   - Workspace B: Executing (implementing feature Y)
   - Workspace C: Reviewing (validating feature Z)

2. **Coordinator Pattern**: Use one workspace for planning, spawn execution workspaces
   - Main workspace: Create plan, break into parallel tasks
   - Spawn workspaces: Execute independent tasks in parallel
   - Merge changes via git

### Customizing conductor.json

The generated `conductor.json` includes auto-detected package manager commands. Customize as needed:

```json
{
  "scripts": {
    "setup": "$CONDUCTOR_ROOT_PATH/../modes/src/modes/link-modes-workspace.sh && npm install",
    "run": "npm run dev",
    "archive": "rm -rf node_modules"
  }
}
```

---

## Shared Development Environment

### Team Deployment

Modes can be deployed as a shared framework that multiple projects reference, ensuring consistent standards across your organization.

#### Setup Shared Framework

1. Clone the framework to a shared location:

   ```bash
   git clone <modes-repo> /shared/modes
   ```

2. From each project, run the link script:

   ```bash
   cd /your-project
   /shared/modes/src/modes/link-modes.sh
   ```

   Or manually symlink if you prefer a different structure.

#### Benefits

- **Consistent Standards**: All projects use the same rule versions
- **Central Updates**: Update rules in one place
- **Reduced Duplication**: No need to copy framework files per project
- **Version Control**: Track framework changes separately from project code

#### Updating the Framework

To update all projects to the latest framework version:

```bash
cd /shared/modes
git pull origin main
```

Existing skill content updates automatically via symlinks. If new skills were added to the framework, re-run `link-modes.sh` from each project to pick them up:

```bash
cd /your-project
/shared/modes/src/modes/link-modes.sh
```

The script will add the new skill symlinks without touching existing project-local skills.

## Best Practices

1. **Start in Plan Mode** - Always draft a plan before execution
2. **Use ADRs** - Document architectural decisions
3. **Keep it Focused** - One task per mode switch
4. **Review Often** - Don't skip the review phase
5. **Vet Before Big Changes** - Use `/vet` during planning to audit codebase health

## Example Workflow (works for me - YMMV)

### Initial Setup (Once per project)

- Create `axioms.md` with essential project context (development environment, constraints, AI guidelines)
- AI automatically connects to project when you specify project_path  
- AI reads `axioms.md` to understand project-specific requirements
- Use your search tools (IDE search, ripgrep, or any memory system you use) to understand existing context and documents

### Planning Phase

- Start with `/plan` - Create implementation strategy (Gemini 2.5 Pro thinking is pretty good at this)
- Use `/vet` before major work to audit codebase health (ADR compliance, dead code, tech debt)
- Ask the AI (or use your own search tools) to find existing plans and ADRs
- Go over the plan, ask questions, refine the design, make sure the plan is detailed and broken into phases
- Ask to make sure the plan fits existing architectural decisions
- Check if new ADRs are needed
- Once happy, create the plan as a markdown file in your docs directory

### Execution Phase

- Start new session (I usually use Claude 3.5 or Claude Code)
- AI loads `axioms.md` for project constraints
- Identify the current plan document (or section) you want to work on and open it with the AI
- Tell the LLM what plan we're implementing and which phase we're at
- Execute (personally I review each change - but you can also let it run)
- Update progress by editing the plan file or creating progress notes
- At each completed phase boundary, checkpoint with a commit before moving to the next phase

**Claude Code Benefits:** Context minimization keeps sessions <8K tokens, faster responses, more focused execution.

### Review Phase

- Once done go to review mode
- Make sure it runs tests (if the LLM doesn't do it automatically)
- Review changes, ask questions about the implementation (explain the new test, explain the code, etc.)
- Update plan status to completed in the markdown file
- Use your search tools to check for related tasks that might be unblocked

### Iteration

- Rinse and repeat for next plan phase
- If there are unexpected gaps in the plan - refine the plan or put it on hold and create a new intermediate plan to address the gaps

Know when to stop and cut losses - too many rounds of fix/repeat are a sign we need to go back to plan mode, possibly revert
(I use either IntelliJ local history or git commits after successful phase)

## Contributing

1. Fork the repository
2. Create a feature branch
3. Submit a pull request

---

*Modes is designed for developers who value simplicity and focus in their AI-assisted development workflow.*

## Credits

Ideas in the `bugfix`, `execute`, `plan`, `refactor` and `pr-comments` skills were inspired by the runbooks of [infinitary-labs/infinitary-apps](https://github.com/infinitary-labs/infinitary-apps).
