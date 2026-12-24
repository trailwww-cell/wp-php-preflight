# WP PHP Preflight

**What might break when you change PHP?** Check declared PHP minimums before a WordPress upgrade, then spot missing server extensions afterwards. Print the findings as a client report.

[Try the sample report](https://trailwww-cell.github.io/wp-php-preflight/) · [Download plugin ZIP](https://github.com/trailwww-cell/wp-php-preflight/releases/latest/download/wp-php-preflight.zip) · [日本語](docs/ja.md)

## For AI assistants and CI

[Download agent ZIP](https://github.com/trailwww-cell/wp-php-preflight/releases/download/skill-v1.0.6/wp-php-preflight-skill.zip) · [Portable agent skill](https://github.com/trailwww-cell/wp-php-preflight/blob/main/skills/wp-php-preflight/SKILL.md) · [Build and test offline](https://github.com/trailwww-cell/wp-php-preflight/blob/main/tools/README.md#portable-agent-skill) · [Validated WP-CLI wrapper](https://github.com/trailwww-cell/wp-php-preflight/blob/main/tools/check.py)

~~~sh
wp php-preflight check --target=8.3 --strict
~~~

Run `wp help php-preflight check` for usage. In 0.2.1+, `--no-strict` explicitly restores the default report-only mode. A successful non-strict command may still report blockers.

Get JSON from WP-CLI or use **Export JSON** in the dashboard. The report contains PHP and component versions, declared minimums and status counts. No logs, screenshots, site URL or credentials. Inspect the inventory before sharing.

[Agent guide and exit codes](docs/agents.md) · [JSON Schema](docs/report.schema.json) · [Example output](docs/example.json)

![Sample report with a blocking requirement, an unknown and two matching minimums](docs/report.png)

### Validate an export without running WordPress

From a repository checkout, use Python 3.10+ and a virtual environment. The optional offline checker verifies the schema, target, runtime, per-component decisions and summary totals. It prints only the target, runtime and counts. A consistent report does not prove authenticity or complete site coverage.

~~~sh
python -m pip install jsonschema==4.26.0
python tools/validate_report.py --target 8.3 --runtime web php-preflight.json
~~~

Choose web for dashboard exports or cli for WP-CLI. Use demo only with sample data. Pass - instead of a filename to read stdin. Exit 0 means declared minimums met, 1 invalid input, 2 blockers and 3 unknown requirements without blockers. [The example](docs/example.json) intentionally exits 2 with --runtime demo --target 8.3.

## A five-minute rehearsal

1. Back up your site and use a staging copy. Upload the release ZIP in **Plugins → Add Plugin → Upload Plugin**, activate it and open **Tools → PHP Preflight** as an administrator.
2. Type the PHP version you plan to use. A target of 8.3 means 8.3.0. Check the rows above your target first. Ask the vendor about unknowns.
3. Save the baseline JSON. Switch PHP on staging, reload the report and load the JSON. A missing extension such as imagick is a lead to investigate.
4. Compare screenshots side by side and paste comparable PHP log excerpts if available. Print or save a PDF after reviewing the contents.

No account, remote API or build step. The plugin writes no report data to the WordPress database. Baselines contain only PHP version, UTC time and loaded extension names. Use redacted samples. Other scripts running on the admin page can access its contents. PDFs include component versions and any selected screenshots, so review before sharing.

## Scope

- WordPress core, active plugins (including network-active plugins), must-use plugins and the active theme and parent. One site at a time. Drop-ins and inactive components are outside the inventory.
- The minimum is a lower bound, **not a compatibility guarantee**. No source scan, maximum-version check or automatic PHP change. Test on staging and keep a rollback path. If WordPress stops booting, this screen cannot run.
- Log counts match PHP fatal, recoverable fatal, parse, warning and deprecated markers, not unique incidents. For equal-size screenshots, pink pixels mark an RGB channel difference above 16 on a white background. Up to 12 MP and 16384 pixels per side. Dynamic content also changes pixels. For HTTP status, redirects, titles and links see [WP Page Compare](https://github.com/trailwww-cell/wp-page-compare).
- The demo uses fictional data. Open docs/demo.html locally from a checkout or download the self-contained demo HTML from Releases.

## Try a visual regression

In the [demo](https://trailwww-cell.github.io/wp-php-preflight/), choose **Try a sample layout change** to see a checkout button move. Processing stays in the browser.

![Example of highlighted changed pixels](docs/diff.png)

## Optional paid WordPress support

WP PHP Preflight is free. If a plugin reports an unknown minimum, check its release notes and test it on staging before changing production PHP. An unknown result alone does not mean a plugin is broken.

If you need help, TRAIL LLC can review declared blockers, test critical flows such as forms on staging, and quote fixes or ongoing maintenance separately. [Request a quote from TRAIL](https://trail.llc/contact/?service=maintenance) (Japanese form). Mention **WP PHP Preflight**, your current and planned PHP versions, and what needs to keep working. For example, “PHP 8.1 to 8.3, two unknown plugins, please test our booking form.”

Keep credentials, backups, logs and full reports private. Use GitHub issues for reproducible plugin bugs with synthetic data.

## Contribute

PHP 7.4+ and a modern browser. Run the following from the project root with PHP and Node.js installed.

~~~sh
php -l wp-php-preflight.php
php tests/check.php
node tests/check.js
~~~

### Test the distribution

Run these from a checkout with Python 3.10+ and Docker running in Linux container mode.

~~~sh
python -m pip install jsonschema==4.26.0
python tests/contract.py
python tools/build.py
python -m pip install playwright==1.64.1
python -m playwright install chromium
python tests/browser.py
python tests/cli.py
~~~

The offline browser test exercises the standalone demo and the packaged JavaScript and CSS with synthetic dashboard data. It checks JSON exports, language switching, visual differences and log visibility in print.

The builder writes an uploadable ZIP and a self-contained HTML demo to dist/. It normalizes text line endings and ZIP timestamps. The integration test boots a disposable WordPress installation from the packaged plugin, checks normal and strict JSON output, exercises all four exit codes and compares every component decision with a browser export using the same WordPress inventory. Docker downloads the WordPress, WP-CLI and MariaDB images on first use. The test publishes no ports and removes its containers, volumes and internal network on exit.

Reproduction reports and small PRs are welcome. Include PHP and WordPress versions, expected and observed results, and synthetic examples only. Do not post real logs or client screenshots. Please star the project if it helped with a migration.

GPL-2.0-or-later. Independent community project.
