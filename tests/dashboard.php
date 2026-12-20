<?php
// Run only inside the disposable WordPress fixture, outside its web root.
if (PHP_SAPI !== 'cli' || !isset($argv[1])) {
    exit(1);
}
define('WP_ADMIN', true);
$_SERVER['HTTP_HOST'] = 'localhost';
require '/var/www/html/wp-load.php';
require_once ABSPATH . 'wp-admin/includes/admin.php';

$user = get_user_by('login', $argv[1]);
if (!$user) {
    throw new RuntimeException('Fixture user missing');
}
wp_set_current_user($user->ID);
$GLOBALS['admin_page_hooks']['tools.php'] = 'tools';
do_action('admin_menu', '');
$page = get_plugin_page_hookname('wp-php-preflight', 'tools.php');
$registered = has_action($page);
$before = wp_script_is('wppf') || wp_style_is('wppf');
do_action('load-' . $page);
ob_start();
do_action($page);
$html = ob_get_clean();
echo wp_json_encode([
    'registered' => $registered,
    'before' => $before,
    'script' => wp_script_is('wppf'),
    'style' => wp_style_is('wppf'),
    'root' => strpos($html, 'id="wppf"') !== false,
    'inline' => wp_scripts()->get_data('wppf', 'before') ?: [],
]);
