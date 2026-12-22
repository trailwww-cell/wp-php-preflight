"""Smoke-test the built ZIP on a disposable WordPress installation with Docker."""
import json
import shutil
import subprocess
import sys
import time
import uuid
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import sync_playwright

from browser import download

ROOT = Path(__file__).resolve().parents[1]


sys.path.insert(0, str(ROOT / "tools"))
from validate_report import validate


def docker(*args, expected=0):
    run = subprocess.run(["docker", *args], capture_output=True, text=True, timeout=180)
    if run.returncode != expected:
        raise RuntimeError(f"expected {expected}, got {run.returncode}: {run.stderr}")
    return run.stdout.strip()


def main():
    network = "preflight-" + uuid.uuid4().hex[:12]
    env = ["-e", "WORDPRESS_DB_HOST=db", "-e", "WORDPRESS_DB_USER=root",
           "-e", "WORDPRESS_DB_PASSWORD="]
    with ExitStack() as cleanup:
        directory = Path(cleanup.enter_context(TemporaryDirectory()))
        with ZipFile(ROOT / "dist/wp-php-preflight.zip") as package:
            package.extractall(directory)
        docker("network", "create", "--internal", network)
        cleanup.callback(docker, "network", "rm", network)

        def start(*args):
            cid = docker("run", "-d", "--network", network, *args)
            cleanup.callback(docker, "rm", "-fv", cid)
            return cid

        db = start("--network-alias", "db", "-e", "MARIADB_ALLOW_EMPTY_ROOT_PASSWORD=yes",
                   "-e", "MARIADB_DATABASE=wordpress", "mariadb:11.4")
        path = directory / "wp-php-preflight"
        site = start(*env, "-v", f"{path}:/var/www/html/wp-content/plugins/wp-php-preflight:ro",
                     "wordpress:php8.3-apache")

        wp_command = ("run", "--rm", "--network", network, "--volumes-from", site,
                      "--user", "33:33", *env, "wordpress:cli", "wp")

        def wp(*args, expected=0):
            return docker(*wp_command, *args, expected=expected)

        def run_wrapper(target, url):
            return subprocess.run(
                [sys.executable, "-c",
                 "import sys, check; sys.exit(check.check('/var/www/html', sys.argv[1], sys.argv[3:], url=sys.argv[2]))",
                 target, url, "docker", *wp_command],
                cwd=ROOT / "tools", timeout=180, capture_output=True,
            )

        for _ in range(60):
            try:
                docker("exec", db, "healthcheck.sh", "--connect", "--innodb_initialized")
                docker("exec", site, "test", "-s", "/var/www/html/wp-config.php")
                break
            except RuntimeError:
                time.sleep(1)
        else:
            raise RuntimeError("WordPress or database not ready")

        wp("core", "install", "--url=http://localhost", "--title=Sample",
           "--admin_user=fixture", "--admin_email=fixture@example.invalid", "--skip-email")
        wp("plugin", "activate", "wp-php-preflight")
        wp("user", "create", "editor_fixture", "editor@example.invalid", "--role=editor")
        docker("cp", str(ROOT / "tests/dashboard.php"), site + ":/tmp/dashboard.php")
        for login, allowed in [("editor_fixture", False), ("fixture", True)]:
            state = json.loads(docker("exec", site, "php", "/tmp/dashboard.php", login))
            assert state["before"] is False
            for key in ("registered", "root", "script", "style"):
                assert state[key] is allowed, (login, key)
            if not allowed:
                assert not state["inline"]
                continue
            inline, = state["inline"]
            prefix = "window.wppfSnapshot = "
            assert inline.startswith(prefix) and inline.endswith(";")
            snapshot = json.loads(inline[len(prefix):-1])
            assert any(x["name"] == "WP PHP Preflight" for x in snapshot["items"])
            assert {x["type"] for x in snapshot["items"]} >= {"core", "plugin", "theme"}
        print("Dashboard hooks and editor/admin asset visibility passed")
        command = ("php-preflight", "check")
        help_text = wp("help", *command)
        assert "--target=<version>" in help_text and "Exit 2" in help_text, help_text[:600]
        assert not wp(*command, "--target=invalid", expected=1)
        assert not wp(*command, expected=1)
        pw = cleanup.enter_context(sync_playwright())
        browser = pw.chromium.launch(executable_path=shutil.which("google-chrome"))
        cleanup.callback(browser.close)
        page = browser.new_page(offline=True)
        for target, code in [("8.5", 0), ("7.0", 2), ("8.5", 3), ("7.0.1", 2)]:
            if code == 3:
                mu = "/var/www/html/wp-content/mu-plugins"
                docker("exec", site, "mkdir", "-p", mu)
                docker("exec", site, "sh", "-c",
                       f"echo '<?php /* Plugin Name: Fixture */' > {mu}/fixture.php")
            if code == 3:
                # Refresh the web inventory after the must-use plugin appears.
                state = json.loads(docker("exec", site, "php", "/tmp/dashboard.php", "fixture"))
                inline, = state["inline"]
            page.goto("about:blank")
            page.set_content('<div id="wppf"></div>')
            page.add_script_tag(content=inline)
            page.add_script_tag(path=str(path / "assets/app.js"))
            page.locator(".actions label input").fill(target)
            web = download(page, "Export JSON")
            assert validate(web, target, "web", path / "docs/report.schema.json") == code
            args = (*command, "--target=" + target)
            result = json.loads(wp(*args, "--strict", expected=code))
            # Run the agent wrapper against the same installation and compare its reduced output.
            wrapper = run_wrapper(target, "http://localhost")
            assert wrapper.returncode == code, wrapper.stderr
            assert json.loads(wrapper.stdout) == {key: result[key] for key in ("runtime", "target", "summary")}
            if code == 0:
                # Dashboard access is role-gated. WP-CLI relies on authorized shell access.
                scoped = wp("--url=http://localhost", "--user=editor_fixture", *args)
                assert json.loads(scoped) == result
                assert "http://localhost" not in scoped
            assert json.loads(wp(*args)) == result
            assert json.loads(wp(*args, "--no-strict")) == result
            assert web["items"] == result["items"]
            assert web["summary"] == result["summary"]
            assert result["target"] == target and result["runtime"] == "cli"
            assert validate(result, target, "cli", path / "docs/report.schema.json") == code
            assert any(x["name"] == "WP PHP Preflight" for x in result["items"])
            assert sum(result["summary"].values()) == len(result["items"])
            if target == "7.0.1":
                # Keep the MU fixture installed. Blockers take priority over missing metadata.
                assert result["summary"]["below_minimum"] and result["summary"]["unknown"]
            if code == 3:
                assert any(x["type"] == "mu" and x["status"] == "unknown" for x in result["items"])
        print("WP-CLI JSON and exit codes 0, 1, 2, 3 passed")

        # A readme alone is not a PHP declaration in WordPress plugin metadata.
        fixture = "/var/www/html/wp-content/plugins/readme-only"
        docker("exec", site, "mkdir", "-p", fixture)
        docker("exec", site, "sh", "-c",
               f"echo '<?php /* Plugin Name: Readme Only */' > {fixture}/readme-only.php && "
               f"echo 'Requires PHP: 9.9' > {fixture}/readme.txt")
        before = json.loads(wp(*command, "--target=8.5"))
        assert not any(item["name"] == "Readme Only" for item in before["items"])
        wp("plugin", "activate", "readme-only")
        after = json.loads(wp(*command, "--target=8.5", "--strict", expected=3))
        item, = [entry for entry in after["items"] if entry["name"] == "Readme Only"]
        assert item["minimum"] == "" and item["status"] == "unknown"
        assert after["summary"]["unknown"] == before["summary"]["unknown"] + 1
        print("Inactive plugin excluded and readme-only minimum reported as unknown after activation")

        # The plugin is site-active on the main site. An ignored --url would
        # incorrectly return its result for the inactive second site.
        wp("core", "multisite-convert", "--skip-config")
        config = ("define('MULTISITE',true);define('SUBDOMAIN_INSTALL',false);"
                  "define('DOMAIN_CURRENT_SITE','localhost');define('PATH_CURRENT_SITE','/');"
                  "define('SITE_ID_CURRENT_SITE',1);define('BLOG_ID_CURRENT_SITE',1);")
        wp_command = (*wp_command[:-2], "-e", "WORDPRESS_CONFIG_EXTRA=" + config, *wp_command[-2:])
        wp("site", "create", "--slug=second", "--email=fixture@example.invalid")
        second = "http://localhost/second/"
        main_result = run_wrapper("7.0", "http://localhost/")
        assert main_result.returncode == 2, main_result.stderr
        inactive = run_wrapper("7.0", second)
        assert inactive.returncode == 1 and not inactive.stdout, inactive.stderr
        wp("plugin", "activate", "wp-php-preflight", "--url=" + second)
        active = run_wrapper("7.0", second)
        assert active.returncode == 2 and json.loads(active.stdout)["summary"]["below_minimum"] > 0, active.stderr
        assert b"localhost" not in active.stdout
        print("Multisite wrapper selected the requested site before and after activation")


if __name__ == "__main__":
    main()
