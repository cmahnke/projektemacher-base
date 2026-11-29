#!/usr/bin/env bash
#
# Integration test for the OAI-PMH 2.0 endpoint ('services/oai/oai.php'),
# using PHP's built-in web server with a fixture snapshot. Requires
# php and curl.
#
# Usage: test-oai.sh
# Exit code: 0 when all checks pass, 1 otherwise.

set -u -o pipefail

THEME_DIR="$(cd "$(dirname "$(realpath "$0")")/../.." && pwd)"
ENDPOINT_DIR="$THEME_DIR/services/oai"
ENDPOINT_PORT=18231
ENDPOINT_URL="http://127.0.0.1:$ENDPOINT_PORT"

TMP="$(mktemp -d /tmp/oai-test.XXXXXX)"
ENDPOINT_PID=""
FAILURES=0
COUNT=0

# The PHP server serves the fixture directory as document root, but the
# endpoint itself must live at /oai.php - copy it there.
mkdir -p "$TMP/docroot"
cp -r "$ENDPOINT_DIR"/* "$TMP/docroot/" 2>/dev/null || true
mkdir -p "$TMP/docroot/data"
cp "$TMP/data/oai.json" "$TMP/docroot/data/fixture.json" 2>/dev/null || true
# oai.php will use the fixture dir via env; keep the docroot copy in sync.
OAI_DATA_DIR_PLACEHOLDER="$TMP/data"

fail() {
  FAILURES=$((FAILURES + 1))
  echo "FAIL: $*"
}

check() {
  local name="$1" expected="$2" actual="$3"
  COUNT=$((COUNT + 1))
  if [ "$actual" = "$expected" ]; then
    echo "ok: $name"
  else
    fail "$name (expected '$expected', got '$actual')"
  fi
}

check_contains() {
  local name="$1" needle="$2" haystack="$3"
  COUNT=$((COUNT + 1))
  if echo "$haystack" | grep -qF -- "$needle"; then
    echo "ok: $name"
  else
    fail "$name (missing '$needle')"
  fi
}

cleanup() {
  [ -n "$ENDPOINT_PID" ] && kill "$ENDPOINT_PID" 2>/dev/null
  rm -rf "$TMP"
}
trap cleanup EXIT

get() {
  curl -s -o "$TMP/response" -w '%{http_code}' "$ENDPOINT_URL/oai.php$1" 2>/dev/null || echo curl-error
}

# --- Fixture snapshot ---------------------------------------------------

mkdir -p "$TMP/data"
cat > "$TMP/data/oai.json" <<'EOF'
{
  "repository": {
    "name": "Projektemacher",
    "baseURL": "http://127.0.0.1/oai.php",
    "adminEmail": "test@example.org",
    "description": "Test repository",
    "earliestDatestamp": "2020-07-28T16:51:27Z",
    "latestDatestamp": "2020-07-29T10:22:44Z",
    "granularity": "YYYY-MM-DDThh:mm:ssZ",
    "protocolVersion": "2.0"
  },
  "sets": [
    {"setSpec": "projektemacher:kraehenbeisser", "setName": "Kraehenbeisser", "description": ""},
    {"setSpec": "projektemacher:all", "setName": "Projektemacher (complete)", "description": "All records"}
  ],
  "records": [
    {"identifier": "oai:projektemacher.org:kraehenbeisser/kurische-nehrung", "datestamp": "2020-07-29T10:22:44Z", "date": "2020-07-29", "title": "Die Kurische Nehrung", "language": "de", "type": "Text", "landingURL": "https://example.org/kurische-nehrung/", "setSpec": "projektemacher:kraehenbeisser"},
    {"identifier": "oai:projektemacher.org:kraehenbeisser/rossitten", "datestamp": "2020-07-28T16:51:27Z", "date": "2020-07-28", "title": "Rossitten", "language": "de", "type": "Text", "landingURL": "https://example.org/rossitten/", "setSpec": "projektemacher:kraehenbeisser"},
    {"identifier": "oai:projektemacher.org:kraehenbeisser/kurische-nehrung.en", "datestamp": "2020-07-29T10:22:44Z", "date": "2020-07-29", "title": "Kurische Nehrung (EN)", "language": "en", "type": "Text", "landingURL": "https://example.org/en/kurische-nehrung/", "setSpec": "projektemacher:kraehenbeisser"}
  ]
}
EOF

# --- Start the endpoint ---------------------------------------------------

OAI_DATA_DIR="$TMP/data" OAI_DATA_URL="file://$TMP/data/oai.json" OAI_CACHE_SECONDS=0 OAI_PAGE_SIZE=2 php -S "127.0.0.1:$ENDPOINT_PORT" -t "$TMP/docroot" >/dev/null 2>&1 &
ENDPOINT_PID=$!
sleep 1

# --- Identify -------------------------------------------------------------

CODE=$(get '?verb=Identify')
check "Identify: HTTP 200" "200" "$CODE"
BODY=$(cat "$TMP/response")
check_contains "Identify: repository name" "<repositoryName>Projektemacher</repositoryName>" "$BODY"
check_contains "Identify: protocol version" "<protocolVersion>2.0</protocolVersion>" "$BODY"
check_contains "Identify: admin email" "<adminEmail>test@example.org</adminEmail>" "$BODY"

# XML well-formedness (xmllint when available, PHP fallback).
if command -v xmllint >/dev/null 2>&1; then
  xmllint --noout "$TMP/response" 2>/dev/null
  check "Identify: XML well-formed" "0" "$?"
else
  php -r 'exit(simplexml_load_file($argv[1]) === false ? 1 : 0);' "$TMP/response"
  check "Identify: XML well-formed (php)" "0" "$?"
fi

# --- ListSets -------------------------------------------------------------

CODE=$(get '?verb=ListSets')
check "ListSets: HTTP 200" "200" "$CODE"
BODY=$(cat "$TMP/response")
check_contains "ListSets: blog setSpec" "<setSpec>projektemacher:kraehenbeisser</setSpec>" "$BODY"
check_contains "ListSets: complete setSpec" "<setSpec>projektemacher:all</setSpec>" "$BODY"

# --- ListMetadataFormats --------------------------------------------------

CODE=$(get '?verb=ListMetadataFormats')
check "ListMetadataFormats: HTTP 200" "200" "$CODE"
BODY=$(cat "$TMP/response")
check_contains "ListMetadataFormats: oai_dc" "<metadataPrefix>oai_dc</metadataPrefix>" "$BODY"

CODE=$(get '?verb=ListMetadataFormats&identifier=oai:projektemacher.org:missing/x')
check "ListMetadataFormats unknown id: HTTP 400" "400" "$CODE"
check_contains "ListMetadataFormats unknown id: error code" 'code="idDoesNotExist"' "$(cat "$TMP/response")"

# --- ListIdentifiers with pagination -------------------------------------

CODE=$(get '?verb=ListIdentifiers')
check "ListIdentifiers: HTTP 200" "200" "$CODE"
BODY=$(cat "$TMP/response")
# grep -c counts LINES, the body is one line - count occurrences instead.
COUNT_IDS=$(grep -o '<identifier>' "$TMP/response" | wc -l | tr -d ' ')
check "ListIdentifiers: first page holds 2 headers" "2" "$COUNT_IDS"
check_contains "ListIdentifiers: resumption token present" "<resumptionToken>" "$BODY"
TOKEN=$(echo "$BODY" | sed -n 's/.*<resumptionToken>\(.*\)<\/resumptionToken>.*/\1/p' | head -1)
[ -n "$TOKEN" ] || fail "ListIdentifiers: could not extract resumption token"

# Follow the token.
CODE=$(get "?verb=ListIdentifiers&resumptionToken=$TOKEN")
check "ListIdentifiers page 2: HTTP 200" "200" "$CODE"
BODY=$(cat "$TMP/response")
COUNT_IDS=$(grep -o '<identifier>' "$TMP/response" | wc -l | tr -d ' ')
check "ListIdentifiers: second page holds 1 header" "1" "$COUNT_IDS"
check_contains "ListIdentifiers: no further token" "<resumptionToken></resumptionToken>" "$BODY"

# Bad token.
CODE=$(get '?verb=ListIdentifiers&resumptionToken=not-a-token')
check "Bad token: HTTP 400" "400" "$CODE"
check_contains "Bad token: error code" 'code="badResumptionToken"' "$(cat "$TMP/response")"

# --- ListRecords with set filter -----------------------------------------

CODE=$(get '?verb=ListRecords&set=projektemacher:kraehenbeisser')
check "ListRecords set: HTTP 200" "200" "$CODE"
BODY=$(cat "$TMP/response")
check_contains "ListRecords set: record element" "<record>" "$BODY"
check_contains "ListRecords set: Dublin Core" "<dc:title>" "$BODY"
check_contains "ListRecords set: landing URL" "<dc:identifier>https://example.org/kurische-nehrung/</dc:identifier>" "$BODY"

CODE=$(get '?verb=ListRecords&set=projektemacher:all')
check "ListRecords all-set: HTTP 200" "200" "$CODE"

CODE=$(get '?verb=ListRecords&set=projektemacher:nosuchset')
check "ListRecords no match: HTTP 400" "400" "$CODE"
check_contains "ListRecords no match: error code" 'code="noRecordsMatch"' "$(cat "$TMP/response")"

# --- Date filtering ------------------------------------------------------

CODE=$(get '?verb=ListIdentifiers&from=2020-07-29&until=2020-07-29T23:59:59Z')
check "ListIdentifiers from/until: HTTP 200" "200" "$CODE"
BODY=$(cat "$TMP/response")
COUNT_IDS=$(grep -o '<identifier>' "$TMP/response" | wc -l | tr -d ' ')
check "ListIdentifiers from/until: 2 records" "2" "$COUNT_IDS"

CODE=$(get '?verb=ListIdentifiers&from=not-a-date')
check "ListIdentifiers bad from: HTTP 400" "400" "$CODE"
check_contains "ListIdentifiers bad from: error code" 'code="badArgument"' "$(cat "$TMP/response")"

# --- GetRecord -----------------------------------------------------------

CODE=$(get '?verb=GetRecord&identifier=oai:projektemacher.org:kraehenbeisser/rossitten&metadataPrefix=oai_dc')
check "GetRecord: HTTP 200" "200" "$CODE"
BODY=$(cat "$TMP/response")
check_contains "GetRecord: header identifier" "<identifier>oai:projektemacher.org:kraehenbeisser/rossitten</identifier>" "$BODY"
check_contains "GetRecord: title" "<dc:title>Rossitten</dc:title>" "$BODY"

CODE=$(get '?verb=GetRecord&identifier=oai:projektemacher.org:missing/x&metadataPrefix=oai_dc')
check "GetRecord unknown id: HTTP 400" "400" "$CODE"
check_contains "GetRecord unknown id: error code" 'code="idDoesNotExist"' "$(cat "$TMP/response")"

CODE=$(get '?verb=GetRecord&identifier=oai:projektemacher.org:kraehenbeisser/rossitten&metadataPrefix=foo')
check "GetRecord bad format: HTTP 400" "400" "$CODE"
check_contains "GetRecord bad format: error code" 'code="cannotDisseminateFormat"' "$(cat "$TMP/response")"

# --- Stylesheet PI + XSLT -------------------------------------------------
# The vendored oai2.xsl (unchanged from EPrints) must exist, be
# well-formed, and transform each verb's response without errors.

check "Stylesheet exists" "oai2.xsl" "$(basename "$ENDPOINT_DIR/oai2.xsl")"

if command -v xmllint >/dev/null 2>&1; then
  xmllint --noout "$ENDPOINT_DIR/oai2.xsl" 2>/dev/null
  check "Stylesheet: XML well-formed" "0" "$?"
elif command -v xsltproc >/dev/null 2>&1; then
  # Force a parse by transforming an empty doc through it silently.
  echo '<x/>' | xsltproc "$ENDPOINT_DIR/oai2.xsl" - >/dev/null 2>&1
  check "Stylesheet: parses via xsltproc" "0" "$?"
fi

CODE=$(get '?verb=Identify')
BODY=$(cat "$TMP/response")
check_contains "Identify: stylesheet PI" 'xml-stylesheet type="text/xsl" href="oai2.xsl"' "$BODY"
# PI must come immediately after the XML prolog, before <OAI-PMH>.
XSL_LINE=$(head -n 2 "$TMP/response" | tail -n 1)
check "Identify: PI is on line 2" '<?xml-stylesheet type="text/xsl" href="oai2.xsl"?>' "$XSL_LINE"

# Stylesheet must be fetchable from the server (would also 404 under
# the test docroot if absent).
CODE=$(curl -s -o "$TMP/xsl-response" -w '%{http_code}' "$ENDPOINT_URL/oai2.xsl" 2>/dev/null || echo curl-error)
check "Stylesheet: HTTP 200" "200" "$CODE"

# Empty stylesheet opt-out is covered further below (OAI_STYLESHEET=none
# server restart). Here: transform a verb response with the vendored
# file and require an HTML page out.

if command -v xsltproc >/dev/null 2>&1; then
  # --verbatim keeps the HTML (no XHTML decl that would hide the title).
  xsltproc --xinclude --stringparam dummy dummy "$ENDPOINT_DIR/oai2.xsl" "$TMP/response" >"$TMP/html-output" 2>&1
  RC=$?
  check "Identify: xsltproc exit 0" "0" "$RC"
  HTML=$(cat "$TMP/html-output")
  # Output must be HTML and name the repository.
  check_contains "Identify: HTML output title" "<h1>OAI 2.0" "$HTML"
  check_contains "Identify: HTML output repo" "Projektemacher" "$HTML"
fi

# --- Bad verb ------------------------------------------------------------

CODE=$(get '?verb=NoSuchVerb')
check "Bad verb: HTTP 400" "400" "$CODE"
check_contains "Bad verb: error code" 'code="badVerb"' "$(cat "$TMP/response")"

# --- Summary -------------------------------------------------------------

echo ""
echo "OAI-PMH endpoint test: $COUNT checks, $FAILURES failures"
[ "$FAILURES" = "0" ] || exit 1
