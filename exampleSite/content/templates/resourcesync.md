---
title: ResourceSync
params:
  displayinlist: false
  metaPage: true
  toc: true
---

# ResourceSync

The theme ships the **ResourceSync core capabilities** ([ANSI/NISO Z39.99-2017](https://www.openarchives.org/rs/1.1/resourcesync)) for the `post` section — a fully static, build-time subset covering the Source Description, the Capability List, the Resource List and the Change List. No PHP endpoint, database or build-time network access is involved: the Hugo build just emits four Sitemap-based XML documents, so any static Hugo site gets harvestable synchronization metadata for free.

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

  [outputFormats.rs-changelist]
    mediaType = "application/xml"
    baseName = "changelist"
    isPlainText = true
    isHTML = false
    notAlternative = true
```

The output files are `resourcesync.xml` (Source Description), `capabilitylist.xml` (Capability List), `resourcelist.xml` (Resource List) and `changelist.xml` (Change List) next to the (home) page. Sites can override any of these values in their own config.

## Enabling it

Add the formats to the home page in the site configuration:

```toml
[outputs]
  home = ["html", "rs-description", "rs-capabilitylist", "rs-resourcelist", "rs-changelist"]
```

Per-section lists (one set per blog section, as ResourceSync sets):

```toml
[outputs]
  section = ["html", "rs-capabilitylist", "rs-resourcelist", "rs-changelist"]
```

The theme ships the three home templates (`layouts/home.rs-description.xml`, `layouts/home.rs-capabilitylist.xml`, `layouts/home.rs-resourcelist.xml`, `layouts/home.rs-changelist.xml`) and the section templates (`layouts/section.rs-capabilitylist.xml`, `layouts/section.rs-resourcelist.xml`, `layouts/section.rs-changelist.xml`), so no site-provided template is needed. ResourceSync is **static only**: the manifest check (`functions/iiif/has-manifest`) and page selection run entirely at build time — there is no PHP endpoint, no freshness requirement (`at` is the build time), and no catalog server.

## Templates

All documents share the Sitemap envelope:

```xml
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"
        xmlns:rs="http://www.openarchives.org/rs/terms/">
```

- **`resourcesync.xml`** (home) — the Source Description (`capability="description"`). Enumerates the Capability Lists of the source, one per set of resources: the site-wide list plus one `<url>` per `post` section that enables the per-section outputs, each with `<rs:md capability="capabilitylist"/>`.
- **`capabilitylist.xml`** (home and per section) — the Capability List (`capability="capabilitylist"`). The home one lists every set's Resource and Change List; section ones list only that section's resourcelist and changelist. Each carries the mandatory `<rs:ln rel="up">` link back to `/resourcesync.xml`.
- **`resourcelist.xml`** (home and per section) — the Resource List (`capability="resourcelist"`, §10.1). Carries the mandatory `at` attribute with the build time in UTC (`YYYY-MM-DDThh:mm:ss±hh:mm`), stating when the snapshot was taken. It enumerates the IIIF-entity posts (`functions/iiif/has-manifest.html`), one `<url>` each with `<loc>` and, when known, `<lastmod>` (same format as `sitemap.xml`).
- **`changelist.xml`** (home and per section) — the Change List (`capability="changelist"`, §10.2). Lists the pages of the Resource List whose `lastmod` differs from their creation date and is newer — entries carry `<rs:md change="updated" datetime="…"/>` (the change time, same format as `lastmod`) instead of a `<lastmod>` element and are ordered most-recent-first (§10.2). Deletions cannot be tracked in static build output, so `updated` is the only change type; the `at` attribute is the build time as above.

Page selection mirrors the [JSON Feed](jsonfeed/) and RSS templates: drafts are excluded by Hugo automatically, pages with `metaPage = true` or `displayinlist = false` (either casing) are excluded explicitly, and only pages with an `iiif-manifest` output are listed. No fixity is computed — no `hash`, `length` or `type` attributes — and only HTML representations of pages are listed, not page resources (images, PDFs, …).

## Discovery

A Destination can discover the capabilities three ways (framework §6.3); the theme implements two of them:

- **HTML link** (§6.3.3): every page advertises the Capability List in its document head as `<link href="…" rel="resourcesync" />` — see `layouts/_partials/html/head/links.html`. Section pages advertise their own section Capability List; all other page kinds advertise the home page's (stable URL, see `section.rs-*.xml`).
- **`robots.txt`** (§6.3.4): the Resource Lists are Sitemaps, so the theme's `robots.txt` template adds a `Sitemap:` directive per list (home + every per-section list, see `layouts/robots.txt`).

The third way — the well-known URI `/.well-known/resourcesync` (§6.3.2) — is intentionally not used; the Source Description lives at `/resourcesync.xml` instead. A site that wants the well-known URI can add a `static/.well-known/resourcesync` stub pointing at it.

## Caveats

- **Sharding:** the implementation always emits one `<urlset>` per document and no indexes. Sites with more than 50,000 posts (the Sitemap protocol limit) will need Resource List sharding with a `<sitemapindex>` Resource List Index (§10.2) — not implemented yet.
- **Not implemented:** Resource Dumps, Change Dumps and their manifests (§11–13), related-resource links (§14: mirrors, alternates, patches, Memento, collections, provenance), and the Change Notification / Framework / Archives addenda. The Capability List therefore advertises only `resourcelist` and `changelist`. All output is static (build time only, no server endpoint) — freshness is not required by the spec.
- **Section filter:** the Resource Lists enumerate `Section == "post"` pages that are IIIF entities (`functions/iiif/has-manifest.html`). Sites using a different content section must override `layouts/home.rs-resourcelist.xml` / `layouts/section.rs-resourcelist.xml` (and their `Section` filter) themselves.
- The example site enables the formats and ships one demo post under `content/post/` whose `lastmod` is newer than its `date`, so the demo build produces a non-empty Resource List and Change List.

## See also

- [Output formats](/templates/) — the theme's other output formats
- [JSON Feed](jsonfeed/) / [sitemap.xml](/templates/404-robots/) — same page selection and `<lastmod>` conventions
