#!/usr/bin/env python3
"""Smoke tests for 'scripts/merge-i18n.py' against the theme's i18n fragments.

Runs the merger on temporary copies of 'i18n/' (the tracked fragments are
never touched) and asserts:

- merging succeeds, merged '<lang>.toml' files parse and contain exactly
  the union of the fragment keys (values included),
- the tag fragments ('common', 'christianmahnke', 'ric',
  'vintagereality', 'yaapb', 'never-built', 'kinderbuecher', 'labs',
  'vorsatzpapier', 'schriftmuster')
  contribute 256 keys per language (case-insensitive duplicates are
  consolidated in 'common'),
- fragments are deleted after merging, kept with '--keep',
- a duplicate key across fragments fails the merge and writes nothing,
- re-running on a merged-only directory is a no-op.

Usage: test-merge-i18n.py   (exit code non zero on failure)
"""

import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
I18N_DIR = ROOT / "i18n"
MERGER = ROOT / "scripts" / "merge-i18n.py"

TAG_IDS = [
    "common",
    "christianmahnke",
    "ric",
    "vintagereality",
    "yaapb",
    "never-built",
    "kinderbuecher",
    "labs",
    "vorsatzpapier",
    "schriftmuster",
]
TAG_KEY_COUNT = 256


def load(path: Path) -> dict:
    return tomllib.loads(path.read_text(encoding="utf-8"))


def fragment_files(lang_dir: Path) -> list[Path]:
    """All fragment files below 'lang_dir' (merged '<lang>.toml' excluded)."""
    return [
        f
        for f in sorted(lang_dir.rglob("*.toml"))
        if f.parent != lang_dir or "." in f.stem
    ]


def copy_fragments(target: Path) -> None:
    target.mkdir(parents=True)
    for file in fragment_files(I18N_DIR):
        dest = target / file.relative_to(I18N_DIR)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(file, dest)


def run_merger(lang_dir: Path, *extra: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(MERGER), str(lang_dir), *extra],
        capture_output=True,
        text=True,
    )


def languages(lang_dir: Path) -> list[str]:
    return sorted({f.stem.rsplit(".", 1)[-1] for f in fragment_files(lang_dir)})


def expected(lang_dir: Path, lang: str) -> dict:
    merged: dict = {}
    for file in fragment_files(lang_dir):
        if file.stem.rsplit(".", 1)[-1] == lang:
            merged.update(load(file))
    return merged


def test_merge(tmp: Path) -> None:
    print("test: merge fragments, fragments deleted")
    lang_dir = tmp / "merge"
    copy_fragments(lang_dir)
    langs = languages(lang_dir)
    assert langs, "no fragments found"
    want = {lang: expected(lang_dir, lang) for lang in langs}

    result = run_merger(lang_dir)
    assert result.returncode == 0, f"merger failed:\n{result.stdout}{result.stderr}"
    assert not fragment_files(lang_dir), "fragments were not deleted after merge"

    for lang in langs:
        got = load(lang_dir / f"{lang}.toml")
        assert got == want[lang], f"{lang}.toml does not equal the fragment union"

    print("test: --keep retains fragments")
    lang_dir = tmp / "keep"
    copy_fragments(lang_dir)
    result = run_merger(lang_dir, "--keep")
    assert result.returncode == 0, f"merger --keep failed:\n{result.stderr}"
    assert fragment_files(lang_dir), "fragments missing although --keep was given"

    print("test: tag fragments contribute 256 keys per language")
    for lang in langs:
        want_tags = {
            key: value
            for tag_id in TAG_IDS
            for key, value in load(I18N_DIR / "tags" / f"{tag_id}.{lang}.toml").items()
        }
        assert len(want_tags) == TAG_KEY_COUNT, (
            f"{lang}: expected {TAG_KEY_COUNT} tag keys, got {len(want_tags)}"
        )
        got = load(tmp / "keep" / f"{lang}.toml")
        for key, value in want_tags.items():
            assert got.get(key) == value, f"{lang}: tag key '{key}' lost or altered in merge"
        assert {
            "photo",
            "drawing",
            "status",
            "eBay",
            "digitalImages",
            "Japan",
            "Lost Place",
            "Themes",
            "Ornamental",
            "Damask",
            "Fraktur",
        } <= set(got), f"{lang}: expected consolidated tag keys missing from '{lang}.toml'"

    print("test: re-running on merged-only directory is a no-op")
    result = run_merger(tmp / "merge")
    assert result.returncode == 0, f"second merger run failed:\n{result.stderr}"


def test_duplicate_rejected(tmp: Path) -> None:
    print("test: duplicate key across fragments is rejected, nothing written")
    lang_dir = tmp / "duplicate"
    copy_fragments(lang_dir)
    # Append a key that already exists in another fragment of the same language.
    victim = next(f for f in fragment_files(lang_dir) if f.stem == "labs.en")
    donor_key = next(iter(load(I18N_DIR / "tags" / "common.en.toml")))
    with victim.open("a", encoding="utf-8") as handle:
        handle.write(f'\n[{donor_key}]\nother = "duplicate"\n')

    result = run_merger(lang_dir)
    assert result.returncode != 0, "merger accepted a duplicate key"
    assert "duplicate key" in result.stderr, f"unexpected merger output:\n{result.stderr}"
    for lang in languages(lang_dir):
        assert not (lang_dir / f"{lang}.toml").exists(), (
            f"{lang}.toml was written although the merge failed"
        )
    assert fragment_files(lang_dir), "fragments must survive a failed merge (no --keep)"


def main() -> int:
    if not I18N_DIR.is_dir():
        print(f"ERROR: '{I18N_DIR}' is not a directory", file=sys.stderr)
        return 2
    with tempfile.TemporaryDirectory(prefix="i18n-merge-test-") as tmp:
        test_merge(Path(tmp))
        test_duplicate_rejected(Path(tmp))
    print("OK: all merge-i18n smoke tests passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
