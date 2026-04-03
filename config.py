"""Harness configuration and CLI argument parsing."""

import argparse
import json
from dataclasses import dataclass, field
from pathlib import Path

HARNESS_ROOT = Path(__file__).parent
WORKSPACE_DIR = HARNESS_ROOT / "workspace"
PROGRESS_FILE = HARNESS_ROOT / "progress.json"
SPEC_FILE = HARNESS_ROOT / "SPEC.md"
PROMPTS_DIR = HARNESS_ROOT / "prompts"

# Ordered by priority — first match wins.
_TEST_COMMAND_DETECTORS: list[tuple[str, str]] = [
    ("go.mod",        "go test ./..."),
    ("Cargo.toml",    "cargo test"),
    ("package.json",  "npm test"),
    ("Makefile",      "make test"),
    ("pytest.ini",    "pytest"),
    ("pyproject.toml", "pytest"),
    ("setup.py",      "pytest"),
    ("setup.cfg",     "pytest"),
]


def detect_test_command(workspace: Path) -> str:
    """Infer the test command from marker files in the workspace."""
    for marker, command in _TEST_COMMAND_DETECTORS:
        if (workspace / marker).exists():
            return command
    # Fallback: look for any *_test.go or test_*.py files
    if any(workspace.rglob("*_test.go")):
        return "go test ./..."
    if any(workspace.rglob("test_*.py")) or any(workspace.rglob("*_test.py")):
        return "pytest"
    return None


@dataclass
class HarnessConfig:
    max_iterations: int = 5
    verbose: bool = False
    spec_file: Path = SPEC_FILE
    workspace_dir: Path = WORKSPACE_DIR
    progress_file: Path = PROGRESS_FILE
    test_command: str | None = None
    resume: bool = False

    def log(self, message: str, *, always: bool = False):
        """Print message. In verbose mode, prints everything. Otherwise only 'always' messages."""
        if self.verbose or always:
            print(message)


def parse_args() -> HarnessConfig:
    parser = argparse.ArgumentParser(
        description="Minimal coding-agent harness: generator loop + LLM evaluator"
    )
    parser.add_argument(
        "--max-iterations", type=int, default=5,
        help="Maximum generator-evaluator iterations (default: 5)"
    )
    parser.add_argument(
        "--verbose", action="store_true",
        help="Annotated output explaining each phase"
    )
    parser.add_argument(
        "--spec", type=Path, default=SPEC_FILE,
        help="Path to specification file (default: SPEC.md)"
    )
    parser.add_argument(
        "--workspace", type=Path, default=WORKSPACE_DIR,
        help="Directory where the agent generates code (default: workspace/)"
    )
    parser.add_argument(
        "--test-command", type=str, default=None,
        help="Shell command to run tests in the workspace (default: auto-detect)"
    )
    parser.add_argument(
        "--resume", action="store_true",
        help="Resume from the last incomplete run using progress.json"
    )
    args = parser.parse_args()

    workspace = args.workspace
    test_command = args.test_command or detect_test_command(workspace)

    return HarnessConfig(
        max_iterations=args.max_iterations,
        verbose=args.verbose,
        spec_file=args.spec,
        workspace_dir=workspace,
        test_command=test_command,
        resume=args.resume,
    )
