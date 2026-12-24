---
title: footnote
params:
  displayinlist: false
  metaPage: true
---

# footnote

Unified footnote/reference collector. Every call renders a superscript reference (`<sup id="fnref:…">` linking to `#fn:…`) and appends one entry to the page's ordered footnote store. The list itself is rendered later — on normal pages automatically by the page template, in the print build via `print/pb footnotes="true"`, or explicitly via [footnote-list](../footnote-list/) — so calls never render list content themselves. Repeated citations of the same entry share one list entry and number; the first call's data wins.

The shortcode template uses `.Inner`, so every call must be closed (`{{</* /footnote */>}}`) or self-closed (`/>}}`) — an unclosed call fails the build. Inner content is only used for structured entries, where it becomes the visible link text (replacing a plain markdown link, so cited URLs never appear twice in print).

This is a test of the footnote shortcode{{< footnote 1 "This is the footnote text." />}} in a page.

## Invocation forms

```text
{{</* footnote "The claim being supported." /*/>}}
{{</* footnote 2 "Legacy form: explicit footnote id and text." /*/>}}
{{</* footnote label="Doe 2020" content="John Doe: Example" url="https://example.org/" isbn="978-3-…" /*/>}}
{{</* footnote cite="doe2020" /*/>}}
```

| Form | Syntax | Behaviour |
| --- | --- | --- |
| Text-only | one positional argument | The argument is the footnote text. |
| Legacy | two positional arguments | First argument is the footnote id, second the text. The id fixes the footnote number. |
| Structured | named `label`/`content`/`url`/`isbn` | Builds a reference entry from the given parameters. |
| Cite | `cite="key"` | Pulls the entry with `id: key` from the page's `params.linkedart.references` front matter and merges its `label`/`content`/`url`/`isbn`. A key that matches no entry — or an entry without any displayable data — raises a build warning. |

Positional and named arguments cannot be mixed within one call.

With a closing tag and inner content, a structured call renders the inner content as the link text followed by the marker (with `url`, the inner content becomes the link):

```text
See {{</* footnote label="Doe 2020" url="https://example.org/" */>}}the study{{</* /footnote */>}} for details.
```

## Parameters

Named arguments:

| Parameter | Type | Required | Purpose |
| --- | --- | --- | --- |
| `label` | string | no | Reference label, e.g. a short citation |
| `content` | string | no | Reference content, e.g. full citation or note |
| `url` | string | no | Link target shown with the entry; linked with the inner content when present |
| `isbn` | string | no | ISBN of the referenced work |
| `cite` | string | no | Key of an entry in `params.linkedart.references` to pull label/content/url/isbn from |

Positional arguments:

| Position | Type | Required | Purpose |
| --- | --- | --- | --- |
| 0 | string | yes | Text-only form: footnote text · Legacy form: footnote id |
| 1 | string | legacy form only | Legacy form: footnote text |

## Deduplication and numbering

Each entry gets an anchor key: explicit ids keep theirs (`id…`), structured entries derive theirs from the normalized label or cite (`l…` — trimmed, whitespace collapsed, lowercased, hashed), text-only entries from the text (`t…`). Explicit ids keep their number (including 0), all other entries continue the sequence after the highest number seen so far; repeated keys reuse the number of the first call.

## Example

```text
Some text{{</* footnote 1 "The footnote text." /*/>}} continues here.

…

{{</* footnote-list */>}}
```

See [footnote-list](../footnote-list/) for the list rendering and [print/pb](print/pb/) for the print variant. For citations given as BibTeX source text instead of front-matter data, see the [`bibtex` shortcode](../bibtex/).
