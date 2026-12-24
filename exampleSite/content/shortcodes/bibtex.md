---
title: bibtex
params:
  displayinlist: false
  metaPage: true
---

# bibtex

Parses a single BibTeX entry from the shortcode's inner content and collects it as a structured footnote/reference entry — the same ordered page store, numbering, deduplication and superscript marker as the [`footnote` shortcode](../footnote/), rendered later by the combined references section (explicitly via [`footnote-list`](../footnote-list/) on this meta page). Use it when a citation exists as BibTeX source text instead of [`cite=`](../footnote/) front-matter data.

The call must be paired — it reads `.Inner`, so every call needs a closing tag — and use the angle-bracket shortcode form, not the percent-sign Markdown form, so the entry stays raw and is not processed as Markdown. Line breaks are insignificant everywhere: the entry may be written on one line or pretty-printed over many, breaks are allowed around `=` and inside values, and blank lines, trailing commas and `%` comments between fields are tolerated.

```text
{{</* bibtex */>}}
@book{doe2020,
  author = {Doe, John},
  title = {Example},
  year = {2020},
}
{{</* /bibtex */>}}
```

## Parameters

None. The BibTeX entry is the inner content. (The former `file=` parameter, which pointed at a page resource, was removed — that stub always failed the build. Legacy invocations now degrade instead of erroring: `file=` is ignored entirely, and a self-closed/empty call warns and collects an empty text marker.)

## Field mapping

The parser (`functions/references/parse-bibtex.html`) maps the entry onto the structured store fields `label`/`content`/`url`/`isbn`, so all references renderers work unchanged:

| BibTeX | Result |
| --- | --- |
| `author` / `editor` surnames + `year` (or first `\d{4}` in `date` when `year` is empty) | `label` — `Doe 2020`, `Doe & Smith 2020`, `Doe et al. 2020`. Fallback order: editor surnames when no author; surnames alone when no year; the year alone when there are no names at all; then `organization`; then the citation key |
| full author names, `title`, container (`journal` / `booktitle` / `publisher` / `school` / `institution` / `organization`, type-preferred), `series`, `volume`, `number`, `edition`, `address`, month + year, `pages`, editor (`(ed.)`), `note`, `howpublished` | `content` — one composed citation string |
| `url`, else `\url{…}` in `howpublished`, else `doi` as `https://doi.org/…` | `url` (rendered as a DOI link when applicable) |
| `isbn` | `isbn` |

Container choice is type-preferred (`article` → `journal`; `incollection`/`inproceedings`/`conference` → `booktitle`; `phdthesis`/`mastersthesis` → `school`; `techreport` → `institution`; otherwise the first non-empty of `journal`, `booktitle`, `publisher`, `school`, `institution`, `organization`). Only that one container is used — competing container fields are dropped — except that a differing `publisher` is appended after a `booktitle` container (`Collected Examples. Example Press`). The remaining fields form a comma-joined tail in this order: `series`; volume as `12(3)`, `12`, or `no. 3` when only `number` is given; `edition` as-is; `address`; month + year (`March 2020`, or the month alone); pages as `pp. X` with `--` rendered as an en dash. An editor segment (`… (ed.)`) is added only when both author and editor are present, and a `howpublished` without `\url{…}` becomes a trailing note sentence.

Values may be braced, quoted (`title = "…"`) or bare (`year = 2020`). Only the 23 fields named above are read — any other field is ignored — and the first `name=` occurrence in the entry body wins, so duplicates or field-like text inside a value or comment can shadow the real field. Bare values must start with a letter or digit and contain no spaces or commas; quoted values cannot contain escaped quotes. Braces nest by case protection (`{The {Example} Book}`) and double braces for corporate authors (`{{Acme Corp}}`); up to three brace levels are matched. Names use the usual `Last, First` or `First Last` forms; split on ` and `. Multi-word surnames yield only their last token (`de la Cruz` → `Cruz`), and name parts after a second comma (`Doe, John, Jr.`) are dropped. Cleaning only collapses whitespace and strips braces — LaTeX commands and accents in values otherwise pass through literally.

## Deduplication and numbering

The anchor key derives from the synthesized label (normalized, hashed — like a structured `footnote` call, with the BibTeX citation key as fallback), so repeated citations of the same work share one list entry and number; the first call's data wins. Two different works with the same label (e.g. a book and an article both by Doe in 2020) therefore merge — the same limitation as structured `footnote` calls.

## Failure modes

The build never fails on bad BibTeX: a field that is present but unbalanced or nested too deeply raises a warning naming the field and that field is skipped; inner content that is not a parsable `@type{key, …}` entry (including `@string`/`@preamble`/`@comment`) raises a warning (`[bibtex] could not parse BibTeX entry in <page>: <first 80 characters>`) and is collected as a plain text entry. `@string` macros and `#` concatenation in values are not resolved — braced/quoted/bare literals only.

Entry shape: exactly one `@type{key, …}` entry is parsed (parenthesized `@{…}` entries, multiple entries in one call, or trailing junk after the final `}` — whitespace and `%` comments excepted — all fall back to the text entry). A fieldless `@book{key}` does parse, yielding the key as label and empty content.

## Live demo

Each example below is rendered live; the eight markers appear in order in the list at the end of this page (expected warnings for examples 7 and 8 in the build log).

<!-- markdownlint-disable MD034 -->
1. Canonical multiline `@book` with case-protected title and ISBN{{< bibtex >}}
@book{doe2020,
  author = {Doe, John},
  title = {The {Example} Book},
  publisher = {Example Press},
  year = {2020},
  isbn = {978-3-16-148410-0},
}
{{< /bibtex >}}

2. `@article` with two authors, volume/number/pages and DOI only (no `url`){{< bibtex >}}
@article{smith2021,
  author = {Smith, Jane and Müller, Hans},
  title = {A Study of Examples},
  journal = {Journal of Examples},
  volume = {12},
  number = {3},
  pages = {1--10},
  year = {2021},
  doi = {10.1234/example.2021},
}
{{< /bibtex >}}

3. `@inproceedings` with quoted-string fields and a `url`{{< bibtex >}}
@inproceedings{lee2019,
  author = "Lee, Kim",
  title = "On Examples",
  booktitle = "Proceedings of the Example Conference",
  year = "2019",
  pages = "42--47",
  url = "https://example.org/lee2019",
}
{{< /bibtex >}}

4. `@misc` with a double-braced corporate author, `\url{…}` in `howpublished` and no year{{< bibtex >}}
@misc{acme,
  author = {{Acme Corporation}},
  title = {Annual Example Report},
  howpublished = {\url{https://example.org/acme}},
  note = {Accessed 2024},
}
{{< /bibtex >}}

5. Three authors (→ *et al.*), title wrapped across lines mid-value and a bare (unbraced) year{{< bibtex >}}
@book{mahnke2023,
  author = {Mahnke, Christian and Doe, John and Smith, Jane},
  title = {A Very Long Title That
           Wraps Across Lines},
  publisher = {Example Press},
  year = 2023,
}
{{< /bibtex >}}

6. The `@book` from example 1 again, written as a single line — it reuses marker 1{{< bibtex >}}@book{doe2020, author = {John Doe}, title = {The {Example} Book}, publisher = {Example Press}, year = {2020}, isbn = {978-3-16-148410-0},}{{< /bibtex >}}

7. Intentionally malformed (unbalanced `author` value; warns and falls back to the citation key as label){{< bibtex >}}
@book{broken,
  author = {Doe, John}
{{< /bibtex >}}

8. Not a BibTeX entry at all (warns and is collected as plain text){{< bibtex >}}This is not a BibTeX entry.{{< /bibtex >}}
<!-- markdownlint-enable MD034 -->

{{< footnote-list >}}
