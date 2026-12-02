# Modes: A Minimal, Focused AI Development Framework

A streamlined framework for AI-assisted development with three clear modes: **Plan**, **Execute**, and **Review**. Designed for clarity and efficiency.

## Core Principles

1. **Simplicity** - Three intuitive modes replace complex workflows
2. **Focus** - Stay in flow with minimal context switching
3. **Safety** - Built-in checks and balances
4. **Documentation-First** - Key decisions and progress are tracked

## Key Features

- **Simple Three-Mode System**: Plan → Execute → Review
- **Language-Specific Execution**: Go, Python, TypeScript, Ruby support
- **Built-in Tools**: Documentation updates, test suggestions, engineering audits
- **Multi-Editor Support**: Works with Cursor, Claude Code, and other AI-enabled editors
- **Minimal Context**: Optimized for efficient AI token usage (<8K tokens)

## Quick Start

### Global install (Claude Code plugin — recommended)

Install once and skills are available in every Claude Code session automatically:

```bash
# Register modes as a local marketplace (once)
claude plugin marketplace add /path/to/modes

# Install the modes plugin globally
claude plugin install modes@modes --scope user
```

### Per-project install (symlinks)

From your project directory, run the link script:

```bash
# Assuming this repo is checked out at ../modes relative to your project
../modes/src/modes/link-modes.sh
```

This creates symlinks for `.claude/` and `CLAUDE.md` pointing to the framework.

## Documentation

For complete documentation including:
- Detailed setup instructions
- Mode descriptions and usage
- Project structure guidelines
- Team deployment options
- Best practices and example workflows

See the [**Modes Framework Documentation**](./src/modes/README.md).

## Modes Overview

| Mode | Command | Purpose |
|------|---------|---------|
| **Plan** | `/plan` | Research and design, no code changes |
| **Execute** | `/execute` | Implement the approved plan |
| **Review** | `/review` | Code review, testing, documentation |

## Contributing

1. Fork the repository
2. Create a feature branch
3. Submit a pull request

---

*Modes is designed for developers who value simplicity and focus in their AI-assisted development workflow.*
