---
title: comment
params:
  displayinlist: false
  metaPage: true
---

# comment

Wraps the inner content in an HTML comment (`<!-- … -->`) — it stays in the published HTML source but is not displayed.

This shortcode shadows Hugo's built-in `comment` shortcode, which was deprecated in Hugo 0.143.0 and removed in a later release. Existing `{{</* comment */>}}` calls keep working through the theme without the deprecation warning.

Note the difference to the old built-in: the deprecated shortcode discarded the inner content completely, while this implementation keeps it in the page source.

## Parameters

None (inner content only).

## Example

```text
{{</* comment */>}}This text is only visible in the page source.{{</* /comment */>}}
```

## Live demo

The following comment is only visible in the page source of this page:

{{< comment >}}This text is only visible in the page source.{{< /comment >}}

Careful: the inner content must not contain `--`, as this would end the HTML comment early. The [html/comment](html/comment/) shortcode behaves identically.
