<?php
/**
 * Plugin Name: WP PHP Preflight
 * Description: Check PHP requirements and compare WordPress environments before and after migration.
 * Version: 0.2.1
 * Requires PHP: 7.4
 * License: GPL-2.0-or-later
 */
namespace TrailPreflight;

defined('ABSPATH') || exit;

function snapshot() {
    global $wp_version, $required_php_version;
    $items = [];
    $add = static function ($type, $name, $version, $minimum) use (&$items) {
        $items[] = [
            'type' => $type,
            'name' => wp_strip_all_tags((string) $name),
            'version' => (string) $version,
            'minimum' => trim((string) $minimum),
        ];
    };
    $add('core', 'WordPress', $wp_version, $required_php_version ?? '');
    require_once ABSPATH . 'wp-admin/includes/plugin.php';
    foreach (get_plugins() as $file => $data) {
        if (is_plugin_active($file)) {
            $add('plugin', $data['Name'], $data['Version'], $data['RequiresPHP'] ?? '');
        }
    }
    foreach (get_mu_plugins() as $data) {
        $add('mu', $data['Name'], $data['Version'], $data['RequiresPHP'] ?? '');
    }
    $theme = wp_get_theme();
    foreach ([$theme, $theme->parent()] as $entry) {
        if ($entry) {
            $add('theme', $entry->get('Name'), $entry->get('Version'), $entry->get('RequiresPHP'));
        }
    }
    $extensions = get_loaded_extensions();
    sort($extensions, SORT_STRING);
    return [
        'php' => PHP_VERSION, 'date' => gmdate('Y-m-d H:i') . ' UTC',
        'items' => $items, 'extensions' => $extensions,
        'locale' => get_user_locale(),
    ];
}

add_action('admin_menu', static function () {
    $page = add_management_page('WP PHP Preflight', 'PHP Preflight', 'manage_options', 'wp-php-preflight', static function () {
        if (current_user_can('manage_options')) {
            echo '<div class="wrap"><div id="wppf"></div></div>';
        }
    });
    add_action('load-' . $page, static function () {
        if (!current_user_can('manage_options')) {
            return;
        }
        wp_enqueue_style('wppf', plugins_url('assets/style.css', __FILE__), [], '0.2.1');
        wp_enqueue_script('wppf', plugins_url('assets/app.js', __FILE__), [], '0.2.1', true);
        wp_add_inline_script('wppf', 'window.wppfSnapshot = ' . wp_json_encode(
            snapshot(), JSON_HEX_TAG | JSON_HEX_AMP | JSON_HEX_QUOT | JSON_HEX_APOS
        ) . ';', 'before');
    });
});

if (defined('WP_CLI') && WP_CLI) {
    require_once __DIR__ . '/report.php';

    \WP_CLI::add_command('php-preflight check', static function ($args, $options) {
        try {
            $result = report(snapshot(), $options['target'] ?? null);
        } catch (\InvalidArgumentException $e) {
            \WP_CLI::error($e->getMessage());
            return;
        }
        $json = wp_json_encode($result, JSON_UNESCAPED_SLASHES | JSON_INVALID_UTF8_SUBSTITUTE);
        if ($json === false) {
            \WP_CLI::error('Cannot encode report.');
            return;
        }
        \WP_CLI::line($json);
        if (!empty($options['strict'])) {
            if ($result['summary']['below_minimum']) {
                \WP_CLI::halt(2);
            }
            if ($result['summary']['unknown']) {
                \WP_CLI::halt(3);
            }
        }
    }, [
        'shortdesc' => 'Check declared PHP minimums and return JSON. No site changes.',
        'synopsis' => '--target=<version> [--strict]',
        'longdesc' => <<<'HELP'
## OPTIONS

--target=<version>
: PHP version to compare, such as 8.3 or 8.3.12. A missing patch means zero.

[--strict]
: Exit 2 for unmet minimums, 3 for unknowns alone, or 0 when all minimums are met.
  Without strict mode a completed report exits 0. Invalid input exits 1.

## EXAMPLES

    wp php-preflight check --target=8.3
    wp php-preflight check --target=8.3 --strict

Output is JSON. CLI PHP may differ from web PHP. Test runtime compatibility on staging.
HELP,
    ]);
}
