import subprocess
import sys
from pathlib import Path
from validate_report import version


def check(site, target, wp=("wp",)):
    command = [*wp, "--path=" + site, "php-preflight", "check", "--target=" + target, "--strict"]
    try:
        report = subprocess.run(command, stdout=subprocess.PIPE)
    except OSError:
        sys.exit("Cannot start WP-CLI. Check that wp is on PATH.")
    if report.returncode not in (0, 2, 3):
        return 1
    verified = subprocess.run(
        [sys.executable, str(Path(__file__).resolve().with_name("validate_report.py")), "--runtime", "cli", "--target", target, "-"],
        input=report.stdout, stdout=subprocess.PIPE,
    )
    if verified.returncode != report.returncode or not verified.stdout.strip():
        print("Strict status and report could not be verified.", file=sys.stderr)
        return 1
    sys.stdout.buffer.write(verified.stdout)
    return verified.returncode


if __name__ == "__main__":
    if len(sys.argv) != 3 or not Path(sys.argv[1]).is_absolute() or not version(sys.argv[2]):
        sys.exit("Usage: python tools/check.py ABSOLUTE_WORDPRESS_PATH PHP_VERSION")
    site, target = sys.argv[1:]
    sys.exit(check(site, target))
