---
title: OAI-PMH
params:
  displayinlist: false
  metaPage: true
  toc: true
---

# OAI-PMH

The theme ships a self-contained [OAI-PMH 2.0](https://www.openarchives.org/OAI/2.0/openarchivesprotocol.htm) repository in `services/oai/` — a PHP dispatcher for cheap shared hosting with no database. The Hugo build emits a JSON snapshot of every record (`oai.json`), the PHP endpoint pulls it over HTTP, caches it, and renders live OAI-PMH 2.0 XML from the cache, so the site itself stays 100% static. See `services/oai/README.md` for the complete pipeline, deployment and operations guide.

From the theme's `hugo.toml` (merged into every site using the theme):

```toml
[outputFormats]
  [outputFormats.oai-data]
    mediaType = "application/json"
    baseName = "oai"
    isPlainText = true
    isHTML = false
    notAlternative = true
```

The output file is `oai.json` next to the page. Sites can override any of these values in their own config.

## Enabling it

Add the format to the home page in the site configuration:

```toml
[outputs]
  home = ["html", "oai-data"]
```

The theme ships a generic snapshot template (`layouts/home.oai-data.json`): a single-section site needs no site-provided template. Sites with a multi-blog layout override it (or first the `_partials/oai-site-config.html` hook — see the snapshot header comment) to publish per-blog sets. When the format is enabled, Hugo renders `oai.json` from the theme template; sites with their own `layouts/home.oai-data.json` shadow it.

## Snapshot contract

`oai.json` (with the defaults above):

```json
{
  "repository": {
    "name": "My Site",
    "baseURL": "https://static.projektemacher.org/services/oai/oai.php",
    "adminEmail": "admin@example.org",
    "earliestDatestamp": "2020-07-28T16:51:27Z",
    "granularity": "YYYY-MM-DDThh:mm:ssZ",
    "protocolVersion": "2.0"
  },
  "sets": [
    { "setSpec": "all", "setName": "My Site", "description": "" }
  ],
  "records": [
    {
      "identifier": "oai:projektemacher.org:example/kurische-nehrung",
      "datestamp": "2020-07-29T10:22:44Z",
      "date": "2020-07-29",
      "title": "Die Kurische Nehrung",
      "language": "de",
      "type": "Text",
      "landingURL": "https://example.org/kurische-nehrung/",
      "manifestURL": "https://example.org/kurische-nehrung/manifest.json",
      "description": "A short description",
      "subjects": ["Danzig", "Postcard"],
      "coverage": ["Danzig", "1925", "54.35, 18.65"],
      "rights": "https://example.org/rights",
      "source": "Field notes",
      "relations": ["https://www.wikidata.org/entity/Q123"],
      "setSpec": "all"
    }
  ]
}
```

Only the core fields (`identifier`, `datestamp`, `title`, `date`, `language`, `type`, `landingURL`, `setSpec`) are required. `manifestURL` is emitted only for IIIF entities and becomes `<dc:relation>` — one record per post, never per canvas. `type` is pre-mapped to a DCMI type by `functions/dc/type-map.html` (`book→Text`, `postcard→Image`, …). Sets with zero surviving records are dropped so `ListRecords&set=…` never answers `noRecordsMatch` for an advertised empty set. Record identifiers are `oai:projektemacher.org:<slug>` in the single-section default: `<identifierPrefix>:<blog>/<slug>`; a non-default (English) variant appends `.<lang>`. The endpoint implements all six verbs (`Identify`, `ListSets`, `ListMetadataFormats`, `ListIdentifiers`, `ListRecords`, `GetRecord`) with `set`/`from`/`until` filtering and `resumptionToken` pagination; only `oai_dc` (minimal Dublin Core) is advertised. If a pull fails, the last good cache is served — the endpoint degrades gracefully instead of erroring for harvesters.

## Site configuration

```toml
[params.oai]
  baseURL = 'https://webhost.example.org/oai/oai.php'
  adminEmail = 'admin@example.org'
```

Setting `baseURL` opts the site in: with `baseURL` set, every page advertises the repository in the document head (`<link rel="alternate" type="application/xml" title="OAI-PMH">`) — see `layouts/_partials/html/head/links.html` — and the snapshot records it as the repository's canonical URL (OAI-PMH spec term, Identify's `<baseURL>`). The theme provides no default on purpose: a site that omits `baseURL` advertises nothing, so no `<link>` ever points at an endpoint without a matching `oai.json`. The example site keeps this commented out (opt-in, like the webmentions endpoint):

```toml
[params.oai]
  # baseURL = 'https://webhost.example.org/oai/oai.php'
```

The dispatcher is configured separately via environment variables (`OAI_DATA_URL`, `OAI_DATA_DIR`, `OAI_CACHE_SECONDS`, `OAI_PAGE_SIZE`, `OAI_STYLESHEET`) — see `services/oai/README.md` § "Configuration" for the full table.

## Caveats

- The example site does not enable `oai-data` and provides no snapshot template, so `oai.json` is not part of its build output; the docs describe the contract consuming sites implement.
- There is no `deleted` semantics: drafts are excluded by the site's snapshot template before the snapshot is built.
- Deployment (`.github/workflows/oai-deploy.yaml`, `scripts/oai/deploy.sh`) shares the webmentions deployment connection (`DEPLOY_SERVER`/`DEPLOY_USER`/`DEPLOY_PATH`/`DEPLOY_PASS`) — see `services/oai/README.md` § "Deploy workflow".

## See also

- [Output formats](/templates/) — the theme's other output formats, including [JSON Feed](jsonfeed/)
- [Linkset](linkset/) — another site-provided output template
- [Site parameters](/config/params/) — `oai.baseURL` in the metadata integrations section
