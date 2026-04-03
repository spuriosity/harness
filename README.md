# harness

A minimal **generator-evaluator harness** that uses Claude Code CLI to autonomously write, test, and refine code against a specification.

You give it a spec. It loops: generate code → run tests → LLM judge reviews → feed rejected issues back in → repeat. It stops when the judge approves or the iteration cap is hit.

```
┌──────────┐     ┌───────────┐     ┌───────────┐
│ SPEC.md  │────▶│ Generator │────▶│ Evaluator │
└──────────┘     │ (Claude)  │◀────│ (tests +  │
                 └───────────┘     │  LLM judge│
                                   └───────────┘
```

## Background

This harness implements patterns from four articles on AI agent orchestration:

- **Separation of generation and evaluation** — the agent that writes code never judges its own output (Anthropic)
- **One task per iteration** — each loop focuses on the single most important unfinished item to preserve context window efficiency (Huntley)
- **Evaluator feedback as backpressure** — rejected issues feed directly into the next generation prompt, creating a closed refinement loop (Anthropic)
- **Progress files for cross-session state** — `progress.json` tracks what's been done so iterations don't repeat work (Anthropic, OpenAI)

See [`best-practices.md`](best-practices.md) for the full synthesis of source material.

## Prerequisites

- **Python 3.10+**
- **Claude Code CLI** — installed and authenticated via a Pro/Max subscription
  - Verify with: `claude --version`

No API keys required. The harness invokes `claude --print` as a subprocess, which uses your existing Claude Code authentication.

## Project Structure

```
harness/
├── harness.py              # Main orchestrator — the loop
├── config.py               # CLI argument parsing + configuration
├── generator.py            # Builds prompts, invokes Claude to write code
├── evaluator.py            # Runs tests + invokes Claude as LLM judge
├── SPEC.md                 # Your project specification (edit this)
├── progress.json           # Runtime state (created automatically)
├── best-practices.md       # Reference: synthesised harness literature
├── prompts/
│   ├── generator.md        # System prompt for the code-writing agent
│   └── evaluator.md        # System prompt for the judge agent
└── workspace/              # Where generated code is written
```

## Quick Start

### 1. Write a spec

Edit `SPEC.md` with a description of what you want built. Be specific — list features, acceptance criteria, and technical constraints. The more concrete the spec, the better the agent performs.

### 2. Run the harness

```bash
# Default: 5 iterations, terse output
python harness.py

# Annotated output explaining each phase (recommended for first run)
python harness.py --verbose

# Custom iteration cap
python harness.py --max-iterations 10

# Custom spec file location
python harness.py --spec path/to/my-spec.md

# Custom test command (default is pytest)
python harness.py --test-command "python -m unittest discover"
```

### 3. Check the results

- Generated code lives in `workspace/`
- Iteration history is in `progress.json`
- The harness prints a final status: `approved`, `in_progress`, or `max_iterations_reached`

## How It Works

Each iteration runs three phases:

1. **Generate** — Claude Code receives the spec, a summary of prior progress, and any evaluator feedback from the last round. It writes or modifies files in `workspace/`.

2. **Test** — The configured test command (default: `pytest`) runs in the workspace. Pass/fail status and output are captured.

3. **Judge** — A second Claude Code invocation acts as an LLM judge. It reads the spec, the current workspace code, and the test output, then responds with `APPROVED` or `REJECTED` plus specific feedback.

If both tests pass and the judge approves, the loop exits. Otherwise, the judge's feedback is injected into the next generator prompt.

## Flags

| Flag | Default | Description |
|------|---------|-------------|
| `--max-iterations` | `5` | Stop after N iterations regardless of approval status |
| `--verbose` | off | Print full prompts, outputs, and phase annotations |
| `--spec` | `SPEC.md` | Path to the specification file |
| `--workspace` | `workspace/` | Directory where the agent writes code |
| `--test-command` | `pytest` | Shell command to run tests in the workspace |

## Customising the Prompts

The generator and evaluator behaviours are controlled by markdown files in `prompts/`:

- **`prompts/generator.md`** — Rules for the code-writing agent. Edit this to change coding conventions, add constraints, or adjust the agent's focus strategy.
- **`prompts/evaluator.md`** — Rubric for the LLM judge. Edit this to change evaluation criteria, strictness, or response format.

## Resuming a Run

The harness writes `progress.json` after every iteration. If you stop and restart, it picks up the progress summary (though it starts a fresh iteration count). To start clean, delete `progress.json`.

## Tips for Writing Good Specs

Drawn from the best-practices literature:

- **Be granular** — list specific, testable behaviours rather than vague goals
- **Include acceptance criteria** — "the function returns X when given Y" beats "it should handle edge cases"
- **Specify the tech stack** — language, framework, and dependency constraints prevent the agent from making arbitrary choices
- **Start small** — a 5-feature CLI tool will converge faster than a full-stack app on your first run
