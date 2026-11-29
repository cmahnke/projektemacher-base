<?php
/**
 * Loads and validates the Hugo-generated JSON snapshot.
 *
 * The snapshot ('oai/oai.json', see 'layouts/home.oai-data.json') is
 * fetched over HTTP once per 'cacheSeconds' window and cached in
 * 'dataDir'. On fetch failure the last good cache is served; only when
 * no cache exists at all is an empty document used (the endpoint then
 * reports noRecordsMatch for everything, which is wrong-but-harmless
 * until the next successful pull).
 */

declare(strict_types=1);

/** Cache file path holding the last good snapshot. */
function oaiCachePath(array $config): string
{
    return $config['dataDir'] . '/oai-cache.json';
}

/**
 * Fetches the snapshot over HTTP. Returns the raw JSON string or null.
 */
function oaiFetchUrl(string $url): ?string
{
    $ctx = stream_context_create([
        'http' => [
            'method' => 'GET',
            'timeout' => 15,
            'ignore_errors' => false,
            'header' => "User-Agent: OAI-PMH endpoint\r\n",
        ],
    ]);
    $body = @file_get_contents($url, false, $ctx);
    if ($body === false || trim($body) === '') {
        return null;
    }
    // file_get_contents follows redirects but does not expose the
    // status; a non-JSON body is rejected by the caller.
    return $body;
}

/** Validates and normalizes a decoded snapshot; returns it or null.
 *
 * Records are whitelisted to the keys the OAI DC renderer knows how to
 * use: identifier/datestamp/setSpec (required), title/date/language/
 * type/landingURL (core DC), plus manifestURL/description/subjects/
 * coverage/rights/source (post-reuse DC, see render.php:oaiRenderRecord).
 * Subjects/coverage/relations are normalized to string slices so a
 * scalar value still validates.
 */
function oaiValidateData(mixed $decoded): ?array
{
    if (!is_array($decoded)) {
        return null;
    }
    if (!isset($decoded['repository'], $decoded['records']) || !is_array($decoded['records'])) {
        return null;
    }
    $readableKeys = [
        'identifier' => true, 'datestamp' => true, 'setSpec' => true,
        'title' => true, 'date' => true, 'language' => true,
        'type' => true, 'landingURL' => true, 'manifestURL' => true,
        'description' => true, 'subjects' => true, 'coverage' => true,
        'rights' => true, 'source' => true, 'relations' => true,
    ];
    foreach ($decoded['records'] as $i => $record) {
        if (!is_array($record)
            || !isset($record['identifier'], $record['datestamp'], $record['setSpec'])
        ) {
            return null;
        }
        foreach (array_keys($record) as $key) {
            unset($decoded['records'][$i][$key]);
            $decoded['records'][$i][$key] = $record[$key];
        }
        // Drop unknown keys, normalize list fields to string slices.
        foreach (array_keys($decoded['records'][$i]) as $key) {
            if (!isset($readableKeys[$key])) {
                unset($decoded['records'][$i][$key]);
            }
        }
        foreach (['subjects', 'coverage', 'relations'] as $listKey) {
            if (!isset($decoded['records'][$i][$listKey])) {
                continue;
            }
            $value = $decoded['records'][$i][$listKey];
            if (is_string($value)) {
                $decoded['records'][$i][$listKey] = [$value];
            } elseif (is_array($value)) {
                $decoded['records'][$i][$listKey] = array_values(array_map(
                    static fn(mixed $v): string => (string) $v,
                    $value
                ));
            } else {
                return null;
            }
        }
    }
    if (!isset($decoded['sets']) || !is_array($decoded['sets'])) {
        $decoded['sets'] = [];
    }
    return $decoded;
}

/** Decodes a raw snapshot string; returns validated data or null. */
function oaiDecode(string $raw): ?array
{
    $decoded = json_decode($raw, true);
    if ($decoded === null) {
        return null;
    }
    return oaiValidateData($decoded);
}

/**
 * Returns the repository data, pulling a fresh snapshot when the cache
 * is stale. Falls back to the last good cache on fetch failure.
 */
function oaiLoadData(array $config): array
{
    $cachePath = oaiCachePath($config);
    $stale = true;
    if (is_file($cachePath)) {
        $age = time() - (int) filemtime($cachePath);
        $stale = $age > $config['cacheSeconds'];
    }

    if ($stale) {
        $raw = oaiFetchUrl((string) $config['dataUrl']);
        $fresh = $raw !== null ? oaiDecode($raw) : null;
        if ($fresh !== null) {
            oaiCacheWrite($cachePath, $raw);
            return $fresh;
        }
    }

    if (is_file($cachePath)) {
        $cached = @file_get_contents($cachePath);
        if ($cached !== false) {
            $decoded = oaiDecode($cached);
            if ($decoded !== null) {
                return $decoded;
            }
        }
    }

    // No data at all: return an empty-shaped document so handlers can
    // answer with spec errors instead of fatalling.
    return [
        'repository' => [
            'name' => 'Projektemacher',
            'baseURL' => '',
            'adminEmail' => 'projektemacher@projektemacher.org',
            'description' => '',
            'earliestDatestamp' => '1970-01-01T00:00:00Z',
            'granularity' => 'YYYY-MM-DDThh:mm:ssZ',
            'protocolVersion' => '2.0',
        ],
        'sets' => [],
        'records' => [],
    ];
}

/** Atomically replaces the cache file (temp file + rename). */
function oaiCacheWrite(string $path, string $contents): void
{
    $dir = dirname($path);
    if (!is_dir($dir)) {
        @mkdir($dir, 0775, true);
    }
    $tmp = @tempnam($dir, 'oai-');
    if ($tmp === false) {
        return;
    }
    if (@file_put_contents($tmp, $contents, LOCK_EX) === false) {
        @unlink($tmp);
        return;
    }
    if (!@rename($tmp, $path)) {
        @unlink($tmp);
        return;
    }
    @chmod($path, 0644);
}
