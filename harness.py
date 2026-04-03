#!/usr/bin/env python3
"""
Minimal coding-agent harness: single generator loop + LLM-as-judge evaluator.

Usage:
    python harness.py                          # defaults: 5 iterations, terse output
    python harness.py --verbose                # annotated output explaining each phase
    python harness.py --max-iterations 10      # override iteration cap
    python harness.py --spec path/to/SPEC.md   # custom spec location

Architecture (from best-practices.md):
    ┌──────────┐     ┌───────────┐     ┌───────────┐
    │ SPEC.md  │────▶│ Generator │────▶│ Evaluator │
    └──────────┘     │ (Claude)  │◀────│ (tests +  │
                     └───────────┘     │  LLM judge│
                                       └───────────┘
    The loop runs until the evaluator approves OR max_iterations is reached.
    State is persisted to progress.json between iterations.
"""

import json
import sys
import time

from config import parse_args, HarnessConfig
from generator import run_generator
from evaluator import run_tests, run_judge


def load_progress(config: HarnessConfig) -> dict:
    if config.progress_file.exists():
        return json.loads(config.progress_file.read_text())
    return {"completed_iterations": [], "status": "not_started"}


def save_progress(config: HarnessConfig, progress: dict):
    config.progress_file.write_text(json.dumps(progress, indent=2))


def run(config: HarnessConfig):
    # ── Preflight checks ──────────────────────────────────────────────
    if not config.spec_file.exists():
        print(f"ERROR: Spec file not found at {config.spec_file}")
        print("Create a SPEC.md describing what the agent should build, then re-run.")
        sys.exit(1)

    config.workspace_dir.mkdir(parents=True, exist_ok=True)

    spec = config.spec_file.read_text()
    progress = load_progress(config)

    config.log("=" * 60, always=True)
    config.log("HARNESS STARTED", always=True)
    config.log(f"  Spec:           {config.spec_file}", always=True)
    config.log(f"  Workspace:      {config.workspace_dir}", always=True)
    config.log(f"  Max iterations: {config.max_iterations}", always=True)
    config.log(f"  Test command:   {config.test_command or '(none — tests skipped)'}", always=True)
    config.log(f"  Verbose:        {config.verbose}", always=True)
    config.log("=" * 60, always=True)

    # ── Resume handling ───────────────────────────────────────────────
    evaluator_feedback = None
    start_iteration = 1

    if config.resume and progress["completed_iterations"]:
        completed = len(progress["completed_iterations"])
        last = progress["completed_iterations"][-1]

        if progress["status"] == "approved":
            config.log("\n✓ Previous run already APPROVED. Nothing to resume.", always=True)
            return

        start_iteration = completed + 1
        evaluator_feedback = last.get("feedback") or last.get("summary")
        config.log(f"[resume] Resuming from iteration {start_iteration} ({completed} completed).", always=True)

    # ── Main loop: generate → test → judge → repeat ──────────────────
    for i in range(start_iteration, config.max_iterations + 1):
        config.log(f"\n{'='*60}", always=True)
        config.log(f"ITERATION {i}/{config.max_iterations}", always=True)
        config.log(f"{'='*60}", always=True)

        config.log(
            "\n[phase] GENERATE — Claude Code implements/refines code against the spec.",
            always=config.verbose,
        )

        # ── Generator ──
        start = time.time()
        generator_output = run_generator(config, spec, progress, evaluator_feedback)
        gen_duration = time.time() - start
        config.log(f"[timing] Generator took {gen_duration:.1f}s", always=True)

        # ── Evaluator: tests ──
        config.log(
            "\n[phase] EVALUATE — Running automated tests, then LLM judge.",
            always=config.verbose,
        )

        tests_passed, test_output = run_tests(config)

        # ── Evaluator: LLM judge ──
        approved, feedback = run_judge(config, spec, test_output)

        # ── Record iteration ──
        iteration_record = {
            "iteration": i,
            "generator_chars": len(generator_output),
            "tests_passed": tests_passed,
            "judge_approved": approved,
            "summary": feedback[:200],
            "feedback": feedback,
            "duration_s": round(gen_duration, 1),
        }
        progress["completed_iterations"].append(iteration_record)
        progress["status"] = "approved" if approved else "in_progress"
        save_progress(config, progress)

        # ── Decision ──
        if approved and tests_passed:
            config.log(f"\n✓ APPROVED after {i} iteration(s).", always=True)
            break

        config.log(
            f"\n✗ Not approved (tests={'pass' if tests_passed else 'fail'}, "
            f"judge={'approved' if approved else 'rejected'}). "
            f"Feeding back into next iteration.",
            always=True,
        )
        evaluator_feedback = feedback
    else:
        config.log(
            f"\n⚠ Reached max iterations ({config.max_iterations}) without approval.",
            always=True,
        )
        progress["status"] = "max_iterations_reached"
        save_progress(config, progress)

    # ── Summary ──
    config.log("\n" + "=" * 60, always=True)
    config.log("HARNESS COMPLETE", always=True)
    config.log(f"  Status:     {progress['status']}", always=True)
    config.log(f"  Iterations: {len(progress['completed_iterations'])}", always=True)
    config.log(f"  Progress:   {config.progress_file}", always=True)
    config.log("=" * 60, always=True)


if __name__ == "__main__":
    config = parse_args()
    run(config)
