---
title: ResourceSync demo post
description: "Demo post in the 'post' section, listed by the ResourceSync resource list"
date: 2025-01-15
lastmod: 2025-02-20
---

# ResourceSync demo post

A regular post in the `post` section. The theme's ResourceSync
Resource List (`/resourcelist.xml`, see
[templates/resourcesync](/templates/resourcesync/)) enumerates exactly
the pages in this section, so this page appears there with its
`<loc>` and `<lastmod>`. Its `lastmod` is newer than the creation
`date`, so the Change List (`/changelist.xml`) lists it as
`rs:md change="updated"` — the demo build produces a non-empty
Change List as well.

The example site's documentation content lives in `content/posts/`,
not `content/post/`; this page exists so the demo build produces a
non-empty Resource List.
