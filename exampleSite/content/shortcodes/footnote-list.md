---
title: footnote-list
params:
  displayinlist: false
  metaPage: true
---

# footnote-list

Renders the footnotes collected by [footnote](../footnote/) (stored in the page's store) as a `div.footnotes` with an ordered list, each entry carrying a back-reference (`↩︎`). Deletes the store afterwards — use it once per page, after the footnotes.

On normal (non-meta) pages the page template renders the combined references section automatically ([`references/footnotes.html`](../../templates/)) — including unmarked entries from `params.linkedart.references` — so this shortcode is only needed for explicit placement, e.g. on meta pages like this one.

Renders nothing when no footnotes were collected.

## Parameters

None.

## Example

```text
Text with a note{{</* footnote 1 "The footnote text." /*/>}}.

…

{{</* footnote-list */>}}
```

## Live demo

On this meta page the page template renders no references section, so the list shortcode is called explicitly:

Text with a note{{< footnote 1 "The first footnote text." />}} and another claim{{< footnote "A text-only footnote." />}}.

{{< footnote-list >}}
