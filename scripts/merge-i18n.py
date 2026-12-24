#!/usr/bin/env python3
"""Merge i18n fragments ('<id>.<lang>.toml') into '<lang>.toml' files.

Groups the TOML files in a directory by language (the last dot separated
part of the file name, e.g. 'common.de.toml' and 'de.toml' both belong to
'de'), parses every fragment with 'tomllib' and writes one merged
'<lang>.toml' per language with a small built-in serializer (standard
library only, so the script also runs in CI jobs and site setups that
install no Python packages). Fragments are deleted
after a successful merge unless '--keep' is given - they MUST be gone at
Hugo build time, as Hugo's multilingual i18n loader would otherwise parse
fragment file names as BCP47 language tags ('art-x-<id>.<lang>': language:
tag is not well-formed). See README.md, section 'i18n language files'.

Duplicate top-level keys across fragments of one language are a hard
error (the previous 'cat' based merge in 'scripts/init/i18n.sh' produced
invalid TOML in that case). Key comparison is case sensitive, so the
deliberate case variants within a single fragment used by the tag
translations ('Book'/'book') remain legal.

If a merged '<lang>.toml' already exists next to fragments it is
regenerated (with a warning) instead of keeping the stale file and
leaving the fragments behind, which used to break multilingual builds.
With no fragments present the script is a no-op.

Usage: merge-i18n.py [LANG_DIR] [--keep]
"""

import argparse
import json
import re
import sys
import tomllib
from pathlib import Path

EXIT_OK = 0
EXIT_ERROR = 2


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="merge-i18n.py",
        description="Merge i18n TOML fragments into per-language files",
    )
    parser.add_argument(
        "lang_dir",
        nargs="?",
        default="i18n",
        help="Directory with '<id>.<lang>.toml' fragments (default: i18n)",
    )
    parser.add_argument(
        "--keep",
        action="store_true",
        help="Keep the fragment files after merging (default: delete them)",
    )
    return parser.parse_args()


def fragments_of(lang_dir: Path) -> dict[str, list[Path]]:
    """Group fragment files by language; '<lang>.toml' is the merge target.

    Fragments may live in subdirectories (e.g. the per-blog tag fragments
    in 'tags/'); only a top-level '<lang>.toml' without a dot in its stem
    counts as an already merged file.
    """
    by_lang: dict[str, list[Path]] = {}
    for file in sorted(lang_dir.rglob("*.toml")):
        if file.parent == lang_dir and "." not in file.stem:
            continue  # merged '<lang>.toml', regenerated below
        lang = file.stem.rsplit(".", 1)[-1]
        by_lang.setdefault(lang, []).append(file)
    return by_lang


def collect_merged(files: list[Path]) -> dict | None:
    """Parse fragments and merge them; None (with errors printed) on failure."""
    merged: dict = {}
    origins: dict[str, Path] = {}
    duplicates: list[str] = []
    for file in files:
        try:
            data = tomllib.loads(file.read_text(encoding="utf-8"))
        except tomllib.TOMLDecodeError as error:
            print(f"ERROR: cannot parse '{file}': {error}", file=sys.stderr)
            return None
        for key, value in data.items():
            if key in merged:
                duplicates.append(
                    f"duplicate key '{key}' in '{file}' (first defined in '{origins[key]}')"
                )
                continue
            merged[key] = value
            origins[key] = file

    if duplicates:
        for line in duplicates:
            print(f"ERROR: {line}", file=sys.stderr)
        return None
    return merged


_BARE_KEY = re.compile(r"[A-Za-z0-9_-]+")


def _toml_key(key: str) -> str:
    return key if _BARE_KEY.fullmatch(key) else json.dumps(key, ensure_ascii=False)


def _toml_value(value) -> str:
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, bool):  # before int: bool is an int subclass
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return repr(value)
    if isinstance(value, list):
        return "[" + ", ".join(_toml_value(item) for item in value) + "]"
    raise TypeError(f"unsupported TOML value type: {type(value).__name__}")


def _emit_table(lines: list[str], prefix: tuple[str, ...], table: dict) -> None:
    scalars = {k: v for k, v in table.items() if not isinstance(v, dict)}
    subtables = {k: v for k, v in table.items() if isinstance(v, dict)}
    if prefix or scalars:
        if lines:
            lines.append("")
        if prefix:
            lines.append("[" + ".".join(_toml_key(part) for part in prefix) + "]")
        for key, value in scalars.items():
            lines.append(f"{_toml_key(key)} = {_toml_value(value)}")
    for key, value in subtables.items():
        _emit_table(lines, prefix + (key,), value)


def dumps_toml(data: dict) -> str:
    """Serialize a dict to TOML (standard library only; see module docstring)."""
    lines: list[str] = []
    _emit_table(lines, (), data)
    return "\n".join(lines) + "\n" if lines else ""


def write_language(lang_dir: Path, lang: str, files: list[Path], merged: dict, keep: bool) -> bool:
    target = lang_dir / f"{lang}.toml"
    if target.exists():
        print(f"WARNING: '{target}' already exists, regenerating it from fragments", file=sys.stderr)

    try:
        target.write_text(dumps_toml(merged), encoding="utf-8")
    except (OSError, TypeError) as error:
        print(f"ERROR: cannot write '{target}': {error}", file=sys.stderr)
        return False
    print(f"{lang}: merged {len(files)} fragment(s), {len(merged)} keys -> '{target}'")

    if not keep:
        for file in files:
            file.unlink()
    return True


def main() -> int:
    args = parse_args()
    lang_dir = Path(args.lang_dir)
    if not lang_dir.is_dir():
        print(f"ERROR: '{lang_dir}' is not a directory", file=sys.stderr)
        return EXIT_ERROR

    by_lang = fragments_of(lang_dir)
    if not by_lang:
        print(f"No i18n fragments found in '{lang_dir}', nothing to merge")
        return EXIT_OK

    # Validate every language first, so a failure leaves the directory
    # untouched (no half-merged output, no prematurely deleted fragments).
    prepared: dict[str, dict] = {}
    for lang in sorted(by_lang):
        merged = collect_merged(by_lang[lang])
        if merged is None:
            return EXIT_ERROR
        prepared[lang] = merged

    ok = True
    for lang in sorted(prepared):
        ok = write_language(lang_dir, lang, by_lang[lang], prepared[lang], args.keep) and ok
    return EXIT_OK if ok else EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
