<?php
/**
 * Plugin Name: WP PHP Preflight
 * Description: Check PHP requirements and compare WordPress environments before and after migration.
 * Version: 0.1.0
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
        wp_enqueue_style('wppf', plugins_url('assets/style.css', __FILE__), [], '0.1.0');
        wp_enqueue_script('wppf', plugins_url('assets/app.js', __FILE__), [], '0.1.0', true);
        wp_add_inline_script('wppf', 'window.wppfSnapshot = ' . wp_json_encode(
            snapshot(), JSON_HEX_TAG | JSON_HEX_AMP | JSON_HEX_QUOT | JSON_HEX_APOS
        ) . ';', 'before');
    });
});
