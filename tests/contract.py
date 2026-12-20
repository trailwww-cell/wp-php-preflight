import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sample = json.loads((ROOT / "docs/example.json").read_text(encoding="utf-8"))


def check(report, expected, runtime="demo", target="8.3"):
    raw = report if isinstance(report, str) else json.dumps(report)
    run = subprocess.run(
        [sys.executable, str(ROOT / "tools/validate_report.py"), "--runtime", runtime,
         "--target", target, "-"], input=raw.encode(), capture_output=True
    )
    assert run.returncode == expected, run.stderr
    if expected == 1:
        assert not run.stdout and b"Invalid report" in run.stderr
    else:
        assert json.loads(run.stdout)["summary"] == report["summary"]


check(sample, 2, target="8.3.0")
check(sample, 1, runtime="web")
check(sample, 1, target="8.4")
check({**sample, "schema_version": 2}, 1)
check({**sample, "summary": {**sample["summary"], "unknown": 9}}, 1)
check({**sample, "items": [{**sample["items"][0], "status": "unknown"}]}, 1)
check('{"runtime":"web",' + json.dumps(sample)[1:], 1)
check("noise" + json.dumps(sample), 1)
check({**sample, "items": [{**sample["items"][0], "minimum": "9.0"}, *sample["items"][1:]]}, 1)
check({**sample, "runtime": "web"}, 2, runtime="web")
