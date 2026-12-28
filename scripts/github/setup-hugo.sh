#!/usr/bin/env bash

set -e -o pipefail

DEFAULT_VARIANT="extended_"
DEFAULT_OS="linux"
DEFAULT_ARCH="amd64"

if [ -z "$VARIANT" ] ; then
  VARIANT=$DEFAULT_VARIANT
fi

if [ -z "$OS" ] ; then
  OS=$DEFAULT_OS
fi

if [ -z "$ARCH" ] ; then
  ARCH=$DEFAULT_ARCH
fi

case "$1" in
  http*)
    URL="$1"
    ARCHIVE="$(basename "$URL")"
    if [ -n "$HUGO_VERSION" ] ; then
      if [ "$(expr "$URL" : ".*$HUGO_VERSION")" -eq 0 ]; then
        echo "Version mismatch between '$HUGO_VERSION' and '$URL'"
        exit 1
      fi
    fi
    ;;
  *)
    if [ -n "$1" ] ; then
      HUGO_VERSION="$1"
    fi

    if [ -z "$HUGO_VERSION" ] ; then
      echo "HUGO_VERSION not set, exiting"
      exit 2
    fi

    if [ "$HUGO_VERSION" = "latest" ] ; then
      # Resolve the *current* upstream release at runtime. The API token is
      # optional: without one we still resolve, but warn, because the
      # unauthenticated limit (60 req/hr per egress IP) is easily exhausted
      # on shared CI runners. Never fall back to a pinned version here.
      GITHUB_API_TOKEN="${GITHUB_TOKEN:-${GH_TOKEN:-}}"
      LATEST_URL="https://api.github.com/repos/gohugoio/hugo/releases/latest"
      LATEST_BODY="$(mktemp)"
      trap 'rm -f "$LATEST_BODY" 2>/dev/null || true' EXIT

      CURL_ARGS=(-sS --retry 3 --connect-timeout 10 --max-time 60
                 -H "Accept: application/vnd.github+json")
      if [ -n "$GITHUB_API_TOKEN" ] ; then
        CURL_ARGS+=(-H "Authorization: Bearer ${GITHUB_API_TOKEN}")
      else
        echo "WARNING: No GITHUB_TOKEN/GH_TOKEN set; using the unauthenticated GitHub API for Hugo 'latest'. This is subject to shared-IP rate limits." >&2
        if [ -n "${GITHUB_ACTIONS:-}" ] ; then
          echo "::warning::No GITHUB_TOKEN/GH_TOKEN set; Hugo 'latest' resolution uses the unauthenticated GitHub API and is subject to shared-IP rate limits."
        fi
      fi

      if ! HTTP_CODE="$(curl "${CURL_ARGS[@]}" -o "$LATEST_BODY" -w '%{http_code}' "$LATEST_URL")" ; then
        echo "Failed to query $LATEST_URL for the latest Hugo release" >&2
        exit 4
      fi

      if [ "$HTTP_CODE" != "200" ] ; then
        echo "Failed to resolve latest Hugo release: HTTP $HTTP_CODE from $LATEST_URL" >&2
        cat "$LATEST_BODY" >&2
        case "$HTTP_CODE" in
          403|429)
            echo "Hint: this is likely a GitHub API rate limit. Re-run with GITHUB_TOKEN/GH_TOKEN set (authenticated limit is 1000 req/hr per repo)." >&2
            ;;
        esac
        exit 4
      fi

      HUGO_VERSION="$(grep '"tag_name":' "$LATEST_BODY" | head -n 1 | cut -d '"' -f 4 | sed 's/^v//')" || true
      if ! printf '%s' "$HUGO_VERSION" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+$' ; then
        echo "Failed to parse a valid Hugo version from $LATEST_URL (got '${HUGO_VERSION}'). Response was:" >&2
        cat "$LATEST_BODY" >&2
        exit 4
      fi
      echo "Resolved latest Hugo version: $HUGO_VERSION"
    fi

    ARCHIVE="hugo_${VARIANT}${HUGO_VERSION}_${OS}-${ARCH}.tar.gz"
    URL="https://github.com/gohugoio/hugo/releases/download/v${HUGO_VERSION}/${ARCHIVE}"
    ;;
esac

echo "Using '$URL' to get '$ARCHIVE'"

curl -fsSL --retry 3 --connect-timeout 10 --max-time 300 -O "${URL}"
mkdir -p "${HOME}/.local/hugo" "${HOME}/.local/bin"
#echo "PATH is '$PATH'"
tar -C "${HOME}/.local/hugo" -xf "${ARCHIVE}"
mv "${HOME}/.local/hugo/hugo" "${HOME}/.local/bin/"
rm -r "${ARCHIVE}" "${HOME}/.local/hugo"
# GITHUB_PATH expects *directories*, one per line. It is unset outside
# GitHub Actions, so guard for local runs. Also put the dir on PATH for
# this step so the verification below works.
export PATH="${HOME}/.local/bin:$PATH"
if [ -n "${GITHUB_PATH:-}" ] ; then
  echo "${HOME}/.local/bin" >> "${GITHUB_PATH}"
fi


if ! [ -x "$(command -v hugo)" ]; then
  echo "'hugo' not installed"
  exit 3
else
  echo "Hugo: $(hugo version)"
fi

if ! [ -x "$(command -v sass)" ]; then
  echo "'sass' not installed"
else
  echo "Dart Sass: $(sass --version)"
fi

if ! [ -x "$(command -v go)" ]; then
  echo "'go' not installed"
else
  echo "Go: $(go version)"
fi


if ! [ -x "$(command -v node)" ]; then
  echo "'node' not installed"
else
  echo "Node.js: $(node --version)"
fi
