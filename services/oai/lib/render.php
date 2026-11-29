<?php
/**
 * OAI-PMH 2.0 verb dispatch and XML rendering.
 *
 * All responses share the envelope
 * (OAI-PMH > responseDate + request + verb payload). Errors use
 * HTTP 400 with an <error code="..."> child, per spec.
 *
 * Filtering: 'set' matches setSpec exactly ('projektemacher:all'
 * matches every record), 'from' / 'until' compare ISO datestamps as
 * strings (valid because granularity is YYYY-MM-DDThh:mm:ssZ).
 * 'resumptionToken' is base64url(JSON {offset, set, from, until});
 * the harvester re-sends the same filters plus the next token.
 */

declare(strict_types=1);

/** Returns the canonical request URL (protocol, host, path). */
function oaiRequestUrl(): string
{
    $https = (!empty($_SERVER['HTTPS']) && $_SERVER['HTTPS'] !== 'off')
        || (($_SERVER['HTTP_X_FORWARDED_PROTO'] ?? '') === 'https');
    $scheme = $https ? 'https' : 'http';
    $host = $_SERVER['HTTP_HOST'] ?? 'localhost';
    $path = $_SERVER['PHP_SELF'] ?? '/oai.php';
    return $scheme . '://' . $host . $path;
}

/** Escapes a value for XML text content. */
function oaiXml(string $value): string
{
    return htmlspecialchars($value, ENT_XML1 | ENT_QUOTES, 'UTF-8');
}

/** Formats a Unix timestamp as an OAI-PMH UTC datestamp. */
function oaiNow(): string
{
    return gmdate('Y-m-d\TH:i:s\Z');
}

/**
 * Sends a complete OAI-PMH response and stops. $body is the verb
 * payload element (e.g. '<Identify>…</Identify>'); $error, when
 * given, is ['code' =>, 'message' =>] and yields HTTP 400.
 *
 * A browser renders the response as HTML by applying the stylesheet
 * advertised via the xml-stylesheet PI ('OAI_STYLESHEET' in
 * config.php, default 'oai2.xsl'; empty string disables it). XML
 * consumers ignore the PI, so the payload is unchanged.
 */
function oaiRespondXml(string $requestUrl, string $verb, string $body, ?array $error = null, string $stylesheet = 'oai2.xsl'): never
{
    http_response_code($error !== null ? 400 : 200);
    header('Content-Type: text/xml; charset=utf-8');
    if ($error !== null) {
        $body = sprintf(
            '<error code="%s">%s</error>',
            oaiXml((string) $error['code']),
            oaiXml((string) $error['message'])
        );
    }
    echo '<?xml version="1.0" encoding="UTF-8"?>' . "\n";
    if ($stylesheet !== '') {
        // Sanitize: the value lands inside an XML PI; a quote or gt
        // would break it. Fall back to the vendored default file.
        if (str_contains($stylesheet, '"') || str_contains($stylesheet, '>')) {
            $stylesheet = 'oai2.xsl';
        }
        echo '<?xml-stylesheet type="text/xsl" href="' . $stylesheet . '"?>' . "\n";
    }
    echo '<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/"'
        . ' xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"'
        . ' xsi:schemaLocation="http://www.openarchives.org/OAI/2.0/'
        . ' http://www.openarchives.org/OAI/2.0/OAI-PMH.xsd">' . "\n";
    echo '  <responseDate>' . oaiXml(oaiNow()) . '</responseDate>' . "\n";
    echo '  <request verb="' . oaiXml($verb) . '">' . oaiXml($requestUrl) . '</request>' . "\n";
    echo '  ' . $body . "\n";
    echo '</OAI-PMH>' . "\n";
    exit;
}

/** Parses a 'from' / 'until' argument into a comparable datestamp. */
function oaiParseDateArg(string $value): ?string
{
    // YYYY-MM-DD or YYYY-MM-DDThh:mm:ssZ (both anchored at day start).
    if (preg_match('/^(\d{4}-\d{2}-\d{2})(?:T(\d{2}:\d{2}:\d{2}Z))?$/', $value, $m) !== 1) {
        return null;
    }
    return $m[1] . 'T' . ($m[2] ?? '00:00:00Z');
}

/**
 * Filters records by set / from / until. Returns [matches, error?].
 */
function oaiFilterRecords(array $records, ?string $set, ?string $from, ?string $until): array
{
    $fromTs = null;
    if ($from !== null && $from !== '') {
        $fromTs = oaiParseDateArg($from);
        if ($fromTs === null) {
            return [[], 'badArgument'];
        }
    }
    $untilTs = null;
    if ($until !== null && $until !== '') {
        $untilTs = oaiParseDateArg($until);
        if ($untilTs === null) {
            return [[], 'badArgument'];
        }
        // Date-only 'until' is inclusive for the whole day.
        if (preg_match('/^\d{4}-\d{2}-\d{2}$/', $until) === 1) {
            $untilTs = substr($untilTs, 0, 10) . 'T23:59:59Z';
        }
    }

    $all = $set === null || $set === '' || $set === 'projektemacher:all';
    $matches = [];
    foreach ($records as $record) {
        if (!$all && (string) ($record['setSpec'] ?? '') !== $set) {
            continue;
        }
        $ts = (string) $record['datestamp'];
        if ($fromTs !== null && strcmp($ts, $fromTs) < 0) {
            continue;
        }
        if ($untilTs !== null && strcmp($ts, $untilTs) > 0) {
            continue;
        }
        $matches[] = $record;
    }
    return [$matches, null];
}

/** Encodes a resumption token. */
function oaiMakeToken(int $offset, ?string $set, ?string $from, ?string $until): string
{
    $json = json_encode([
        'offset' => $offset,
        'set' => $set,
        'from' => $from,
        'until' => $until,
    ]);
    return rtrim(strtr(base64_encode($json), '+/', '-_'), '=');
}

/** Decodes a resumption token; returns [offset, set, from, until] or null. */
function oaiParseToken(string $token): ?array
{
    $b64 = strtr($token, '-_', '+/');
    $rem = strlen($b64) % 4;
    if ($rem > 0) {
        $b64 .= str_repeat('=', 4 - $rem);
    }
    $json = base64_decode($b64, true);
    if ($json === false) {
        return null;
    }
    $decoded = json_decode($json, true);
    if (!is_array($decoded) || !isset($decoded['offset']) || !is_int($decoded['offset'])) {
        return null;
    }
    return [
        'offset' => $decoded['offset'],
        'set' => $decoded['set'] ?? null,
        'from' => $decoded['from'] ?? null,
        'until' => $decoded['until'] ?? null,
    ];
}

/** Renders a single <header> element. */
function oaiRenderHeader(array $record): string
{
    return '<header>'
        . '<identifier>' . oaiXml((string) $record['identifier']) . '</identifier>'
        . '<datestamp>' . oaiXml((string) $record['datestamp']) . '</datestamp>'
        . (isset($record['setSpec'])
            ? '<setSpec>' . oaiXml((string) $record['setSpec']) . '</setSpec>'
            : '')
        . '</header>';
}

/** Renders a <record> element with unqualified Dublin Core (oai_dc).
 *
 * Core fields are always present (title, date, identifier, type,
 * language). Post-reuse fields are emitted only when non-empty:
 *
 *   manifestURL -> <dc:relation> (one per manifest; the record's
 *                   IIIF entity — one record per post, never per
 *                   canvas); extracted as the first relation so the
 *                   common single-value case stays a single value.
 *   description -> <dc:description>
 *   subjects    -> <dc:subject> (repeatable)
 *   coverage    -> <dc:coverage> (repeatable)
 *   rights      -> <dc:rights>
 *   source      -> <dc:source>
 *   relations   -> extra <dc:relation> values (after manifestURL)
 *
 * Elements without entry in the snapshot are skipped, so a harvester
 * never sees an empty <dc:description/> etc. (oai_dc tolerates both).
 */
function oaiRenderRecord(array $record): string
{
    $elements = '';
    $add = static function (string $name, string $value) use (&$elements): void {
        if ($value === '') {
            return;
        }
        $elements .= '<dc:' . $name . '>' . oaiXml($value) . '</dc:' . $name . '>';
    };

    $add('title', (string) ($record['title'] ?? ''));
    $add('date', (string) ($record['date'] ?? ''));
    $add('identifier', (string) ($record['landingURL'] ?? ''));
    $add('type', (string) ($record['type'] ?? 'Text'));
    $add('language', (string) ($record['language'] ?? ''));
    $add('description', (string) ($record['description'] ?? ''));
    foreach ((array) ($record['subjects'] ?? []) as $subject) {
        $add('subject', (string) $subject);
    }
    foreach ((array) ($record['coverage'] ?? []) as $entry) {
        $add('coverage', (string) $entry);
    }
    $add('rights', (string) ($record['rights'] ?? ''));
    $add('source', (string) ($record['source'] ?? ''));
    // Manifest URL first so the IIIF entity is the canonical relation.
    if (!empty($record['manifestURL'])) {
        $add('relation', (string) $record['manifestURL']);
    }
    foreach ((array) ($record['relations'] ?? []) as $relation) {
        $add('relation', (string) $relation);
    }

    $dc = '<metadata>'
        . '<oai_dc:dc xmlns:oai_dc="http://www.openarchives.org/OAI/2.0/oai_dc/"'
        . ' xmlns:dc="http://purl.org/dc/elements/1.1/"'
        . ' xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"'
        . ' xsi:schemaLocation="http://www.openarchives.org/OAI/2.0/oai_dc/'
        . ' http://www.openarchives.org/OAI/2.0/OAI_DC.xsd">'
        . $elements
        . '</oai_dc:dc></metadata>';
    return '<record>' . oaiRenderHeader($record) . $dc . '</record>';
}

/** Renders a <resumptionToken> element (empty when done). */
function oaiRenderToken(string $token): string
{
    return '<resumptionToken>' . $token . '</resumptionToken>';
}

/** Dispatches on the 'verb' argument. */
function oaiRespond(array $config, array $data, string $verb, array $params, string $requestUrl): never
{
    $repository = $data['repository'] ?? [];
    $sets = $data['sets'] ?? [];
    $records = $data['records'] ?? [];
    $stylesheet = (string) ($config['stylesheet'] ?? 'oai2.xsl');
    // Local alias so every oaiRespondXml() call below forwards the config.
    $respond = static function (string $body, ?array $error = null) use ($requestUrl, $verb, $stylesheet): never {
        oaiRespondXml($requestUrl, $verb, $body, $error, $stylesheet);
    };

    switch ($verb) {
        case 'Identify':
            $body = '<Identify>'
                . '<repositoryName>' . oaiXml((string) ($repository['name'] ?? 'Projektemacher')) . '</repositoryName>'
                . '<baseURL>' . oaiXml($requestUrl) . '</baseURL>'
                . '<protocolVersion>2.0</protocolVersion>'
                . '<adminEmail>' . oaiXml((string) ($repository['adminEmail'] ?? '')) . '</adminEmail>'
                . '<earliestDatestamp>' . oaiXml((string) ($repository['granularity'] ?? 'YYYY-MM-DDThh:mm:ssZ')) . '</earliestDatestamp>'
                . '<earliestDatestampFallback>' . oaiXml((string) ($repository['earliestDatestamp'] ?? oaiNow())) . '</earliestDatestampFallback>'
                . '<granularity>' . oaiXml((string) ($repository['granularity'] ?? 'YYYY-MM-DDThh:mm:ssZ')) . '</granularity>'
                . (isset($repository['description']) && $repository['description'] !== ''
                    ? '<description>' . oaiXml((string) $repository['description']) . '</description>'
                    : '')
                . '</Identify>';
            $respond($body);

        case 'ListSets':
            $parts = [];
            foreach ($sets as $set) {
                $entry = '<set>'
                    . '<setSpec>' . oaiXml((string) ($set['setSpec'] ?? '')) . '</setSpec>'
                    . '<setName>' . oaiXml((string) ($set['setName'] ?? '')) . '</setName>';
                if (isset($set['description']) && $set['description'] !== '') {
                    $entry .= '<setDescription>' . oaiXml((string) $set['description']) . '</setDescription>';
                }
                $entry .= '</set>';
                $parts[] = $entry;
            }
            $respond('<ListSets>' . implode('', $parts) . '</ListSets>');

        case 'ListMetadataFormats':
            // When 'identifier' is given, validate it exists first.
            if (isset($params['identifier'])) {
                $found = false;
                foreach ($records as $record) {
                    if ((string) ($record['identifier'] ?? '') === (string) $params['identifier']) {
                        $found = true;
                        break;
                    }
                }
                if (!$found) {
                    $respond('', [
                        'code' => 'idDoesNotExist',
                        'message' => 'Unknown identifier',
                    ]);
                }
            }
            $body = '<ListMetadataFormats>'
                . '<metadataFormat>'
                . '<metadataPrefix>oai_dc</metadataPrefix>'
                . '<schema>http://www.openarchives.org/OAI/2.0/oai_dc.xsd</schema>'
                . '<metadataNamespace>http://www.openarchives.org/OAI/2.0/oai_dc/</metadataNamespace>'
                . '</metadataFormat>'
                . '</ListMetadataFormats>';
            $respond($body);

        case 'ListIdentifiers':
        case 'ListRecords':
            $set = isset($params['set']) ? (string) $params['set'] : null;
            $from = isset($params['from']) ? (string) $params['from'] : null;
            $until = isset($params['until']) ? (string) $params['until'] : null;

            $offset = 0;
            if (isset($params['resumptionToken'])) {
                $parsed = oaiParseToken((string) $params['resumptionToken']);
                if ($parsed === null) {
                    $respond('', [
                        'code' => 'badResumptionToken',
                        'message' => 'Invalid resumption token',
                    ]);
                }
                $offset = $parsed['offset'];
                if ($set === null) {
                    $set = $parsed['set'];
                }
                if ($from === null) {
                    $from = $parsed['from'];
                }
                if ($until === null) {
                    $until = $parsed['until'];
                }
            }

            [$matches, $filterError] = oaiFilterRecords($records, $set, $from, $until);
            if ($filterError === 'badArgument') {
                $respond('', [
                    'code' => 'badArgument',
                    'message' => 'Invalid from/until argument',
                ]);
            }
            if ($matches === []) {
                $respond('', [
                    'code' => 'noRecordsMatch',
                    'message' => 'No records match the request',
                ]);
            }

            $pageSize = (int) $config['pageSize'];
            $page = array_slice($matches, $offset, $pageSize);
            $next = $offset + count($page);
            $token = $next < count($matches)
                ? oaiMakeToken($next, $set, $from, $until)
                : '';

            $items = [];
            foreach ($page as $record) {
                $items[] = $verb === 'ListIdentifiers'
                    ? oaiRenderHeader($record)
                    : oaiRenderRecord($record);
            }
            $body = '<' . $verb . '>' . implode('', $items)
                . oaiRenderToken($token) . '</' . $verb . '>';
            $respond($body);

        case 'GetRecord':
            $identifier = isset($params['identifier']) ? (string) $params['identifier'] : '';
            $prefix = isset($params['metadataPrefix']) ? (string) $params['metadataPrefix'] : '';
            if ($identifier === '' || $prefix === '') {
                $respond('', [
                    'code' => 'badArgument',
                    'message' => 'GetRecord requires identifier and metadataPrefix',
                ]);
            }
            if ($prefix !== 'oai_dc') {
                $respond('', [
                    'code' => 'cannotDisseminateFormat',
                    'message' => "Format '$prefix' is not available",
                ]);
            }
            $target = null;
            foreach ($records as $record) {
                if ((string) ($record['identifier'] ?? '') === $identifier) {
                    $target = $record;
                    break;
                }
            }
            if ($target === null) {
                $respond('', [
                    'code' => 'idDoesNotExist',
                    'message' => 'Unknown identifier',
                ]);
            }
            $respond('<GetRecord>' . oaiRenderRecord($target) . '</GetRecord>');

        default:
            $respond('', [
                'code' => 'badVerb',
                'message' => "Unknown verb '$verb'",
            ]);
    }
}
