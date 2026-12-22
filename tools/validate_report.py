"""Check an exported report locally. No WordPress credentials or runtime required."""
import argparse
import json
import re
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

SCHEMA = Path(__file__).resolve().parents[1] / "docs/report.schema.json"


MISSING_JSONSCHEMA = ("Missing jsonschema. In this Python environment run "
                      "python -m pip install jsonschema==4.26.0")


class ReportMismatch(ValueError):
    """Only fixed messages may reach stderr. Never include report contents."""


def version(text):
    if not re.fullmatch(r"[0-9]{1,3}\.[0-9]{1,3}(?:\.[0-9]{1,3})?", text):
        return None
    parts = list(map(int, text.split(".")))
    return tuple((parts + [0])[:3])


def validate(report, target, runtime, schema=SCHEMA):
    from jsonschema import Draft202012Validator

    contract = json.loads(schema.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(contract)
    Draft202012Validator(contract).validate(report)
    requested = version(target)
    if requested is None or version(report["target"]) != requested:
        raise ReportMismatch("target mismatch")
    if report["runtime"] != runtime:
        raise ReportMismatch("runtime mismatch")
    if sum(item["type"] == "core" for item in report["items"]) != 1:
        raise ReportMismatch("expected exactly one WordPress core entry")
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
            raise ReportMismatch("inconsistent item status")
        counts[status] += 1
    if counts != report["summary"]:
        raise ReportMismatch("inconsistent summary")
    return 2 if counts["below_minimum"] else 3 if counts["unknown"] else 0


def whole_number(token):
    # The only numbers in this format are the schema version and item counts.
    value = Decimal(token)
    if value != value.to_integral_value() or not 0 <= value <= sys.maxsize:
        raise ReportMismatch("invalid report number")
    return int(value)


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ReportMismatch("duplicate key")
        # json.loads accepts lone surrogate escapes that PHP cannot decode.
        key.encode("utf-8")
        if isinstance(value, str):
            value.encode("utf-8")
        result[key] = value
    return result


class ExpectedValue(argparse.Action):
    """Reject conflicting expectations before reading the report."""

    def __call__(self, parser, namespace, values, option_string=None):
        previous = getattr(namespace, self.dest)
        if previous is not None and previous != values:
            if self.dest == "target" and version(previous) is not None and version(previous) == version(values):
                return
            raise argparse.ArgumentError(self, "conflicting values")
        setattr(namespace, self.dest, values)


def main():
    parser = argparse.ArgumentParser(
        # An input path like "--h" must not turn a validation into a successful help request.
        allow_abbrev=False,
        add_help=len(sys.argv) == 2 and sys.argv[1] in ("-h", "--help"),
        description=__doc__,
        epilog="Exit codes: 0 declared minimums met, 1 invalid input, "
               "2 below minimum, 3 unknown minimums without blockers. "
               "Example (returns 2): python tools/validate_report.py "
               "--runtime demo --target 8.3 docs/example.json. See tools/README.md for a tested Python example.",
    )
    parser.add_argument("--runtime", required=True, action=ExpectedValue, choices=["web", "cli", "demo"],
                        help="Expected source: dashboard (web), WP-CLI (cli), or sample (demo)")
    parser.add_argument("--target", required=True, action=ExpectedValue,
                        help="Expected PHP version, e.g. 8.3 or 8.3.12")
    parser.add_argument("file", help="JSON file or - for stdin")
    try:
        args = parser.parse_args()
        if version(args.target) is None:
            parser.error("--target requires a PHP version such as 8.3 or 8.3.12")
    except SystemExit as exc:
        return 1 if exc.code else 0
    try:
        from jsonschema import SchemaError, ValidationError
    except ModuleNotFoundError as exc:
        if exc.name != "jsonschema":
            raise
        print(MISSING_JSONSCHEMA, file=sys.stderr)
        return 1
    try:
        raw = sys.stdin.buffer.read() if args.file == "-" else Path(args.file).read_bytes()
    except OSError:
        print("Invalid report: cannot read input.", file=sys.stderr)
        return 1
    try:
        data = json.loads(raw, object_pairs_hook=unique_keys, parse_float=whole_number)
    except ReportMismatch as exc:
        print(f"Invalid report: {exc}.", file=sys.stderr)
        return 1
    except (ValueError, InvalidOperation, RecursionError):
        print("Invalid report: cannot decode JSON.", file=sys.stderr)
        return 1
    try:
        code = validate(data, args.target, args.runtime)
    except ReportMismatch as exc:
        print(f"Invalid report: {exc}.", file=sys.stderr)
        return 1
    except ValidationError:
        print("Invalid report: schema mismatch.", file=sys.stderr)
        return 1
    except (OSError, ValueError, RecursionError, SchemaError):
        print("Invalid report: cannot load report schema.", file=sys.stderr)
        return 1
    print(json.dumps({"runtime": data["runtime"], "target": data["target"], "summary": data["summary"]}))
    return code


if __name__ == "__main__":
    sys.exit(main())
