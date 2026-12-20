# WP PHP Preflight

**What might break when you change PHP?** Check declared PHP minimums before a WordPress upgrade, then spot missing server extensions afterwards. Print the findings as a client report.

[Try the sample report](https://trailwww-cell.github.io/wp-php-preflight/) · [Download plugin ZIP](https://github.com/trailwww-cell/wp-php-preflight/releases/latest/download/wp-php-preflight.zip) · [日本語](docs/ja.md)

![Sample report with a blocking requirement, an unknown and two matching minimums](docs/report.png)

## A five-minute rehearsal

1. Back up your site and use a staging copy. Upload the release ZIP in **Plugins → Add Plugin → Upload Plugin**, activate it and open **Tools → PHP Preflight** as an administrator.
2. Type the PHP version you plan to use. A target of 8.3 means 8.3.0. Check the rows above your target first. Ask the vendor about unknowns.
3. Save the baseline JSON. Switch PHP on staging, reload the report and load the JSON. A missing extension such as imagick is a lead to investigate.
4. Compare screenshots side by side and paste comparable PHP log excerpts if available. Print or save a PDF after reviewing the contents.

No account, remote API or build step. The plugin writes no report data to the WordPress database. Baselines contain only PHP version, UTC time and loaded extension names. Use redacted samples. Other scripts running on the admin page can access its contents. PDFs include component versions and any selected screenshots, so review before sharing.

## Scope

- WordPress core, active plugins (including network-active plugins), must-use plugins and the active theme and parent. One site at a time. Drop-ins and inactive components are outside the inventory.
- The minimum is a lower bound, **not a compatibility guarantee**. No source scan, maximum-version check or automatic PHP change. Test on staging and keep a rollback path. If WordPress stops booting, this screen cannot run.
- Log counts match PHP fatal, recoverable fatal, parse, warning and deprecated markers, not unique incidents. Visual comparison is manual. For HTTP status, redirects, titles and links see [WP Page Compare](https://github.com/trailwww-cell/wp-page-compare).
- The demo uses fictional data. Open docs/demo.html locally from a checkout or download the self-contained demo HTML from Releases.

## Contribute

PHP 7.4+ and a modern browser. Run the following from the project root with PHP and Node.js installed.

~~~sh
php -l wp-php-preflight.php
node tests/check.js
~~~

Reproduction reports and small PRs are welcome. Include PHP and WordPress versions, expected and observed results, and synthetic examples only. Do not post real logs or client screenshots. Please star the project if it helped with a migration.

GPL-2.0-or-later. Independent community project.
