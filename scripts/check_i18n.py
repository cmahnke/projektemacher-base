#!/usr/bin/env python3
"""Check the theme's i18n files for missing translations and duplicates.

Groups all TOML files in an i18n directory by language (the last
dot separated part of the file name, e.g. 'de.toml' and 'common.de.toml'
both belong to 'de') and checks, per language:

- completeness: the merged keys of a language must cover the union of
  keys of all languages,
- per-fragment parity: a fragment (path without the language, e.g.
  'tags/common' for 'tags/common.de.toml'/'tags/common.en.toml') must
  define the same keys in every language,
- duplicates: a key must be defined in at most one file per language -
  the merge step ('scripts/merge-i18n.py') rejects duplicates, as they
  would produce invalid TOML. Comparison is case sensitive, so the
  deliberate case variants within a single fragment used by the tag
  translations ('Book'/'book') are fine.

Exits non zero and lists the problems if a check fails. Works with both
merged files and unmerged fragments.

This mirrors the grouping of the example site's 'i18n-strings' shortcode
(exampleSite/layouts/_shortcodes/i18n-strings.html).

Usage: check_i18n.py [LANG_DIR]
"""

import sys
import tomllib
from pathlib import Path

EXIT_OK = 0
EXIT_MISSING = 1
EXIT_ERROR = 2


def split_stem(rel_stem: str) -> tuple[str, str]:
    """Return (fragment id, language) for a relative file stem.

    The fragment id is the path without the language suffix ('theme' for
    'theme.de.toml', 'tags/common' for 'tags/common.de.toml'); id '' for a
    top-level merged '<lang>.toml'.
    """
    if "." in rel_stem.rsplit("/", 1)[-1]:
        fragment_id, lang = rel_stem.rsplit(".", 1)
        return fragment_id, lang
    return "", rel_stem


def collect(lang_dir: Path) -> dict[str, dict[str, set[str]]]:
    """Map language -> fragment id -> keys. Raises on unparseable TOML."""
    languages: dict[str, dict[str, set[str]]] = {}
    files = sorted(lang_dir.rglob("*.toml"))
    if not files:
        raise RuntimeError(f"No TOML files found in '{lang_dir}'")
    for file in files:
        rel_stem = file.relative_to(lang_dir).with_suffix("").as_posix()
        fragment_id, lang = split_stem(rel_stem)
        data = tomllib.loads(file.read_text(encoding="utf-8"))
        by_fragment = languages.setdefault(lang, {})
        if fragment_id in by_fragment:
            raise RuntimeError(f"Multiple files for fragment '{fragment_id or lang}' ({lang})")
        by_fragment[fragment_id] = set(data.keys())
    return languages


def find_duplicates(languages: dict[str, dict[str, set[str]]]) -> list[str]:
    problems = []
    for lang in sorted(languages):
        seen: dict[str, set[str]] = {}
        for fragment_id, keys in sorted(languages[lang].items()):
            label = f"{fragment_id}.{lang}.toml" if fragment_id else f"{lang}.toml"
            for key in keys:
                seen.setdefault(key, set()).add(label)
        for key in sorted(seen):
            if len(seen[key]) > 1:
                where = ", ".join(sorted(seen[key]))
                problems.append(f"{lang}: duplicate key '{key}' in {where}")
    return problems


def find_parity_problems(languages: dict[str, dict[str, set[str]]]) -> list[str]:
    problems = []
    fragment_ids = sorted({fid for by_fragment in languages.values() for fid in by_fragment})
    for fragment_id in fragment_ids:
        if not fragment_id:
            continue  # merged files: completeness check below covers them
        union: set[str] = set()
        for by_fragment in languages.values():
            union |= by_fragment.get(fragment_id, set())
        for lang in sorted(languages):
            keys = languages[lang].get(fragment_id)
            if keys is None:
                problems.append(f"{fragment_id}: missing file for language '{lang}'")
                continue
            missing = sorted(union - keys)
            if missing:
                shown = ", ".join(missing[:10])
                suffix = " …" if len(missing) > 10 else ""
                problems.append(
                    f"{fragment_id}.{lang}.toml: missing keys {shown}{suffix}"
                )
    return problems


def main() -> int:
    lang_dir = Path(sys.argv[1] if len(sys.argv) > 1 else "i18n")
    if not lang_dir.is_dir():
        print(f"ERROR: '{lang_dir}' is not a directory", file=sys.stderr)
        return EXIT_ERROR

    try:
        languages = collect(lang_dir)
    except (RuntimeError, tomllib.TOMLDecodeError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return EXIT_ERROR

    ok = True

    duplicates = find_duplicates(languages)
    for problem in duplicates:
        print(f"DUPLICATE: {problem}")
    ok = ok and not duplicates

    parity_problems = find_parity_problems(languages)
    for problem in parity_problems:
        print(f"PARITY: {problem}")
    ok = ok and not parity_problems

    union: set[str] = set()
    for by_fragment in languages.values():
        for keys in by_fragment.values():
            union |= keys

    for lang in sorted(languages):
        keys: set[str] = set()
        for fragment_keys in languages[lang].values():
            keys |= fragment_keys
        missing = sorted(union - keys)
        print(f"{lang}: {len(keys)} keys, missing {len(missing)}")
        if missing:
            ok = False
            shown = ", ".join(missing[:10])
            suffix = " …" if len(missing) > 10 else ""
            print(f"  missing: {shown}{suffix}")

    if not ok:
        print("MISSING TRANSLATIONS: add the keys above to every language file", file=sys.stderr)
        return EXIT_MISSING
    print("OK: all languages define the same keys, fragments are in parity, no duplicates")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
