<?php
require __DIR__ . '/../report.php';
$sample = json_decode(file_get_contents(__DIR__ . '/../docs/example.json'), true, 512, JSON_THROW_ON_ERROR);
$expected = $sample;
$expected['runtime'] = 'cli';
if (TrailPreflight\report($sample, $sample['target']) !== $expected) {
    throw new Exception('Unexpected CLI result');
}
foreach (['8', '', '8.x', '8.3beta', true] as $bad) {
    if (TrailPreflight\numeric_version($bad) !== null) {
        throw new Exception('Invalid target accepted');
    }
}
if (TrailPreflight\numeric_version('8.10') <= TrailPreflight\numeric_version('8.9.99')) {
    throw new Exception('Version ordering failed');
}
