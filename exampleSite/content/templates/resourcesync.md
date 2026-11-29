---
title: ResourceSync
params:
  displayinlist: false
  metaPage: true
  toc: true
---

# ResourceSync

The theme ships the **ResourceSync core capabilities** ([ANSI/NISO Z39.99-2017](https://www.openarchives.org/rs/1.1/resourcesync)) for the `post` section — a fully static, build-time subset covering the Source Description, the Capability List and the Resource List. No PHP endpoint, database or build-time network access is involved: the Hugo build just emits three Sitemap-based XML documents, so any static Hugo site gets harvestable synchronization metadata for free.

## Output format definition

From the theme's `hugo.toml` (merged into every site using the theme):

```toml
[outputFormats]
  [outputFormats.rs-description]
    mediaType = "application/xml"
    baseName = "resourcesync"
    isPlainText = true
    isHTML = false
    notAlternative = true

  [outputFormats.rs-capabilitylist]
    mediaType = "application/xml"
    baseName = "capabilitylist"
    isPlainText = true
    isHTML = false
    notAlternative = true

  [outputFormats.rs-resourcelist]
    mediaType = "application/xml"
    baseName = "resourcelist"
    isPlainText = true
    isHTML = false
    notAlternative = true
```

The output files are `resourcesync.xml` (Source Description), `capabilitylist.xml` (Capability List) and `resourcelist.xml` (Resource List) next to the (home) page. Sites can override any of these values in their own config.

## Enabling it

Add the formats to the home page in the site configuration:

```toml
[outputs]
  home = ["html", "rs-description", "rs-capabilitylist", "rs-resourcelist"]
```

The theme ships the three templates (`layouts/home.rs-description.xml`, `layouts/home.rs-capabilitylist.xml`, `layouts/home.rs-resourcelist.xml`), so no site-provided template is needed — unlike [`oai-data`](oai/), which the site must provide itself.

## Templates

All three documents share the Sitemap envelope:

```xml
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"
        xmlns:rs="http://www.openarchives.org/rs/terms/">
```

- **`resourcesync.xml`** — the Source Description (`capability="description"`). Enumerates the Capability Lists of the source, one per set of resources. The theme has a single set of resources (the `post` section), hence exactly one `<url>` pointing at `/capabilitylist.xml` with `<rs:md capability="capabilitylist"/>`.
- **`capabilitylist.xml`** — the Capability List (`capability="capabilitylist"`). Carries the mandatory `<rs:ln rel="up">` link back to `/resourcesync.xml`, and one `<url>` pointing at `/resourcelist.xml` with `<rs:md capability="resourcelist"/>` — the only capability implemented.
- **`resourcelist.xml`** — the Resource List (`capability="resourcelist"`, §10.1). Carries the mandatory `<rs:ln rel="up">` link back to `/capabilitylist.xml` and the mandatory `at` attribute with the build time in UTC (`YYYY-MM-DDThh:mm:ss±hh:mm`), stating when the snapshot was taken. It enumerates the site's `post` section pages, one `<url>` each with `<loc>` and, when known, `<lastmod>` (same format as `sitemap.xml`).

Page selection mirrors the [JSON Feed](jsonfeed/) and RSS templates: drafts are excluded by Hugo automatically, pages with `metaPage = true` or `displayinlist = false` (either casing) are excluded explicitly. No fixity is computed — no `hash`, `length` or `type` attributes — and only HTML representations of pages are listed, not page resources (images, PDFs, …).

## Discovery

A Destination can discover the capabilities three ways (framework §6.3); the theme implements two of them:

- **HTML link** (§6.3.3): every page advertises the Capability List in its document head as `<link href="…" rel="resourcesync" />` — see `layouts/_partials/html/head/links.html`. The link is emitted from `site.Home`'s output formats, so enablement is central and the URL is stable across page kinds.
- **`robots.txt`** (§6.3.4): the Resource List is a Sitemap, so the theme's `robots.txt` template adds a second `Sitemap:` directive pointing at `/resourcelist.xml` (see `layouts/robots.txt`).

The third way — the well-known URI `/.well-known/resourcesync` (§6.3.2) — is intentionally not used; the Source Description lives at `/resourcesync.xml` instead. A site that wants the well-known URI can add a `static/.well-known/resourcesync` stub pointing at it.

## Caveats

- **Single list:** the implementation always emits one `<urlset>` per document and no indexes. Sites with more than 50,000 posts (the Sitemap protocol limit) will need Resource List sharding with a `<sitemapindex>` Resource List Index (§10.2) — not implemented yet.
- **Not implemented:** Change Lists, Resource Dumps, Change Dumps and their manifests (§11–13), related-resource links (§14: mirrors, alternates, patches, Memento, collections, provenance), and the Change Notification / Framework / Archives addenda. The Capability List therefore advertises only `resourcelist`.
- **Hard-coded section:** the Resource List enumerates the `post` section only. Sites using a different content section must override `layouts/home.rs-resourcelist.xml` (and their `Section` filter) themselves.
- The example site enables the formats and ships one demo post under `content/post/`, so its demo build produces a non-empty Resource List.

## See also

- [Output formats](/templates/) — the theme's other output formats
- [OAI-PMH](oai/) — the other harvesting protocol shipped by the theme
- [JSON Feed](jsonfeed/) / [sitemap.xml](/templates/404-robots/) — same page selection and `<lastmod>` conventions
