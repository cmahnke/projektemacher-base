---
title: Metadata formats
params:
  displayinlist: false
  metaPage: true
---

# Metadata output formats

The theme can generate machine readable metadata descriptions of a site or page: schema.org JSON-LD, CodeMeta for software and Linked Art for cultural heritage objects.

## `schemaorg`

Template: `schema-org.json`, typically applied to the home page or a section. It renders a `WebSite` with a `Blog` (`hasPart`) containing all `BlogPosting` entries of the section's pages.

### Parameters

| Parameter | Type | Default | Purpose |
| --- | --- | --- | --- |
| `section` | string | `post` | Section the blog posts are taken from |
| `itemType` | string | `Blog` | `@type` of the blog node |

The author information comes from the `author`/`authors` front matter or site parameters, additional `about` entities are collected from the page metadata partials (`metadata/schema.org/`).

### Enabling

```toml
[outputs]
    home = ["HTML", "schemaorg"]
```

## `codemeta`

Template: `single.codemeta.json`. Renders [CodeMeta](https://codemeta.github.io/) JSON for software pages. The metadata is built by the `metadata/codemeta/` partials, which can also parse `CITATION.cff` files (via `parse-cff.html`). The `@id` is set to the permalink of the `codemeta` output format itself.

### Enabling

```toml
[outputs]
    page = ["HTML", "codemeta"]
```

## `linkedart`

Templates: `single.linkedart.json` and `linked-art-collection.json`. Render [Linked Art](https://linked.art/) JSON-LD via the `metadata/linked-art/` partials — for single objects (e.g. postcards or works, see the `media/` partials) and for collections. Entity labels are resolved from Wikidata with the `wikidata-label.html` partial.

### Enabling

```toml
[outputFormats]
    [outputFormats.linkedart]
        mediaType = "application/ld+json"
[outputs]
    page = ["HTML", "linkedart"]
```

## `mets`

Template: `single.mets.xml`. Renders a [METS](https://www.loc.gov/standards/mets/) 1.12 document (`mets.xml`) for digitised pages: the `dmdSec` wraps MODS 3.7 descriptive metadata (title, publication year, language, the plain text page description as abstract, the site as host record), `fileSec` and the physical `structMap` reference the full-size images of the resources' IIIF Image API directory structure (`{dir}/full/full/0/default.jpg` behind the same deployment prefix the manifest generation uses), and the `iiif.structure` front matter entries become the logical `structMap` — chapter divs referencing the physical pages via `mptr` (the DFG-Viewer convention).

### Requirements

- The page's media resources need a `params.iiif` Image API directory — the `FLocat` entries reference the directories' `full/full/0/default.jpg` renditions, the build fails when the page has no such resources, when media can't be represented (audio, 3D models) or when an image resource lacks its Image API directory
- Resources that are no media at all are skipped (they are no canvases in the manifest generation either)
- The format is independent of the `iiif-manifest` output — both share the front matter contract (see [IIIF templates](iiif-templates/)); when a page enables the manifest as well, it is referenced as `altRecordID` in the `metsHdr`

The page labels (in the physical and the logical `structMap`) come from the shared `functions/media/label.html` partial — the same chain the manifest generation uses (resource `params.label`, `pageNNN`/`page-…` names, the `iiifCanvas*` i18n keys).

### Enabling

Per page front matter, alongside the manifest:

```yaml
outputs: [html, iiif-manifest, mets]
```

Working examples: [Presentation 3](/iiif/presentation-3/) and [Presentation 3 Structure Nesting](/iiif/presentation-3-nesting/) — the nesting demo covers the logical `structMap` with nested chapter divs.

### Validation

```shell
./themes/projektemacher-base/scripts/validate-mets.sh docs
```

Validates all `mets.xml` documents against the official [METS](https://www.loc.gov/standards/mets/) 1.12.1 and [MODS](https://www.loc.gov/standards/mods/) 3.7 schemas (downloaded into a cache directory, `xmllint` required). The MODS records of the `dmdSec` elements are validated in a second pass.

## Validation

The theme ships scripts to validate the generated IIIF, Linked Art and METS documents, they are typically run against the build output after `hugo`:

```shell
./themes/projektemacher-base/scripts/validate-iiif.sh docs
./themes/projektemacher-base/scripts/validate-linked-art.py docs
```

- `validate-iiif.sh` uses the [official Presentation API validator](https://github.com/IIIF/presentation-validator) and validates all `manifest.json` and `collection.json` files. The API version is detected from the `@context`, versions 2.0, 2.1, 3.0 and 4.0 (draft) are supported. The validator command can be overridden with `IIIF_VALIDATOR`, the validated versions with `IIIF_VERSIONS`.
- `validate-linked-art.py` validates single object documents (files named `linkedart.json`) against the official [JSON schemas](https://linked.art/api/1.0/schema_docs/). Collections (type `Set`) are skipped, as the schemas don't cover them. The schema source defaults to the [linked.art repository](https://github.com/linked-art/linked.art/tree/master/docs/api/1.0/schema) and can be changed with `LA_SCHEMA_BASE` or `--schema-base`, e.g. to pin a specific revision. Downloaded schemas can be cached with `LA_SCHEMA_CACHE` or `--cache`.
- `validate-mets.sh` validates all `mets.xml` documents against the official METS 1.12.1 and MODS 3.7 XML schemas, requires `xmllint`. The schemas are downloaded into a cache directory (`METS_SCHEMA_CACHE`), see the [`mets` section](#mets).

Both scripts expect the Python dependencies from the theme's `requirements.txt` (`iiif-validator` needs to be installed via `pip install git+https://github.com/IIIF/presentation-validator`).

## See also

- [IIIF templates](iiif-templates/) — the other JSON-LD output formats
- [Data lists](data-lists/) — internal JSON indexes
