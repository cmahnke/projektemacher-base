#!/usr/bin/env bash
#
# Merges i18n fragments named '<id>.<lang>.toml' into '<lang>.toml' and deletes
# the fragments afterwards. The merged files are gitignored, the fragments are
# tracked. MUST be run before building multilingual sites (exampleSite, CI) -
# if fragments are present at build time, Hugo's multilingual i18n loader fails
# with '"art-x-<id>.<lang>": language: tag is not well-formed' because it parses
# the filename as a BCP47 language tag. See README.md, section 'i18n language
# files'.
#
# The actual merging (TOML parsing, duplicate-key detection across fragments)
# lives in '../../merge-i18n.py'; this script is kept as the stable entry
# point for downstream sites that call 'scripts/init/*.sh'. Extra arguments
# ('--keep') are passed through. Without arguments the theme's own 'i18n'
# directory ('../../i18n' relative to this script) is merged.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)"

if [ $# -eq 0 ]; then
  set -- "$(cd "$SCRIPT_DIR/../.." && pwd)/i18n"
fi

exec python3 "$SCRIPT_DIR/../merge-i18n.py" "$@"
