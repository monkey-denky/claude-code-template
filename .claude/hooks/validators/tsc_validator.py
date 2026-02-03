#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""
TypeScript Type Checker Validator for Claude Code PostToolUse Hook

Runs `npx tsc --noEmit` to type check TypeScript files after Write/Edit operations.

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
LOG_FILE = SCRIPT_DIR / "tsc_validator.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[logging.FileHandler(LOG_FILE, mode='a')]
)
logger = logging.getLogger(__name__)

# TypeScript file extensions
TS_EXTENSIONS = (".ts", ".tsx", ".mts", ".cts")


def find_project_root(file_path: str) -> Path | None:
    """Find the nearest directory containing tsconfig.json"""
    current = Path(file_path).parent
    while current != current.parent:
        if (current / "tsconfig.json").exists():
            return current
        current = current.parent
    return None


def main():
    logger.info("=" * 50)
    logger.info("TSC VALIDATOR POSTTOOLUSE HOOK TRIGGERED")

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

    # Only run for TypeScript files
    if not file_path.endswith(TS_EXTENSIONS):
        logger.info("Skipping non-TypeScript file")
        print(json.dumps({}))
        return

    # Find project root with tsconfig.json
    project_root = find_project_root(file_path)
    if not project_root:
        logger.info("No tsconfig.json found, skipping type check")
        print(json.dumps({}))
        return

    logger.info(f"Project root: {project_root}")
    logger.info(f"Running: npx tsc --noEmit")

    try:
        result = subprocess.run(
            ["npx", "tsc", "--noEmit"],
            capture_output=True,
            text=True,
            timeout=120,
            cwd=project_root
        )

        stdout = result.stdout.strip()
        stderr = result.stderr.strip()

        if stdout:
            for line in stdout.split('\n')[:20]:  # Limit log lines
                logger.info(f"  {line}")

        if result.returncode == 0:
            logger.info("RESULT: PASS - Type check successful")
            print(json.dumps({}))
        else:
            logger.info(f"RESULT: BLOCK (exit code {result.returncode})")
            if stderr:
                for line in stderr.split('\n')[:10]:
                    logger.info(f"  stderr: {line}")
            error_output = stdout or stderr or "Type check failed"
            print(json.dumps({
                "decision": "block",
                "reason": f"TypeScript type check failed:\n{error_output[:500]}"
            }))

    except subprocess.TimeoutExpired:
        logger.info("RESULT: BLOCK (timeout)")
        print(json.dumps({
            "decision": "block",
            "reason": "Type check timed out after 120 seconds"
        }))
    except FileNotFoundError:
        logger.info("RESULT: PASS (npx/tsc not found, skipping)")
        print(json.dumps({}))


if __name__ == "__main__":
    main()
