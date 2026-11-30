# OAI-PMH 2.0 repository endpoint

The theme ships a self-contained [OAI-PMH 2.0](https://www.openarchives.org/OAI/2.0/openarchivesprotocol.htm)
repository built for cheap, PHP-only shared hosting and a fully static
Hugo site. There is no database: the site build emits a JSON snapshot
of every record, the PHP endpoint pulls it over HTTP, caches it, and
renders live OAI-PMH 2.0 XML from the cache.

This document describes the complete pipeline and how to operate it.

# Process overview

```
Hugo build (GitHub Pages)
   |
   | layouts/home.oai-data.json -> docs/oai/oai.json  (static file)
   v
oai.php (web host) -- pulls snapshot when cache is stale --> data/
   |                (OAI_CACHE_SECONDS, default 300s)
   |
   | harvester requests ?verb=ListRecords&set=…&from=…
   v
live OAI-PMH 2.0 XML response (all six verbs)
```

The web host holds no build credentials; the build machine holds no
web host credentials. If the pull fails, the last good cache is served
instead of an error — the endpoint degrades gracefully rather than
breaking for harvesters.

# 1. The PHP dispatcher (this repository, `services/oai/`)

| File                  | Purpose                                                    |
|-----------------------|------------------------------------------------------------|
| `oai.php`             | GET-only front controller: reads `$_GET`, dispatches on `verb` |
| `config.php`          | Configuration, all values overridable via environment variables |
| `lib/json.php`        | Pull + atomic cache of the Hugo snapshot, validation       |
| `lib/render.php`      | Verb dispatch, `set`/`from`/`until` filtering, `resumptionToken` pagination, XML rendering |
| `oai2.xsl`            | Browser stylesheet (vendored unchanged from EPrints, see below) — applied client-side only |
| `.htaccess`           | MIME for `oai2.xsl` (`AddType text/xsl .xsl`) — browsers refuse `text/plain` XSL |
| `data/.htaccess`      | Denies direct HTTP access to the cached snapshot           |

## Browser frontend (XSLT)

The endpoint advertises `oai2.xsl` via the `xml-stylesheet`
processing instruction that `lib/render.php:oaiRespondXml` emits
right after the `<?xml?>` prolog. Browsers fetch the XSL from the
same directory and render HTML; harvesters (and `view-source`)
ignore the PI — the XML payload itself is byte-identical.

- `oai2.xsl` is vendored **unchanged** from the EPrints project
  (`lib/static/oai2.xsl`, LGPL-3.0, © 2022 University of Southampton,
  author Christopher Gutteridge). The header/attribution in the file
  is kept as-is. It uses XSLT 1.0, which all browser-native
  processors support (no server-side XSLT, no `php-xsl` needed).
- The stylesheet renders all six verbs (`Identify`, `ListSets`,
  `ListMetadataFormats`, `ListIdentifiers`, `ListRecords`,
  `GetRecord`) plus `<error>`, and its QuickLinks / set / resumption
  navigation is relative (`?verb=…`), resolving against `oai.php`.

## Configuration (`config.php` / environment)

| Variable              | Default                                       | Meaning                                     |
|-----------------------|-----------------------------------------------|---------------------------------------------|
| `OAI_DATA_URL`        | `https://projektemacher.org/oai/oai.json`    | Snapshot source (pull mode)                 |
| `OAI_DATA_DIR`        | `./data`                                      | Local cache directory (see nginx note below) |
| `OAI_CACHE_SECONDS`   | `300`                                         | Re-pull interval for the snapshot           |
| `OAI_PAGE_SIZE`       | `100`                                         | Records per response page                   |
| `OAI_STYLESHEET`      | `oai2.xsl`                                    | `xml-stylesheet` href; `none` (any case) disables the PI |

- Only GET is accepted, POST (and other methods) return 405.
- All six verbs are implemented: `Identify`, `ListSets`,
  `ListMetadataFormats`, `ListIdentifiers`, `ListRecords`,
  `GetRecord`. Only metadata format `oai_dc` (unqualified Dublin Core:
  title, date, identifier, type, language, plus post-reuse
  description, subject, coverage, rights, source and relation — see
  below) is advertised.
- Filtering: `set` matches a blog setSpec (`projektemacher:<blog>`)
  or `projektemacher:all` for the complete repository; `from` /
  `until` compare ISO datestamps (date-only `until` is inclusive for
  the whole day).
- Pagination: `pageSize` records per response (default 100);
  pagination state travels in `resumptionToken`
  (base64url JSON `{offset, set, from, until}`). Tampered tokens
  answer `badResumptionToken`.
- Pagination: `pageSize` records per response (default 100);
  pagination state travels in `resumptionToken`
  (base64url JSON `{offset, set, from, until}`). Tampered tokens
  answer `badResumptionToken`.
- Errors carry HTTP 400 plus an `<error code="…">` child with the
  spec-defined code (`badVerb`, `badArgument`, `badResumptionToken`,
  `idDoesNotExist`, `noRecordsMatch`, `cannotDisseminateFormat`).
- There is no `deleted` semantics initially: drafts are excluded by
  the Hugo partial before the snapshot is built. Wire up deletions
  later if the corpus ever removes published posts.

## Snapshot format

`docs/oai/oai.json` (see `layouts/home.oai-data.json`):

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
      "manifestURL": "https://xn--krhenbeisser-hcb.de/…/manifest.json",
      "description": "A short description",
      "subjects": ["Danzig", "Postcard"],
      "coverage": ["Danzig", "1925", "54.35, 18.65"],
      "rights": "https://example.org/rights",
      "source": "Field notes",
      "relations": ["https://www.wikidata.org/entity/Q123"],
      "setSpec": "projektemacher:kraehenbeisser"
    }
  ]
}
```

One record per post (never per canvas); `manifestURL` is emitted only
for IIIF entities and becomes one `<dc:relation>` per manifest. Record
identifiers are `oai:projektemacher.org:<blog>/<slug>`; a
non-default (English) variant appends `.<lang>` and becomes its own
record with its own identifier. `subjects`, `coverage` and `relations`
are accepted as a scalar string or a string slice; scalar values are
normalized to one-element slices by `oaiValidateData`. The renderer
emits `dc:title`, `dc:date`, `dc:identifier`, `dc:type`, `dc:language`
always plus `dc:description`, `dc:subject` (repeatable),
`dc:coverage` (repeatable), `dc:rights`, `dc:source` and
`dc:relation` (manifest URL first, then `relations`) only when
non-empty.

## Configuration (`config.php` / environment)

| Variable              | Default                                       | Meaning                                     |
|-----------------------|-----------------------------------------------|---------------------------------------------|
| `OAI_DATA_URL`        | `https://projektemacher.org/oai/oai.json`    | Snapshot source (pull mode)                 |
| `OAI_DATA_DIR`        | `./data`                                      | Local cache directory (see nginx note below) |
| `OAI_CACHE_SECONDS`   | `300`                                         | Re-pull interval for the snapshot           |
| `OAI_PAGE_SIZE`       | `100`                                         | Records per response page                   |

On nginx give the data directory no HTTP exposure either by pointing
`OAI_DATA_DIR` outside of the document root or by adding a location
block:

```nginx
location ^~ /oai/data/ {
    deny all;
}
```

On Apache the XSL MIME type is already handled by the top-level
`.htaccess` (`AddType text/xsl .xsl`). On nginx add:

```nginx
location ~ \.xsl$ {
    types { }
    default_type text/xsl;
}
```

# 2. Deploying to the web host

The host needs PHP >= 8 and HTTPS. Apache hosts get `data/.htaccess`
deployed automatically; on nginx use the block above.

Deployment (rsync over SSH, all paths configured via environment
variables — the same connection variables as the webmention service):

```
export DEPLOY_SERVER=webhost.example.org   # or set in the workflow secrets
export DEPLOY_USER=deploy
export DEPLOY_PATH=/home/deploy            # absolute base dir, no trailing
                                           # slash - the service lives in the
                                           # fixed 'projektemacher.org/services/oai'
                                           # subdir
export DEPLOY_PASS=…                       # password auth via sshpass;
                                           # unset = local ssh agent/key
./scripts/oai/deploy.sh [--dry-run]
```

The connection usage is defined **exactly once** in
`scripts/oai/host.sh`: the four variables above are the only ones it
understands (there is no port or host-key variable - the connection
always uses port 22, host keys are collected with `ssh-keyscan`).
Only application files are synchronized - the cached `data/` on the
host is protected from `rsync --delete` (only the tracked
`data/.htaccess` is kept in place). Use `--dry-run` to preview. Point
the site's endpoint parameter at the deployed `oai.php`.

Note: unlike the webmention service, the OAI snapshot is *pulled* by
the endpoint over HTTP, so there is no data harvest over the
deployment connection. The only thing deployed is the dispatcher
itself.

# 3. Deploy workflow

`.github/workflows/oai-deploy.yaml` (theme repository) fires on
commits (`services/oai/**`, `scripts/oai/**`, the workflow file) and
on manual *workflow_dispatch*:

- job `deploy`: variable check + connection test via `host.sh`,
  `php -l` on every service PHP file, the full `test-oai.sh`
  suite, the rsync deployment, and a post-deploy `Identify` check
  over the same connection.

Required **repository Actions secrets** (the deployment connection):

| Secret             | Meaning                                     |
|--------------------|---------------------------------------------|
| `DEPLOY_SERVER`    | web host hostname                           |
| `DEPLOY_USER`      | SSH user                                    |
| `DEPLOY_PATH`      | absolute base directory on the host - the service lives in the fixed subdirectory `projektemacher.org/services/oai` |
| `DEPLOY_PASS`      | SSH password (sshpass); without a private SSH key |

The same secrets also drive the webmention deployment
(`scripts/webmention/host.sh`) — one connection, two services.

# 4. Getting records into a Hugo build

No fetch step, no HTTP, no SSH at build time: the snapshot is built
as part of the site's normal `hugo` build, from the front matter
already in the repository:

- `layouts/home.oai-data.json` (site layout, `oai-data` output
  format) selects posts via `layouts/_partials/blog-posts.html`,
  resolves external landing URLs via
  `layouts/_partials/page-url.html`, and derives identifiers,
  sets and datestamps from the content paths.
- The `oai-data` output format must be enabled for the home page
  (`outputs = ["oai-data", …]` in the site config) and the template
  must exist — otherwise Hugo warns and skips rendering.

# 5. Site configuration

```toml
[params.oai]
  baseURL = 'https://webhost.example.org/oai/oai.php'
  adminEmail = 'admin@example.org'
```

Setting `baseURL` opts the site in: the value is the repository's
canonical URL (OAI-PMH spec term, Identify's `<baseURL>`). The
theme provides no default on purpose. With `baseURL` set, every
page advertises the repository in the document head
(`<link rel="alternate" type="application/xml"
title="OAI-PMH">`) — see `layouts/_partials/html/head/links.html` —
and the snapshot records `baseURL` as the repository's own URL.
That snapshot field is informational metadata only: Identify
answers `<baseURL>` from the live request URL
(`lib/render.php:oaiRequestUrl`), and the snapshot's pull source is
the unrelated `OAI_DATA_URL` environment variable (section
"Configuration" above) — the two must not be conflated.

# 6. Operations

- **Snapshot not updating:** check `data/oai-cache.json` mtime on the
  host — the endpoint re-pulls at most every `OAI_CACHE_SECONDS`.
  A stale cache with a failing pull is served as-is (graceful
  degradation); fix the `OAI_DATA_URL` or GitHub Pages outage.
- **Forcing a run:** Actions -> "Deploy OAI-PMH" ->
  `workflow_dispatch`.
- **Raising page size:** set `OAI_PAGE_SIZE` via the environment
  (e.g. in the host's PHP-FPM pool config).

# 7. Tests

| Script                           | Covers                        |
|----------------------------------|-------------------------------|
| `scripts/oai/test-oai.sh`        | Endpoint behaviour with a fixture snapshot: Identify, ListSets, filtering, resumptionToken pagination, GetRecord, error codes, XML well-formedness; stylesheet PI placement, `oai2.xsl` fetch, and `xsltproc` transform of a verb response |
| `hugo` (site) + `jq`             | Snapshot sanity: record count, setSpec coverage |
