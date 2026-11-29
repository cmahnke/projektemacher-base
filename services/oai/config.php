<?php
/**
 * Configuration for the OAI-PMH 2.0 endpoint.
 *
 * Every value can be overridden through an environment variable, which
 * keeps deployments identical across hosts and makes local testing
 * possible without editing this file:
 *
 *   OAI_DATA_URL        where to pull the JSON snapshot from
 *                       (default: https://projektemacher.org/oai/oai.json)
 *   OAI_CACHE_SECONDS   how long a cached snapshot is reused
 *                       (default: 300)
 *   OAI_PAGE_SIZE       records per response page (resumptionToken
 *                       pagination), default: 100
 *   OAI_DATA_DIR        local cache directory (default: ./data)
 *   OAI_STYLESHEET      stylesheet advertised via the xml-stylesheet
 *                       processing instruction (default: oai2.xsl);
 *                       empty string disables it. Browser-only — the
 *                       XML payload itself never changes.
 */

declare(strict_types=1);

/** Returns the environment value if set, falls back to the default. */
function oaiConfigValue(string $envVar, mixed $default): mixed
{
    $value = getenv($envVar);
    if ($value === false || $value === '') {
        return $default;
    }
    return $value;
}

return [
    'dataUrl' => (string) oaiConfigValue(
        'OAI_DATA_URL',
        'https://projektemacher.org/oai/oai.json'
    ),
    'dataDir' => (string) oaiConfigValue('OAI_DATA_DIR', __DIR__ . '/data'),
    'cacheSeconds' => (int) oaiConfigValue('OAI_CACHE_SECONDS', 300),
    'pageSize' => max(1, (int) oaiConfigValue('OAI_PAGE_SIZE', 100)),
    // Browser-only stylesheet PI value. oaiConfigValue() falls back on
    // empty strings, so a plain env default cannot disable it — treat a
    // getenv() value of exactly 'none' (any case) as off, else fall back.
    'stylesheet' => (static function (): string {
        $value = getenv('OAI_STYLESHEET');
        if ($value === false || $value === '') {
            return 'oai2.xsl';
        }
        return strtolower(trim($value)) === 'none' ? '' : $value;
    })(),
];
