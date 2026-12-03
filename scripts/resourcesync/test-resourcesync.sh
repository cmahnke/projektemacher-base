#!/usr/bin/env bash
#
# Integration test for the ResourceSync core capabilities ('layouts/
# home.rs-*.xml'). Builds the example site (hugo assumed on PATH) and
# checks the generated 'resourcesync.xml', 'capabilitylist.xml',
# 'resourcelist.xml' and 'changelist.xml' plus their discovery hooks
# (head link, robots.txt).
#
# Usage: test-resourcesync.sh [publishDir]
#   publishDir defaults to 'exampleSite/docs' (the Hugo publishDir of
#   the example site). Pass a different directory if the site was
#   built elsewhere - the check runs against the files on disk.
# Exit code: 0 when all checks pass, 1 otherwise.

set -u -o pipefail

THEME_DIR="$(cd "$(dirname "$(realpath "$0")")/../.." && pwd)"
EXAMPLE_DIR="$THEME_DIR/exampleSite"
PUBLISH_DIR="${1:-$EXAMPLE_DIR/docs}"

FAILURES=0
COUNT=0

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

check_present() {
  local name="$1" file="$2"
  COUNT=$((COUNT + 1))
  if [ -f "$file" ]; then
    echo "ok: $name"
  else
    fail "$name ($file not found)"
  fi
}

# --- Build (skipped when the publish dir already exists) -------------------
# The script is self-contained: if nothing has been built yet, it runs
# the example-site build itself so a bare checkout can be tested.
if [ ! -f "$PUBLISH_DIR/resourcesync.xml" ]; then
  if ! command -v hugo >/dev/null 2>&1; then
    echo "hugo is not on PATH and $PUBLISH_DIR/resourcesync.xml does not exist" >&2
    exit 1
  fi
  echo "Building example site (publish dir: $PUBLISH_DIR) ..."
  (cd "$EXAMPLE_DIR" && hugo) || exit 1
fi

# --- Files exist ------------------------------------------------------------

check_present "Source Description file exists" "$PUBLISH_DIR/resourcesync.xml"
check_present "Capability List file exists" "$PUBLISH_DIR/capabilitylist.xml"
check_present "Resource List file exists" "$PUBLISH_DIR/resourcelist.xml"
check_present "robots.txt exists" "$PUBLISH_DIR/robots.txt"

DESC=$(cat "$PUBLISH_DIR/resourcesync.xml" 2>/dev/null)
CAPL=$(cat "$PUBLISH_DIR/capabilitylist.xml" 2>/dev/null)
RESL=$(cat "$PUBLISH_DIR/resourcelist.xml" 2>/dev/null)

# --- XML well-formedness -----------------------------------------------------
# xmllint when available, python3 fallback (both are expected in CI).

xml_ok() {
  if command -v xmllint >/dev/null 2>&1; then
    xmllint --noout "$1" 2>/dev/null
  else
    python3 -c 'import sys, xml.etree.ElementTree as ET; ET.parse(sys.argv[1])' "$1" 2>/dev/null
  fi
}

xml_ok "$PUBLISH_DIR/resourcesync.xml"
check "Source Description: XML well-formed" "0" "$?"
xml_ok "$PUBLISH_DIR/capabilitylist.xml"
check "Capability List: XML well-formed" "0" "$?"
xml_ok "$PUBLISH_DIR/resourcelist.xml"
check "Resource List: XML well-formed" "0" "$?"

# --- Envelope ---------------------------------------------------------------

check_contains "Source Description: urlset root" "<urlset" "$DESC"
check_contains "Source Description: rs namespace" 'xmlns:rs="http://www.openarchives.org/rs/terms/"' "$DESC"
check_contains "Source Description: capability" 'capability="description"' "$DESC"
check_contains "Source Description: capabilitylist entry" 'capability="capabilitylist"' "$DESC"

check_contains "Capability List: capability" 'capability="capabilitylist"' "$CAPL"
check_contains "Capability List: up link" 'rel="up"' "$CAPL"
check_contains "Capability List: resourcelist entry" 'capability="resourcelist"' "$CAPL"

check_contains "Resource List: capability" 'capability="resourcelist"' "$RESL"
check_contains "Resource List: up link" 'rel="up"' "$RESL"
check_contains "Resource List: at attribute" 'at="' "$RESL"

# Document-level links must point at the right documents.
DESC_UP=$(echo "$CAPL" | grep -o 'href="[^"]*resourcesync\.xml"' | head -1)
check_contains "Capability List: up targets resourcesync.xml" "resourcesync.xml" "$DESC_UP"
RESL_UP=$(echo "$RESL" | grep -o 'href="[^"]*capabilitylist\.xml"' | head -1)
check_contains "Resource List: up targets capabilitylist.xml" "capabilitylist.xml" "$RESL_UP"

# --- Resource List content ----------------------------------------------------

# Every <loc> must be a published post page; the demo post must be listed.
check_contains "Resource List: demo post listed" "/post/resourcesync/" "$RESL"

NOT_LOC=$(echo "$RESL" | grep -o '<loc>[^<]*</loc>' | grep -v '/post/' || true)
check "Resource List: no non-post URLs" "" "$NOT_LOC"

# <lastmod> values, where present, use the W3C datetime format.
BAD_LASTMOD=$(echo "$RESL" | grep -o '<lastmod>[^<]*</lastmod>' | grep -vE '<lastmod>[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(-07:00|Z|[+-][0-9]{2}:[0-9]{2})</lastmod>' || true)
check "Resource List: lastmod format" "" "$BAD_LASTMOD"

# The 'at' attribute is a W3C datetime.
check_contains "Resource List: at is W3C datetime" 'at="20' "$RESL"

# The HTML homepage advertises the Capability List (§6.3.3).
INDEX=$(cat "$PUBLISH_DIR/index.html" 2>/dev/null)
check_contains "index.html: resourcesync link" 'rel="resourcesync"' "$INDEX"

# robots.txt discovers the Resource List (§6.3.4).
ROBOTS=$(cat "$PUBLISH_DIR/robots.txt" 2>/dev/null)
check_contains "robots.txt: resourcelist Sitemap directive" "resourcelist.xml" "$ROBOTS"

# --- Change List ----------------------------------------------------------------

check_present "Change List file exists" "$PUBLISH_DIR/changelist.xml"
CHGL=$(cat "$PUBLISH_DIR/changelist.xml" 2>/dev/null)
xml_ok "$PUBLISH_DIR/changelist.xml"
check "Change List: XML well-formed" "0" "$?"

check_contains "Change List: capability" 'capability="changelist"' "$CHGL"
check_contains "Change List: up link" 'rel="up"' "$CHGL"
check_contains "Change List: at attribute" 'at="' "$CHGL"
CHGL_UP=$(echo "$CHGL" | grep -o 'href="[^"]*capabilitylist\.xml"' | head -1)
check_contains "Change List: up targets capabilitylist.xml" "capabilitylist.xml" "$CHGL_UP"
check_contains "Capability List: changelist entry" 'capability="changelist"' "$CAPL"

# Change entries use the 'rs:md' change/datetime attributes, not <lastmod>.
check_contains "Change List: updated change entries" 'change="updated"' "$CHGL"
NOT_LASTMOD=$(echo "$CHGL" | grep -o '<lastmod>' || true)
check "Change List: no lastmod elements" "" "$NOT_LASTMOD"

# 'datetime' values use the W3C datetime format (same pattern as <lastmod>).
BAD_DATETIME=$(echo "$CHGL" | grep -o 'datetime="[^"]*"' | grep -vE 'datetime="[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(-07:00|Z|[+-][0-9]{2}:[0-9]{2})"' || true)
check "Change List: datetime format" "" "$BAD_DATETIME"

# The demo post carries a lastmod newer than its date, so it must be listed.
check_contains "Change List: demo post listed" "/post/resourcesync/" "$CHGL"

# --- Summary ------------------------------------------------------------------

echo ""
echo "ResourceSync test: $COUNT checks, $FAILURES failures"
[ "$FAILURES" = "0" ] || exit 1
