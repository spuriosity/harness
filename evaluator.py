"""Evaluator agent: runs tests + LLM-as-judge to assess generator output."""

import subprocess
from pathlib import Path

from config import HarnessConfig, PROMPTS_DIR


def run_tests(config: HarnessConfig) -> tuple[bool, str]:
    """Execute the test command in the workspace. Returns (passed, output)."""
    if config.test_command is None:
        config.log("[evaluator] No test runner detected — skipping tests (pass).", always=True)
        return True, "No test runner detected. Skipped."

    config.log(f"[evaluator] Running tests: {config.test_command}", always=True)

    result = subprocess.run(
        config.test_command,
        shell=True,
        cwd=config.workspace_dir,
        capture_output=True,
        text=True,
        timeout=120,
    )

    output = (result.stdout + "\n" + result.stderr).strip()
    passed = result.returncode == 0

    config.log(f"[evaluator] Tests {'PASSED' if passed else 'FAILED'}", always=True)
    config.log("\n--- TEST OUTPUT ---", always=False)
    config.log(output[:2000] + ("..." if len(output) > 2000 else ""), always=False)
    config.log("--- END TEST OUTPUT ---\n", always=False)

    return passed, output


def _collect_workspace_files(workspace: Path, max_chars: int = 50_000) -> str:
    """Read workspace source files into a single string for the judge."""
    collected = []
    total = 0
    for f in sorted(workspace.rglob("*")):
        if f.is_file() and f.suffix in (".py", ".go", ".rs", ".js", ".ts", ".html", ".css", ".md", ".json", ".yaml", ".toml"):
            try:
                content = f.read_text()
            except (UnicodeDecodeError, PermissionError):
                continue
            header = f"### {f.relative_to(workspace)}\n"
            if total + len(header) + len(content) > max_chars:
                break
            collected.append(header + content)
            total += len(header) + len(content)
    return "\n\n".join(collected)


def run_judge(config: HarnessConfig, spec: str, test_output: str) -> tuple[bool, str]:
    """Invoke Claude Code CLI as an LLM judge. Returns (approved, feedback)."""
    judge_prompt_template = (PROMPTS_DIR / "evaluator.md").read_text()
    workspace_code = _collect_workspace_files(config.workspace_dir)

    judge_prompt = (
        judge_prompt_template
        + "\n\n## Specification\n\n" + spec
        + "\n\n## Current Code\n\n" + workspace_code
        + "\n\n## Test Results\n\n" + test_output
    )

    config.log("[evaluator] Invoking Claude Code CLI as judge...", always=True)

    result = subprocess.run(
        [
            "claude",
            "--print",
            "--output-format", "text",
            judge_prompt,
        ],
        capture_output=True,
        text=True,
        timeout=300,
    )

    feedback = result.stdout.strip()
    config.log(f"[evaluator] Judge response length: {len(feedback)} chars", always=True)
    config.log("\n--- JUDGE FEEDBACK ---", always=False)
    config.log(feedback[:3000] + ("..." if len(feedback) > 3000 else ""), always=False)
    config.log("--- END JUDGE FEEDBACK ---\n", always=False)

    # The judge must include APPROVED or REJECTED as the first word of its response.
    # Strip leading markdown formatting (bold, headers, whitespace) before checking.
    verdict_text = feedback.lstrip("*# \n\t").upper()
    approved = verdict_text.startswith("APPROVED")

    return approved, feedback
