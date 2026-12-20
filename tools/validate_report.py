"""Check an exported report locally. No WordPress credentials or runtime required."""
import argparse
import json
import re
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

from jsonschema import Draft202012Validator, ValidationError

SCHEMA = Path(__file__).resolve().parents[1] / "docs/report.schema.json"


def version(text):
    if not re.fullmatch(r"[0-9]{1,3}\.[0-9]{1,3}(?:\.[0-9]{1,3})?", text):
        return None
    parts = list(map(int, text.split(".")))
    return tuple((parts + [0])[:3])


def validate(report, target, runtime, schema=SCHEMA):
    contract = json.loads(schema.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(contract)
    Draft202012Validator(contract).validate(report)
    requested = version(target)
    if requested is None or version(report["target"]) != requested:
        raise ValueError("target mismatch")
    if report["runtime"] != runtime:
        raise ValueError("runtime mismatch")
    if sum(item["type"] == "core" for item in report["items"]) != 1:
        raise ValueError("expected exactly one WordPress core entry")
    counts = dict.fromkeys(report["summary"], 0)
    for item in report["items"]:
        minimum = version(item["minimum"])
        if minimum is None:
            status = "unknown"
        elif minimum > requested:
            status = "below_minimum"
        else:
            status = "meets_minimum"
        if item["status"] != status:
            raise ValueError("inconsistent item status")
        counts[status] += 1
    if counts != report["summary"]:
        raise ValueError("inconsistent summary")
    return 2 if counts["below_minimum"] else 3 if counts["unknown"] else 0


def whole_number(token):
    # The only numbers in this format are the schema version and item counts.
    value = Decimal(token)
    if value != value.to_integral_value() or not 0 <= value <= sys.maxsize:
        raise ValueError("invalid report number")
    return int(value)


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", required=True, choices=["web", "cli", "demo"])
    parser.add_argument("--target", required=True)
    parser.add_argument("file", help="JSON file or - for stdin")
    try:
        args = parser.parse_args()
    except SystemExit as exc:
        return 1 if exc.code else 0
    try:
        raw = sys.stdin.buffer.read() if args.file == "-" else Path(args.file).read_bytes()
        data = json.loads(raw, object_pairs_hook=unique_keys, parse_float=whole_number)
        code = validate(data, args.target, args.runtime)
    except (OSError, ValueError, InvalidOperation, ValidationError, RecursionError):
        print("Invalid report, inconsistent results or unexpected target/runtime.", file=sys.stderr)
        return 1
    print(json.dumps({"runtime": data["runtime"], "target": data["target"], "summary": data["summary"]}))
    return code


if __name__ == "__main__":
    sys.exit(main())
