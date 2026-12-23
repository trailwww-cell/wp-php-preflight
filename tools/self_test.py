"""Verify the bundled demo offline without invoking WP-CLI or reading site data."""
import json
import subprocess
import sys
from pathlib import Path


def main():
    if len(sys.argv) != 1:
        sys.exit("Usage: python tools/self_test.py")
    root = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        [sys.executable, "tools/validate_report.py", "--runtime", "demo",
         "--target", "8.3", "docs/example.json"],
        cwd=root, stdout=subprocess.PIPE,
    )
    expected = {
        "runtime": "demo",
        "target": "8.3",
        "summary": {"below_minimum": 1, "unknown": 1, "meets_minimum": 2},
    }
    try:
        if result.returncode == 2 and json.loads(result.stdout) == expected:
            print("Demo passed. No WordPress site was checked.")
            return
    except ValueError:
        pass
    sys.exit("Offline demo failed. Check the installation and bundled example.")


if __name__ == "__main__":
    main()
