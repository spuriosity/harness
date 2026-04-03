"""Generator agent: invokes Claude Code CLI to implement or refine code against a spec."""

import subprocess
from pathlib import Path

from config import HarnessConfig, PROMPTS_DIR


def _build_prompt(spec: str, progress: dict, evaluator_feedback: str | None) -> str:
    """Compose the full prompt sent to Claude Code on each iteration."""
    system_prompt = (PROMPTS_DIR / "generator.md").read_text()

    parts = [system_prompt, "\n\n## Specification\n\n", spec]

    # Inject prior progress so the agent knows what's been done
    if progress.get("completed_iterations"):
        parts.append("\n\n## Prior Progress\n\n")
        for entry in progress["completed_iterations"]:
            parts.append(f"- Iteration {entry['iteration']}: {entry['summary']}\n")

    # Inject evaluator feedback from the previous round
    if evaluator_feedback:
        parts.append("\n\n## Evaluator Feedback (fix these issues)\n\n")
        parts.append(evaluator_feedback)

    return "".join(parts)


def run_generator(
    config: HarnessConfig,
    spec: str,
    progress: dict,
    evaluator_feedback: str | None = None,
) -> str:
    """Invoke Claude Code CLI and return its output."""
    prompt = _build_prompt(spec, progress, evaluator_feedback)

    config.log("\n--- GENERATOR PROMPT ---", always=False)
    config.log(prompt[:2000] + ("..." if len(prompt) > 2000 else ""), always=False)
    config.log("--- END PROMPT ---\n", always=False)

    config.log("[generator] Invoking Claude Code CLI...", always=True)

    result = subprocess.run(
        [
            "claude",
            "--print",              # non-interactive, stdout output
            "--output-format", "text",
            prompt,
        ],
        cwd=config.workspace_dir,
        capture_output=True,
        text=True,
        timeout=600,  # 10 minute ceiling per iteration
    )

    if result.returncode != 0:
        config.log(f"[generator] CLI exited with code {result.returncode}", always=True)
        config.log(f"[generator] stderr: {result.stderr[:1000]}", always=True)

    output = result.stdout.strip()
    config.log(f"[generator] Output length: {len(output)} chars", always=True)
    config.log("\n--- GENERATOR OUTPUT ---", always=False)
    config.log(output[:3000] + ("..." if len(output) > 3000 else ""), always=False)
    config.log("--- END OUTPUT ---\n", always=False)

    return output
