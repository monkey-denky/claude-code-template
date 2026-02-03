#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""
Ultracite (Biome) Linter/Formatter Validator for Claude Code PostToolUse Hook

Runs `npx biome check` to lint and format TypeScript/JavaScript files after Write/Edit.
Ultracite extends Biome with opinionated defaults.

Outputs JSON decision for Claude Code PostToolUse hook:
- {"decision": "block", "reason": "..."} to block and retry
- {} to allow completion
"""
import json
import logging
import subprocess
import sys
from pathlib import Path

# Logging setup - log file next to this script
SCRIPT_DIR = Path(__file__).parent
LOG_FILE = SCRIPT_DIR / "ultracite_validator.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[logging.FileHandler(LOG_FILE, mode='a')]
)
logger = logging.getLogger(__name__)

# Supported file extensions for Ultracite/Biome
SUPPORTED_EXTENSIONS = (
    ".ts", ".tsx", ".mts", ".cts",  # TypeScript
    ".js", ".jsx", ".mjs", ".cjs",  # JavaScript
    ".json", ".jsonc",               # JSON
)


def find_project_root(file_path: str) -> Path | None:
    """Find the nearest directory containing biome.json or biome.jsonc"""
    current = Path(file_path).parent
    while current != current.parent:
        if (current / "biome.json").exists() or (current / "biome.jsonc").exists():
            return current
        # Also check for package.json as fallback
        if (current / "package.json").exists():
            return current
        current = current.parent
    return None


def main():
    logger.info("=" * 50)
    logger.info("ULTRACITE VALIDATOR POSTTOOLUSE HOOK TRIGGERED")

    # Read hook input from stdin (Claude Code passes JSON)
    try:
        stdin_data = sys.stdin.read()
        if stdin_data.strip():
            hook_input = json.loads(stdin_data)
            logger.info(f"hook_input keys: {list(hook_input.keys())}")
        else:
            hook_input = {}
    except json.JSONDecodeError:
        hook_input = {}

    # Extract file_path from PostToolUse input
    file_path = hook_input.get("tool_input", {}).get("file_path", "")
    logger.info(f"file_path: {file_path}")

    # Only run for supported files
    if not file_path.endswith(SUPPORTED_EXTENSIONS):
        logger.info("Skipping unsupported file type")
        print(json.dumps({}))
        return

    # Find project root
    project_root = find_project_root(file_path)
    if not project_root:
        logger.info("No biome.json/biome.jsonc or package.json found, skipping")
        print(json.dumps({}))
        return

    logger.info(f"Project root: {project_root}")
    logger.info(f"Running: npx biome check {file_path}")

    try:
        # Run biome check on the specific file
        result = subprocess.run(
            ["npx", "biome", "check", file_path],
            capture_output=True,
            text=True,
            timeout=60,
            cwd=project_root
        )

        stdout = result.stdout.strip()
        stderr = result.stderr.strip()

        if stdout:
            for line in stdout.split('\n')[:20]:  # Limit log lines
                logger.info(f"  {line}")

        if result.returncode == 0:
            logger.info("RESULT: PASS - Lint/format check successful")
            print(json.dumps({}))
        else:
            logger.info(f"RESULT: BLOCK (exit code {result.returncode})")
            if stderr:
                for line in stderr.split('\n')[:10]:
                    logger.info(f"  stderr: {line}")
            error_output = stdout or stderr or "Lint/format check failed"

            # Suggest auto-fix command
            fix_hint = f"\n\nTo auto-fix, run: npx biome check --write {file_path}"
            print(json.dumps({
                "decision": "block",
                "reason": f"Ultracite lint/format check failed:\n{error_output[:450]}{fix_hint}"
            }))

    except subprocess.TimeoutExpired:
        logger.info("RESULT: BLOCK (timeout)")
        print(json.dumps({
            "decision": "block",
            "reason": "Lint/format check timed out after 60 seconds"
        }))
    except FileNotFoundError:
        logger.info("RESULT: PASS (npx/biome not found, skipping)")
        print(json.dumps({}))


if __name__ == "__main__":
    main()
