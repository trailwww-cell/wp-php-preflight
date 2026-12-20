<?php
namespace TrailPreflight;

function numeric_version($value) {
    if (!is_string($value) || !preg_match('/^\d{1,3}\.\d{1,3}(?:\.\d{1,3})?$/D', $value)) {
        return null;
    }
    $parts = explode('.', $value);
    return (int) $parts[0] * 1000000 + (int) $parts[1] * 1000 + (int) ($parts[2] ?? 0);
}

function report(array $data, $target) {
    $number = numeric_version($target);
    if ($number === null) {
        throw new \InvalidArgumentException('Use --target=8.3 or --target=8.3.12.');
    }
    $counts = ['below_minimum' => 0, 'unknown' => 0, 'meets_minimum' => 0];
    $items = [];
    foreach ($data['items'] as $item) {
        $required = numeric_version($item['minimum']);
        $result = $required === null ? 'unknown' : ($required > $number ? 'below_minimum' : 'meets_minimum');
        $counts[$result]++;
        $item['status'] = $result;
        $items[] = $item;
    }
    return [
        'schema_version' => 1,
        'scope' => 'declared_php_minimums',
        'runtime' => 'cli',
        'php' => $data['php'],
        'target' => $target,
        'summary' => $counts,
        'items' => $items,
    ];
}
