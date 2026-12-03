---
title: IIIF
params:
  displayinlist: false
  metaPage: true
  toc: true
---

# IIIF support

This theme generates [IIIF](https://iiif.io/) resources at three levels:

- **Manifests** ([Presentation API](https://iiif.io/api/presentation/3.0/)) — one manifest per page opt-in, rendering the page's `resources` as canvases. Plain images (resources without an Image API path) are embedded directly, GLB model resources become Presentation 4 `Scene` containers (see [Page metadata](page-metadata/#3d-models)), and a two-sided "leaflet" layout can be triggered with the `hint: leaflet-front` / `leaflet-back` resource params — see [Page metadata](page-metadata/). Selected via the `iiif-manifest` output format. The [`mets`](/templates/metadata-formats/#mets) output format renders the same front matter as a [METS](https://www.loc.gov/standards/mets/) 1.12/MODS 3.7 document.
- **Collections** ([Presentation API](https://iiif.io/api/presentation/3.0/)) — aggregations of manifests on home and term pages. Selected via the `iiif-collection` output format.
- **Images** ([Image API](https://iiif.io/api/image/3.0/)) — tile generation is handled outside of Hugo, see `scripts/iiif.sh`.

## Presentation API versions

| Version | Status | Context |
| --- | --- | --- |
| 3 | Default, stable | `http://iiif.io/api/presentation/3/context.json` |
| 4 | Draft (4.0.0-draft) | `http://iiif.io/api/presentation/4/context.json` |

The version is selected per page or globally, see [Presentation 4](presentation-4/).

## Presentation API 2 is no longer supported

Generation of Presentation API 2 manifests (the former `iiif` output format with `sc:Manifest`/`sc:Sequence` vocabulary, templates `_default/single.json` and `_default/single.iiif.json`) has been phased out — the templates were removed. Pages still using `iiifContext` with a `presentation/2` context produce no manifest output at all.

**Migration path:**

1. Set `outputs` to include `iiif-manifest` instead of `iiif`
2. Move manifest front matter to the `iiif.` namespace, see [Page metadata](page-metadata/). Notably `iiifMetadata` → `iiif.metadata` and `iiifStructure` → `iiif.structure`
3. `iiifAttribution` is replaced by `iiif.requiredStatement`, `iiifLogo` by `iiif.logo`

## Pages in this section

- [Configuration](configuration/) — site level `hugo.toml` settings
- [Page metadata](page-metadata/) — front matter reference for manifests and viewers
- [Annotations](annotations/) — working example for the `annotations` resource params
- [Presentation 3](presentation-3/) — working example generating an API 3 manifest
- [Presentation 4](presentation-4/) — the version switch, draft caveats and an API 4 manifest example
- [IIIF shortcodes](/shortcodes/iiif/iiif/) and [iiif/presentation](/shortcodes/iiif/presentation/) — embedding viewers in markdown (part of the [shortcodes section](/shortcodes/))

## See also

- Site params overview: [Site params](/posts/site-params/)
