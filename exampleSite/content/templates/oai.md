---
title: OAI-PMH
params:
  displayinlist: false
  metaPage: true
  toc: true
---

# OAI-PMH

The theme ships a self-contained [OAI-PMH 2.0](https://www.openarchives.org/OAI/2.0/openarchivesprotocol.htm) repository in `services/oai/` — a PHP dispatcher for cheap shared hosting with no database. The Hugo build emits a JSON snapshot of every record (`oai.json`), the PHP endpoint pulls it over HTTP, caches it, and renders live OAI-PMH 2.0 XML from the cache, so the site itself stays 100% static. See `services/oai/README.md` for the complete pipeline, deployment and operations guide.

## Output format definition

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

The snapshot template is **provided by the site**, not by the theme (like the [linkset template](linkset/)): the site's `layouts/home.oai-data.json` must emit the JSON snapshot described below. When the format is enabled but no template exists, Hugo warns (`found no layout file`) and skips rendering — the configuration alone does not produce `oai.json`.

> [!NOTE]
> `services/oai/README.md` § "Getting records into a Hugo build" refers to `layouts/home.oai-data.json` together with the partials `blog-posts.html` and `page-url.html` as if they shipped with the theme; they currently exist neither in the theme nor in the example site. Sites must provide the snapshot template themselves until the theme ships one.

## Snapshot contract

`docs/oai/oai.json` (with the defaults above):

```json
{
  "repository": {
    "name": "Projektemacher",
    "baseURL": "https://static.projektemacher.org/services/oai/oai.php",
    "adminEmail": "projektemacher@projektemacher.org",
    "earliestDatestamp": "2020-07-28T16:51:27Z",
    "granularity": "YYYY-MM-DDThh:mm:ssZ",
    "protocolVersion": "2.0"
  },
  "sets": [
    { "setSpec": "projektemacher:kraehenbeisser", "setName": "Krähenbeißer" },
    { "setSpec": "projektemacher:all",            "setName": "Projektemacher (complete)" }
  ],
  "records": [
    {
      "identifier": "oai:projektemacher.org:kraehenbeisser/kurische-nehrung",
      "datestamp": "2020-07-29T10:22:44Z",
      "date": "2020-07-29",
      "title": "Die Kurische Nehrung",
      "language": "de",
      "type": "Text",
      "landingURL": "https://xn--krhenbeisser-hcb.de/…",
      "setSpec": "projektemacher:kraehenbeisser"
    }
  ]
}
```

Record identifiers are `oai:projektemacher.org:<blog>/<slug>`; a non-default (English) variant appends `.<lang>` and becomes its own record with its own identifier. The endpoint implements all six verbs (`Identify`, `ListSets`, `ListMetadataFormats`, `ListIdentifiers`, `ListRecords`, `GetRecord`) with `set`/`from`/`until` filtering and `resumptionToken` pagination; only `oai_dc` (minimal Dublin Core) is advertised. If a pull fails, the last good cache is served — the endpoint degrades gracefully instead of erroring for harvesters.

## Site configuration

```toml
[params.oai]
  endpoint = 'https://webhost.example.org/oai/oai.php'
  adminEmail = 'admin@example.org'
```

The theme's default `hugo.toml` already sets `endpoint = 'https://static.projektemacher.org/services/oai/oai.php'`; site configs can override or unset it. With `endpoint` set, every page advertises the repository in the document head (`<link rel="alternate" type="application/xml" title="OAI-PMH">`) — see `layouts/_partials/html/head/links.html`. The example site keeps this commented out (opt-in, like the webmentions endpoint):

```toml
[params.oai]
  # endpoint = 'https://webhost.example.org/oai/oai.php'
```

The dispatcher is configured separately via environment variables (`OAI_DATA_URL`, `OAI_DATA_DIR`, `OAI_CACHE_SECONDS`, `OAI_PAGE_SIZE`, `OAI_STYLESHEET`) — see `services/oai/README.md` § "Configuration" for the full table.

## Caveats

- The example site does not enable `oai-data` and provides no snapshot template, so `oai.json` is not part of its build output; the docs describe the contract consuming sites implement.
- There is no `deleted` semantics: drafts are excluded by the site's snapshot template before the snapshot is built.
- Deployment (`.github/workflows/oai-deploy.yaml`, `scripts/oai/deploy.sh`) shares the webmentions deployment connection (`DEPLOY_SERVER`/`DEPLOY_USER`/`DEPLOY_PATH`/`DEPLOY_PASS`) — see `services/oai/README.md` § "Deploy workflow".

## See also

- [Output formats](/templates/) — the theme's other output formats, including [JSON Feed](jsonfeed/)
- [Linkset](linkset/) — another site-provided output template
- [Site parameters](/config/params/) — `oai.endpoint` in the metadata integrations section
