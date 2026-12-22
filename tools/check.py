import re
import subprocess
import sys
from importlib.util import find_spec
from pathlib import Path
from urllib.parse import urlsplit
from validate_report import MISSING_JSONSCHEMA, version

USAGE = "Usage: python tools/check.py ABSOLUTE_WORDPRESS_PATH PHP_VERSION [--url=SITE_URL]"
HELP = USAGE + """

Example: python tools/check.py /srv/wordpress 8.3
Multisite: append --url=https://example.org/site/ for an authorized site.
The summary omits the site URL. Record the selected site separately.
Requires Python 3.10+, jsonschema, trusted WP-CLI and active WP PHP Preflight.
Use only on an authorized installation. WP-CLI loads site code.
Runs wp php-preflight check --strict and validates the report locally.
Only matching results print a JSON summary to stdout. Diagnostics go to stderr.

Exit codes for checks:
  0  All declared PHP minimums met. Test compatibility on staging.
  1  Invalid arguments, unavailable tools, failed check or inconsistent report.
  2  At least one declared minimum exceeds the target.
  3  Unknown minimums with no declared blocker."""


def valid_site_url(url):
    if any(ord(c) < 33 or c.isspace() or c in "\\?#" for c in url):
        return False
    try:
        parts = urlsplit(url)
        # urlsplit accepts empty DNS labels, which cannot select a site reliably.
        host = parts.hostname or ""
        # WP-CLI needs a literal site host. Encoded paths are still allowed.
        if "%" in host and ":" not in host:
            return False
        if re.search(r"%(?![0-9a-fA-F]{2})", parts.path):
            return False
        if not all(host.removesuffix(".").split(".")):
            return False
        return (parts.scheme in ("http", "https")
                and parts.username is None and parts.port != 0 and not parts.netloc.endswith(":"))
    except ValueError:
        return False


def check(site, target, wp=("wp",), *, url=None):
    # Avoid bootstrapping WordPress when local verification is unavailable.
    if find_spec("jsonschema") is None:
        print(MISSING_JSONSCHEMA, file=sys.stderr)
        return 1
    scope = ["--url=" + url] if url else []
    command = [*wp, "--path=" + site, *scope, "php-preflight", "check", "--target=" + target, "--strict"]
    try:
        report = subprocess.run(command, stdout=subprocess.PIPE)
    except OSError:
        sys.exit("Cannot start WP-CLI. Check that wp is on PATH.")
    if report.returncode not in (0, 2, 3):
        print(f"WP-CLI exited with status {report.returncode}. No verified report.", file=sys.stderr)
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
    if sys.argv[1:] in (["-h"], ["--help"]):
        print(HELP)
        sys.exit(0)
    if len(sys.argv) not in (3, 4) or not Path(sys.argv[1]).is_absolute() or not version(sys.argv[2]):
        sys.exit(USAGE)
    site, target = sys.argv[1:3]
    url = None
    if len(sys.argv) == 4:
        option, _, url = sys.argv[3].partition("=")
        if option != "--url" or not valid_site_url(url):
            sys.exit(USAGE)
    sys.exit(check(site, target, url=url))
