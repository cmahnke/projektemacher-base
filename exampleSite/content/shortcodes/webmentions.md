---
title: Webmentions
params:
  displayinlist: false
  metaPage: true
  toc: true
---

# Webmentions

Renders the webmentions received for the current page from the site's `data/webmentions/mentions.json` — a thin wrapper around the `webmentions/list.html` partial, so the list can be placed anywhere in the content instead of only below the page body:

{{< webmentions >}}

The shortcode takes no parameters; it always lists the mentions targeting the page it is used on. The collector, deployment and data harvesting are covered by the theme's `services/webmentions/README.md` — the example [webmentions post](/posts/webmentions/) shows the same list rendered via the shortcode.

## See also

- [Webmentions post](/posts/webmentions/) — configuration and sample data
- [Templates](/templates/) — partials and output formats
