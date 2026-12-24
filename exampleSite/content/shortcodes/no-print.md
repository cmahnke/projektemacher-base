---
title: no-print
params:
  displayinlist: false
  metaPage: true
---

# no-print

Screen-only wrapper: renders its inner content (as Markdown block) on the website, but emits nothing in the print/PDF build. Use it for content that only makes sense while a browser is loading or processing something — e.g. a "please wait while the graph loads" note before a graph shortcode.

The print behavior comes from the theme's `no-print.pdf-article.html` twin (`layouts/_shortcodes/no-print.pdf-article.html`), which produces no output; sites that provide their own `pdf-article` templates keep the suppression by using the theme twin (or an equivalent empty override of their own).

## Parameters

None (inner content only).

## Example

```text
{{</* no-print */>}}
This note only makes sense in the browser.
{{</* /no-print */>}}
```

## Live demo

{{< no-print >}}
This paragraph is rendered on the website (see page source / rendered HTML) but is dropped in the pdf-article print build.
{{< /no-print >}}

(Immediately above this note, the wrapped paragraph; this sentence is outside the wrapper and prints normally.)
