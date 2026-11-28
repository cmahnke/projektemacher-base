<?php
/**
 * OAI-PMH 2.0 repository endpoint.
 *
 * A tiny dispatcher that turns a Hugo-generated JSON snapshot
 * ('oai/oai.json', published by layouts/home.oai-data.json) into a
 * fully spec-compliant OAI-PMH 2.0 service. The data is pulled over
 * HTTP ('dataUrl' in config.php) and cached locally ('dataDir'), so
 * the site itself stays 100% static - see 'services/oai/README.md'.
 *
 * Supports all six verbs:
 *   Identify, ListSets, ListMetadataFormats,
 *   ListIdentifiers, ListRecords, GetRecord
 * with set / from / until filtering and resumptionToken pagination.
 *
 * Response: application/xml envelope per OAI-PMH 2.0. Bad requests
 * answer with HTTP 400 plus an <error code="..."> element carrying
 * the spec-defined code (badVerb, badArgument, ...).
 */

declare(strict_types=1);

require __DIR__ . '/lib/json.php';
require __DIR__ . '/lib/render.php';

$config = require __DIR__ . '/config.php';

if (($_SERVER['REQUEST_METHOD'] ?? 'GET') !== 'GET') {
    http_response_code(405);
    header('Allow: GET');
    header('Content-Type: text/plain; charset=utf-8');
    echo 'Method Not Allowed';
    exit;
}

$data = oaiLoadData($config);
$requestUrl = oaiRequestUrl();

oaiRespond($config, $data, (string) ($_GET['verb'] ?? ''), $_GET, $requestUrl);
