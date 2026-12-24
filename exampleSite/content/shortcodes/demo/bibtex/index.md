---
title: BibTeX
params:
  displayinlist: false
  linkedart:
    references:
      - id: doe2020
        label: "Doe 2020"
        content: "John Doe: The Example Book. Example Press"
        url: "https://example.org/doe2020"
        isbn: "978-3-16-148410-0"
      - id: unmarked2019
        label: "Unmarked 2019"
        content: "Jane Roe: An Unmarked Example"
---

# BibTeX on a normal page

Live test for the [`bibtex` shortcode](../../bibtex/) mixed with
[`footnote`](../../footnote/) forms on a regular (non-meta) page, where
the page template renders the combined references section automatically
(markers below are expected to read 0, 1, 2, 2, 3, with the unmarked
linked-art reference appended as 4).

An explicit-zero-id footnote{{< footnote 0 "An explicit zero-id footnote." />}}
and a text-only footnote claim{{< footnote "Plain footnote text." />}}
<!-- markdownlint-disable MD034 -->
and a BibTeX `@book` citation{{< bibtex >}}
@book{doe2020,
  author = {Doe, John},
  title = {The {Example} Book},
  publisher = {Example Press},
  year = {2020},
  isbn = {978-3-16-148410-0},
}
{{< /bibtex >}}
followed by the same work cited via `cite=` against this page's
`params.linkedart.references`{{< footnote cite="doe2020" />}}
(reusing marker 2), and a structured footnote{{< footnote label="Lee 2019" content="Kim Lee: On Examples" url="https://example.org/lee2019" />}}
to finish.
<!-- markdownlint-enable MD034 -->
